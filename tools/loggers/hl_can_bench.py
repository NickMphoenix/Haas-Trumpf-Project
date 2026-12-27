"""
HL CAN bench: live status page and power-supply (CLV) simulator for the Haas/Trumpf HL CB1.

Two modes, one status page in your browser (http://127.0.0.1:8088):

  monitor   Listen-only. The adapter never sends or ACKs. Safe on the real machine.
  simulate  Transmits as the power supply (node 0). BENCH ONLY: CB1 + adapter, no supply.
            Before it sends anything it listens for 3 s; if it hears a real supply it refuses.
            If a real supply appears later, it stops transmitting at once.

  python hl_can_bench.py                 (asks which mode)
  python hl_can_bench.py --mode monitor
  python hl_can_bench.py --mode simulate
  python hl_can_bench.py --demo          (no adapter: fake CB1 traffic, to try the page)

Haas framing (from the firmware): 11-bit ID = message type * 8 + sender node.
CB1 sends from node 1, the supply from node 0. data[0] is an address mask.

Simulator behaviour lives in bench_rules.json next to this script (created on first run):
replies to CB1 messages, the boot announcement and fault presets. Edit it after a real
power-up capture to make the simulator answer like the real supply.
"""
import argparse
import collections
import datetime as dt
import json
import os
import queue
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
LOGDIR = os.path.join(HERE, "logs")
RULES_FILE = os.path.join(HERE, "bench_rules.json")
PORT = 8088
SIM_NODE = 0          # the supply's node number
CB1_NODE = 1

try:
    from can_logger import TYPES, NODES, bit_timing, _pip
except Exception as e:  # can_logger.py must be in the same folder
    sys.exit(f"can_logger.py must be in the same folder as this script ({e}).")

CFG = [  # the CLV's configuration dump after a CB1 "laser on" (42h), captured 27 Dec 2026, CLVK2020
    {"type": "5A", "data": "02"},
    {"type": "98", "data": "02 00 96"}, {"type": "9A", "data": "02 13 88"},
    {"type": "9C", "data": "02 07 C2"}, {"type": "9E", "data": "02 03 97"},
    {"type": "A0", "data": "02 21 16"}, {"type": "A2", "data": "02 03 1F"},
    {"type": "A4", "data": "02 00 37"}, {"type": "E8", "data": "02 64 73"},
    {"type": "A6", "data": "02 14"}, {"type": "A8", "data": "02 09 C4"},
    {"type": "AA", "data": "02 01 2C"}, {"type": "AC", "data": "02 50 64"},
    {"type": "B2", "data": "02 00 DF 50 36"}, {"type": "B4", "data": "02 00 DF 50 36"},
    {"type": "18", "data": "02 FF 00"},
]

DEFAULT_RULES = {
    "_note": "Hex strings, from a real CB1 + CLVK2020 capture (27 Dec 2026). 'reply': when the CB1 "
             "sends type 'on' (and, if given, first payload byte 'req'), the simulator sends each "
             "frame in 'send'. Values are big-endian. Data byte 0 is the address mask (02 = CB1, 7F = all).",
    "announce": [{"type": "FA", "data": "00"}, {"type": "5A", "data": "7F"},
                 {"type": "48", "data": "7F CA 20"}],
    "reply": [
        {"on": "42", "send": CFG, "why": "laser on: CLV answers with its configuration"},
        {"on": "4E", "send": [{"type": "52", "data": "02"}], "why": "shutter close -> closed"},
        {"on": "0A", "send": [{"type": "0C", "data": "02"}], "why": "seen after 0Ah every time"},
        {"on": "64", "req": "18", "send": [{"type": "18", "data": "02 FF 00"}], "why": "status bits"},
        {"on": "64", "req": "F2", "send": [{"type": "F2", "data": "02 32 30 32 30 00 17"}], "why": "firmware ID '2020'"},
        {"on": "64", "req": "F4", "send": [{"type": "F4", "data": "02 8F 40"}], "why": "unknown item F4h"},
    ],
    "keepalive": {"enabled": True, "interval_ms": 585, "type": "FA", "data": "7F"},
    "fault_presets": [
        {"name": "1361h coolant flow", "type": "48", "data": "7F 13 61"},
        {"name": "1350h water level", "type": "48", "data": "7F 13 50"},
        {"name": "A405h emergency stop", "type": "48", "data": "7F A4 05"},
        {"name": "CA20h (seen at CLV boot)", "type": "48", "data": "7F CA 20"},
        {"name": "2301h mains voltage", "type": "48", "data": "7F 23 01"},
    ],
    "_fault_note": "Fault frame: mask 7F, code big-endian. Confirmed from a real 1361h capture.",
}


