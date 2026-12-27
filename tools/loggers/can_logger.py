"""
CAN logger for the Haas/Trumpf HL laser bus (CB1 <-> CLV power supply).

Haas framing (decoded from the CB1 and CLVK 2020 firmware):
  11-bit ID = message type * 8 + sender node (0-7)
  data[0]   = destination bitmask (bit n = node n, FF = all)
  data[1..] = payload, 16-bit values big-endian (high byte first; confirmed against the CLV EEPROM screen)
  CB1 = node 6 (mask 40h), power supply = node 0 (mask 01h)

Writes logs/can_<date-time>.csv (raw) and .log (decoded).
Listen-only by default: the adapter never ACKs or sends.

Examples (pick the line for your adapter):
  python can_logger.py --interface pcan   --channel PCAN_USBBUS1 --bitrate 1000000
  python can_logger.py --interface slcan  --channel COM5        --bitrate 1000000
  python can_logger.py --interface gs_usb --channel 0           --bitrate 1000000
CANBdR setting -> bitrate: 1 = 1000000, 2 = 500000, 3 = 200000, 4 = 100000
(0 = 1.6 Mbit/s, which most adapters cannot do).
"""
import argparse
import csv
import datetime as dt
import os
import sys

try:
    import can
except ImportError:
    # Install into whichever Python is running this script (VS Code, py, python...)
    import subprocess
    print("python-can not found for", sys.executable, "- installing it now...")
    subprocess.call([sys.executable, "-m", "pip", "install", "--user", "python-can", "pyserial"])
    try:
        import can
    except ImportError:
        sys.exit("Could not install python-can. Run:  \"" + sys.executable + "\" -m pip install python-can pyserial")

HERE = os.path.dirname(os.path.abspath(__file__))
LOGDIR = os.path.join(HERE, "logs")

NODES = {0: "PSU", 1: "CB1"}

# Names: decoded from firmware. "?" = meaning inferred, not confirmed.
TYPES = {
    0x0A: "start pulsing?", 0x14: "end of parameter set / trigger?",
    0x1E: "PAR pulse period us (24-bit)", 0x20: "PAR pulse duration us",
    0x22: "PAR field EF06 x500", 0x24: "PAR field EF07 x500",
    0x26: "PAR pulse count", 0x28: "PAR peak power W",
    0x3C: "reset counters?", 0x3E: "?", 0x40: "laser off?", 0x42: "laser on?",
    0x48: "fault/warning code (big-endian)", 0x4A: "release assignment?", 0x4C: "request assignment?",
    0x4E: "shutter close?", 0x50: "shutter open?", 0x52: "shutter closed reply (to 4Eh)",
    0x54: "shutter open reply?", 0x56: "fault acknowledge?", 0x58: "?",
    0x5A: "supply status/announce?", 0x64: "data request", 0x18: "laser status bits",
    0x98: "PulsVrl? (150)", 0x9A: "L_100 W", 0x9C: "PQL_100 W", 0x9E: "PL_MAX kW",
    0xA0: "WL_100 J", 0xA2: "PL_100 kW", 0xA4: "P_SCHW kW", 0xA6: "pump power check limit", 0xA8: "L_PQL_100 W", 0xAC: "PQL_LOW / PQL_HIGH %",
    0xAA: "L_MIN W", 0xB2: "pulse counter?", 0xB4: "pulse counter copy?", 0xF2: "firmware ID", 0x0C: "reply to 0Ah", 0xBC: "lamp limit (x1000 pulses)?",
    0xC8: "U_ZWK V", 0xCA: "U_SOLLgrIST V", 0xCC: "U_ELKO_G V", 0xCE: "Z_TIME_A s",
    0xD0: "U_BOOST_A V", 0xD2: "U_ZK_A_MAX V", 0xD4: "U_L_A_500 V",
    0xD6: "MP_SOLL kW", 0xD8: "MP_ST11 kW", 0xDA: "MP_ST12 kW",
    0xDC: "U_P_PULS kW", 0xDE: "U_E_PDEND V", 0xE0: "W_PULS_CLV J",
    0xE4: "PQL_P_CLV %", 0xE8: "LF_AKT % / LF_MAX %", 0xF4: "?", 0xF8: "mode flag?",
    0xFA: "keep-alive",
}


class _Frame:
    """Minimal message object so decode() works for both drivers."""
    def __init__(self, arbitration_id, data, extended=False, error=False):
        self.arbitration_id = arbitration_id
        self.data = bytes(data)
        self.dlc = len(self.data)
        self.is_extended_id = extended
        self.is_error_frame = error


