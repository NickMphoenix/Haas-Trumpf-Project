# Power-up, E-stop chain and mains start (HL124P)

Field notes from bringing up an HL124P supply with the CB1 but **no SB board**, worked out
from the SB2 drawings (18-08-27-AE), the operator-unit wiring plan (Interface 54P,
05-04-8…), the LSV wiring diagram (05-24-03-AD) and the SUN4 drawing (18-12-08-AE), plus
measurements on the machine. Items marked *inferred* are not yet confirmed by measurement.

## 1. How the original machine switches on

**Standby.** The supply's control transformer is live whenever the supply's main switch is
on: 24 V AC appears on the cable to the operator unit (SB X18.8 / X18.15). The CB1, SB and
CLV are all unpowered.

**Pressing ON at the panel (SB2 sheet 2):**

1. 24 V AC → **K6** (PRMA1B05, 5 V reed relay, normally closed; it opens once the SB has
   5 V, so ON only works while the system is off) → panel ON contact (X14.16 → X14.35) →
   bridge V24 → **K5 "EIN-TAST-RELAIS"** (ON push-button relay).
2. K5 contact 1 puts 24 V AC on **X18.7 NETZ_EIN** (test point P6), only while ON is held.
3. K5 contact 2 energises **K3** via bridge V19. K3 switches 230 V to the **24 V DC power
   supply A2** (SB X7.6 L1_NT), which feeds 24 V DC back to the SB and the CB1.
4. The CB1 boots and writes the SB output latch (*LATCH_RBS → 74HC573 → ULN2803) to pull
   in **K4 "HALTERELAIS"** (hold relay). K4 keeps K3 on after ON is released, so **the CB1
   holds its own 24 V supply on in software**. The same latch drives K1 (fume extraction,
   X2.6) and K2 (lamp, X2.3/X2.4).
5. Pressing Off makes the CB1 release K4, which drops its own power. Fault **E101 EFFF**
   ("Off key pressed but the supply did not switch off; the SB stop relay did not drop")
   is what you get when that doesn't happen, e.g. on a bench with the CB1 on a fixed 24 V.

## 2. The supply's start circuit (SUN4, X15 "Arbeitsplatz")

The DB15 cable from SB X18 lands on the 14-pin COMBICON **X15** of the SUN4 board in the
supply ("Signalumsetzung Netzversorgung, SUN4 f. 124P/MS"):

Measured by ringing out the cable end to the SUN4 (27 Dec 2026). Pin numbers are **D-sub pin
numbers**: some DB15 breakout boards label their terminals in ribbon/IDC order (D-sub k = label
2k−1, D-sub 8+k = label 2k), which puts jumpers on the wrong pins.

| SB X18 D-sub pin | Signal | SUN4 X15 |
| --- | --- | --- |
| 8 | +24V_AC | X15.9 |
| 15 | 0V_AC | X15.10 |
| 7 | NETZ_EIN | X15.8 |
| 13 | NA_1.1 side | X15.6 **NETZ_ON** |
| 4 | NA_2 | X15.7 (joined to X15.8 on the board) |
| 14 | LNL | X15.5 LASERWARNLAMPE |
| 1 / 2 / 9 / 10 | CAN_H / CAN_L / CAN_GND1 / CAN_GND2 | X15.3 / X15.1 / X15.4 / X15.2 |
| 12 / 11 | +24V_LG / 0VDC | X15.11 / X15.14 (+24V_NV/1, GND_NV) |
| 6 / 5 | SPULE_V1 / SPULE_V2 | X15.12 / X15.13 |

(An earlier version of this table had 13 and 4 swapped. For a 13–4 link it makes no difference.)
CR1 coil (Siemens 3RT1016, 24 V AC): A1 → X15.6 measures 0 Ω, A1 → X15.9 12 Ω.

**Start jumpers (D-sub pins):** link 13–4 (E-stop loop), touch 7–8 briefly (start).
Directly on SUN4 X15: link 6–7, touch 9–8.

The drawing shows the circuit it expects on X15 as one series loop:

**24 V AC (X15.9) → ON contact → X15.8/X15.7 (NA1/NETZ_EIN) → E-stop contact → X15.6
NETZ_ON → coil on SUN4 X3.5 → 0 V AC**

- On the SB side, the ON contact is K5 (pin 8 → pin 7), and the E-stop chain runs from
  NA_1.1 (pin 13) through SB X11, the panel E-stop and X19 back to NA_2 (pin 4).