def load_rules():
    if not os.path.exists(RULES_FILE):
        with open(RULES_FILE, "w") as f:
            json.dump(DEFAULT_RULES, f, indent=2)
    with open(RULES_FILE) as f:
        return json.load(f)


def hexbytes(s):
    s = (s or "").replace(",", " ").split()
    b = bytes(int(x, 16) for x in s)
    if len(b) > 8:
        raise ValueError("more than 8 data bytes")
    return b


def node_name(n):
    return NODES.get(n, f"node {n}")


def describe(t, data):
    """Short decoded text for a frame."""
    pay = data[1:]
    s = ""
    if data:
        m = data[0]
        s = "to ALL" if m == 0xFF else ("to " + (",".join(node_name(i) for i in range(8) if m >> i & 1) or "none"))
    if t == 0x64 and pay:
        s += f"  requests {pay[0]:02X}h {TYPES.get(pay[0], '')}"
    elif t == 0x48 and len(pay) >= 2:
        s += f"  code {int.from_bytes(pay[:2], 'big'):04X}h"
    elif t in (0xE8, 0xAC) and len(pay) == 2:
        s += f"  {pay[0]} % / {pay[1]} %"
    elif t == 0xF2 and len(pay) >= 4:
        s += f"  firmware '{pay[:4].decode('latin-1')}' rev {pay[4:].hex()}"
    elif len(pay) in (2, 4):
        s += f"  value {int.from_bytes(pay, 'big')}"
    elif pay:
        s += "  " + pay.hex(" ")
    return s.strip()