def _pip(*pkgs):
    import subprocess
    subprocess.call([sys.executable, "-m", "pip", "install", "--user", "--quiet", *pkgs])


def bit_timing(cap, bitrate, target_sp=87.5):
    """Exact bit timing for this adapter's clock and limits, sample point near 87.5 %."""
    best = None
    for brp in range(max(1, cap.brp_min), cap.brp_max + 1, max(1, cap.brp_inc)):
        if cap.fclk_can % (brp * bitrate):
            continue
        ntq = cap.fclk_can // (brp * bitrate)
        for tseg2 in range(max(1, cap.tseg2_min), cap.tseg2_max + 1):
            tseg1 = ntq - 1 - tseg2
            if not (max(2, cap.tseg1_min) <= tseg1 <= cap.tseg1_max):
                continue
            sp = 100.0 * (1 + tseg1) / ntq
            score = (abs(sp - target_sp), -ntq)
            if best is None or score < best[0]:
                best = (score, brp, tseg1, tseg2, sp)
    if best is None:
        sys.exit(f"Adapter clock {cap.fclk_can} Hz cannot make exactly {bitrate} bit/s.")
    return best[1:]


def candlelight_frames(index, bitrate, listen_only=True):
    """Read a candleLight (gs_usb) adapter directly, in true hardware listen-only.

    python-can's own gs_usb driver always opens in normal mode (the adapter
    would ACK every frame), so this talks to the gs_usb library itself.
    Any bitrate works, including the Haas 200 kbit/s.
    """
    try:
        import usb, gs_usb, libusb_package  # noqa: F401
    except ImportError:
        print("Installing USB support (pyusb, gs_usb, libusb-package)...")
        _pip("pyusb", "gs_usb", "libusb-package")
    import libusb_package
    lib = libusb_package.get_library_path()
    if lib:  # put libusb-1.0.dll where pyusb looks for it
        d = os.path.dirname(str(lib))
        os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(d)
    from gs_usb.gs_usb import GsUsb
    from gs_usb.gs_usb_frame import GsUsbFrame
    from gs_usb.constants import GS_CAN_MODE_NORMAL, GS_CAN_MODE_LISTEN_ONLY, GS_CAN_MODE_HW_TIMESTAMP

    devs = GsUsb.scan()
    if len(devs) <= index:
        sys.exit(f"No candleLight adapter found (found {len(devs)}). Is it plugged in, BOOT switch in "
                 "normal position, and flashed with candleLight firmware?")
    dev = devs[index]
    try:
        cap = dev.device_capability
    except Exception as e:  # usb.core.USBError etc.
        msg = str(e)
        print("\nWindows would not let us open the adapter:", msg)
        if "NOT_SUPPORTED" in msg.upper() or "not supported" in msg.lower() or "Errno 40" in msg or "Errno 12" in msg:
            print("-> WinUSB driver is not on 'canable2 gs_usb' (Interface 0). Device Manager: right-click it,\n"
                  "   Update driver > Browse > Let me pick > Universal Serial Bus devices > WinUsb Device,\n"
                  "   or Zadig: Options > List All Devices > canable2 gs_usb (Interface 0) > WinUSB > Install.")
        elif "ACCESS" in msg.upper() or "Errno 13" in msg or "BUSY" in msg.upper():
            print("-> Another program has the adapter open. Close the canable.io updater tab, Cangaroo,\n"
                  "   SavvyCAN or any other CAN tool, then unplug and replug the adapter.")
        else:
            print("-> Unplug and replug the adapter and try again; if it repeats, send this message to Claude.")
        sys.exit(1)
    brp, tseg1, tseg2, sp = bit_timing(cap, bitrate)
    dev.set_timing(prop_seg=1, phase_seg1=tseg1 - 1, phase_seg2=tseg2, sjw=min(tseg2, cap.sjw_max), brp=brp)
    print(f"bit timing: brp {brp}, tseg1 {tseg1}, tseg2 {tseg2}, sample point {sp:.1f} %")
    mode = (GS_CAN_MODE_LISTEN_ONLY if listen_only else GS_CAN_MODE_NORMAL) | GS_CAN_MODE_HW_TIMESTAMP
    dev.start(mode)
    lo = bool(dev.device_flags & GS_CAN_MODE_LISTEN_ONLY)
    print(f"candleLight: {dev}  clock {cap.fclk_can/1e6:g} MHz  {bitrate} bit/s  listen-only={lo}")
    if listen_only and not lo:
        dev.stop()
        sys.exit("This adapter firmware does not offer listen-only; refusing to join the bus. Use --active to override.")
    f = GsUsbFrame()
    try:
        while True:
            if dev.read(f, 500):
                yield _Frame(f.arbitration_id, f.data[:f.can_dlc], f.is_extended_id, f.is_error_frame)
    finally:
        dev.stop()