- A small LED path (V25, R21, V24) feeds the NA1 node from 24 V AC, so an open pin 7 or an
  open 13–4 reads about 20 V on a meter. It cannot pull in a coil.
- After start, the CLV's **\*SH_NA_SCHUETZ** output (SUN4 X14.10; "\*SH_NA_SCH" in the CLV
  output test) holds the contactor via a relay on the SUN4 that feeds 24 V AC back into the
  NA1 node. The hold therefore **also runs through the E-stop chain**: opening it drops the
  mains whether starting or running. Confirmed: stepping the CLV output test (menu 6.1) to
  \*SH_NA_SCH dropped CR1.
- The CLV watches NETZ_ON. With mains up but the E-stop chain open it reports **E101 A405
  "EMERGENCY STOP"** ("cancel E-stop, switch panel off and on").

**Open point.** SUN4 X3 carries two coils: "K1" on X3.5 NETZ_ON ("switches 24 V DC + LSV")
and "Schütz im Ladeteil" on X3.7 24VAC_LSV, which is fed through relay K4 (FK_OPTIK_OK,
X12) and the cover-switch / fibre-interlock chain. Which one the cabinet contactor CR1
(Siemens 3RT1016, 24 V AC coil) is wired to is still to be checked. In the bench test,
linking 13–4 and pulsing 7–8 did not pull in CR1; pushing CR1 in by hand started the fans
and pump, the CLV booted and held it, and then reported A405.

## 3. Rest of the E-stop chain and X19

- **X19 is "zweiter Arbeitsplatz"** (second workstation, twin mode). The chain leaves the
  SB on X19.13 (NA_1.2) and only returns on X19.4 (NA_2) through the second workstation or
  a dummy plug. Without one, something must link X19.13 to X19.4; a 13–4 link on the X18
  side is electrically equivalent.
- **SB X11 → X35 "Sicherheitsschnittstelle"** (safety interface) is drawn with links 1–8,
  2–9 and 3–5. The 3–5 link joins NA_1.1 and NA_1.2: that is where external E-stops or a
  safety PLC go.

## 4. Charging stage (SUN4 sheet 2) – needed after mains-on

The charging path needs, besides NETZ_ON:

- **FK_OPTIK_OK** (SUN4 X12.1, the optics function check from +24V_NV via external
  contacts) to energise K4,
- the **cover switch** ("Haubenschalter", SUN4 X5),
- the **fibre-cable interlock loops LLK 1–6** (X20–X25), each a resistor/LED loop through
  the fibre connector. Unplugged outputs without a blanking plug block charging
  (LLK_SS_DEF).

## 5. Other signals identified

- **LNL** (X18.14 = X15.5) feeds the **laser warning lamps** (SB X6 → operator unit X34
  "Laserwarnlampe"). It reads a constant ~25 V AC in standby. It is not "supply on" feedback.
- **+24V_LG / 0VDC** (X18.12/11) come *from* the supply; the SB uses them for the shutter
  coils and to sense a fault output (\*FAULT_AUSG).
- **Air-flow sensor** ("Luftsensor", operator unit X36 → SB X12.1/X12.3 → CB1 X7.4
  U_NTC_ABS). This is the fume-extraction check behind CB1 faults EF50/EF51, tested just
  before the parameter-set download.
- **Door contact** ("Türkontakt", X33 → SB X1) is one of the CB1's start interlocks.

## 6. What a safety PLC has to do without the SB

| Job | How |
| --- | --- |
| Mains off / E-stop | Safety-relay **dry contacts in series between pins 13 and 4**. The loop runs at the supply's ~20–24 V AC, low current. |
| Mains on | Relay contact switching the supply's own 24 V AC **from pin 8 to pin 7**, pulsed for about 1 s. Not a transistor output; keep the AC isolated from the PLC's 24 V DC. |
| Supply-on feedback | An auxiliary contact on CR1, or the CLV status over CAN. Not LNL. |
| CB1 power | 24 V DC from the PLC side. CB1 Off then gives EFFF, cleared by power-cycling. |

## 7. Bench results so far (26 Dec 2026)

- CB1 ↔ supply CAN works without the SB. The CLV sends keep-alive frames (ID 7D0h: type
  FAh from node 0) as soon as it has power. CAN IDs are **type × 8 + node** (CB1 = node 1).
