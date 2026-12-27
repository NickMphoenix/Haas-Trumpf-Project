# Haas/Trumpf HL firmware internals – CB1 cb22934 and CLVK2021

Dec 25, 2026 · @Nicholas

## At a glance

Two NEC 78K/III processors run the laser. The CB1 operator terminal holds the parameter sets, runs the keypad, LCD and service console, and decides when to pulse. The CLV controller in the power supply receives each parameter set over CAN, checks it against its own limits, and fires the flash-lamp power stage.

*Diagram: The CB1 sets up each pulse; the CLV fires it (system overview · 3 boards, 2 links)*

SB / customer side · PLC or foot switch · PS\_START to INTP6 · PULS\_SCH to INTP5 · inputs at F900h\
CB1 operator terminal · uPD78323, cb22934 (27C512) · LCD at F800h, keypad · battery RAM F000h: parameter sets · I2C EEPROM: switches, constants · serial console X4, 2400 baud · SJA1000 CAN at F700h\
CLV power supply · CLVK2021 (27C1001) · bank 0: kernel, menus · bank 1: laser control · 24C08 EEPROM · SJA1000 CAN at E800h · fires the lamp stage\
X7\
CAN

The CAN link runs at 200 kbit/s; the CB1 is node 1 and the power supply node 0. Both firmwares share one kernel (same author, same serial console, same CAN driver and same fault mechanism), so a routine learned in one usually exists in the other. Message meanings, EEPROM switches and constants, and fault help texts are in the [CB1 reference doc](https://claude.ai/artifact/VwZmTYHH2noHaKXaXm1Jpx); this doc maps how the code is built.

|  | CB1 | CLV |
| --- | --- | --- |
| Firmware | cb22934, kernel V2.41, 27C512 (64 KB) | CLVK2021, CLV-KERNEL V2.5, 27C1001 (2 × 64 KB banks) |
| Image sum16 / ROM check word | 0AE5h / E527h at 0080h | C1C0h / EE64h (bank 0), D250h (bank 1) |
| Program area | 0000h–EEFFh | 0000h–BFFFh in each bank |
| Routines traced | 13,349 instructions, 2,407 labels | 8,785 (bank 0) + 16,207 (bank 1) instructions |
| CAN controller | SJA1000 at F700h (fallback C800h) | SJA1000 at E800h |
| Fault-raise routine | sub\_66E4 | sub\_3139 (bank 1) |

## How this map was made

Everything here comes from the three listings in your folder (`cb22934_disassembly.lst`, `CLVK2021_bank0_disassembly.lst`, `CLVK2021_bank1_disassembly.lst`), cross-checked against the earlier reference-doc work and the EEPROM, battery-RAM and console captures. Addresses are those of cb22934 and CLVK2021. cb22934 is byte-identical to CBA2934 apart from one data byte at 8000h, so CBA2934 addresses in the reference doc still apply. CLVK2021 addresses differ from CLVK2020.

- **Certain:** anything read directly from the code. That includes vectors, call graphs, the addresses a routine touches, the fault codes it raises, jump-table contents, and the strings it prints.
- **Inferred:** what a routine is *for*, unless a string, a known hardware address or an earlier live test names it. Inferred roles are written as “likely”.
- **Not covered:** code reached only through RAM hook vectors (the CB1 keeps several at FBA0h–FBA4h) or through jumps between the CLV’s two banks. It appears in the listings as raw bytes.
- **Routine names:** the tracer names entries `sub_` (called), `callt_` (CALLT service), `int_` (interrupt), `ptr_` (reached through a stored pointer), `case_` (jump-table entry) and `L_` (branch target). Names given in this doc, such as `ROM_checksum_test`, are mine.

## CB1: memory map and interrupts

The CB1 runs from 60 KB of EPROM, keeps its working variables in internal RAM, and talks to everything else through five memory-mapped devices.

| Address | What | Evidence |
| --- | --- | --- |
| 0000h–003Fh | Interrupt vectors | Listing |
| 0040h–007Fh | CALLT table: 21 kernel services (0788h–22D2h, D91Bh–DA04h) | Listing |
| 0080h | ROM checksum word E527h | ROM test at 6784h |
| 0082h–EEFFh | Program, text and tables | Listing |
| EF00h–EFFFh | RAM page: CAN receive ring at EFFBh (6 × 10 bytes), values received from the supply at EFA8h–EFDBh, parameter-set fields | Code references (307) |
| F000h–F6FFh | M48Z12 battery RAM: fault log F068h–F09Fh, parameter-set store F0A1h–F6FFh | Battery-RAM checksum routines 68ACh / 68CCh |
| F700h | SJA1000 CAN controller (C800h if not found); base kept in RAM at FBA9h | Probe at 636Fh in sub\_612E |
| F800h / F801h | LCD controller, command / data | Display routines 206Eh–26DBh |
| F900h | SB board data port (latches and input buffers) | sub\_75D5, sub\_76EE |
| FB00h–FEFFh | Internal RAM; stack from FB9Fh down; RAM hook vectors FBA0h–FBA4h; flags and short variables in FE00h–FEFFh | Reset code, code references |
| FF00h–FFFFh | Special function registers (ports, timers, serial, A/D, interrupt masks) | Listing |

The interrupts with their own handlers are listed below. All other vectors point to `int_077D`, a trap for unexpected interrupts. Vectors 0Ch and 16h hold small constants rather than code addresses.

| Vector | Handler | What the handler does | Likely role |
| --- | --- | --- | --- |
| 00h | `RESET_entry` 024Dh | Power-on start, self-tests, then the main loop | Reset |
| 02h | `int_47CA` | Raises fault EF20h, writes the battery-RAM log, sets the SB port | Highest-priority event, likely NMI (power fail) |
| 0Eh | `int_72CB` | Empties the CAN receive ring at EFFBh through jump tables 6B0Fh / 6B49h | CAN receive processing |
| 12h | `INTP5_PULS_SCH_handler` 457Eh | Reads port 2, calls the pulse-start path | PULS\_SCH input (X7.13) |
| 14h | `INTP6_PS_START_handler` 45DDh | Reads ports 2 and 3, reads the active parameter set | PS\_START input (X7.14) |
| 18h | `int_6822` | Masks itself, sets flag FE3Dh.1, drives an SB output bit | One-shot external input; role unknown |
| 1Ah | `int_464D` | Samples ports 2 and 3, raises faults, updates the fault log | Periodic tick: input debounce and supervision |
| 22h / 24h / 26h | `int_0CB8` / `int_0BAE` / `int_0C76` | Serial error / receive (RXB) / transmit (TXS) | Service console UART |
| 2Ah | `int_16E7` | Reads the A/D result register | A/D conversion done |

## CB1: boot sequence

After reset the CB1 sets up the CPU, runs five self-tests, printing each result on the serial console, then either opens the service console or starts the main program. A failed test raises a fault code, and the shared result printer `sub_04DB` reports it.

1. **CPU setup (024Dh–033Fh):** interrupts off, a short delay loop (1388h counts), stack at FB9Fh, clock (STBC = 08h), memory mode (MM = 07h), wait states and chip selects.
2. **Serial interface (0394h):** the console UART is set up and tested; prints “Testing Serial Interface”.
3. **Port A (03ACh):** I/O port test, result through `sub_04DB`.
4. **CAN bus presence (03C8h, `sub_068C`):** prints “No HAAS-Bus connected” when nothing answers. This is normal on the bench.
5. **EEPROM checksum (03DDh, `sub_63BA`):** checks the triple-redundant I²C EEPROM.
6. **User hardware (03FDh, `sub_612E`):** probes for the SJA1000 at F700h (C800h as fallback) and stores its address at FBA9h. It also checks the battery-RAM marker and XOR (fault EF40h, “Speicherfehler”).
7. **ROM checksum (041Dh, `ROM_checksum_test` 6784h):** sums 0000h–EEFFh. A mismatch raises C010h and reboots: the boot loop you saw. Two branches skip the test (“Emulator detected” and “Checksum generation disabled”).
8. **Banner (`sub_0534`):** “HAAS LASER KERNEL V 2.41”, controller name and EEPROM ID.
9. **Console prompt:** “^V(VT100) ^T(Televideo) or ^P(PC) and \<ENTER>”. CALLT 42h waits for a key. A key opens the HAAS> service menu, likely at `L_2E59`.
10. **Main program:** without a key the CB1 prints “... running MAIN” and jumps to `L_DA56`.

**`sub_04DB` (result printer):** reads the pending fault code with `sub_6614`. Below C800h it prints “failed!” with a bell and shows the code; otherwise it prints “OK!”. That is the same fault/warning split the LCD uses.

**Kernel services used throughout:** CALLT 44h (print the length-prefixed string addressed by VP), 48h (print character or line end), 42h (read a console key), 40h (early hardware setup). The other 17 CALLT services are listed in the routine map.

## CB1: CAN layer

The CB1’s CAN code is a small driver with a software receive queue: a send routine driven by a table, a ring of received frames, and a dispatcher that hands each frame to a handler chosen by message type. The message meanings are in the reference doc’s CAN section.

| Part | Where | What it does |
| --- | --- | --- |
| Controller probe | `sub_612E`, at 636Fh | Tries F700h, saves the base at FBA9h, falls back to C800h |
| Controller setup | `sub_2A95` | BasicCAN mode, accept all frames, output control 1Ah, interrupts on; bit rate from EEPROM byte 11h via the table at 2A85h |
| Send | `sub_6B07` (8+ callers) | Takes a message type from the table at 6AD7h, builds the ID (type × 8 + own node) and the destination mask, writes the TX buffer |
| Receive queue | RAM EFF1h (ring state), EFFBh (6 × 10-byte slots) | Received frames wait here, outside interrupt time |
| Ring service | CALLT 64h (`callt_D9C5`) | Gets the count and the next slot index of the ring at DE |
| Dispatcher | `int_72CB` (vector 0Eh) | Takes each queued frame, checks the destination mask, then calls a handler through jump table 6B0Fh or 6B49h |
| Parameter-set download | `sub_E76A` | Sends 22h, 24h, 28h, 20h, 26h, 1Eh, then 14h (see the reference doc for the unit conversions) |
| Pulsing supervision | `sub_7756` | Raises EE10h, “Pulsing stopped” |

**Where the frames come from.** The values the power supply reports (types 98h–E4h) land at EFA8h–EFDBh, which is why the diagnostic LCD screens point there. Status frame 18h sets the laser-state flags, and 48h delivers the supply’s current fault code, which goes through `sub_66E4` into the battery-RAM log like the CB1’s own faults.

**Not yet mapped.** I haven’t found the code that copies frames from the SJA1000 into the receive ring. It is probably reached through one of the RAM hook vectors at FBA0h–FBA4h, which the code calls only when they’re non-zero; a live trace would show which routine is installed there.

## CB1: firing chain

The CB1 never fires anything itself. A start input only arms a debounce timer, and the real decision happens when that timer runs out. The pulse happens in the CLV after the CB1 has sent it the whole parameter set.

*Diagram: A pulse starts only after the debounce and ten interlock checks pass (CB1 firing chain · PS\_START to CAN type 14h)*

PS\_START edge (X7.14, INTP6, 45DDh) · Compares P2.7 with its last state; if the set number · on the SB inputs changed, loads that set (sub\_690C)\
Debounce timer (timer compare CM02) · Runs for PStartDbnc x 100 timer ticks (EEPROM EF0Dh), · then interrupt 1Ah (int\_464D) re-reads the input\
Parameter-set check (sub\_68EF) · The selected set must be valid; otherwise warning · CA85h (CA87h when switch FE76h.4 is set and set 0)\
Interlock chain (int\_464D, 468Eh to 46F0h) · Ten state flags in a fixed order; the first one that · fails gives its code, EE01h to EE0Fh\
Parameter-set download (sub\_E76A) · CAN types 22h, 24h, 28h, 20h, 26h, 1Eh to the power · supply, each field converted to its fixed unit\
Type 14h: the CLV arms its pulse timer and fires · End of the parameter set; pulsing follows in the CLV\
Start refused · No CAN frames are sent · The code shows on the LCD · and goes to the fault log · (sub\_66E4, battery RAM)\
fails\
fails\
valid\
all pass

**The interlock chain in order.** Each line is one test at the end of `int_464D`; the first that fails sets the code shown and stops the start. The flags are status bits kept in FExxh. EE0Ah is named “Laser not assigned at start” in the firmware; the others are known only by the flag they test.

| Order | Test | Code if it fails |
| --- | --- | --- |
| 0 | `sub_7810`, then flag FE3Ch.1 set: start at once, skipping the rest | — |
| 1 | FE71h.5 set | EE08h |
| 2 | FE71h.6 set | EE09h |
| 3 | FE70h.5 clear | EE04h |
| 4 | FE3Ch.6 clear | EE0Ah (laser not assigned) |
| 5 | FE73h.2 set | EE01h |
| 6 | FE70h.1 set | EE02h |
| 7 | FE3Bh.0 clear | EE03h |
| 8 | FE70h.0 clear | EE05h |
| 9 | FE3Fh.6 clear | EE07h |
| 10 | `sub_7810` again, FE3Ch.1 still clear | EE0Fh |

**Releasing PS\_START.** When the debounced input goes low, `int_464D` sets FE73h.4 and queues a stop request through CALLT 60h, unless FE72h.7 is set.

**The PULS\_SCH path (INTP5, 457Eh).** It works the same way, through the same timer and the same `sub_E8AD` status update, with two differences. It is ignored unless FE75h.1 is set, which matches the PedalStart switch if FE74h–FE7Bh hold the EEPROM switch bytes, as they do on the CLV. And it uses fixed timer values (9C40h when pressed, EA60h ticks when released) instead of PStartDbnc.

**Output P3.3.** Both handlers pull port 3 bit 3 high while they run. It is most likely a handshake line back to the SB board; the SB drawing would confirm it.

**For your PLC setup:** PStartDbnc sets the debounce time. The parameter set comes from the five bits in FE3Fh (set by the SB inputs), so without the SB the set chosen on the CB1 keypad stays in force. Every interlock flag in the table must be satisfied before the CB1 sends anything.

## CB1: parameter sets, EEPROM switches and limits

**Where the sets live.** The parameter sets are fixed-size records in battery RAM. Byte F0A3h holds the record length. Set *n* starts at F0A4h + *n* × length, and this is computed in `sub_690C`. The whole store from F0A4h to F6FFh is covered by one 16-bit checksum kept at F0A1h. `sub_68AC` computes it after every change and `sub_68CC` checks it at boot; a mismatch raises EF40h.

**Selecting a set.** `sub_68EF` checks the requested set number against a lower and an upper limit held at FCDCh/FCDDh (FCD7h+5/+6); these come from the EEPROM block “Konstanten Blendschutz, Sprache, Parametergrenzen” (menu 1.4). `sub_690C` then copies the set into four working records in internal RAM at FCDEh, FCE8h, FCF2h and FD03h. The LCD screens and the CAN download read from those records. A field holding FFFFh is treated as not programmed.

**Checks before download (`sub_E76A`).** Before anything is sent, the routine tests the fume-extraction air-flow sensor status. A status of FFh raises EF51h and FEh raises EF50h, and in either case nothing goes out on the CAN bus. The service manual confirms what these mean: EF50h is the air-flow reading still below its threshold one minute after switch-on (extractor off, filter blocked or sensor faulty), and EF51h is a reading above 490 (sensor NTC missing or faulty). The sensor is U\_NTC\_ABS on X7.4 (“ABS” stands for Absaugung, extraction). **Without the SB, an unconnected air-flow sensor can block every start.**

**EEPROM switches and constants.** The CB1 keeps its switches and constants in its own EEPROM, which is checked at boot (`sub_63BA`). At run time they sit in the FE7xh bit area tested all over the code; for example, FE76h.4 changes which code a bad set gives and FE76h.6 changes how PULS\_SCH is treated. The names, meanings and defaults of every switch and constant are in the reference doc and are not repeated here. They are edited from menus 1.1–1.8 (section 8).

**In your CB1-without-SB1 setup**, the CB1 sends whatever set the keypad selected, provided the set number lies within the limits and the record is not empty (FEh or FFh). Store and check the sets with the CB1 running on its normal display before you wire up the PLC.

## CB1: fault codes and service menus

**How faults are raised.** Every local fault goes through `sub_66E4`, with the code in RP0 and an extra info word in RP1. The routine writes the code to the fault log in battery RAM (F068h–F09Fh) and marks it as pending. The boot report reads the pending code back through `sub_6614`, and the CAN layer forwards faults reported by the power supply.

**Codes the CB1 raises itself.** The meanings below follow from where each code is raised. The reference doc has the firmware’s own help texts.

| Code | Raised by | What it means |
| --- | --- | --- |
| C010h | ROM checksum, boot | EPROM sum wrong |
| EF40h, EF41h | Battery RAM check, boot | Parameter store checksum wrong; RAM backup failed (manual: “RAM buffering defective”) |
| EF20h | Interrupt 02h (`int_47CA`) | Voltage dip: NMI became active (confirmed by manual) |
| EF11h | Command handling | Command buffer full: software error or poor keyboard connection (manual) |
| EF50h, EF51h | `sub_E76A` | Fume-extraction air-flow sensor: too low after 1 min / above 490, NTC missing (manual) |
| EFFFh | Off sequence | Off key pressed but the supply did not switch off: the SB stop relay didn’t drop (manual) |
| EE01h–EE0Fh | Start interlock chain | Start refused (section 6) |
| EE0Ah | Start interlock chain | Laser not assigned |
| EE10h | `sub_7756` | Pulsing stopped |
| CA85h, CA87h | Start check | Set number outside limits |
| CA80h, CA86h, CB00h | Parameter / CAN code | See reference doc |
| D000h, D001h | CAN layer | See reference doc |
| 0100h, 0103h, 0104h, 2000h, 3000h–3002h | Boot and hardware tests | See reference doc |

**Service menu.** Pressing a key on the serial console during the boot countdown opens the menu (“HAAS>”, from L\_2E59h). The menus are text screens with German headings, and the logger translates them.

| Menu | Items |
| --- | --- |
| 1 Software switches | 1.1 Standard switches · 1.2 Other switches · 1.3 EEPROM constants · 1.4 Constants: glare shield, language, parameter limits · 1.5 Constants: defocusing · 1.6 More switches · 1.8 EEPROM editor · **1.9 Reset EEPROM switches and constants** |
| 2 Standard tests | 2.1 Read access 0000h–FFFFh · **2.2 Output test** · 2.3 Input test · 2.5 EEPROM signal test · 2.F Test frequency |
| 4 Special tests | 4.1 Read keyboard · 4.2 Write to display · **4.3 Clear parameter-set RAM** · 4.4 Glare shield at 5 Hz · 4.5 Glare shield fully on · 4.6 Motorised defocusing · **4.A SB1 output test** · 4.B SB1 input test · 4.F Test frequency |
| 5 CAN tests | 5.1 Send a frame every 1 ms |

The main menu lists no item 3. The items in bold either wipe stored data or drive outputs, so we leave them alone without an explicit go-ahead. Menu 2.1 only reads memory, so it is a safe way to dump the battery RAM over the serial port.

## CLVK2021: banks, memory map and vectors

**Two banks with one kernel.** The 27C1001 holds two 64 KB images. Both start with the same kernel (“HAAS LASER CLV-KERNEL V 2.5”, “Developed by Martin Griesshaber”): the same reset code at 0279h, the same CALLT table, serial handlers and boot tests, and the banner “CLV fuer 124 / 204”. Above the kernel the two banks do different jobs:

| Bank | Role | What it holds |
| --- | --- | --- |
| 0 | Service | The full test-program set (about 400 text strings): software switches, standard tests, A/D converter tests, CLV tests, CAN and IKN tests, EEPROM editor |
| 1 | Laser control | CAN dispatch, pulse supervision, pump-power control, the fault monitor, and the “Run\_Time\_Infos” screens, which show every I/O line, voltage, temperature and pulse parameter live |

**Changing bank.** The address line A16 is most likely port P8.4: `CLR1 P8.4` sits at 05F6h in both banks, just before the jump into MAIN at A559h. The two banks also hand over through byte FB00h in internal RAM, which survives a jump back to 0280h (warm restart, skipping the clearing at 0279h):

- **37h** means “back to the main program”. Menu key E in either bank writes it and restarts.
- **AAh** means “skip the console wait”. The boot checks for it at 052Ah and 05EBh and goes straight to MAIN. Bank 1 writes it when fault C666h is raised (314Bh), so that fault gives a quick self-restart.

**Memory and I/O (bank 1).**

| Address | What it is |
| --- | --- |
| 0000h–BFFFh | Program and tables (per bank) |
| C000h–C1FFh, C400h, C700h | External RAM: parameter set as received (C0D6h–C0DEh pump-power fields, C0F0h/C0F2h correction values) |
| E000h–E003h, EC00h/EC01h, ED00h/ED01h, EE00h–EE03h, EF00h–EF02h | Memory-mapped I/O. EC00h is written by the pump-power code; EE00h/EE01h are read by the pulse interrupts |
| E800h | SJA1000 CAN controller |
| FB00h–FEFFh | Internal RAM; FB00h is the bank hand-over byte, FE76h holds switch byte 3 |

**Interrupt vectors.**

| Vector | Bank 0 | Bank 1 |
| --- | --- | --- |
| 02h | `int_2112` (watchdog/NMI, raises 2000h/2001h) | same |
| Serial | `int_0D07` receive, `int_0DCF` transmit, `int_0E11` error | same |
| A/D done | `int_1890` | same |
| 0Ah | — | `int_5525`: pulse timing monitor, raises 3117h and 3140h |
| 10h | — | `int_54F5`: calls `sub_4EC7`, raises faults through `sub_3139` |
| 18h | — | `int_5767`: main pulse/discharge supervision (390 bytes, eleven 31xxh codes, reads P0, EE00h/EE01h) |
| 1Ch | — | `int_54C8`: timer interrupt, reloads 900 (384h), calls `sub_44DA` |
| Others | kernel trap | `int_74EA`: raises C701h (unexpected interrupt) |

## CLVK2021: CAN dispatch

Every frame the SJA1000 at E800h receives ends up in `CAN_rx_dispatch_by_type` (751Bh). The routine takes the message type from the frame, halves it to get a table index, and calls the handler it finds through `CALL RP0`. Which table it uses depends on switch **CLV\_ZR** (FE76h.3):

| Table | When | Message types handled |
| --- | --- | --- |
| `table_7559` | CLV\_ZR off (normal; both of your HL204P supplies) | 35 types: 0A, 14, 18, 1E, 20, 22, 24, 26, 28, 3C, 3E, 40, 42, 48, 4A, 4C, 4E, 50, 52, 56, 5A, 64, 94, 96, 9A–A4, BC, E8, F4, F8, FA |
| `table_AF06` | CLV\_ZR on | 41 types: 30–96 and F0, FA |

Each table has 128 entries. A type with no handler points to `sub_7679`, which ignores the frame. Odd type numbers are never dispatched.

**The ones that matter for firing.** The CB1 sends the parameter set as types 22h, 24h, 28h, 20h, 26h and 1Eh (section 6), then 14h. In the normal table those are all handled, and the 14h handler is what arms the pulse timer. The meaning of every type, as far as we have it, is in the reference doc’s CAN chapter; this doc adds only the handler addresses (in the routine map, section 13).

**For a CAN sniffer.** A supply with CLV\_ZR off ignores the 30h–96h range used by the ZR variant except where the two lists overlap, so frames you see on the bus that this table doesn’t list are for another node, not a fault.

## CLVK2021: pulse generation and pump-power control

**What is in the code.** The CLV forms the pulses itself. The CB1 only supplies the parameter set and the go. The “Run\_Time\_Infos” parameter screen in bank 1 lists what the CLV works with:

| Group | Fields (as shown on the screen) |
| --- | --- |
| Pulse shape | T\_PER, T\_PD, P\_ANZ, T1, T10, T\_BS, T\_FA, T\_PP, T\_PULS, T\_PM, FRQ\_L, FRQ\_H |
| Power and energy | P\_LEIST, PL\_MAX, PL\_100, P\_SCHW, L\_100, PQL\_MAX, PQL\_100, PQL\_AKT, WL\_MAX, WL\_100, W\_PULS, WP\_MESS |
| Pump set-points | MP\_SOLL, MP\_ST11, MP\_ST12, TP\_SOLL (kW) |
| LF | LF\_AKT, LF\_MAX (%) |

**Supervision interrupts.** `int_5767` (vector 18h) is the core: it reads port P0 and the I/O at EE00h/EE01h, writes EC00h, and raises eleven of the 31xxh codes, so 31xxh faults are pulse/discharge faults found during a pulse. `int_5525` (0Ah) checks pulse timing (3117h, 3140h). `int_54C8` (1Ch) is a timer tick.

**P\_SCHW\_LF\_K correction (3FE4h).** This routine is new in CLVK2021 and goes with EEPROM constant P\_SCHW\_LF\_K at logical 99h. It takes the threshold power P\_SCHW and the LF value, scales them with the constant (limit 1FFFh, factor 1000), and writes the corrected value to C0F0h/C0F2h and out through EC00h. In CLVK2020 that output was uncorrected. That is the only functional difference between the two versions, and it is why the 2021 EEPROM image needs its extra byte.

**Pump power.** The received pump-power fields sit at C0D6h–C0DEh. They are converted into the MP\_ST11/ST12 set-points per pump chamber and the analogue outputs U\_P\_ST11…U\_P\_ST22 (shown in mV on the voltage screen). The voltage screen also shows the DC-link and capacitor voltages (U\_ZWK, U\_ZK\_A/B, U\_ELKO), the boost voltages and the charge times Z\_TIME\_A/B. These are the values the 13xxh, 19xxh and 23xxh monitors compare against their limits.

**Not mapped yet.** The exact timer setup inside the 14h handler, and how T\_PER/T\_PD become timer reloads, needs either a closer read of `int_54C8`/`sub_44DA` or a logic-analyser trace on the pulse output. Both are listed in the routine map.

## CLVK2021: EEPROM switches, constants and faults

**EEPROM (24C08).** The EEPROM is stored three times over: logical byte *n* is at physical address 3*n*, giving 170 logical bytes. The blocks start at logical 02h, 20h, 30h, 60h, 80h and 99h. In CLVK2021 the last block starts at 99h and is 9 bytes long; it was 9Ah with 8 bytes in CLVK2020. The extra byte is P\_SCHW\_LF\_K. The full layout and the decoded master/slave dumps are in the reference doc.

**Switch byte 3 (FE76h).** Bit 0 is CLV\_124, bit 1 MASTER\_204, bit 2 SLAVE\_204 and bit 3 CLV\_ZR. Bank 1 also checks it for the device-type banner (“CLV fuer LCB-Geraete”, “Master-CLV fuer LCB”, “Slave-CLV fuer LCB”, “CLV fuer LCU-Geraete”, “CLV fuer Geraet: 54P”). The last of those suggests the same firmware also serves the larger models.

**Faults.** Every fault goes through `sub_3139` in bank 1. There are 202 call sites raising 125 distinct codes. The “Raised mostly by” column shows where each group comes from; the help texts are in the reference doc.

| Group | Codes | Raised mostly by | Area |
| --- | --- | --- | --- |
| 13xxh | 15 | `sub_8C46`, `sub_8EF7`, monitor `ptr_62C0` | Cooling, temperature and conductivity measurement |
| 14xxh, 18xxh, 19xxh, 1E00h | 14 | Monitor `ptr_62C0`, `ptr_45B9` | Supply monitoring |
| 20xxh | 2 | `sub_4F3F`, `sub_4116` | Watchdog / system |
| 23xxh, 25xxh | 19 | `ptr_62C0`, `ptr_45B9`, `ptr_4C91` | DC-link, capacitor and boost voltages |
| 31xxh | 23 | `int_5767`, `ptr_5580`, `ptr_5A96`, `int_5525` | Pulse and discharge |
| 40xxh | 10 | `ptr_62C0` | Interlocks and inputs |
| C8xxh, CAxxh, CBxxh, CC00h, CD00h, F00xh | 36 | `ptr_3767`, `ptr_36A0` | Parameter-set and CAN command checks |
| C600h, C666h | 2 | `sub_4F3F`, `sub_87F0` | C666h restarts the CLV (section 9) |
| C701h | 1 | `int_74EA` | Unexpected interrupt |
| A2FFh, E800h, 0000h | 3 | `sub_1533`, `sub_7DAE`, `sub_4116` | Miscellaneous |

**A trap when reading the listing.** Words such as C600h, C800h and CA00h appear as immediates all over the code. They are fault codes passed to `sub_3139`, not hardware addresses. The real I/O is listed in section 9.

## Routine map

The full map is in its own sheet: [HL firmware routine map – CB1 cb22934 and CLVK2021](https://claude.ai/artifact/6Jjvf9etFw7Xjhmi7gbUfL). It has 551 routines: 236 in cb22934, 134 in CLVK2021 bank 0 and 181 in bank 1. Each row gives the address, the name, a one-line summary, the size, the number of callers and the first routines it calls. You can filter and sort it by firmware.

**How far to trust the summaries.** The *Source* column says where each one came from.

- **hand** (63 routines): named by reading the code. These are the ones the sections above rely on: vectors, boot tests, fault raising, CAN, the firing chain, parameter sets and pulse supervision.
- **auto** (the rest): built from what the routine touches, meaning the strings it prints, the SFRs it uses, the I/O and RAM addresses it reads or writes, and whether it raises faults. They tell you what kind of job a routine does, not what it means. A row that reads “leaf helper” uses no I/O and prints nothing.

**Gaps worth closing next, in order of usefulness:**

1. How the CLV’s type-14h handler and `int_54C8`/`sub_44DA` turn T\_PER/T\_PD into timer reloads. A logic-analyser trace on the pulse output alongside a CAN capture would settle it.
2. What fills the CB1 CAN receive ring: watch the RAM hooks FBA0h–FBA4h with menu 2.1 while the machine runs.
3. What each of the flags FE70h–FE73h and FE3Bh/FE3Ch is wired to. Menu 2.3 (input test) while toggling the SB inputs one at a time would map them, and then section 6’s interlock table gets real names.
4. Whether P8.4 really selects the CLV bank: check it on the board against A16 of the 27C1001.