def dests(mask):
    if mask == 0xFF:
        return "ALL"
    return ",".join(NODES.get(n, f"n{n}") for n in range(8) if mask >> n & 1) or "none"


def decode(msg):
    if msg.is_extended_id:
        return f"extended ID {msg.arbitration_id:08X} (not Haas framing)"
    t, src = msg.arbitration_id >> 3, msg.arbitration_id & 7
    d = bytes(msg.data)
    name = TYPES.get(t, "")
    s = f"type {t:02X}h from {NODES.get(src, f'n{src}')} to {dests(d[0]) if d else '-'}"
    pay = d[1:]
    if t == 0x64 and pay:
        s += f"  requests {pay[0]:02X}h ({TYPES.get(pay[0], '')})"
    elif t == 0x48 and len(pay) >= 2:
        s += f"  code {int.from_bytes(pay[:2], 'big'):04X}h"
    elif t in (0xE8, 0xAC) and len(pay) == 2:
        s += f"  {pay[0]} % / {pay[1]} %"
    elif t == 0xF2 and len(pay) >= 4:
        s += f"  firmware '{pay[:4].decode('latin-1')}' rev {pay[4:].hex()}"
    elif len(pay) == 2:
        s += f"  value {int.from_bytes(pay, 'big')}"
    elif len(pay) == 4:
        s += f"  value {int.from_bytes(pay, 'big')}"
    elif pay:
        s += f"  payload {pay.hex(' ')}"
    return s + (f"  [{name}]" if name else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interface", required=True)
    ap.add_argument("--channel", required=True)
    ap.add_argument("--bitrate", type=int, default=200000)
    ap.add_argument("--active", action="store_true",
                    help="NOT listen-only (adapter will ACK frames). Default is listen-only.")
    if len(sys.argv) == 1:
        # Started with no arguments (e.g. the Run button in VS Code): ask.
        print("Jhoinrch RH-02 PRO / CANable with candleLight firmware: type candlelight, channel 0")
        i = input("Adapter type [candlelight]: ").strip() or "candlelight"
        c = input("Channel [0]: ").strip() or "0"
        b = input("Bitrate [200000]: ").strip() or "200000"
        sys.argv += ["--interface", i, "--channel", c, "--bitrate", b]
    a = ap.parse_args()

    os.makedirs(LOGDIR, exist_ok=True)
    base = os.path.join(LOGDIR, "can_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S"))
    if a.interface.lower() in ("candlelight", "gs_usb"):
        bus = None
        frames = candlelight_frames(int(a.channel or 0), a.bitrate, listen_only=not a.active)
    else:
        if a.interface == "slcan" and a.bitrate not in (10000, 20000, 50000, 100000, 125000, 250000, 500000, 750000, 1000000):
            sys.exit(f"slcan firmware has no {a.bitrate} bit/s setting. Flash candleLight firmware and use adapter type candlelight.")
        kw = dict(interface=a.interface, channel=a.channel, bitrate=a.bitrate)
        if not a.active:
            kw["listen_only"] = True
        try:
            bus = can.Bus(**kw)
        except TypeError:
            kw.pop("listen_only", None)
            print("Note: this adapter driver has no listen-only option; opening normally.")
            bus = can.Bus(**kw)
        frames = bus

    print(f"Logging to {base}.log  (Ctrl-C to stop)")
    with open(base + ".csv", "w", newline="") as fc, open(base + ".log", "w", encoding="utf-8", buffering=1) as fl:
        w = csv.writer(fc)
        w.writerow(["time", "id_hex", "dlc", "data_hex"])
        fl.write(f"## {a.interface} {a.channel} {a.bitrate} bit/s listen_only={not a.active}\n")
        try:
            for msg in frames:
                ts = dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]
                w.writerow([ts, f"{msg.arbitration_id:03X}", msg.dlc, bytes(msg.data).hex(" ")])
                if getattr(msg, "is_error_frame", False):
                    fl.write(f"{ts} ERROR FRAME {bytes(msg.data).hex(' ')}\n"); print(ts, "ERROR FRAME"); continue
                line = f"{ts} {msg.arbitration_id:03X} [{msg.dlc}] {bytes(msg.data).hex(' '):<24} {decode(msg)}"
                fl.write(line + "\n")
                print(line)
        except KeyboardInterrupt:
            pass
    if bus is not None:
        bus.shutdown()
    print("Saved:", base + ".log")


if __name__ == "__main__":
    main()
