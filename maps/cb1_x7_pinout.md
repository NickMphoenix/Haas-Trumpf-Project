# CB1 X7 / SB X14 (DB37) and SB X18 (DB15)

From the schematics and checked on the bench. `*` marks an active-low signal.

## CB1 X7 = SB X14 (DB37)

| Pin | Signal | Notes |
| --- | --- | --- |
| 22 | +24V | Logic supply, shared rail (not supplied by the SB) |
| 3, 18, 21, 28, 30, 31, 32, 33, 36, 37 | GND | |
| 1 | CAN_H | Isolated CAN, 200 kbit/s |
| 20 | CAN_L | |
| 2 | CAN_GND | Isolated CAN ground, **not** the 0 V of the 24 V supply |
| 14 | P_START | Start input → INTP6, debounced by PStartDbnc |
| 13 | PULS_SCH | Pedal / pulse switch → INTP5, only used when the PedalStart switch is set |
| 10 | *OE_FUSS | |
| 29 | *OE_E1-8 | Read enable, SB inputs 1–8 |
| 11 | *LATCH_RBS | |
| 12 | *LATCH_A1-8 | Latch, SB outputs 1–8 |
| 5, 24, 6, 25, 7, 26, 8, 27 | DATA7 … DATA0 | 8-bit SB data bus, in that order |
| 9 | *SERVO_IMPULS | Motorised defocus: RC-servo-style pulses, 0.5–2.05 ms |
| 17 | NA_HIN | Panel E-stop contact, out. Dry contact routed straight through |
| 19 | NA_RUECK | Panel E-stop contact, return |
| 16 | EIN_HIN | Panel ON contact, out (CB1 sheet 2). Dry contact routed straight through |
| 35 | EIN_RUECK | Panel ON contact, return |
| 15 | TXD | |
| 34 | RXD | |
| 4 | U_NTC_ABS | Analogue |
| 23 | U_RCS | Analogue |

## SB X18 (DB15, to the power supply)

| Pin | Signal |
| --- | --- |
| 1 | CAN_H |
| 2 | CAN_L |
| 9, 10 | CAN_GND |
| 7 | NETZ_EIN (24 V AC start pulse, = supply SUN4 X15.8) |
| 13 | NA_1.1 (E-stop chain out, = SUN4 X15.7) |
| 4 | NA_2 (E-stop chain return, = SUN4 X15.6 NETZ_ON) |
| 14 | LNL (laser warning lamp feed, = SUN4 X15.5) |
| 8 / 15 | +24V AC / 0V AC |
| 12 / 11 | +24V_LG / 0VDC |
| 6 / 5 | SPULE_V1 / SPULE_V2 |

## SB X15 outputs

The X15 outputs come from N1 (UDN2987A), which is powered from +24V_INTERN. Switch S1 selects where that rail comes from:

- **EXTERN:** from X15.1 / X15.14, through V41.
- **INTERN:** from D2 (LM1951) through the PTC R4.

Test points: P2 (+) / P1 (−) for the output rail, P3 = +24 V, P4 = GND. V2 is an ITA25B TVS array.

If K2 (the coil that powers up the CNC control) gets no 24 V and nothing feeds X15.1/X15.14, S1 is probably in EXTERN. The likely feed for K2 is X15.22, LASER_IST_EIN.

See `docs/power-up-and-safety-chain.md` for the full start circuit.
