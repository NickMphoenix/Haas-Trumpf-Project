# HL124P service drawings – index

A list of the Haas-Laser / Trumpf service drawings used for this project, by drawing
number, with what each sheet covers. The drawings themselves are Haas-Laser / Trumpf
documents and are not included in this repository; this index helps an owner with the
same binder find the right sheet. The file names are those of the maintainer's private
photo set.

## 01 – CB1 operator terminal, 18-08-25-AE

| File | Shows |
| --- | --- |
| sheet1_full.jpg | CPU side: latches (74HC573), GAL16V8 decoder, MAX233 RS-232, X7.15/X7.34 TXD/RXD |
| sheet2_full_panel-ON-and-E-stop.jpg | Sheet 2: inputs (74HC14), PS_START/PULS_SCH, the 5 V regulator, and the panel's ON and E-stop contacts on X2 routed to X7.16/35 and X7.17/19 |

## 02 – SB2 signal board ("Signalumsetzung Bedieneinheit"), 18-08-27-AE

| File | Shows |
| --- | --- |
| sheet1_full.jpg | Sheet 1: input optocouplers, output driver UDN2987A, the X15 outputs to the machine, S1 EXTERN/INTERN 24 V |
| sheet1_part_X15-outputs.jpg | Sheet 1, X15 output list (LASER_IST_EIN …) and the +24 V supply selection |
| sheet1_part_X15-list.jpg | Sheet 1, X15 list (lower resolution) |
| sheet2_full.jpg | Sheet 2: mains switching (K1–K6), CAN, DB37 X14, DB15 X18 / X19 |
| sheet2_part_X1-X9-X7.jpg | Sheet 2, right side: X1 (shield, servo), X9, X7 24 V DC |
| sheet2_q1_X1-X2-X7-mains-outputs.jpg | Quadrant: X2 230 V outputs (lamp, extraction), X7 to the 24 V supply, X6 warning lamps |
| sheet2_q2_latch-ULN2803-K4-X14.jpg | Quadrant: 74HC573 output latch, ULN2803, K4 hold relay, X14 DB37 pins |
| sheet2_q3_K5-NETZ_EIN-X18-X11.jpg | Quadrant: K5 ON relay, NETZ_EIN (P6), X18 and X10/X11 pin lists, E-stop chain |
| sheet2_q4_K1-K3-X19-title.jpg | Quadrant: K1–K3, V19, X19 second-workstation pin list, title block |

## 03 – Operator unit wiring plan, "Interface 54P" (05-04-8…)

| File | Shows |
| --- | --- |
| wiring_plan_Interface-54P.jpg | How the SB2 connects inside the operator unit: 230 V feed X40, extraction X38, lighting X39, 24 V supply A2, air-flow sensor X36, shield, servo, gas, door contact, laser warning lamp, safety interface X35 (links 1–8, 2–9, 3–5), and X14–X19 to panel, parallel interface, foot switches, laser and second workstation |

## 04 – LSV lamp power supply, 05-24-03

| File | Shows |
| --- | --- |
| index_05-24-03-00.jpg | Index of all supply drawings (ESP, SLS, LTL 124P, IKN, CLV3, ZBS, SUL, BDS, LRS2, AZI2) |
| wiring_05-24-03-AD_part1_mains-K1-K2-modules.jpg | Wiring diagram: mains in, K1 mains contactor, K2 charging contactor with soft-charge resistors, mains filter, rectifier, module overview (LTL, IKN, LRS2, CLV2, SLS) |
| wiring_05-24-03-AD_part2_ESP-IGBT-AZI.jpg | Capacitor board ESP, IGBT stage, AZI2 driver, SUL connections |
| wiring_05-24-03-AD_part3_BDS-ZBS.jpg | BDS IGBT pair, ZBS ignition/booster/simmer, lamp connections |

## 05 – SUN4 mains signal board ("Signalumsetzung Netzversorgung, SUN4 f. 124P/MS"), 18-12-08-AE

| File | Shows |
| --- | --- |
| sheet1_part1_X15-start-circuit-X3-X11-X9.jpg | X15 "Arbeitsplatz" with the ON and E-stop series circuit, X3 contactor coils, X4 warning lamps, X11/X9/X6 shutter connections |
| sheet1_part2_X15-X3-detail.jpg | Close-up of X15, X3, X12 FK_OPTIK_OK and K4 |
| sheet1_part3_relays-K1-K7.jpg | Relays K1–K3 and K6/K7, the 24 V AC hold relays |
| sheet1_part4_relays-optocouplers.jpg | Lower relay area, bridge V20, optocoupler U3 |
| sheet1_part5_X1-X13-X18-CLV.jpg | X1 cooling contactor, X13 pump/valves (IKN), X16 cabinet fan PT100, X18 CLV link, U1/U2 |
| sheet1_part6_X14-IKN-X17-title.jpg | X14 to IKN (including \*SH_NA_SCHUETZ, \*WARNLAMPE_EIN, shutter signals), X17, title block |
| sheet2_cover-switch-LLK-fibre-interlocks.jpg | Sheet 2: cover switch X5, relays K5.1–K5.3, fibre-cable interlock loops LLK 1–6 (X20–X25) |

## 06 – Service manual

| File | Shows |
| --- | --- |
| fault-codes_page12_EF11-EFFF.jpg | Fault table page 12: EF11, EF20, EF40, EF50, EF51, EFFF |

## Still to photograph

From the LSV index (05-24-03-00): **CLV3 18-06-63-AE** (needed for the logic analyzer),
ESP 18-02-03-AE, ZBS 18-07-30-AE, SUL 18-13-10-AE, and the remaining service-manual
fault pages.
