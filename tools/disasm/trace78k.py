#!/usr/bin/env python3
"""Flow-following disassembly of a 78K/III (uPD78323) ROM image into an annotated listing.

Usage: trace78k.py image.bin out.lst  [--end EF00]
Uses the MAME uPD78322 disassembler (./mame/d78k) for decoding single instructions.
"""
import re, subprocess, sys, collections

import os
D78K = os.environ.get("D78K", os.path.join(os.path.dirname(os.path.abspath(__file__)), "mame", "d78k"))
LINE = re.compile(r"^([0-9A-F]{4}): ((?:[0-9A-F]{2} )+)\s*(\S+)\s*(.*?)\s*$")


def decode_run(img_path, start, end):
    out = subprocess.run([D78K, img_path, "%X" % start, "%X" % end],
                         capture_output=True, text=True).stdout
    res = []
    for ln in out.splitlines():
        m = LINE.match(ln)
        if m:
            a = int(m.group(1), 16)
            b = bytes.fromhex(m.group(2))
            res.append((a, b, m.group(3), m.group(4)))
    return res


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("img"); ap.add_argument("out")
    ap.add_argument("--end", default="EF00")
    ap.add_argument("--title", default="CB1 operator terminal firmware cb22934 (Haas/Trumpf HL), 27C512, kernel V2.41")
    ap.add_argument("--cpu", default="CPU NEC uPD78323 (78K/III), 16 MHz.")
    ap.add_argument("--known", default="")   # ADDR=name,ADDR=name
    ap.add_argument("--vec", default="")     # ADDR=name for vector comments
    ap.add_argument("--tail", default="not program ROM (RAM, I/O and SFR addresses in the CPU's map)")
    args = ap.parse_args()
    img_path, out_path = args.img, args.out
    code_end = int(args.end, 16)
    img = open(img_path, "rb").read()
    size = len(img)
    w = lambda a: img[a] | img[a + 1] << 8

    insn = {}            # addr -> (bytes, mnem, ops)
    owner = {}           # byte addr -> insn addr
    labels = collections.defaultdict(set)   # addr -> kinds
    xrefs = collections.defaultdict(set)    # target -> from addrs
    tables = {}          # table addr -> (count, kind)
    data_words = {}      # addr -> comment (vector/callt words)

    def valid_target(t):
        return 0x0080 <= t < code_end

    work = []

    def add_entry(t, kind, frm=None):
        if not valid_target(t):
            return
        labels[t].add(kind)
        if frm is not None:
            xrefs[t].add(frm)
        if t not in insn:
            work.append(t)

    # vectors 0000-003F
    for a in range(0, 0x40, 2):
        t = w(a)
        name = "RESET" if a == 0 else "vector %02Xh" % a
        if args.vec:
            for kv in args.vec.split(","):
                k, v = kv.split("=", 1)
                if int(k, 16) == a: name = "vector %02Xh (%s)" % (a, v)
        data_words[a] = (name, t)
        if valid_target(t):
            add_entry(t, "RESET" if a == 0 else "INT_%02X" % a)
    # CALLT table 0040-007F
    for a in range(0x40, 0x80, 2):
        t = w(a)
        data_words[a] = ("CALLT [%02Xh]" % a, t)
        if valid_target(t):
            add_entry(t, "CALLT_%02X" % a)

    target_re = re.compile(r"[\$!]([0-9A-F]+)H")
    tbl_re = re.compile(r"\b0?([0-9A-F]{4,5})H\[A\]|\b0?([0-9A-F]{4,5})H\[")

    def run_trace():
        nonlocal_dummy = None
        while work:
            a = work.pop()
            while a < code_end and a not in insn:
                if a in owner:          # lands inside another instruction: conflict, stop
                    labels[a].add("OVERLAP")
                    break
                run = decode_run(img_path, a, min(a + 0x200, code_end))
                if not run:
                    break
                stop = False
                for (ia, b, mn, ops) in run:
                    if ia != a:
                        stop = True; break
                    if ia in insn:
                        stop = True; break
                    if mn == "DB" or any(x in owner for x in range(ia, ia + len(b))):
                        labels[ia].add("BAD")
                        stop = True; break
                    insn[ia] = (b, mn, ops)
                    for x in range(ia, ia + len(b)):
                        owner[x] = ia
                    nxt = ia + len(b)
                    # branch / call targets
                    tm = target_re.findall(ops)
                    if mn.startswith(("B", "DBNZ", "CALL", "RETCS")) and tm:
                        t = int(tm[-1], 16)
                        kind = "SUB" if mn.startswith("CALL") else "L"
                        add_entry(t, kind, ia)
                    if mn == "CALLT":
                        m = re.search(r"\[([0-9A-F]+)H\]", ops)
                        if m:
                            slot = int(m.group(1), 16)
                            if 0x40 <= slot < 0x80:
                                t = w(slot)
                                xrefs[t].add(ia)
                    # jump/call tables: MOVW AX,tbl[A] etc. followed by BR AX / CALL AX
                    m = tbl_re.search(ops)
                    if mn == "MOVW" and m:
                        base = int(m.group(1) or m.group(2), 16)
                        if valid_target(base) and base not in tables:
                            n = 0
                            while n < 128:
                                t = w(base + 2 * n)
                                if not valid_target(t):
                                    break
                                n += 1
                            # only treat as code table if the routine branches through AX soon
                            follow = decode_run(img_path, nxt, min(nxt + 12, code_end))
                            if n >= 2 and any(f[2] in ("BR", "CALL") and ("AX" in f[3] or "RP0" in f[3]) for f in follow[:6]):
                                tables[base] = (n, "jump table")
                                for k in range(n):
                                    add_entry(w(base + 2 * k), "CASE", ia)
                    a = nxt
                    if mn in ("BR", "RET", "RETI", "RETB") or (mn == "RETCS"):
                        stop = True; break
                if stop:
                    break


    def clean_from(t):
        """Tentative decode: True if t decodes cleanly to a terminator without touching known code."""
        run = decode_run(img_path, t, min(t + 0x180, code_end))
        if not run or run[0][0] != t:
            return False
        n = 0
        for (ia, b, mn, ops) in run:
            if mn in ("DB", "NOP") or any(x in owner or x in text_any for x in range(ia, ia + len(b))):
                return False
            if mn == "CALLT":
                mm = re.search(r"\[([0-9A-F]+)H\]", ops)
                if mm and w(int(mm.group(1), 16)) == 0xFFFF:
                    return False
            n += 1
            if n > 40:
                return False
            if mn in ("BR", "RET", "RETI", "RETB", "RETCS"):
                return n >= 2
        return False

    text_any = set()
    for m in re.finditer(rb"[ -~]{4,}", img[:code_end]):
        if sum(chr(c).isalpha() for c in m.group()) >= 3:
            text_any.update(range(m.start(), m.end()))

    run_trace()
    heuristic = set()
    for _round in range(6):
        text_bytes = set()
        for m in re.finditer(rb"[ -~]{5,}", img[:code_end]):
            text_bytes.update(range(m.start(), m.end()))
        cands = set()
        for a in range(0x80, code_end - 1):
            if a in owner or (a + 1) in owner or a in text_bytes:
                continue
            t = img[a] | img[a + 1] << 8
            if valid_target(t) and t not in owner and t not in text_bytes:
                cands.add(t)
        new = [t for t in sorted(cands) if t not in owner and clean_from(t)]
        if not new:
            break
        for t in new:
            if t in owner:
                continue
            heuristic.add(t)
            labels[t].add("PTR")
            work.append(t)
            run_trace()
    # mark table bytes as owned by data
    tbl_bytes = set()
    for base, (n, _) in tables.items():
        tbl_bytes.update(range(base, base + 2 * n))

    # strings (for comments and data regions)
    strings = {}
    for m in re.finditer(rb"[ -~\x80-\xff]{4,}", img[:code_end]):
        s = m.group().decode("latin-1")
        if sum(c.isalpha() for c in s) >= 3:
            strings[m.start()] = s

    def str_at(t):
        for st in (t, t + 1):   # length-prefixed strings: allow 1 byte before
            if st in strings:
                return strings[st]
        return None

    # names
    known = {}
    for kv in filter(None, args.known.split(",")):
        k, v = kv.split("=", 1)
        known[int(k, 16)] = v

    def name(t):
        if t in known: return known[t]
        k = labels.get(t, set())
        if "RESET" in k: return "RESET_entry"
        for kk in k:
            if kk.startswith("INT_"): return "int_%04X" % t
        for kk in k:
            if kk.startswith("CALLT_"): return "callt_%04X" % t
        if "SUB" in k: return "sub_%04X" % t
        if "CASE" in k: return "case_%04X" % t
        if "PTR" in k: return "ptr_%04X" % t
        return "L_%04X" % t

    def is_label(t):
        return t in insn and (t in labels or t in known)

    def pretty_ops(ops):
        def rep(m):
            t = int(m.group(1), 16)
            return (m.group(0)[0] + name(t)) if is_label(t) else m.group(0)
        return target_re.sub(rep, ops)

    out = []
    P = out.append
    code_bytes = sum(len(v[0]) for v in insn.values())
    P(";" + "=" * 98)
    P("; " + args.title)
    P("; %s  Image sum16 = %04Xh, ROM checksum word at 0080h = %04Xh" % (args.cpu, sum(img) & 0xFFFF, w(0x80)))
    P("; Flow-following disassembly: decoded from the reset/interrupt vectors, the CALLT table, every")
    P(";   branch and call, and jump tables reached through 'MOVW AX,table[A]' + 'BR/CALL AX'.")
    P(";   Bytes never reached that way are listed as data (DB) or text (DB '...').")
    P(";   Second pass: code reached through stored pointers (menu/handler tables, RAM hooks) is added when a")
    P(";   pointer found in a data area decodes cleanly to a return; such labels are named ptr_xxxx.")
    P(";   Anything still shown as binary DB inside the program area is data or not-yet-traced code.")
    P("; Columns: ADDR  OPCODE+OPERAND BYTES  MNEMONIC  OPERANDS  ; comment")
    P(";   0FExxH / 0FFxxH operands are short direct (saddr) RAM / SFR addresses.")
    P("; Statistics: %d instructions, %d code bytes, %d labels, %d jump tables." %
      (len(insn), code_bytes, sum(1 for t in labels if t in insn), len(tables)))
    P(";" + "=" * 98)
    P("")

    a = 0
    while a < size:
        if a in data_words and a < 0x80:
            nm, t = data_words[a]
            tgt = name(t) if is_label(t) else "%04Xh" % t
            if a == 0:
                P("; ---- interrupt vector table 0000h-003Fh ----")
            if a == 0x40:
                P("; ---- CALLT table 0040h-007Fh ----")
            P("%04X: %02X %02X%s DW      %04XH%s; %s -> %s" % (a, img[a], img[a + 1], " " * 13, t, " " * 10, nm, tgt))
            a += 2
            continue
        if a == 0x80:
            P("; ---- ROM checksum word (makes the sum of 0000h-%04Xh come to 0000h) ----" % (code_end - 1))
            P("0080: %02X %02X%s DW      %04XH" % (img[0x80], img[0x81], " " * 13, w(0x80)))
            a = 0x82
            continue
        if a == code_end:
            P("")
            P("; ---- %04Xh-FFFFh: %s ----" % (code_end, args.tail))
        if a in insn:
            b, mn, ops = insn[a]
            if is_label(a):
                P("")
                xr = sorted(xrefs.get(a, ()))
                xs = (" ; called/jumped from " + ", ".join("%04X" % x for x in xr[:8]) + (" ..." if len(xr) > 8 else "")) if xr else ""
                P("%s:%s%s" % (name(a), xs, "  ; entry found via a stored pointer (heuristic)" if a in heuristic and not xr else ""))
            comment = ""
            m = re.search(r"#([0-9A-F]{4,5})H", ops)
            if m:
                s = str_at(int(m.group(1), 16))
                if s:
                    comment = '"%s"' % s[:48].strip()
            if mn == "CALLT":
                mm = re.search(r"\[([0-9A-F]+)H\]", ops)
                if mm and 0x40 <= int(mm.group(1), 16) < 0x80:
                    t = w(int(mm.group(1), 16))
                    comment = "-> " + (name(t) if is_label(t) else "%04Xh" % t)
            P("%04X: %-18s %-7s %-22s%s" % (a, b.hex(" ").upper(), mn, pretty_ops(ops),
                                           ("; " + comment) if comment else ""))
            a += len(b)
            continue
        # data region until next instruction / table / boundary
        start = a
        a += 1   # always make progress
        while a < size and a not in insn and a != code_end and a not in tables \
                and not (a in tbl_bytes and start not in tbl_bytes) \
                and not (start in tbl_bytes and a not in tbl_bytes):
            a += 1
        blk = img[start:a]
        if start in tables:
            n, kind = tables[start]
            P("")
            P("table_%04X: ; %s, %d entries" % (start, kind, n))
            for k in range(n):
                t = w(start + 2 * k)
                P("%04X: %02X %02X%s DW      %04XH%s; [%d] -> %s" % (start + 2 * k, img[start + 2 * k], img[start + 2 * k + 1],
                                                                  " " * 13, t, " " * 10, k, name(t) if is_label(t) else "%04Xh" % t))
            a = start + 2 * n
            continue
        if blk.count(0xFF) == len(blk) and len(blk) >= 16:
            P("%04X: ; %d bytes of FFh (unused)" % (start, len(blk)))
            continue
        # split into text and binary runs
        i = 0
        while i < len(blk):
            m = re.match(rb"[ -~]{5,}", blk[i:])
            if m:
                txt = m.group().decode()
                for j in range(0, len(txt), 48):
                    seg = txt[j:j + 48].replace("'", "''")
                    P("%04X: %-18s DB      '%s'" % (start + i + j, "", seg))
                i += len(txt)
                continue
            j = i
            while j < len(blk) and j - i < 8 and not re.match(rb"[ -~]{5,}", blk[j:]):
                j += 1
            chunk = blk[i:j]
            P("%04X: %-18s DB      %s" % (start + i, chunk.hex(" ").upper(),
                                         ",".join("%02XH" % c for c in chunk)))
            i = j

    open(out_path, "w").write("\n".join(out) + "\n")
    print("instructions", len(insn), "code bytes", code_bytes, "tables", len(tables),
          "labels", sum(1 for t in labels if t in insn),
          "overlaps", sum(1 for t in labels if "OVERLAP" in labels[t]),
          "bad", sum(1 for t in labels if "BAD" in labels[t]))


if __name__ == "__main__":
    main()