- CLV fault **E001 1361h** after the forced start: **coolant flow**. The CLV input test
  showed \*DF_OK HIGH (no flow) while \*NIV_OK was LOW (level OK). Raised at 7306h in
  CLVK2021 bank 1 when the flow input (FE52h.0) stays off past its debounce time (FC44h).
  Manual fix: vent the pump; also check pump rotation, filters and the flow switch.
- CLV input test page 1 (CLVK2020): \*DF_OK HIGH, \*NIV_OK LOW, \*LLK_OK LOW, \*LLK_SS_DEF
  HIGH, \*NSZU_AKTIV HIGH, \*NSAUF_AKTIV HIGH (neither shutter feedback active),
  \*NS_DURCHG_ZVW LOW, \*NS_UMLENK_ZVW HIGH, \*NSAUF_V2_AKTIV HIGH, \*UEBERW_EMDC HIGH.
- CB1 menu 1.2 switches on this unit: PedalStart = 1, parallelIF = 1, NoFocus = 0,
  NoAntiDazzle = 0, Shutter = 1, EE_Resetted = 0. With parallelIF on and no SB, the CB1
  reads the set number from a floating bus at each start: turn it off for PLC operation.

## 8. CLV EEPROM constants (menu 4.4, CLVK2020) – interpretation

These are **lamp-side electrical** values, not laser output. HL124P spec: 120 W average,
5 kW peak. PL_100 79.9 kW → 5 kW is about 6 %, and with threshold P_SCHW = 5.5 kW the
slope efficiency comes out at about 6.7 %. L_100 5000 W → 120 W is about 2.4 %.
Meanings are inferred from names and units.

| Key | Name | Value | Probable meaning |
| --- | --- | --- | --- |
| 1 / 2 | PL_MAX / PL_100 | 91.9 / 79.9 kW | Peak lamp power: limit / at 100 % |
| 3 | P_SCHW | 5.5 kW | Lasing threshold as lamp power |
| 4 | L_100 | 5000 W | Average lamp power at 100 % |
| 5 / 6 | PQL_MAX / PQL_100 | 2284 / 1986 W | Average-power limit and 100 % point (unclear) |
| 7 / 8 | WL_MAX / WL_100 | 975 / 847 J | Lamp pulse energy: limit / at 100 % |
| 9 | T_ANSTieg | 0.20 ms | Pulse rise time |
| A | LKOMP_ANF | 100 % | Lamp-ageing compensation start value |
| B | LF_AKTuell | 100 % | Current lamp factor; expected to rise as the lamp ages, up to LF_MAX |
| C | ANZ_STeller | 2 | Number of IGBT power stages |
| D / E / F | BS_Bewegung / BS_FAckel / BS_PERiode | 2 / 24 / 50 ms | Anti-dazzle shield: move time / hold for plasma flash / min period |
| G | Schaltfreq. | 35 kHz | IGBT chopper switching frequency |
| H / I | U_ZWK_RV, limit | 530 V, 17 % | Reference DC-link voltage and tolerance |
| J / K | U_ZWK, limit | 560 V, 15 % | DC-link voltage and tolerance (×2 on the low side) |
| L | Storage cap set voltage | 650 V | Storage capacitor bank target |
| M | Electrolytic cap … | 30 | Text cut off; probably allowed difference between groups |
| N / O / P | Burn voltage max / monitor / min | 450 / 350 / 90 V | Lamp arc-voltage limits |
| Q | U_ZKA_MAX | 840 V | Circuit A capacitor maximum |
| R | U_BOOST_MIN | 500 V | Minimum boost (ignition/simmer) voltage |
| S | Pump power check limit | 20 | Pump-power monitoring tolerance |
| T | L_MIN | 300 W | Minimum average lamp power |
| U | L_PQL_100 | 2500 W | Unclear |
| V / W | PQL_HIGH / PQL_LOW | 100 / 80 % | PQL monitoring band |
| X | ZWK_PHASE | 120 V | Probably phase-loss detection on the DC link |

## 9. Fault codes confirmed from the service manual

