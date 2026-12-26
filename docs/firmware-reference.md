# Haas/Trumpf HL CB1 operator terminal – firmware reference

Dec 8, 2026 · @Nicholas

## Overview

The board is the **CB1 ("Controller Bedienterminal 1") operator terminal controller** for Haas-Laser / Trumpf HL lamp-pumped Nd:YAG lasers such as the HL 124P. It runs the LCD, keypad, foot switches, anti-dazzle filter, motorized focus lens and customer interface, and talks to the laser power supply over CAN. All three laser images share the same boot kernel, **HAAS LASER KERNEL V 2.41**; only the application code differs.

Everything in this doc comes from text strings and vector tables in the EPROM dumps. The code itself has not been disassembled yet.

| EPROM label | Size | Branding | Version notes |
| --- | --- | --- | --- |
| cb12832 | 64 KB (27C512) | HAAS Laser GmbH | Probably oldest. Still has the interactive motorized-focus calibration program (service menu 4.6). No LSV power supply support. |
| cb22932 | 64 KB | HAAS Laser GmbH | Adds LSV power supply menus and a limit values menu. Focus calibration program removed for space. |
| CBA2934 | 64 KB | TRUMPF Laser | Same feature set as cb22932 with code shifted in about 50 places, plus cleaned-up English, French and Spanish texts. Probably newest. |
| 27C4001 powerweld | 512 KB | none found | Not a laser board: a Motorola 68332 X/Y motion controller (SM300/SM400 terminal, encoders, ArcNet) from the Powerweld X/Y table. |

The two uploads named cb12832 were byte-identical copies of the same dump.

**Power supply controller.** The laser power supply has its own controller board of the same design (µPD78323, SJA1000), with a 128 KB EPROM labelled 09-07-20-20 / CLVK 2020 (27C1001). It runs "HAAS LASER CLV-KERNEL V 2.5", identifies itself as "CLV for 124 / 204", and holds two 64 KB banks; the CAN and application code is in the upper bank. It has the same serial service console, plus A/D converter and CLV test menus.

**What was removed for space.** In cb12832, service menu 4.6 lets a technician enter the focus setting, fiber diameter (dol) and the collimator and focusing lens focal lengths (fc, ff). It then calculates the positive, minimum and negative focus positions, lens travel and pulse times, and stores calibration pulse times. The newer versions replace it with a note to use the CB1 PC software or edit the EEPROM constants directly.

## Hardware map

The board is a ROM-less NEC 78K/III microcontroller running from an external EPROM, with CAN, analog and opto-isolated I/O around it. Part identities come from the board photos; roles marked (inferred) are not confirmed by the firmware.

| Part | Identity | Role |
| --- | --- | --- |
| CPU | NEC µPD78323 (PLCC-68) | 78K/III 16/8-bit MCU, no internal ROM. Firmware text calls it a 78320, a compatible family member. Built-in UART and A/D converter. |
| Firmware | 27C512 EPROM, label 09-07-23-19 | Program code at 0000h. Reset vector at 0000h points to 024Dh in all three laser images. |
| Settings | I2C serial EEPROM, likely an NM24C05 (512 bytes), marked 2405U; SDA on pin 5, SCL on pin 6 | Software switches, constants, CAN address, language, ID number |
| Parameter sets | ST M48Z12 ZEROPOWER RAM, 2 KB with built-in lithium cell, mapped at F000h | Stored weld parameter sets ("Parametersatz-RAM") |
| Glue logic | PALs labelled 09-13-02-07 and 09-13-02-10 | Address decoding (inferred) |
| CAN | Philips SJA1000 | Link to the laser power supply (LSV) and other nodes. Interrupt on INTP2 (\*INT\_CAN). Galvanically isolated: PCA82C250 transceiver behind optocouplers, with its own transformer supply. |
| Analog out | 2 × Analog Devices DAC8228 | Setpoints or analog output option (inferred) |
| Analog in | HI-508 8-channel mux | Feeds the CPU's A/D converter (inferred) |
| Digital I/O | Optocouplers + DB25 | Customer interface (Kundenschnittstelle) |
| Supervisor | ADM706 | Reset and watchdog. A MAX692A also switches the RAM to battery backup, which supports the battery-backed RAM reading. |
| Service port | X20, 3-pin | RS-232 service console on the CPU UART, via a MAX233 driver (see below) |

The firmware also refers to a second board, **SB1**, which carries the customer interface (X15), the parameter and gas foot switches (X5, X16) and relays for lighting, shielding gas and fume extraction.

## Serial service console

At power-up the CB1 prints a self-test and offers a German-language test menu on its serial port. The UART setup routine (07A0h in CBA2934, D5D7h in cb12832) writes BRG = 000Ch, BRGM = 80h and ASIM = CCh, which most likely means 8 data bits, no parity, transmit and receive enabled. Confirmed on a live board on 2026-12-12: the console runs at 2400 baud (the BRGM setting adds a further divide-by-16), so set the terminal to **2400 8N1**. The round service socket (X4 on the schematic: pin 1 GND, pin 2 RXD, pin 3 TXD) is driven by a MAX233, so it is true RS-232 and a standard USB-to-RS232 adapter will work. Ctrl-S (XOFF) pauses the board's output.

Boot output, in order:

1. `** HAAS LASER KERNEL V 2.41` and `** EEPROM ID #`
2. Self-tests: serial interface, Port A, HAAS-Bus present, ROM checksum, EEPROM checksum, user hardware
3. The prompt `^V(VT100) ^T(Televideo) or ^P(PC) and <ENTER>` … `to call test programs`
4. `... running MAIN` if nothing is pressed

Press **Ctrl-V then Enter** for VT100 mode (Ctrl-T for Televideo, Ctrl-P for PC). The console prompt is `HAAS>`.

**Menu tree**

- (1) Software switches
  - 1.1 Standard switches
  - 1.2 Other switches
  - 1.3 EEPROM constants
  - 1.4 Constants: anti-dazzle, language, parameter limits
  - 1.5 Constants: motorized defocus (MDF)
  - 1.6 Further switches
  - 1.8 EEPROM hex editor
  - 1.9 Reset EEPROM switches and constants
- (2) Standard test programs
  - 2.1 Read access 0000h–FFFFh (toggles all address and chip-select lines)
  - 2.2 Output signal test
  - 2.3 Input signal test
  - 2.5 EEPROM lines and serial bus test (ends with a system reset)
  - 2.F Test frequency (0.2 Hz, 2 Hz, 250 Hz, max)
- (4) Special test programs
  - 4.1 Read keypad
  - 4.2 Write characters to the display
  - 4.3 Clear parameter set RAM
  - 4.4 Toggle anti-dazzle at 5 Hz
  - 4.5 Anti-dazzle full current
  - 4.6 Motorized defocus (full calibration only in cb12832)
  - 4.A SB1 output test
  - 4.B SB1 input test
