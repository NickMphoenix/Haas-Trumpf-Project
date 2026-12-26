#!/usr/bin/env python3
"""Parse a trace78k listing into a routine map (JSON) with callers, callees, RAM/IO use, strings, constants."""
import re, sys, json, collections

LBL = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):(.*)$")
INS = re.compile(r"^([0-9A-F]{4}): ([0-9A-F ]+?)\s{2,}([A-Z0-9]+)\s*(.*?)\s*(?:;\s*(.*))?$")
TXT = re.compile(r"^([0-9A-F]{4}):\s+DB\s+'(.*)'$")
FUNC_PREFIX = ("sub_", "callt_", "int_", "ptr_", "RESET_entry", "case_")


def parse(path, io_lo, io_hi):
    lines = open(path, encoding="latin-1").read().split("\n")
    funcs = collections.OrderedDict()
    cur = None
    texts = {}
    all_insn = []
    for ln in lines:
        m = LBL.match(ln)
        if m and not ln.startswith(";"):
            name = m.group(1)
            if name.startswith(FUNC_PREFIX) or (not name.startswith(("L_", "table_")) and not re.match(r"^[0-9A-F]{4}$", name)):
                cur = name
                funcs[cur] = dict(name=name, start=None, end=None, n=0, bytes=0, calls=set(), jumps_out=set(),
                                  saddr=set(), absaddr=set(), sfr=set(), io=set(), strings=[], imm=set(),
                                  callers=set(), ret=False)
            continue
        m = TXT.match(ln)
        if m:
            texts[int(m.group(1), 16)] = m.group(2)
            continue
        m = INS.match(ln)
        if not m or m.group(3) in ("DB", "DW"):
            continue
        a = int(m.group(1), 16); nb = len(m.group(2).split()); mn = m.group(3); ops = m.group(4) or ""; cm = m.group(5) or ""
        all_insn.append((a, mn, ops, cm, cur))
        if cur is None:
            continue
        f = funcs[cur]
        if f["start"] is None:
            f["start"] = a
        f["end"] = a + nb
        f["n"] += 1; f["bytes"] += nb
        if mn.startswith("RET"):
            f["ret"] = True
        for t in re.findall(r"!([A-Za-z_][A-Za-z0-9_]*)", ops):
            if mn.startswith("CALL"): f["calls"].add(t)
        if mn == "CALLT" and cm.startswith("->"):
            f["calls"].add(cm[3:].strip())
        for x in re.findall(r"\b0?(F[EF][0-9A-F]{2})H\b", ops):
            v = int(x, 16)
            (f["sfr"] if v >= 0xFF00 else f["saddr"]).add(v)
        for x in re.findall(r"!0?([0-9A-F]{4,5})H", ops):
            v = int(x, 16) & 0xFFFF
            if io_lo <= v <= io_hi: f["io"].add(v)
            elif v >= 0xC000: f["absaddr"].add(v)
        for x in re.findall(r"#0?([0-9A-F]{3,5})H", ops):
            f["imm"].add(int(x, 16) & 0xFFFF)
        for sfr in re.findall(r"\b(P[0-9]+[LH]?|PM[0-9]+|STBC|PSW[LH]|TM[0-9]|CR[0-9]+|TMC[0-9]|PRM[0-9]?|ASIM|ASIS|RXB|TXS|BRG[MC]?|IF0[LH]?|MK0[LH]?|PR0[LH]?|ISM0[LH]?|INTM[0-9]|MM|PWC[0-9]|ADM|ADCR[0-9]|CSIM|SBIC|SIO)\b", ops):
            f["sfr_names"] = f.get("sfr_names", set()); f["sfr_names"].add(sfr)
        if cm.startswith('"'):
            f["strings"].append(cm.strip('"'))
    # callers
    for fn, f in funcs.items():
        for c in f["calls"]:
            if c in funcs: funcs[c]["callers"].add(fn)
    return funcs, texts, all_insn


def jsonable(funcs):
    out = []
    for f in funcs.values():
        if f["start"] is None: continue
        d = {k: (sorted(v) if isinstance(v, set) else v) for k, v in f.items()}
        out.append(d)
    return out


if __name__ == "__main__":
    path, io_lo, io_hi, out = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3], 16), sys.argv[4]
    funcs, texts, ins = parse(path, io_lo, io_hi)
    json.dump(dict(funcs=jsonable(funcs), texts={"%04X" % k: v for k, v in texts.items()}), open(out, "w"))
    print(path, "routines", len([f for f in funcs.values() if f["start"] is not None]))
