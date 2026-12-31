# Haas-Laser / Trumpf HL…P pulsed Nd:YAG – reverse-engineering notes

Documentation and tools for keeping Haas-Laser / Trumpf HL124P, HL204P and related
pulsed Nd:YAG lasers (about 1998–2005) running after the end of factory support.
Everything here comes from reading the firmware of our own machines and from
working on the hardware. It is **not** official Trumpf documentation and comes
with no warranty. These are Class 4 lasers with lethal voltages in the supply:
work on them only if you know what you are doing, and never bypass the interlocks.

**The docs and tools need no firmware from here.** ROM, EEPROM and battery-RAM
images, and listings made from them, are Trumpf's copyright. The tools below rebuild
every listing from a ROM you have read from your own machine.

## What is here

| Path | Contents |
| --- | --- |
| `docs/firmware-internals.md` | How the CB1 (cb22934) and power-supply controller (CLVK2021) firmware works: memory maps, interrupts, boot, CAN, firing chain, parameter sets, faults, service menus |
| `docs/firmware-reference.md` | Reference: CAN messages, fault meanings, EEPROM switches and constants, parameter-set download, CLVK2020 vs 2021, CLV EEPROM layout |
| `docs/power-up-and-safety-chain.md` | How the machine switches on, the E-stop chain, the supply's start circuit (SUN4 X15), what a safety PLC must replace, bench results, CLV EEPROM constants |
| `docs/drawing-index.md` | Index of the Haas/Trumpf service drawings (drawing numbers and what each sheet shows); drawings not included |
| `docs/cb1-service-cheat-sheet.md` | Symptom → cause → fix for the CB1, the serial service console, replacement parts, reflashing |
| `maps/routine_map.csv` | All 551 routines of cb22934 and both CLVK2021 banks: address, name, one-line summary, size, callers, calls. The `Source` column says whether a summary was hand-checked or generated |
| `maps/clv_fault_codes.csv` | The 125 fault codes the CLV raises, with the routines that raise them |
| `maps/cb1_x7_pinout.md` | CB1 X7 / SB X14 (DB37) and SB X18 (DB15) pin maps |
| `tools/loggers/` | Windows serial logger (with German → English translation) and listen-only CAN logger for a candleLight / CANable adapter |
| `tools/disasm/` | 78K/III flow-following disassembler and listing analyser |
| `tools/loggers/hl_can_bench.py` | CAN bench app with a browser status page: monitor, or simulate the supply (CLVK2020 handshake) for a bench CB1 |
| `hardware/cb1-clv-adapter/` | SB replacement board: CB1 ↔ supply with terminals for E-stop, start (mains on) and fire. Gerbers, KiCad schematic and board, BOM |

## Hardware covered

- **CB1 operator terminal:** NEC µPD78323 (78K/III), 27C512 EPROM, M48Z12 battery RAM, NM24C05 settings EEPROM, SJA1000 CAN.
- **CLV power-supply controller:** 78K/III, 27C1001 EPROM in two 64 KB banks, 24C08 EEPROM (stored three times over), SJA1000 CAN.
- **SB1 interface board** and the CAN link at 200 kbit/s.
- **Running a CB1 and supply without the SB:** start circuit, E-stop loop, CLV pump/flow/temperature logic (`docs/power-up-and-safety-chain.md`) and a replacement board (`hardware/`).

## Tools

### Loggers (Windows)

Install Python 3 and tick "Add Python to PATH". Each `.bat` installs what it needs.

- `1_CB1_serial_console.bat`: CB1 (or CLV) service port, 2400 8N1, interactive. The CB1/CLV menus are drawn with VT100 cursor codes; the logger passes them to Windows Terminal and writes a clean screen copy to the `_en.txt` log. Press Ctrl-V then Enter during boot for the `HAAS>` menu. F5 toggles the English translation; the translated log is saved as `_en.txt`.
- `2_SM300_panel_tap.bat`: passive tap of the SM300 CNC panel link, 9600 8N1.
- `4_CAN_bench.bat`: live **status page** in the browser (http://127.0.0.1:8088) and a **power-supply simulator** for bench-testing a CB1. Monitor mode is listen-only; simulate mode transmits as the supply (node 0) and refuses to run if it hears a real supply. Replies are set in `bench_rules.json`.
- `3_CAN_logger.bat`: CAN bus, **listen-only**, 200 kbit/s. Needs a CANable 2.0 / RH-02 PRO flashed with candleLight, with the WinUSB driver installed through Zadig.

### Disassembler (Linux, macOS, WSL)

```sh
tools/disasm/mame/build.sh            # builds the uPD78322 disassembler (needs g++ with C++20)
python3 tools/disasm/trace78k.py your_cb1.bin cb1.lst --title "CB1" \
  --known "6784=ROM_checksum_test,457E=INTP5_PULS_SCH_handler,45DD=INTP6_PS_START_handler"
python3 tools/disasm/analyze_lst.py cb1.lst cb1.json   # routine map as JSON
```

For a CLV bank, split the 27C1001 image into two 64 KB halves and add
`--end C000 --known "2027=ROM_checksum_test,3FE4=P_SCHW_LF_K_correction,751B=CAN_rx_dispatch_by_type"`.

The disassembler core is a small part of MAME (BSD-3-Clause, see `tools/disasm/mame/LICENSE-MAME`).

## Things that will cost you data

- CB1 menu **1.9** resets the EEPROM switches and constants. Menu **4.3** clears every parameter set.
- CB1 menus **2.2** and **4.A** drive real outputs.
- On the M48Z12, use the programmer's **Read** only: an SRAM test, erase or blank check wipes it.
- Read and save every chip before changing anything, and keep the old chips.

## Still open

- How the CLV turns the pulse period and duration into timer reloads (CAN capture plus a logic-analyser trace).
- What each CB1 interlock flag is wired to (menu 2.3 input test).
- Confirm that CLV port P8.4 drives A16 (the bank select).
- Capture a real single shot (CB1-triggered) on CAN to document the firing sequence.
- Which data bit carries \*FAULT_AUSG on the CB1 bus.

Contributions and captures from other machines (HL504P, HL1004P, other firmware
versions) are welcome. Please share findings and logs, not firmware images.

## License

Code: MIT (`LICENSE`). Documentation and the `hardware/` design files: CC BY 4.0 (`LICENSE-docs.md`). The MAME disassembler core keeps its BSD-3-Clause license. Firmware images and other Haas/Trumpf material are not covered; see `LICENSE-docs.md`.