# ----------------------------------------------------------------------------- state
class Bench:
    def __init__(self, mode):
        self.mode = mode                      # "monitor" | "simulate" | "demo"
        self.lock = threading.Lock()
        self.t0 = time.time()
        self.rules = load_rules()
        self.types = {}                       # (src, type) -> dict
        self.log = collections.deque(maxlen=400)
        self.seq = 0
        self.nodes = {}                       # node -> last seen time
        self.frames = 0
        self.errors = 0
        self.tx_count = 0
        self.tx_enabled = mode == "simulate"
        self.status = "starting"
        self.alarm = ""
        self.adapter = ""
        self.txq = queue.Queue()
        self.keepalive = dict(self.rules.get("keepalive", DEFAULT_RULES["keepalive"]))
        self.last_ka = 0.0
        os.makedirs(LOGDIR, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.logfile = open(os.path.join(LOGDIR, f"bench_{mode}_{stamp}.log"), "a", buffering=1)
        self.logfile.write(f"## hl_can_bench {mode} started {dt.datetime.now().isoformat()}\n")

    # frames ------------------------------------------------------------------
    def record(self, can_id, data, direction, error=False):
        now = time.time()
        with self.lock:
            if error:
                self.errors += 1
                self._log(now, "ERR", can_id, data, "error frame")
                return
            t, src = can_id >> 3, can_id & 7
            self.frames += 1
            if direction == "rx":
                self.nodes[src] = now
            key = (src, t)
            e = self.types.get(key)
            if e is None:
                e = self.types[key] = {"src": src, "type": t, "count": 0, "first": now, "last": now,
                                       "data": "", "text": ""}
            e["count"] += 1
            e["last"] = now
            e["data"] = data.hex(" ")
            e["text"] = describe(t, data)
            self._log(now, "TX" if direction == "tx" else "RX", can_id, data, e["text"])
        if direction == "rx" and src != SIM_NODE:
            self.on_rx(t, src, data)
        if direction == "rx" and src == SIM_NODE and self.mode == "simulate" and self.tx_enabled:
            self.stop_tx("A real power supply (node 0) is on this bus. Transmitting stopped.")

    def _log(self, now, d, can_id, data, text):
        self.seq += 1
        t, src = can_id >> 3, can_id & 7
        line = {"n": self.seq, "t": round(now - self.t0, 3), "dir": d, "id": f"{can_id:03X}",
                "type": f"{t:02X}", "src": node_name(src), "data": data.hex(" "),
                "name": TYPES.get(t, ""), "text": text}
        self.log.append(line)
        self.logfile.write(f"{dt.datetime.now().strftime('%H:%M:%S.%f')[:-3]} {d} {can_id:03X} "
                           f"[{len(data)}] {data.hex(' '):24s} type {t:02X}h from {node_name(src)}  "
                           f"{text}  {TYPES.get(t, '')}\n")

    def note(self, text):
        with self.lock:
            self.seq += 1
            self.log.append({"n": self.seq, "t": round(time.time() - self.t0, 3), "dir": "--", "id": "",
                             "type": "", "src": "", "data": "", "name": "", "text": text})
            self.logfile.write(f"{dt.datetime.now().strftime('%H:%M:%S')} -- {text}\n")

    # simulator ---------------------------------------------------------------
    def send(self, t, data):
        if self.mode == "monitor":
            return "monitor mode: sending is disabled"
        if not self.tx_enabled:
            return "transmitting is stopped"
        self.txq.put(((t << 3) | SIM_NODE, bytes(data)))
        return "queued"

    def on_rx(self, t, src, data):
        if self.mode not in ("simulate", "demo") or not self.tx_enabled:
            return
        for r in self.rules.get("reply", []):
            try:
                if int(r["on"], 16) == t and (
                        "req" not in r or (len(data) > 1 and data[1] == int(r["req"], 16))):
                    for f in r.get("send", []):
                        self.send(int(f["type"], 16), hexbytes(f["data"]))
            except (KeyError, ValueError):
                continue

    def announce(self):
        for f in self.rules.get("announce", []):
            self.send(int(f["type"], 16), hexbytes(f["data"]))

    def tick(self):
        ka = self.keepalive
        if self.tx_enabled and ka.get("enabled") and time.time() - self.last_ka >= ka.get("interval_ms", 1000) / 1000:
            self.last_ka = time.time()
            self.send(int(ka.get("type", "FA"), 16), hexbytes(ka.get("data", "00")))

    def stop_tx(self, why):
        with self.lock:
            self.tx_enabled = False
            self.alarm = why
        self.note("TX STOPPED: " + why)

    # page --------------------------------------------------------------------
    def snapshot(self, since):
        now = time.time()
        with self.lock:
            rows = []
            for e in sorted(self.types.values(), key=lambda e: (e["src"], e["type"])):
                span = max(e["last"] - e["first"], 1e-3)
                rows.append({"src": node_name(e["src"]), "type": f"{e['type']:02X}",
                             "name": TYPES.get(e["type"], ""), "count": e["count"],
                             "data": e["data"], "text": e["text"],
                             "age": round(now - e["last"], 1),
                             "rate": round((e["count"] - 1) / span, 1) if e["count"] > 1 else 0})
            return {
                "mode": self.mode, "status": self.status, "alarm": self.alarm, "adapter": self.adapter,
                "uptime": round(now - self.t0), "frames": self.frames, "errors": self.errors,
                "tx_enabled": self.tx_enabled, "tx_count": self.tx_count,
                "keepalive": self.keepalive,
                "nodes": {node_name(n): round(now - t, 1) for n, t in self.nodes.items()},
                "types": rows,
                "log": [l for l in self.log if l["n"] > since],
                "presets": self.rules.get("fault_presets", []),
                "rules_file": RULES_FILE,
            }

    def command(self, c):
        a = c.get("action")
        if a == "announce":
            self.announce()
            return "announce queued"
        if a == "send":
            return self.send(int(c["type"], 16), hexbytes(c.get("data", "")))
        if a == "keepalive":
            self.keepalive["enabled"] = bool(c.get("enabled"))
            self.keepalive["interval_ms"] = max(50, int(c.get("interval_ms", 1000)))
            return "keep-alive " + ("on" if self.keepalive["enabled"] else "off")
        if a == "stop":
            self.stop_tx("Stopped from the status page.")
            return "stopped"
        if a == "resume":
            if self.mode != "simulate" and self.mode != "demo":
                return "monitor mode: sending is disabled"
            recent_psu = SIM_NODE in self.nodes and time.time() - self.nodes[SIM_NODE] < 5
            if recent_psu:
                return "refused: a real supply was heard in the last 5 s"
            with self.lock:
                self.tx_enabled, self.alarm = True, ""
            self.note("transmitting resumed")
            return "resumed"
        if a == "reload":
            self.rules = load_rules()
            return "rules reloaded"
        if a == "clear":
            with self.lock:
                self.types.clear()
                self.frames = self.errors = 0
            return "counters cleared"
        return "unknown command"


# ----------------------------------------------------------------------------- adapter
def open_candlelight(index, bitrate, listen_only):
    try:
        import usb, gs_usb, libusb_package  # noqa: F401
    except ImportError:
        print("Installing USB support (pyusb, gs_usb, libusb-package)...")
        _pip("pyusb", "gs_usb", "libusb-package")
    import libusb_package
    lib = libusb_package.get_library_path()
    if lib:
        d = os.path.dirname(str(lib))
        os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(d)
    from gs_usb.gs_usb import GsUsb
    from gs_usb.constants import GS_CAN_MODE_NORMAL, GS_CAN_MODE_LISTEN_ONLY, GS_CAN_MODE_HW_TIMESTAMP
    devs = GsUsb.scan()
    if len(devs) <= index:
        sys.exit("No candleLight adapter found. Plug in the RH-02 (BOOT switch off) and close other CAN tools.")
    dev = devs[index]
    cap = dev.device_capability
    brp, tseg1, tseg2, sp = bit_timing(cap, bitrate)
    dev.set_timing(prop_seg=1, phase_seg1=tseg1 - 1, phase_seg2=tseg2, sjw=min(tseg2, cap.sjw_max), brp=brp)
    mode = (GS_CAN_MODE_LISTEN_ONLY if listen_only else GS_CAN_MODE_NORMAL) | GS_CAN_MODE_HW_TIMESTAMP
    dev.start(mode)
    lo = bool(dev.device_flags & GS_CAN_MODE_LISTEN_ONLY)
    if listen_only and not lo:
        dev.stop()
        sys.exit("Adapter firmware has no listen-only mode; refusing to join the bus.")
    return dev, f"{dev} {bitrate} bit/s, sample point {sp:.1f} %, listen-only={lo}"


def can_loop(bench, index, bitrate):
    from gs_usb.gs_usb_frame import GsUsbFrame
    GS_USB_NONE_ECHO_ID = 0xFFFFFFFF

    def reader(dev, until):
        f = GsUsbFrame()
        while time.time() < until:
            if dev.read(f, 20):
                own = f.echo_id != GS_USB_NONE_ECHO_ID
                bench.record(f.arbitration_id, bytes(f.data[:f.can_dlc]),
                             "tx" if own else "rx", f.is_error_frame)
                if own:
                    bench.tx_count += 1
            if bench.mode == "simulate":
                bench.tick()
                while not bench.txq.empty():
                    can_id, data = bench.txq.get()
                    if bench.tx_enabled:
                        dev.send(GsUsbFrame(can_id=can_id, data=data))

    if bench.mode == "monitor":
        dev, info = open_candlelight(index, bitrate, listen_only=True)
        bench.adapter, bench.status = info, "monitoring (listen-only)"
        bench.note("monitor mode: listen-only, nothing will be sent")
        try:
            reader(dev, float("inf"))
        finally:
            dev.stop()
        return

    # simulate: listen first, then join the bus
    dev, info = open_candlelight(index, bitrate, listen_only=True)
    bench.adapter, bench.status = info, "safety check: listening 3 s for a real supply"
    bench.note("safety check: listening for 3 s before transmitting")
    bench.tx_enabled = False
    reader(dev, time.time() + 3)
    dev.stop()
    if SIM_NODE in bench.nodes:
        bench.stop_tx("A real power supply (node 0) was heard. The simulator will not transmit on this bus.")
        bench.status = "refused: real supply present (monitoring only)"
        dev, info = open_candlelight(index, bitrate, listen_only=True)
        bench.adapter = info
        try:
            reader(dev, float("inf"))
        finally:
            dev.stop()
        return
    dev, info = open_candlelight(index, bitrate, listen_only=False)
    bench.adapter, bench.status = info, "simulating power supply (node 0)"
    bench.tx_enabled = True
    bench.note("no supply heard: simulating the power supply as node 0")
    bench.announce()
    try:
        reader(dev, float("inf"))
    finally:
        dev.stop()


def demo_loop(bench):
    """No hardware: fake CB1 traffic and loop our own frames back, to try the page."""
    bench.adapter, bench.status = "demo (no adapter)", "demo: fake CB1 traffic"
    bench.tx_enabled = True
    bench.note("demo mode: no adapter, frames are simulated")
    bench.announce()
    script = [(0xFA, "41"), (0x42, "41"), (0x4E, "41"), (0x0A, "41"), (0x42, "41"),
              (0xF8, "01 01"), (0x64, "01 18"), (0x64, "01 F2"), (0x64, "01 F4"), (0x56, "FF")]
    i = 0
    while True:
        t, d = script[i % len(script)]
        bench.record((t << 3) | CB1_NODE, hexbytes(d), "rx")
        bench.tick()
        while not bench.txq.empty():
            can_id, data = bench.txq.get()
            bench.record(can_id, data, "tx")
            bench.tx_count += 1
        i += 1
        time.sleep(0.7)


# ----------------------------------------------------------------------------- web page
PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><title>HL CAN bench</title>
<style>
:root{--bg:#101418;--panel:#182028;--line:#2a3540;--ink:#e6edf3;--dim:#8b98a5;--ok:#3fb950;--warn:#d29922;--bad:#f85149;--acc:#58a6ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.4 system-ui,Segoe UI,sans-serif}
header{display:flex;gap:16px;align-items:center;padding:12px 20px;border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0}.badge{padding:3px 10px;border-radius:12px;font-weight:600;font-size:12px}
.mon{background:#1f6feb33;color:var(--acc)}.sim{background:#d2992233;color:var(--warn)}
main{display:grid;grid-template-columns:1fr 360px;gap:16px;padding:16px 20px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:12px 14px;margin-bottom:16px}
.card h2{font-size:13px;text-transform:uppercase;letter-spacing:.05em;color:var(--dim);margin:0 0 10px}
.stats{display:flex;gap:24px}.stat b{display:block;font-size:20px}.stat span{color:var(--dim);font-size:12px}
.nodes{display:flex;gap:12px}.node{flex:1;border:1px solid var(--line);border-radius:6px;padding:8px 10px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:var(--dim)}
.on{background:var(--ok)}.stale{background:var(--warn)}
table{width:100%;border-collapse:collapse;font:12px ui-monospace,Consolas,monospace}
th,td{text-align:left;padding:4px 6px;border-bottom:1px solid var(--line);white-space:nowrap}
th{color:var(--dim);font-weight:500}tr.fresh td{background:#58a6ff14}
#log{height:340px;overflow:auto;font:12px ui-monospace,Consolas,monospace}
#log div{white-space:nowrap}.TX{color:var(--warn)}.ERR{color:var(--bad)}.note{color:var(--dim)}
button{background:#21262d;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:6px 10px;cursor:pointer;margin:2px 0}
button:hover{border-color:var(--acc)}button.danger{border-color:var(--bad);color:var(--bad)}
input{background:#0d1117;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:5px 7px;width:100%}
label{color:var(--dim);font-size:12px}.row{display:flex;gap:8px;align-items:end;margin-bottom:8px}.row>*{flex:1}
#alarm{display:none;background:#f8514922;border:1px solid var(--bad);color:var(--bad);padding:10px 14px;border-radius:8px;margin:12px 20px 0}
.dim{color:var(--dim);font-size:12px}#msg{color:var(--acc);font-size:12px;min-height:16px}
</style></head><body>
<header><h1>HL CAN bench</h1><span id="mode" class="badge"></span><span id="status" class="dim"></span>
<span style="flex:1"></span><span id="adapter" class="dim"></span></header>
<div id="alarm"></div>
<main><div>
 <div class="card"><h2>Bus</h2><div class="stats">
  <div class="stat"><b id="frames">0</b><span>frames</span></div>
  <div class="stat"><b id="errors">0</b><span>error frames</span></div>
  <div class="stat"><b id="txc">0</b><span>sent by simulator</span></div>
  <div class="stat"><b id="up">0</b><span>uptime s</span></div></div></div>
 <div class="card"><h2>Nodes</h2><div class="nodes" id="nodes"></div></div>
 <div class="card"><h2>Messages (latest per type)</h2><table><thead><tr><th>from</th><th>type</th><th>name</th>
  <th>count</th><th>rate/s</th><th>age s</th><th>last data</th><th>decoded</th></tr></thead><tbody id="types"></tbody></table></div>
 <div class="card"><h2>Live log</h2><div id="log"></div></div>
</div><div>
 <div class="card" id="simcard"><h2>Simulator (power supply, node 0)</h2>
  <div id="simstate" class="dim"></div>
  <button onclick="cmd({action:'announce'})">Announce (boot frames)</button>
  <button onclick="cmd({action:'resume'})">Resume transmitting</button>
  <button class="danger" onclick="cmd({action:'stop'})">Stop transmitting</button>
  <h2 style="margin-top:14px">Keep-alive</h2>
  <div class="row"><div><label>interval ms</label><input id="kaint" value="1000"></div>
   <div><button onclick="ka(true)">On</button> <button onclick="ka(false)">Off</button></div></div>
  <h2 style="margin-top:14px">Send a frame</h2>
  <div class="row"><div style="flex:0 0 70px"><label>type hex</label><input id="ftype" value="FA"></div>
   <div><label>data hex (first byte = mask)</label><input id="fdata" value="00"></div></div>
  <button onclick="cmd({action:'send',type:val('ftype'),data:val('fdata')})">Send</button>
  <h2 style="margin-top:14px">Inject supply fault</h2><div id="presets"></div>
  <div class="dim">Fault frame layout is unconfirmed until a real capture.</div>
  <h2 style="margin-top:14px">Rules</h2>
  <button onclick="cmd({action:'reload'})">Reload rules file</button>
  <button onclick="cmd({action:'clear'})">Clear counters</button>
  <div class="dim" id="rules"></div></div>
 <div class="card"><div id="msg"></div></div>
</div></main>
<script>
let since=0;const $=id=>document.getElementById(id);const val=id=>$(id).value;
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
async function cmd(c){const r=await fetch('/cmd',{method:'POST',body:JSON.stringify(c)});$('msg').textContent=await r.text()}
function ka(on){cmd({action:'keepalive',enabled:on,interval_ms:parseInt(val('kaint'))||1000})}
async function poll(){try{const s=await (await fetch('/state?since='+since)).json();
 const m=$('mode');m.textContent=s.mode.toUpperCase();m.className='badge '+(s.mode=='monitor'?'mon':'sim');
 $('status').textContent=s.status;$('adapter').textContent=s.adapter;
 $('frames').textContent=s.frames;$('errors').textContent=s.errors;$('txc').textContent=s.tx_count;$('up').textContent=s.uptime;
 $('alarm').style.display=s.alarm?'block':'none';$('alarm').textContent=s.alarm;
 $('simcard').style.display=s.mode=='monitor'?'none':'block';
 $('simstate').textContent='Transmitting: '+(s.tx_enabled?'yes':'NO')+'   keep-alive: '+(s.keepalive.enabled?('every '+s.keepalive.interval_ms+' ms'):'off');
 $('rules').textContent=s.rules_file;
 const want=['CB1','PSU'];let nh='';for(const n of new Set([...want,...Object.keys(s.nodes)])){const a=s.nodes[n];
  const cls=a===undefined?'':(a<3?'on':'stale');nh+=`<div class="node"><span class="dot ${cls}"></span><b>${esc(n)}</b><div class="dim">${a===undefined?'not heard':'last heard '+a+' s ago'}</div></div>`}
 $('nodes').innerHTML=nh;
 $('types').innerHTML=s.types.map(r=>`<tr class="${r.age<1?'fresh':''}"><td>${esc(r.src)}</td><td>${r.type}h</td><td>${esc(r.name)}</td><td>${r.count}</td><td>${r.rate}</td><td>${r.age}</td><td>${esc(r.data)}</td><td>${esc(r.text)}</td></tr>`).join('');
 if(!$('presets').dataset.done){$('presets').innerHTML=s.presets.map((p,i)=>`<button onclick='cmd({action:"send",type:${JSON.stringify(p.type)},data:${JSON.stringify(p.data)}})'>${esc(p.name)}</button> `).join('');$('presets').dataset.done=1}
 const L=$('log');const atEnd=L.scrollTop+L.clientHeight>=L.scrollHeight-20;
 for(const l of s.log){since=l.n;const d=document.createElement('div');
  d.className=l.dir=='--'?'note':l.dir;d.textContent=l.dir=='--'?`${l.t.toFixed(3)}  ${l.text}`:
  `${l.t.toFixed(3)} ${l.dir} ${l.id} [${l.data}]  ${l.type}h from ${l.src}  ${l.text}  ${l.name}`;L.appendChild(d)}
 while(L.childNodes.length>600)L.removeChild(L.firstChild);if(atEnd)L.scrollTop=L.scrollHeight;
}catch(e){$('status').textContent='lost connection to hl_can_bench.py'}setTimeout(poll,300)}
poll();
</script></body></html>"""


def serve(bench):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype):
            b = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path.startswith("/state"):
                since = 0
                if "since=" in self.path:
                    try:
                        since = int(self.path.split("since=")[1].split("&")[0])
                    except ValueError:
                        pass
                self._send(200, json.dumps(bench.snapshot(since)), "application/json")
            elif self.path in ("/", "/index.html"):
                self._send(200, PAGE, "text/html; charset=utf-8")
            else:
                self._send(404, "not found", "text/plain")

        def do_POST(self):
            if self.path != "/cmd":
                return self._send(404, "not found", "text/plain")
            try:
                n = int(self.headers.get("Content-Length", 0))
                c = json.loads(self.rfile.read(n) or b"{}")
                msg = bench.command(c)
            except Exception as e:
                msg = f"error: {e}"
            self._send(200, msg, "text/plain")

    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["monitor", "simulate"])
    ap.add_argument("--demo", action="store_true", help="no adapter: fake traffic to try the page")
    ap.add_argument("--channel", type=int, default=0)
    ap.add_argument("--bitrate", type=int, default=200000)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    mode = "demo" if a.demo else a.mode
    if not mode:
        print("1 = monitor  (listen-only, safe on the real machine)")
        print("2 = simulate (acts as the power supply: BENCH ONLY, CB1 + adapter, no supply connected)")
        mode = {"1": "monitor", "2": "simulate"}.get(input("Choose 1 or 2: ").strip(), "monitor")
    if mode == "simulate":
        print("\nSIMULATE transmits as the power supply. Only use it with the CB1 alone on the bench.")
        if input("Type YES if no laser power supply is connected to this CAN bus: ").strip() != "YES":
            sys.exit("Not confirmed. Start again in monitor mode.")
    bench = Bench(mode)
    serve(bench)
    url = f"http://127.0.0.1:{PORT}"
    print(f"\nStatus page: {url}   (Ctrl-C here to quit)\nLog: {bench.logfile.name}\n")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        if mode == "demo":
            demo_loop(bench)
        else:
            can_loop(bench, a.channel, a.bitrate)
    except KeyboardInterrupt:
        pass
    finally:
        bench.note("stopped")
        bench.logfile.close()
        print("Stopped.")


if __name__ == "__main__":
    main()
