"""
Serial logger / terminal for the Haas/Trumpf CB1 service port and the SM300 panel link.

Shows everything it receives live in the window, and logs every byte with a timestamp to:
  logs/<label>_<date-time>.log          human-readable (time, port, hex, text)
  logs/<label>_<date-time>_<port>.bin   raw bytes per port

Hotkeys (never sent to the laser):
  F1 / F2   baud rate down / up   (1200 ... 115200, changes immediately)
  F3        display: text  <->  hex
  F4        auto-detect baud: tries each rate for a few seconds, keeps the most readable one
  F5        German -> English translation of the display on/off (default on)
  Ctrl-]    quit

Translation: the CB1 / CLV console text is German. The live display shows it in English
(de_en.py, same folder) and a translated copy is written to logs/<label>_<date-time>_en.txt.
The .log and .bin files always keep the original bytes.

Modes
  Passive (default): only listens. Nothing you type is sent.
  --interactive: normal keys are sent to the FIRST port (CB1 service menu: Ctrl-V then Enter during boot).

Examples
  py serial_logger.py                      (asks for everything)
  py serial_logger.py COM4 --baud 38400 --label cb1 --interactive
  py serial_logger.py COM3:ctrl COM4:panel --baud 9600 --label sm300
"""
import argparse
import datetime as dt
import os
import re
import sys
import threading
import time

try:
    import serial
except ImportError:
    sys.exit("pyserial is missing: run  py -m pip install pyserial")

HERE = os.path.dirname(os.path.abspath(__file__))
LOGDIR = os.path.join(HERE, "logs")
BAUDS = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 76800, 115200]
HELP = "F1/F2 baud down/up, F3 hex/text, F4 auto-detect, F5 English on/off, Ctrl-] quit"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from de_en import translate
except ImportError:  # de_en.py missing: show the original text
    def translate(text):
        return text

_CSI = re.compile(r"\x1b\[[0-9;?]*[@-~]")          # VT100 control sequence, e.g. ESC[8;7H
_TOKEN = re.compile(r"(\x1b\[[0-9;?]*[@-~]|[\x00-\x1f\x7f])")