| Code | Meaning |
| --- | --- |
| E101 EF11 | Command buffer full: software error or poor keyboard connection |
| E101 EF20 | Voltage dip: NMI became active |
| E101 EF40 | RAM deleted, parameter sets reset: RAM backup defective |
| E101 EF50 | Air-flow (extraction) reading below threshold 1 min after switch-on |
| E101 EF51 | Air-flow reading above 490: sensor NTC missing or faulty |
| E101 EFFF | Off key pressed but the supply did not switch off: SB stop relay didn't drop |
| E101 A405 | Emergency stop (reported with the supply up but the E-stop chain open) |
| E101 2000 | Parallel interface reports a short circuit or overload on its outputs (\*FAULT_AUSG). Not clearable with RESET. Without an SB this bit floats: set parallelIF = 0 in CB1 menu 1.2 |
| E001 1360h / 1361h / 1362h | Laser coolant flow (CLV), see section 10 |
| E001 1323h | Coolant undertemperature (CLV), see section 10 |
| E001 CA20h | Warning at every CLV boot: cooling state machine started, water not yet at temperature. CA22h = temperature OK |
| E001 A405h | Emergency stop: NETZ_ON missing, e.g. after the CLV output test released \*SH_NA_SCHUETZ |

The prefix appears to show the source: E101 from the CB1, E001 from the CLV.

## 10. Bench session 27–31 Dec 2026: what the CLV does after mains-on

**I/O ports (CLVK2020, from the firmware).** The CLV reads and drives PCF8574 I²C port
expanders. The menu names "D2.4" etc. are the chip's pin numbers (pin 4 = P0 … pin 7 = P3,
pin 9 = P4 … pin 12 = P7).

| Port | I²C addr | RAM copy | Bits |
| --- | --- | --- | --- |
| D2 inputs ("Port 0") | 40h | FE52h | 0 \*DF_OK (flow), 1 \*NIV_OK (level), 2 \*LLK_OK, 3 \*LLK_SS_DEF, 4 \*NSZU_AKTIV, 5 \*NSAUF_AKTIV, 6 \*NS_DURCHG_ZVW, 7 \*NS_UMLENK_ZVW |
| D1 outputs ("Port 1") | 42h | FE53h | 0 MVSK, 1 MVSQ, 2 **\*PUMPE_EIN** (X2.2), 3 warning lamp, 4 Drehmagnet, 5 DM_V1, 6 DM_V2, 7 **\*SH_NA_SCHUETZ** (CR1 hold). Active-low; boot value 7Fh = only the CR1 hold on |

**The CLV switches the pump itself.** \*PUMPE_EIN turns on in the cooling routine (bank 1,
≈8C07h–8D87h) right after boot, in the same step that raises warning CA20h and loads the
flow grace timer. On any fault, the shutdown routine turns every D1 output off except the
warning lamp and the CR1 hold, so **CR1 stays in while the pump stops.**

**Flow check (bank 1, 7240h–72D7h).** While \*DF_OK reads OK, a debounce counter (FD35h) is
reloaded from FC44h; while it reads "no flow" it counts down. On timeout:
- during the start-up grace period (FD39h, loaded from FC45h): 1360h if FE53h.2 is set,
  otherwise a "flow never came" flag (FE71h.6) is set;
- after the grace period: **1362h** if that flag is set (flow never came up),
  **1361h** if flow was there and then dropped out.

**Cooling state machine (bank 1, C163h and 8C07h–8D87h).** It averages the coolant temperature
reading and compares it with a window from the CLV settings (FCB5h/FCB7h/FCBDh/FCC1h).
CA20h = running, below working temperature (sent at every boot); CA22h = temperature OK;
below the lower limit for FC47h cycles = **1323h undertemperature**; too warm = 1326h.
The lower limit is normally there to keep the rod and optics above the dew point. Warm the
water rather than lowering it.

**The reboot loop seen on 27 Dec.** Flow fault, then the CB1 retries "laser on" (0Ah → 42h)
about every 3.5 s and shows SYSTEM FAULT each time (the pulsing reset light). After 3–4
retries the CB1 sends **56h to all nodes**, and the CLV restarts 4.9 s later. A CLV restart
releases the CR1 hold. Venting the pump cleared it.

**Other observations**
- Leaving the CLV service console restarts the CLV (CR1 drops). Stepping the 6.1 output
  test onto \*SH_NA_SCHUETZ drops CR1 → A405h.
- CB1 X7 pins 14 (P_START) and 13 (PULS_SCH) idle at about 0 V: active-high inputs.
- With parallelIF = 0 in CB1 menu 1.2, the CB1 runs without an SB and E101 2000 goes away.
- Don't set the CLV runtime flag "KUEHLUNG: ignore cooling and LLK faults": it would let
  the supply fire lamps with no flow.

Hardware: `hardware/cb1-clv-adapter/` is a board that replaces the SB for bench/PLC use.