- (5) CAN test programs
  - 5.1 Send a telegram cyclically every 1 ms (sample frame shown as `55 x3 02 33 55`)

**Cautions**

- Menu 1.9 (EEPROM initialise) and 4.3 (clear parameter RAM) wipe the machine's configuration and stored parameter sets. Save the EEPROM first.
- The firmware has a screen warning that the parameter set EEPROM will be cleared in 10 seconds unless power is switched off. The trigger is not yet known.
- Output tests (2.2, 4.4, 4.5, 4.A) drive real outputs, including relays and the anti-dazzle filter. Run them with the laser power supply and shutter locked out.

## CAN protocol

The CB1 talks to the laser power supply over CAN using a simple Haas framing: an 8-bit message type plus the sender's node address in the CAN ID, and a destination bitmask as the first data byte. Everything below comes from the CBA2934 disassembly; addresses are code locations in that image.

**Controller setup (2A95h)**

- SJA1000 at **F700h** on this board (C800h is the driver's fallback), in BasicCAN mode, clocked at 16 MHz.
- Acceptance code 00h, mask FFh: every frame is received, then filtered in software.
- Output control 1Ah. Control register 3Ah: receive, error and overrun interrupts on.
- Bit rate from EEPROM byte 11h (CANBdR), using the table at 2A85h:

| CANBdR | BTR0 BTR1 | Bit rate |
| --- | --- | --- |
| 0 | 00 11 | 1.6 Mbit/s |
| 1 | 00 14 | 1 Mbit/s |
| 2 | 00 1C | 500 kbit/s |
| 3 | 01 2F | 200 kbit/s |
| 4 | 03 2F | 100 kbit/s |

Further table entries (07 2F, 13 2F, 27 2F) give 50, 20 and 10 kbit/s but are outside the documented range.

**Frame format**

| Field | Contents |
| --- | --- |
| CAN ID (11 bits) | Message type × 8 + sender node address (0–7, EEPROM byte 10h, CANAdr) |
| DLC | Payload length + 1 |
| Data byte 0 | Destination bitmask: bit n = node n; FFh = all nodes |
| Data bytes 1–7 | Payload; 16-bit values are little-endian |

Message types are always even. A receiver accepts a frame only if its own bit is set in data byte 0. CLVCANAddress (default 81h) marks nodes 0 and 7 as CLV nodes. The CB1 sends most commands to node 0 (mask 01h), which is most likely the laser power supply.

**Messages the CB1 sends** (table at 6AD7h, sent by the routine at 6B07h)

Meanings come from the matching handlers in the power supply firmware (CLVK 2020, table at 74F6h in its upper bank). "Likely" marks a meaning inferred from what the handler does rather than from a name in the firmware.

| Type | Payload | What the power supply does | Meaning |
| --- | --- | --- | --- |
| 64h | 1 byte: a message type | Queues a reply of that type | Data request: the supply answers with the requested value (for example C8h returns U\_ZWK) |
| 1Eh, 20h, 22h, 24h, 26h, 28h | 2–6 bytes | Stores consecutive 16-bit fields at C0DEh, C0DCh, C0DAh, FC5Fh, FC61h, C0D6h, C0D8h; 28h applies them | Parameter set download, split across frames (likely power, pulse duration, frequency and related fields) |
| 0Ah | none | Checks the sender is the assigned controller and a field is ≤ 10000, then sets a start flag | Likely start pulsing / start parameter set |
| 14h | none | Arms a hardware timer for a pulse | Likely single pulse or pulse trigger |
| 42h / 40h | none | Sets / clears the sender's bit in a request mask; when no bits remain, switches off | Likely laser on / laser off request |
| 50h / 4Eh | none | Sets / clears the sender's bit in a second mask; replies with 54h / 52h | Likely shutter open / shutter close request |
| 4Ch / 4Ah | none | Sets / clears the sender's bit in the assignment mask | Likely request / release laser assignment ("laser assigned") |
| 3Ch | none | Clears pulse counters and energy totals, replies with B2h | Likely reset / clear counters |
| 56h | none | Clears a fault flag | Likely fault acknowledge |
| BCh | 2 bytes | Multiplies the value by 1000 and stores it as a limit | Likely lamp limit in thousands of pulses |
| E8h | 1 byte | Compares with a stored value and replies with E8h | Likely lamp factor |
| F4h | 2 bytes | Stores the value and sets a flag | Not decoded |
| F8h | 1 byte | Value 1 sets an operating-mode flag | Not decoded |
| FAh | none | Accepted only from node 6 | Keep-alive (sender to be confirmed) |
| 58h | none | Ignored by this power supply version | Not used |

The power supply accepts keep-alive and some status frames only from node 6 (mask 40h). The CB1 EEPROM dump sets CANAdr = 1, so node 6 may be a different unit, or that board is configured differently; a live capture will settle it. The power supply is node 0 (mask 01h). On the power supply board the SJA1000 sits at E800h, and the same driver code is used as on the CB1. A live capture would confirm the "likely" meanings.

**Values the CB1 receives and shows on the LCD**

Each of these types carries one 16-bit value, which the CB1 stores in RAM and displays on a diagnostic screen. The labels come from the LCD screen records that point at the same RAM address.

| Type | RAM | LCD label |
| --- | --- | --- |
| 98h | EFA8h | PulsVrl. \[µs\] (pulse lead time) |
| 9Ah | EFAAh | L\_100 \[W\] |
| 9Ch | EFACh | PQL\_100 \[W\] |
| 9Eh | EFAEh | PL\_MAX \[kW\] |
| A0h | EFB0h | WL\_100 \[J\] |
| A2h | EFB2h | PL\_100 \[kW\] |
| A4h | EFB4h | P\_SCHW \[kW\] |
| A8h | EFB7h | L\_PQL\_100 \[W\] |
| AAh | EFB9h | L\_MIN \[W\] |
| C8h | EFC3h | U\_ZWK \[V\] |
| CAh | EFC5h | U\_SOLLgrIST \[V\] |
| CCh | EFC7h | U\_ELKO\_G \[V\] |
| CEh | EFC9h | Z\_TIME\_A \[s\] |
| D0h | EFCBh | U\_BOOST\_A \[V\] |
| D2h | EFD7h | U\_ZK\_A\_MAX \[V\] |
| D4h | EFD9h | U\_L\_A\_500 \[V\] |
| D6h | EFD3h | MP\_SOLL \[kW\] |
| D8h | EFD5h | MP\_ST11 \[kW\] |
| DAh | EFDBh | MP\_ST12 \[kW\] |
| DCh | EFCDh | U\_P\_PULS \[kW\] |
| DEh | EFCFh | U\_E\_PDEND \[V\] |
| E0h | EFD1h | W\_PULS\_CLV \[J\] |
| E4h | EFC1h | PQL\_P\_CLV \[%\] |

**Other incoming types with handlers**

- 18h: laser status bits (sets internal state flags).
- 52h, 54h, 5Ah: raise LCD messages (message codes 2Dh, 2Eh, 2Bh).
- B2h, B4h: 4-byte blocks stored at FD2Ch and FD3Ch.
- B6h, B8h, BAh, BCh: values for parameter screens.
- FAh: likely a keep-alive; it increments a counter.
- 0Ch, 16h, 3Eh, 44h, 46h, 48h, 56h, 58h, A6h, ACh, E2h, E8h, F2h, F4h: handled, meaning not yet decoded.
- All other types are ignored.

Incoming frames are queued in a ring of six 10-byte buffers at EFFBh and processed outside the interrupt (dispatcher at 72CBh, jump tables at 6B49h and 6B0Fh).

## Parameter set download

When a parameter set is started, the CB1 converts each LCD field to a fixed unit and sends it to the power supply as one CAN frame per field, in this order. Payloads are little-endian. Source: CB1 routine at E76Ah; receiving handlers at 7706h–77B0h in the power supply.

| Order | Type | Payload | Contents | Conversion from the LCD value | Stored in power supply at |
| --- | --- | --- | --- | --- | --- |
| 1 | 22h | 16-bit | Anti-dazzle filter movement time, µs (BSBewDauer, EF06h) | value × 500; sent as 0 when a mode flag is set | FC5Fh |
| 2 | 24h | 16-bit | Anti-dazzle weld-flash time, µs (BSFackelZeit, EF07h) | value × 500; sent as 0 when a mode flag is set | FC61h |
| 3 | 28h | 16-bit | Peak pulse power, W | kW × 100 (0.1 kW display) or × 10 (0.01 kW display) | C0D8h |
| 4 | 20h | 16-bit | Pulse duration, µs | ms × 1000 (whole ms display) or × 100 (0.1 ms display) | C0DAh |
| 5 | 26h | 16-bit | Number of pulses | sent as entered; the supply refuses to start above 10000 | C0D6h |
| 6 | 1Eh | 24-bit | Pulse period, µs | 1,000,000 ÷ frequency in Hz, or 10,000,000 ÷ frequency in 0.1 Hz | C0DEh, C0DCh |
| 7 | 14h | none | End of parameter set | — | arms the pulse timer |

The LCD fields come from small records in RAM: Power at FCDEh, Pulse duration at FCE8h, Pulse count at FCF2h and Frequency at FD03h. In each record, byte 1 selects the display resolution and bytes 4–5 hold the value.

## Fault codes

Fault and warning codes are 16-bit numbers. The power supply raises them internally and reports the current one to the CB1 in CAN message 48h. The CB1 shows a help text, logs the code in its message stack, and copies it to the battery-backed RAM log at F068h–F09Fh, so the history survives power-off.

- Codes below C800h are **faults**; C800h and above are **warnings**.
- The high byte is a subsystem group; the low byte is the specific check.
- EExxh codes come from the CB1 itself.

| Code | Type | LCD text (English) |
| --- | --- | --- |
| 1000h–1312h, 1316h–1322h, 1327h–1332h, 1340h | Fault | Lamp current supply — check fuses |
| 1313h, 1323h, 1324h | Fault | Undertemperature — ambient temperature too low? |
| 1314h, 1315h, 1325h, 1326h | Fault | Overtemperature — water connection open? |
| 1333h | Fault | Conductivity — replace deionisation filter |
| 1350h | Fault | Water level — refill with deionized water |
| 1360h–1362h | Fault | Laser flow — vent pump |
| 18xxh | Fault | Laser light cable (or FK optics) — exchange |
| 1E00h | Fault | Energy monitoring — check the energy |
| 2000h–2003h, 2100h–22FFh, 2320h, 3100h | Fault | Lamp current supply — check fuses |
| 2301h–2305h | Fault | Mains voltage — check mains fuses |
| 2501h–2502h, 2512h–2514h | Fault | Flash lamp — replace |
| Any other code below C800h | Fault | General — note the fault number and call Service |
| CA21h, CA25h | Warning | Overtemperature — water connection open? |
| CA22h, CA26h | Warning | Temperature OK (cleared) |
| CA31h | Warning | Conductivity — replace ion filter soon |
| CAA0h–CAA1h | Warning | Power limit |
| CBxxh | Warning | Operating voltage — replace flash lamp soon |
| CC00h | Warning | Lamp limit reached — exchange lamp |
| Any other code C800h and above | Warning | Limit condition — read manual |
| EE0Ah | CB1 | Laser not assigned at start |
| EE10h–EE20h | CB1 | Pulsing stopped |

The power supply firmware raises about 130 distinct codes. The groups seen there are 13xx (lamp supply and cooling), 14xx (measured value out of limits), 18xx (fiber), 19xx, 20xx–25xx (lamp supply and mains), 31xx, 40xx, and CAxx–CExx, F0xx (warnings). Codes in groups the CB1 does not name, such as 19xx, 31xx and 40xx, show as "General"; identifying each one means tracing its check in the power supply code.

## Software switches

Each switch is one bit in the I2C EEPROM, set to 1 to enable. Names and meanings are the firmware's own, translated from German. Switches listed without a description in the firmware are MSTMOD, Master\_Ctl, PulsSp\_Mode, Puls\_Sync, Min\_Tol, RunTimeInfos, TeleVideo, KeyMonitor, WrapSelection, VarFat, VarBlankTermd and EE\_By4.3 to EE\_By4.6.

| Switch | When set to 1 |
| --- | --- |
| ScrlCompltMnu | All main menu items can be selected with the foot switch |
| InputBeep | Beep on key press |
| ErrorBeep | Beep on fault |
| VGBluff | Run without VG (meaning of VG unknown) |
| KeyStart | Start from the keypad |
| PedalStart | Start from the foot switch |
| PulsePacket | Pulse packets allowed |
| parallelIF | Parallel interface enabled |
| NoAntiDazzle | Do not use the anti-dazzle filter |
| NoFocus | No motorized focus (MDF) fitted |
| Shutter | Main shutter present in the system |
| EE\_Resetted | Flag: EEPROM has been initialised |
| FocusNegativ | Negative focus values allowed |
| TinyPowerSteps | Fine step size for pulse power |
| LampLimitWng | Warn when the lamp limit is reached |
| AnalogOutput | Analog output signal via add-on board |
| TwinMode | Twin unit |
| GlobalReset | In twin mode, reset via CAN allowed |
| FSSelfSync | Pulse foot switch syncs itself to "laser assigned" |
| NoContPulse | Continuous pulsing blocked |
| GS\_Absaug | GS-compliant fume extraction: pulsing blocked without it |
| BW50\_150 | Focal length range 50–150 mm instead of 100–200 mm |
| NoLampFactor | Lamp factor cannot be adjusted |
| EE\_By4.7 | Test: DI + loop after pulse start |

## EEPROM constants

Constants are entered in hex from menus 1.3–1.5. Units are per digit, as the firmware states them. Further EEPROM bytes without descriptions are MODW\_1, MODW\_2, EE\_By1–EE\_By6 and ID\_NUM.

| Constant | Meaning | Unit or range |
| --- | --- | --- |
| CANAdr | Address of this CAN node | 00h–07h |
| CANBdR | CAN baud rate | 0 = 1.6 MBd, 1 = 1 MBd, 2 = 500 kBd, 3 = 200 kBd, 4 = 100 kBd |
| CLVCANAddress | CAN nodes that have CLVs, bit-coded | default 81h |
| ELOffTime | Minutes until the display backlight turns off | min |
| LGOffTime | Minutes until the laser unit (LG) turns off | min |
| DispCntrst | Display contrast | 00–0F |
| Language | Display language | 0–2 |
| Level | Access level | 0 = normal, 1 = diagnostic, 2 = service |
| BSTVollStrom | Anti-dazzle: time at full current | 500 µs |
| BSBewDauer | Anti-dazzle: movement time | 500 µs |
| BSFackelZeit | Anti-dazzle: weld flash duration | 500 µs |
| VsVerfahrZeit | Shutter travel time | 10 ms |
| MinPPower | Minimum pulse power | 10 W |
| MinPDauer | Minimum pulse duration | 100 µs |
| MaxPDauer | Maximum pulse duration | 1 ms |
| MaxFrq | Maximum pulse frequency | 10 Hz |
| PStartDbnc | Debounce time for PLC pulse start | 100 µs |
| XPosMax | Maximum positive lens travel | 0.1 mm |
| XNegMax | Maximum negative lens travel | 0.1 mm |
| vdol | Fiber diameter | 0.1 mm |
| vfc | Collimator lens focal length | 2 mm |
| vff | MDF (focusing) lens focal length | 2 mm |
| vImpFopos | Pulse time at maximum positive focus diameter | 10 µs |
| vImpFomin | Pulse time at minimum focus diameter | 10 µs |
| vImpFoneg | Pulse time at maximum negative focus diameter | 10 µs |
| ServoDelay | Wait before moving the MDF | 10 ms |
| FokusFaktor | Focus diameter compensation factor | 0.001 |

The LCD service menus also show power supply values (U\_ZWK, U\_BOOST\_A, U\_P\_PULS, W\_PULS\_CLV, MP\_SOLL and others) and laser parameters (PL\_MAX, PL\_100, P\_SCHW, PQL\_100 or PQL\_HIGH/LOW, rise time, pulse lead time). These are read from the power supply, not stored on the CB1 (inferred).

## EEPROM layout (NM24C05U)

The 512-byte I2C EEPROM stores every setting three times in a row (triple redundancy, majority vote), so it holds 170 logical bytes. Logical byte n sits at file offsets 3n, 3n+1 and 3n+2. The CB1 loads it at boot in fixed blocks (code at 3312h–345Ah and 63D6h–64A4h). Values below are from a spare CB1 bought on eBay (not one of the working machines); all 170 triplets agreed.

| Logical index | Loaded into | Contents | Value in this dump |
| --- | --- | --- | --- |
| 00h–01h | checked at boot | Header / version check | 29h 26h |
| 02h | FE74h | EE\_By1 switches | 6Eh: WrapSelection, VarFat, VarBlankTermd, InputBeep, ErrorBeep |
| 03h | FE75h | EE\_By2 switches | 4Fh: KeyStart, PedalStart, PulsePacket, parallelIF, Shutter |
| 04h | FE76h | EE\_By3 switches | 46h: TinyPowerSteps, LampLimitWng, FSSelfSync |
| 05h | FE77h | EE\_By4 switches | 00h: none |
| 06h–07h | FE78h–FE79h | EE\_By5, EE\_By6 | 00h, 00h |
| 08h–09h | FE7Ah–FE7Bh | MODW\_1, MODW\_2 | 8Fh, 40h |
| 0Ah | FC01h | ID\_NUM | 01h |
| 10h | FBACh | CANAdr | 1 |
| 11h | FBADh | CANBdR | 3 = 200 kbit/s |
| 30h–39h | EF0Eh–EF17h | Focus lens: XPosMax, XNegMax, vdol, vfc, vff, vImpFopos, vImpFomin, vImpFoneg, ServoDelay, FokusFaktor | 15.0 mm, 0.5 mm, 0.4 mm fiber, 200 mm, 150 mm, 2.05 ms, 1.11 ms, 0.50 ms, 1.0 s, 0.154 |
| 40h–4Dh | EF00h–EF0Dh | ELOffTime, LGOffTime, DispCntrst, Language, Level, BSTVollStrom, BSBewDauer, BSFackelZeit, VsVerfahrZeit, MinPPower, MinPDauer, MaxPDauer, MaxFrq, PStartDbnc | 10 min, 0 (off), 7, 1 (English), 1 (diagnostic), 5 ms, 2 ms, 24 ms, 250 ms, 300 W, 0.3 ms, 20 ms, 300 Hz, 0 |
| 52h–53h | FD5Dh | 16-bit value, meaning not decoded | 100 |
| 80h | checked at boot | Flag | 41h |

Switch bits are numbered from bit 0 of each byte, in the order the menus list them. EE\_By1: KeyMonitor, WrapSelection, VarFat, VarBlankTermd, ScrlCompltMnu, InputBeep, ErrorBeep, VGBluff. EE\_By2: KeyStart, PedalStart, PulsePacket, parallelIF, NoAntiDazzle, NoFocus, Shutter, EE\_Resetted. EE\_By3: FocusNegativ, TinyPowerSteps, LampLimitWng, AnalogOutput, TwinMode, GlobalReset, FSSelfSync, NoContPulse. EE\_By4: GS\_Absaug, BW50\_150, NoLampFactor, then spare bits and a test bit.

This CB1 runs CAN at 200 kbit/s, which any USB-CAN adapter handles.

## Battery RAM layout (M48Z12)

The 2 KB battery-backed RAM is mapped at F000h–F7FFh on the CB1. Layout from the CB1 code and a dump of the same spare eBay board:

| Address | Contents |
| --- | --- |
| F000h–F036h | Short log of 1–2-byte entries, not yet decoded |
| F068h–F09Fh | Fault and warning history: 4-byte entries of code (little-endian), source, flag |
| F0A0h–F0A3h | Parameter set area header; F0A3h holds the record size (36h = 54 bytes) |
| F0A4h–F5E9h | Parameter sets, 54 bytes each (about 25 sets) |
| F700h–F719h | Copy of the EEPROM settings (display, anti-dazzle, limits, focus constants) |
| F75Ah | Last message line as shown on the LCD |
| F7E0h–F7FFh | Message stack pointers and a second copy of recent codes |

The spare board's history holds warning CA80h, CAN driver errors A409h (transmit timeout: the SJA1000 never freed its transmit buffer, so no other node acknowledged) and A404h (CAN error status), then fault 2220h (lamp current supply). The CAN errors fit a board that was powered on a bench without its power supply on the bus. All of its parameter sets hold identical values, which looks like factory defaults or a cleared memory.

CAN driver error codes in both firmwares: A404h = error status, A405h = bus-off, A409h = transmit timeout; A401h–A40Ch cover the rest of the driver's checks.

## Parameter set record format

Each stored parameter set is 54 bytes made of six fields. Every field carries its own resolution, step and limits, so the keypad's +/− keys and the allowed range are stored per set. Decoded from the working machine's battery RAM and checked against the CB1 code, which reads the resolution at byte 1 and the value at byte 4 of each field.

| Offset | Size | Field | Layout |
| --- | --- | --- | --- |
| 0 | 10 | Peak power (resolution 2 = 0.01 kW) | flag, resolution, step (16-bit), value, min, max (16-bit each) |
| 10 | 10 | Pulse duration (resolution 1 = 0.1 ms) | same |
| 20 | 10 | Pulse count (FFFFh = continuous) | same |
| 30 | 7 | Not confirmed; likely focus spot diameter, mm (0.30–2.00) | flag, resolution, step (16-bit), value, min, max (8-bit each) |
| 37 | 10 | Frequency (resolution 1 = 0.1 Hz) | 16-bit layout |
| 47 | 7 | Not confirmed; 0–2, likely shield gas mode | 8-bit layout |

The area header at F0A2h holds the number of sets in use (18h = 24 on the working machine).

## Working machine data (HL124P, CB1 firmware CBA2934)

Read on 2026-12-09. The EEPROM matches the spare eBay board except for the header bytes and display contrast (6 instead of 7), so CANAdr 1 at 200 kbit/s is this machine's normal setting.

The fault history (F068h–F09Fh) holds 14 entries, all **1801h: laser light cable** (fiber cable / FK optics monitoring). Cause confirmed by the operator: a poor fiber connection. The last LCD message line reads "114 1 1801".

Stored parameter sets (energy and average power calculated from power × duration × frequency):

| Set | Power kW | Duration ms | Pulses | Field 4 | Frequency Hz | Energy J | Avg power W |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.88 | 7.2 | cont. | 0.95 | 12.3 | 6.3 | 78 |
| 2 | 0.30 | 5.4 | 1 | 0.30 | 7.7 | 1.6 | 12 |
| 3 | 0.34 | 10.0 | cont. | 0.60 | 9.6 | 3.4 | 33 |
| 4 | 0.70 | 7.0 | cont. | 0.90 | 10.0 | 4.9 | 49 |
| 5 | 1.00 | 8.4 | cont. | 1.00 | 9.8 | 8.4 | 82 |
| 6 | 2.00 | 5.2 | cont. | 1.00 | 9.9 | 10.4 | 103 |
| 7 | 1.60 | 6.2 | cont. | 1.10 | 9.8 | 9.9 | 97 |
| 8 | 1.20 | 7.0 | cont. | 1.10 | 10.5 | 8.4 | 88 |
| 9 | 2.60 | 9.8 | cont. | 1.40 | 4.5 | 25.5 | 115 |
| 10 | 3.80 | 6.0 | cont. | 1.30 | 4.1 | 22.8 | 93 |
| 11 | 4.50 | 7.0 | cont. | 1.50 | 3.8 | 31.5 | 120 |
| 12 | 5.00 | 4.0 | cont. | 1.80 | 5.9 | 20.0 | 118 |
| 13 | 5.00 | 4.8 | cont. | 2.00 | 16.5 | 24.0 | 396 |
| 14 | 2.50 | 5.8 | cont. | 1.50 | 7.8 | 14.5 | 113 |
| 15 | 5.00 | 4.8 | cont. | 0.85 | 5.0 | 24.0 | 120 |
| 16 | 4.20 | 9.8 | cont. | 0.80 | 2.9 | 41.2 | 119 |
| 17 | 5.00 | 4.8 | cont. | 0.80 | 5.0 | 24.0 | 120 |
| 18–20 | 0.50 | 1.0 | 1 | 0.30 | 1.0 | 0.5 | — (defaults, unused) |
| 21 | 0.94 | 14.0 | cont. | 1.00 | 6.0 | 13.2 | 79 |
| 22 | 3.50 | 6.8 | cont. | 1.40 | 4.9 | 23.8 | 117 |
| 23 | 2.50 | 9.0 | cont. | 1.30 | 5.0 | 22.5 | 112 |
| 24 | 2.50 | 9.0 | cont. | 1.30 | 5.0 | 22.5 | 112 |
| 25 | 2.30 | 5.4 | cont. | 0.90 | 8.8 | 12.4 | 109 |

Most sets sit at 110–120 W average, the HL124P's rated average power, which confirms the power, duration and frequency decoding. Set 13 works out to 396 W, well above that rating; it was programmed deliberately to test the limit. Result: the average power value blinks on the LCD and the laser will not fire. The CB1 enforces this itself (routine around D350h): it interpolates an allowed average power from curve values the power supply reports over CAN (L\_MIN at EFAAh, L\_PQL\_100 at EFB7h, PQL\_100 at EFACh, plus a lamp factor at EFBBh), stores it at EFBFh and blocks the start when the set exceeds it. Power ranges are stored per set as 0.30–1.00, 1.00–2.00 or 2.00–5.00 kW.

## I/O signals by connector

These are the signal names the firmware's input and output tests print, with their connector pins. An asterisk marks an active-low signal.

| Connector.pin | Signal | Meaning |
| --- | --- | --- |
| X1.5 | ENTER\_LED | Keypad LED |
| X1.6 | MENU\_LED | Keypad LED |
| X1.7 | RESET\_LED | Keypad LED |
| X1.8 | LASER\_LED | Keypad LED |
| X1.9 | START/STOP\_LED | Keypad LED |
| X7.5, .24, .6, .25, .7, .26, .8, .27 | DATA 0–7 | Data bus to/from SB1 |
| X7.9 | SERVO\_IMPULS | Focus servo pulse |
| X7.10 | \*OE\_FUSS | Foot switch input enable |
| X7.11 | LATCH\_RBS | Latch (RBS meaning unknown) |
| X7.12 | LATCH\_A1-8 | Output latch 1–8 |
| X7.13 | PULS\_SCH | Pulse switch, interrupt INTP5 |
| X7.14 | PS\_START | Parameter set start, interrupt INTP6 |
| X7.29 | \*OE\_E1-8 | Input enable 1–8 |
| N2.13–N2.16 | KONTRAST\_8/4/2/1 | LCD contrast bits |
| N3.1 | Hinterleuchtung | LCD backlight |
| — | PIEZO | Beeper |
| D7.21 | 652\_G\_CS | Chip select (652 device) |
| SB1.X5.2 / .3 / .4 / .6 | PAR\_MINUS / PAR\_AB / PAR\_PLUS / PAR\_AUF | Parameter foot switch: minus, down, plus, up |
| SB1.X16.3 | PULS\_GAS | Pulse/gas foot switch |
| SB1.N1.9 | \*FAULT\_AUSG | Fault output |
| SB1.D1.7 / D1.8 | BS\_I11 / PHASE | Anti-dazzle feedback, mains phase |
| SB1.N2.1 / N2.3 / N2.4 | BELEUCHT\_REL / SCHUTZGAS / ABSAUG\_REL | Lighting relay, shielding gas, fume extraction relay |
| SB1.X15.17, .5, .18, .6, .19 | PSN\_1, 2, 4, 8, 16 | Customer input: parameter set number (binary) |
| SB1.X15.7 | LASER\_EIN | Customer input: laser on |
| SB1.X15.20 | BED\_SPERREN | Customer input: lock the operating unit |
| SB1.X15.8 | RESET | Customer input: reset |
| SB1.X15.22 | LASER\_IST\_EIN | Customer output: laser is on |
| SB1.X15.10 | LASER\_PULSBEREIT | Customer output: ready to pulse |
| SB1.X15.23 | VERSCHLUSS\_IST\_AUF | Customer output: shutter open |
| SB1.X15.11 | PAR\_SATZ\_AKTIV | Customer output: parameter set active |
| SB1.X15.24 | PAR\_SATZ\_BEENDET | Customer output: parameter set finished |
| SB1.X15.12 | UEBERWACHUNG | Customer output: monitoring |
| SB1.X15.25 | LASER\_ZUGETEILT | Customer output: laser assigned |
| SB1.X15.13 | STOERUNG | Customer output: fault |
| CPU INTP2 | \*INT\_CAN | Interrupt from the SJA1000 |

## Fault and status messages

The LCD shows messages in German, English, French or Spanish. These are the English texts from the firmware, with the condition each one implies.

| Message | Advice shown |
| --- | --- |
| General | Note the fault number and call Service |
| Limit condition | Read the manual |
| Lamp current supply | Check fuses |
| Undertemperature | Ambient temperature too low? |
| Overtemperature | Water connection open? |
| Conductivity | Replace the deionisation filter (or: replace soon) |
| Water level | Refill with deionized water |
| Laser flow | Vent the pump |
| Mains voltage | Check mains fuses |
| Flash lamp | Replace (read manual) |
| Laser light cable | Replace cable or FK optics |
| Power limit | — |
| Operating voltage | Replace flash lamp soon |
| Energy monitoring | Check the energy |
| Lamp limit is reached | Lamp to be exchanged as soon as possible |
| EMERGENCY STOP | Release the emergency stop, switch the panel off and on |
| Start not possible | Switch on the laser and wait for "Ready" |
| Memory fault | Reprogram parameter sets; delete with ENTER? |
| Extraction efficiency | Check the fume extraction |
| Interface | Timing or "Ready" error |
| Laser not assigned at start | — |
| Pulsing stopped | — |
| SYSTEMFEHLER: Fehlercode | System error with a numeric code |

Status lines on the main screen: LASER ON, LASER READY, PAR-SET ACTIVE, PAR SET FINISHED, SHUTTER IS OPEN, LASER ASSIGNED, MONITORING, FAULT, LOCK OP. UNIT.

## Open questions

The serial baud rate and the CAN message format need the code disassembled; the strings alone do not give them.

- [x] Confirm 38400 baud on a live board (one bit should measure about 26 µs)
- [x] Pinout of the 3-pin X20 socket (which pin is TX, RX and ground)
- [ ] Confirm the "likely" CAN command meanings with a live capture (USB-CAN adapter, 1 Mbit/s or the rate set in CANBdR)
- [x] Dump the I2C settings EEPROM from each machine before changing anything
- [ ] Identify the blue socketed part and the two large NEC 40-pin chips
- [ ] Meaning of CLV, VG and RBS
- [ ] What triggers the "parameter set EEPROM cleared in 10 sec" screenhc

## X7 interface spec (for an SB1 replacement)

The CB1 talks to the SB1 over X7 as a simple memory-mapped 8-bit bus: one data port at address F900h, two read strobes and two write strobes driven from CPU port pins. Source: CB1 routines at 75E2h (inputs) and 76EEh (outputs); bit names from the I/O test tables at 5660h–5AD8h. Signal polarities at the X7 connector itself still need a scope check, because buffers on the CB1 may invert the strobes.

**Control lines**

| X7 pin | Signal | CPU pin | Function |
| --- | --- | --- | --- |
| 5, 24, 6, 25, 7, 26, 8, 27 | DATA 0–7 | via 74HC652 (D7) | Bidirectional data, bit 0 on pin 5 to bit 7 on pin 27 |
| 10 | \*OE\_FUSS | P0.3 | Low while the CB1 reads the foot-switch buffer |
| 29 | \*OE\_E1-8 | P0.4 | Low while the CB1 reads the customer-input buffer |
| 11 | LATCH\_RBS | P0.5 | Pulse latches the relay / anti-dazzle byte |
| 12 | LATCH\_A1-8 | P3.2 | Pulse latches the customer-output byte |
| 9 | SERVO\_IMPULS | — | Focus lens servo pulse output |
| 13 | PULS\_SCH | INTP5 | Interrupt input: pulse switch |
| 14 | PS\_START | INTP6 | Interrupt input: parameter set start |
| — | Power, ground | — | Not in the firmware; measure on a working machine |

Write cycle: the CB1 writes the byte to F900h, enables the bus driver (P8.5 low), raises the latch strobe, waits a few microseconds, drops the strobe and releases the bus. Read cycle: the CB1 pulls the read strobe low, reads F900h, releases the strobe. Interrupts are disabled during each cycle. Every input byte must read identical three times in a row before the CB1 accepts it (debounce).

**Customer outputs (latch A1-8, RAM FE3Ch, inverted: bus bit 0 = output on)**

| Bit | X15 pin | Signal |
| --- | --- | --- |
| 0 | 22 | LASER\_IST\_EIN (laser on) |
| 1 | 10 | LASER\_PULSBEREIT (ready to pulse) |
| 2 | 23 | VERSCHLUSS\_IST\_AUF (shutter open) |
| 3 | 11 | PAR\_SATZ\_AKTIV (parameter set active) |
| 4 | 24 | PAR\_SATZ\_BEENDET (parameter set finished) |
| 5 | 12 | UEBERWACHUNG (monitoring) |
| 6 | 25 | LASER\_ZUGETEILT (laser assigned) |
| 7 | 13 | STOERUNG (fault) |

**Relay and anti-dazzle outputs (latch RBS, RAM FE3Dh, not inverted: bus bit 1 = on)**

| Bit | SB1 location | Signal |
| --- | --- | --- |
| 1 | D1.7 | BS\_I11: anti-dazzle filter drive |
| 2 | D1.8 | PHASE: anti-dazzle filter phase |
| 4 | N2.1 | BELEUCHT\_REL: work light relay |
| 5 | — | Used by the firmware, not in the test list |
| 6 | N2.3 | SCHUTZGAS: shielding gas valve |
| 7 | N2.4 | ABSAUG\_REL: fume extraction relay |

**Customer inputs (buffer E1-8, RAM FE3Fh, inverted: bus bit 0 = input active; read only when switch parallelIF is on)**

| Bit | X15 pin | Signal |
| --- | --- | --- |
| 0 | 17 | PSN\_1 |
| 1 | 5 | PSN\_2 |
| 2 | 18 | PSN\_4 |
| 3 | 6 | PSN\_8 |
| 4 | 19 | PSN\_16 |
| 5 | 7 | LASER\_EIN (laser on request) |
| 6 | 20 | BED\_SPERREN (lock operator panel) |
| 7 | 8 | RESET |

**Foot switches and fault input (buffer FUSS, RAM FE3Eh, not inverted)**

| Bit | SB1 location | Signal |
| --- | --- | --- |
| 0 | X5.2 | PAR\_MINUS |
| 1 | X5.3 | PAR\_AB (down) |
| 2 | X5.4 | PAR\_PLUS |
| 3 | X16.3 | PULS\_GAS (pulse/gas foot switch) |
| 4 | X5.6 | PAR\_AUF (up) |
| 7 | N1.9 | \*FAULT\_AUSG (active low) |

**Building a replacement:** two 8-bit latches clocked by LATCH\_A1-8 and LATCH\_RBS (for example 74HC574), feeding optocouplers or relay drivers; two 8-bit tri-state buffers enabled by \*OE\_E1-8 and \*OE\_FUSS (for example 74HC541), fed from optocoupled 24 V inputs; PS\_START and PULS\_SCH through optocouplers straight to X7.13 and X7.14. Customer-side levels (24 V, sourcing or sinking) are a design choice to match the PLC, since the original X15 electrical spec is not in the firmware.

## Minimal PLC pulse control without an SB1

The CB1 panel selects and edits the parameter set; the PLC only starts and stops pulsing by driving X7.13 (PULS\_SCH), the same input the pulse foot switch uses. Source: interrupt handler at 457Eh (INTP5, CPU pin P2.6).

**How the CB1 handles PULS\_SCH**

- Both edges are acted on: active starts pulsing, release stops it, and each edge is debounced by a hardware timer before it takes effect.
- Ignored unless switch **PedalStart** is on (it is on the working machine).
- Ignored while BED\_SPERREN (panel lock) is active.
- Needs "laser assigned", or switch **FSSelfSync** on, which makes the foot switch assign itself (it is on the working machine).
- Continuous sets pulse for as long as the line is held, unless switch NoContPulse is on (it is off on the working machine).

**PS\_START (X7.14) is not used in this mode.** Its handler (45DDh, INTP6) only acts while BED\_SPERREN locks the panel, then reads the set number from PSN\_1–16, so it needs the full customer-input buffer.

**Settings and wiring for the spare CB1**

1. Switch **parallelIF off** (EE\_By2 bit 3). With no SB1 the customer-input byte would read floating bus values; with parallelIF off the CB1 forces it to zero, so the panel can never be locked by noise.
2. Give the foot-switch read a defined idle value. The CB1 reads that byte (X7 data lines while \*OE\_FUSS on X7.10 is low) on every poll, and floating lines could act as PAR\_PLUS / PAR\_MINUS presses or a fault. Use one 74HC541 enabled by \*OE\_FUSS with bits 0–6 tied low and bit 7 (\*FAULT\_AUSG) tied high.
3. Drive X7.13 from the PLC through an optocoupler to the CB1's logic supply. The active level at the CPU pin is high; whether the CB1 inverts between X7.13 and P2.6 is not yet confirmed, so check with the input test (menu 2.3) before relying on it.
4. Take logic power and ground from X7; those pins still need to be identified on the working machine.
5. Keep emergency stop, enclosure interlocks and beam enable on the laser's hard-wired safety circuits, driven by the safety PLC's monitored outputs. PULS\_SCH is a process signal only.

## CB1 schematic notes (drawing 18-08-25-AE, "Controller Bedieneinheit (CB1)")

Read from the Haas-Laser schematic. This drawing revision shows a PCA82C200 CAN controller (D13); later boards carry the register-compatible SJA1000.

| Connector | Pin | Signal | Notes |
| --- | --- | --- | --- |
| X4 (3-pin, the round socket) | 1 | GND |  |
| X4 | 2 | RXD | Board input, MAX233 R1IN |
| X4 | 3 | TXD | Board output, MAX233 T1OUT; idles at about −7 V |
| X5, X6 (jumpers) | — | Second MAX233 channel to X7.15 / X7.34 | Routes serial to the SB1 side; likely the FGD link on LCU devices |
| X7 (D-sub 37) | 1 | CAN\_HIGH | Isolated CAN (6N137 optocouplers, PCA82C250, NME0505S DC/DC) |
| X7 | 20 | CAN\_LOW |  |
| X7 | 2 | GND\_CAN |  |
| X9 (jumper) | — | 121 Ω CAN termination across CAN\_HIGH / CAN\_LOW | Fit when this CB1 is an end of the bus |
| X8 (4-pin header) | — | CAN lines and GND\_CAN |  |
| X12 (2×10) | — | LCD: DATA 0–7, ADR0, \*RD, \*WR, \*CS5, \*RESET, +5 V | Display connector |
| X1 | 5–9 | Keypad LEDs | ENTER, MENU, RESET, LASER, START/STOP |

X4 is a true RS-232 port, so it needs a USB-to-RS232 adapter (DB9: pin 2 RX to X4.3, pin 3 TX to X4.2, pin 5 GND to X4.1). A TTL-level adapter reads the −7 V idle as a constant break and shows only 0x00 bytes.

## ROM checksum test

At boot the kernel checks the firmware EPROM (routine 6784h). It adds every byte from 0000h to EEFFh except 0080h and 0081h, then adds the 16-bit word stored at 0080h–0081h; the total must be 0000h. A mismatch prints "Testing ROM Checksum: failed!", raises SYSTEMFEHLER E101h C010h and restarts the CB1. The checksum lives in the EPROM image itself, so any correct image passes regardless of version, and a failure means the EPROM contents are corrupt.

| Dump | Stored word | Check |
| --- | --- | --- |
| cb12832 | 2D81h | Pass |
| cb22932 | B06Fh | Fail, off by 1 (single bit) |
| CBA2934 | E527h | Fail, off by 40h (single bit) |

A known-good CBA2934 image (file cb22934\_0064\_0ae5, TRUMPF Laser branding, kernel V 2.41) passes the check, and burning it fixed the boot loop on 2026-12-12. Its whole-chip 16-bit sum, as the TL866 programmer shows it, is 0AE5h; the stored word at 0080h is E527h. It is identical to the failing CBA2934 dump except for one byte: at 8000h the good image holds 70h and the bad dump 30h (bit 6 dropped).

Boot output seen on a CB1 in the boot loop: serial interface OK, Port A OK, "No HAAS-Bus connected", EEPROM checksum OK, user hardware OK, ROM checksum failed.

## Power supply firmware: CLVK2020 vs CLVK2021

CLVK2021 is a small revision of CLVK2020: same kernel, same menus, same CAN protocol, plus one new tuning constant that only acts on “ZR” devices. CLVK2021 was read from an HL204P with two power supplies (master and slave), both running the same firmware.

| Item | CLVK2020 | CLVK2021 |
| --- | --- | --- |
| Chip | 27C1001, two 64 KB banks | 27C1001, two 64 KB banks |
| Kernel string | HAAS LASER CLV-KERNEL V 2.5 | HAAS LASER CLV-KERNEL V 2.5 |
| Whole-chip sum16 (TL866) | CCB5h | C1C0h |
| Bank 0 stored checksum word (0080h) | ECC5h | EE64h |
| Bank 1 stored checksum word (0080h) | C934h | D250h |
| CAN message types handled | 35 (normal table) + 41 (ZR table) | identical |
| New EEPROM constant | none | (Y) P\_SCHW\_LF\_K, % |

**The new constant.** It appears on the CLV “EEPROM constants” page next to ZWK\_PHASE, labelled `(Y) P_SCHW_LF_K. xx %`. P\_SCHW is the lamp threshold power and LF the lamp factor, so this is a correction factor between the two. Its table entry suggests a range of 0–200 %.

**What it does.** In the pump-power calculation (bank 1, 3FE4h in CLVK2021) the firmware computes a threshold reference (RAM FCFBh). It then moves the computed power toward that reference by P\_SCHW\_LF\_K percent of the difference, before the usual upper limits (FCEDh/FCEFh) are applied. Variable: RAM FC7Bh.

**When it applies.** Only when switch **CLV\_ZR** is set. RAM FE74h–FE7Bh hold a copy of CLV EEPROM switch bytes 1–8 (read from EEPROM address 0002h at boot), so FE76h is switch byte 3:

| FE76h bit | Switch | Meaning |
| --- | --- | --- |
| 0 | CLV\_124 | Device type LG 124 / 54P |
| 1 | MASTER\_204 | Master supply of an HL204P |
| 2 | SLAVE\_204 | Slave supply of an HL204P |
| 3 | CLV\_ZR | “ZR device”; also selects the second CAN dispatch table (AEA3h in 2020, AF06h in 2021) |

Master and slave are set by these switches in each supply’s own CLV EEPROM, not by different firmware. What a “ZR device” is remains open; CLV\_ZR is off on the two-supply HL204P, so the new correction is inactive there.

**Why 65,000 bytes differ.** Adding the constant shifted RAM variables by a few bytes and moved several routines, so most changed bytes are relocated addresses. Aligned, the real changes are the new constant’s table entry and menu text, the correction code at 3FE4h, and reordered routines that use the same (shifted) variables.

### CLV EEPROM (24C08) of the two-supply HL204P

Each CLV board carries a 24C08 serial EEPROM. Only the first 510 bytes are used, as 170 logical bytes each stored three times in a row (the same scheme as the CB1); logical byte n sits at physical 3n to 3n+2. All copies agreed in both dumps. The firmware reads it in blocks:

| Logical start | Bytes | Loaded to RAM | Contents |
| --- | --- | --- | --- |
| 02h | 8 | FE74h–FE7Bh | Switch bytes 1–8 |
| 20h | 16 | FC3Bh | Constants |
| 30h | 45 | — | Constants |
| 60h | 31 | — | Constants |
| 80h | 18 | — | Constants |
| 9Ah (2020) / 99h (2021) | 8 / 9 | — | Constants; 2021 adds P\_SCHW\_LF\_K as the first byte, at 99h |

No other block moved, so the 2020 and 2021 layouts are compatible apart from that one byte.

**Master and slave compared.** The left chip is the master and the right chip the slave. Every constant is identical; only these bytes differ:

| Logical byte | Master (left) | Slave (right) | Meaning |
| --- | --- | --- | --- |
| 4 (switch byte 3, FE76h) | 02h | 04h | MASTER\_204 / SLAVE\_204 |
| 5 (switch byte 4, FE77h) | 00h | 01h | Slave monitoring off on the slave |
| 3 (switch byte 2, FE75h) | 88h | 80h | Both: pump-power monitoring. Master only: shutter 1 on X9 |
| 10 | 01h | 02h | Probably the supply’s number; unconfirmed |
| 16 | 00h | 06h | Unknown |
| 146–149 | 0628h, 0763h | 0 | Two 16-bit values on the master only; possibly counters |
| 0–1 | 20 C3h | 68 85h | Header or checksum |

CLV\_ZR (switch byte 3, bit 3) is off on both supplies. P\_SCHW\_LF\_K is stored as 02h (2 %) on both but has no effect.

**Open questions**

- Does the firmware keep a per-block checksum? If so, a chip moved between CLVK2020 and CLVK2021 supplies may raise a memory warning even though the layouts line up. Back up both EEPROMs before any swap.
- What is a ZR device?
- What are logical bytes 10, 16 and 146–149?