def enable_vt():
    """Let the Windows console interpret VT100 codes (cursor moves, clear screen)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)):
            k.SetConsoleMode(h, mode.value | 0x0004)   # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        pass


class StreamTranslator:
    """Buffers console text so words split across serial reads are translated whole.

    The CB1 draws its menus with VT100 codes (ESC[row;colH ...). Those codes are kept
    whole and passed to the console untouched, so Windows Terminal draws the screen;
    only the text between them is translated. Text is released at line ends and after
    complete codes; flush() releases whatever is left (called after a pause in the data)."""

    def __init__(self, enabled=True):
        self.enabled = enabled
        self.pend = ""

    def _render(self, s):
        out = []
        for part in _TOKEN.split(s):
            if not part:
                continue
            if _TOKEN.fullmatch(part):
                if part.startswith("\x1b") or part in "\r\n\t\x08\x07":
                    out.append(part)
                # other control bytes are dropped from the display
            else:
                out.append(translate(part) if self.enabled else part)
        return "".join(out)

    def _cut(self):
        cut = -1
        for m in _CSI.finditer(self.pend):
            cut = m.end() - 1
        nl = max(self.pend.rfind("\r"), self.pend.rfind("\n"))
        cut = max(cut, nl)
        esc = self.pend.rfind("\x1b")
        if esc > cut and not _CSI.match(self.pend, esc):   # code still arriving: keep it back
            cut = min(cut, esc - 1) if cut >= 0 else -1
        return cut

    def feed(self, b):
        self.pend += b.decode("latin-1")
        cut = self._cut()
        if cut < 0 and len(self.pend) < 160:
            return ""
        if cut < 0:
            cut = len(self.pend) - 1
        done, self.pend = self.pend[:cut + 1], self.pend[cut + 1:]
        return self._render(done)

    def flush(self):
        done, self.pend = self.pend, ""
        return self._render(done) if done else ""


class TextScreen:
    """A small 24x80 VT100 screen used to turn the CB1's drawn menus into plain text lines
    for the _en.txt log. Lines go to the file when they scroll off, when the screen is
    cleared, and at the end."""

    ROWS, COLS = 24, 80

    def __init__(self, out):
        self.out = out
        self.clear_grid()

    def clear_grid(self):
        self.g = [[" "] * self.COLS for _ in range(self.ROWS)]
        self.r = self.c = 0
        self.dirty = False

    def dump(self):
        if self.dirty:
            lines = ["".join(row).rstrip() for row in self.g]
            while lines and not lines[-1]:
                lines.pop()
            self.out.write("\n".join(lines) + "\n")
        self.clear_grid()

    def _newline(self):
        self.c = 0
        if self.r < self.ROWS - 1:
            self.r += 1
        else:
            line = "".join(self.g.pop(0)).rstrip()
            self.out.write(line + "\n")
            self.g.append([" "] * self.COLS)

    def write(self, s):
        for part in _TOKEN.split(s):
            if not part:
                continue
            if part.startswith("\x1b["):
                args, cmd = part[2:-1], part[-1]
                nums = [int(x) if x.isdigit() else 0 for x in args.split(";")] if args else []
                if cmd in "Hf":
                    row = (nums[0] if nums and nums[0] else 1) - 1
                    col = (nums[1] if len(nums) > 1 and nums[1] else 1) - 1
                    self.r, self.c = min(row, self.ROWS - 1), min(col, self.COLS - 1)
                elif cmd == "J":
                    self.dump()                      # screen cleared: keep what was on it
                elif cmd == "K":
                    for x in range(self.c, self.COLS):
                        self.g[self.r][x] = " "
            elif part == "\n":
                self._newline()
            elif part == "\r":
                self.c = 0
            elif part == "\x08":
                self.c = max(0, self.c - 1)
            elif len(part) == 1 and ord(part) < 32:
                continue
            else:
                for ch in part:
                    if self.c >= self.COLS:
                        self._newline()
                    self.g[self.r][self.c] = ch
                    self.c += 1
                    self.dirty = True


def now():
    return dt.datetime.now().strftime("%H:%M:%S.%f")[:-3]


def printable(b):
    out = []
    for c in b:
        if 32 <= c < 127:
            out.append(chr(c))
        elif c == 0x0D:
            out.append("<CR>")
        elif c == 0x0A:
            out.append("<LF>")
        elif c == 0x1B:
            out.append("<ESC>")
        else:
            out.append("<%02X>" % c)
    return "".join(out)


def readable_score(b):
    if not b:
        return 0.0
    good = sum(1 for c in b if 32 <= c < 127 or c in (9, 10, 13))
    return good / len(b)


class Logger:
    def __init__(self, label):
        os.makedirs(LOGDIR, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        self.base = os.path.join(LOGDIR, f"{label}_{stamp}")
        self.log = open(self.base + ".log", "a", encoding="utf-8", buffering=1)
        self.bins = {}
        self.lock = threading.Lock()
        self.en = open(self.base + "_en.txt", "a", encoding="utf-8", buffering=1)
        self.en_tr = {}
        self.en_scr = {}

    def english(self, name, b=None):
        """Write the translated console text (b=None: flush after a pause)."""
        with self.lock:
            tr = self.en_tr.setdefault(name, StreamTranslator(True))
            scr = self.en_scr.setdefault(name, TextScreen(self.en))
            txt = tr.flush() if b is None else tr.feed(b)
            if txt:
                scr.write(txt)

    def close_english(self):
        with self.lock:
            for name, tr in self.en_tr.items():
                scr = self.en_scr.setdefault(name, TextScreen(self.en))
                scr.write(tr.flush())
                scr.dump()

    def note(self, text):
        with self.lock:
            self.log.write(f"{now()} ## {text}\n")

    def data(self, name, direction, b):
        with self.lock:
            if name not in self.bins:
                self.bins[name] = open(f"{self.base}_{name}.bin", "ab")
            self.bins[name].write(b)
            self.bins[name].flush()
            self.log.write(f"{now()} {name:<8}{direction} {b.hex(' ')}  |{printable(b)}|\n")


class Display:
    """Live output in the console window."""

    def __init__(self, multi):
        self.hex = False
        self.multi = multi
        self.lock = threading.Lock()
        self.at_line_start = True
        self.tr = StreamTranslator(True)

    def _write_text(self, txt):
        if txt:
            sys.stdout.write(txt)
            self.at_line_start = txt.endswith("\n")
            sys.stdout.flush()

    def flush_text(self):
        with self.lock:
            if not (self.hex or self.multi):
                self._write_text(self.tr.flush())

    def status(self, text):
        with self.lock:
            if not self.at_line_start:
                sys.stdout.write("\n")
            sys.stdout.write(f"\n=== {text} ===\n")
            sys.stdout.flush()
            self.at_line_start = True

    def show(self, name, b):
        with self.lock:
            if self.hex or self.multi:
                if not self.at_line_start:
                    sys.stdout.write("\n")
                tag = f"{name:<6} " if self.multi else ""
                sys.stdout.write(f"{now()} {tag}{b.hex(' ')}  |{printable(b)}|\n")
                self.at_line_start = True
            else:
                self._write_text(self.tr.feed(b))
            sys.stdout.flush()


class Link:
    def __init__(self, port, name, baud):
        self.port = port
        self.name = name
        self.baud = baud
        self.recent = bytearray()


def set_baud(links, baud, logger, display):
    for ln in links:
        try:
            ln.port.baudrate = baud
            ln.baud = baud
        except Exception as e:
            display.status(f"{ln.name}: could not set {baud}: {e}")
    logger.note(f"baud rate set to {baud}")
    display.status(f"baud {baud} 8N1   ({HELP})")


def reader(ln, logger, display, stop):
    last = time.time()
    flushed = True
    while not stop.is_set():
        try:
            b = ln.port.read(ln.port.in_waiting or 1)
        except serial.SerialException as e:
            logger.note(f"{ln.name}: read error {e}")
            display.status(f"{ln.name}: read error {e} (adapter unplugged?)")
            break
        if b:
            logger.data(ln.name, "<", b)
            logger.english(ln.name, b)
            ln.recent.extend(b)
            del ln.recent[:-4096]
            display.show(ln.name, b)
            last, flushed = time.time(), False
        elif not flushed and time.time() - last > 0.25:
            # quiet for a moment: show the rest of a half-received line
            display.flush_text()
            logger.english(ln.name)
            flushed = True


def auto_detect(links, logger, display, stop, dwell=3.0):
    display.status("auto-detect: trying each baud rate - make the device send now (e.g. power-cycle)")
    results = []
    for baud in BAUDS:
        if stop.is_set():
            return
        set_baud(links, baud, logger, display)
        for ln in links:
            ln.recent.clear()
        time.sleep(dwell)
        data = b"".join(bytes(ln.recent) for ln in links)
        score = readable_score(data)
        results.append((score, len(data), baud))
        logger.note(f"auto-detect {baud}: {len(data)} bytes, {score:.0%} readable")
    display.status("auto-detect results  " + ", ".join(f"{b}: {n}B {s:.0%}" for s, n, b in results))
    best = max((r for r in results if r[1] >= 8), default=None)
    if best and best[0] >= 0.6:
        set_baud(links, best[2], logger, display)
        display.status(f"auto-detect picked {best[2]} ({best[0]:.0%} readable)")
    else:
        display.status("auto-detect: no rate gave readable text (check wiring, ground, adapter type)")


def keyboard(links, interactive, logger, display, stop):
    import msvcrt  # Windows console
    worker = None
    while not stop.is_set():
        if not msvcrt.kbhit():
            time.sleep(0.01)
            continue
        ch = msvcrt.getch()
        if ch == b"\x1d":  # Ctrl-]
            stop.set()
            break
        if ch in (b"\x00", b"\xe0"):  # function / arrow keys: handled here, never sent
            code = msvcrt.getch()
            cur = links[0].baud
            i = BAUDS.index(cur) if cur in BAUDS else BAUDS.index(38400)
            if code == b"\x3b":  # F1
                set_baud(links, BAUDS[max(0, i - 1)], logger, display)
            elif code == b"\x3c":  # F2
                set_baud(links, BAUDS[min(len(BAUDS) - 1, i + 1)], logger, display)
            elif code == b"\x3d":  # F3
                display.hex = not display.hex
                display.status("display: " + ("HEX" if display.hex else "TEXT"))
            elif code == b"\x3f":  # F5
                display.flush_text()
                display.tr.enabled = not display.tr.enabled
                display.status("display: " + ("ENGLISH (translated)" if display.tr.enabled else "ORIGINAL German"))
            elif code == b"\x3e":  # F4
                if worker is None or not worker.is_alive():
                    worker = threading.Thread(target=auto_detect, args=(links, logger, display, stop), daemon=True)
                    worker.start()
            continue
        if interactive:
            links[0].port.write(ch)
            logger.data(links[0].name, ">", ch)


def ask_settings(a):
    try:
        from serial.tools import list_ports
        print("Serial ports found:", ", ".join(p.device for p in list_ports.comports()) or "none")
    except Exception:
        pass
    print("1 = CB1 service console (you can type into the menu)")
    print("2 = SM300 panel tap (listen only)")
    mode = input("Choose 1 or 2: ").strip()
    port = input("COM port (e.g. COM4): ").strip().upper()
    if mode == "2":
        a.ports, a.baud, a.label, a.interactive = [port + ":ctrl"], 9600, "sm300", False
        p2 = input("Second COM port for the panel's TX line (Enter to skip): ").strip().upper()
        if p2:
            a.ports.append(p2 + ":panel")
    else:
        a.ports, a.baud, a.label, a.interactive = [port + ":cb1"], 2400, "cb1", True
    b = input(f"Baud rate (Enter = {a.baud}): ").strip()
    if b.isdigit():
        a.baud = int(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ports", nargs="*", help="COMx or COMx:name (several for a tap)")
    ap.add_argument("--baud", type=int, default=38400)
    ap.add_argument("--label", default="serial")
    ap.add_argument("--interactive", action="store_true")
    a = ap.parse_args()
    enable_vt()
    if not a.ports:
        ask_settings(a)

    logger = Logger(a.label)
    display = Display(multi=len(a.ports) > 1)
    stop = threading.Event()
    links = []
    for spec in a.ports:
        dev, _, name = spec.partition(":")
        p = serial.Serial(dev, a.baud, bytesize=8, parity="N", stopbits=1, timeout=0.05)
        links.append(Link(p, name or dev, a.baud))
        logger.note(f"opened {dev} as '{name or dev}' at {a.baud} 8N1")
        threading.Thread(target=reader, args=(links[-1], logger, display, stop), daemon=True).start()

    print(f"Logging to {logger.base}.log  (English copy: {os.path.basename(logger.base)}_en.txt)")
    print(("Interactive: normal keys go to " + links[0].name) if a.interactive else "Passive: listening only.")
    display.status(f"baud {a.baud} 8N1   ({HELP})")
    try:
        keyboard(links, a.interactive, logger, display, stop)
    except KeyboardInterrupt:
        stop.set()
    logger.note("stopped")
    time.sleep(0.2)
    for ln in links:
        ln.port.close()
    for ln in links:
        logger.english(ln.name)
    logger.close_english()
    print("\nSaved:", logger.base + ".log", "and", logger.base + "_en.txt")


if __name__ == "__main__":
    main()
