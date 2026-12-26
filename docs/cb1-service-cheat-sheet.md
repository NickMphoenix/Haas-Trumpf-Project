# Haas/Trumpf HL124P – CB1 service cheat sheet

Dec 17, 2026 · @Nicholas

## How to use this sheet

This sheet covers the common faults on the CB1 operator terminal of the Haas/Trumpf HL124P, with the fix for each. It is based on reading the CB1 and power supply firmware and on our own machines; it is not official Trumpf documentation.

- Fault codes are shown in **hex** (letters A–F are digits).
- A code **below C800** is a **fault**: the laser will not run until it is cleared.
- A code **C800 or higher** is a **warning**: the laser can still run.
- Most problems are easier to diagnose with a laptop on the CB1’s service socket (see the console section). It shows the boot self-tests in plain text.

## Symptom, cause and fix

Check the console boot messages first: they tell a dead EPROM apart from a CAN or power supply problem in seconds.

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| CB1 restarts over and over at “Verbindungsaufbau” (connecting). Console shows **ROM Checksum failed!** and **SYSTEMFEHLER E101h C010h** | CB1 firmware EPROM has lost a bit. Common on 25-year-old chips | Burn the known-good image onto a new chip (see reflashing section). The old chip cannot be trusted again |
| Stuck at “Verbindungsaufbau”, but the console shows **ROM checksum OK** | CB1 cannot reach the power supply over CAN | Check the CAN cable on X7, its plugs and pins, and that the power supply is on and booting |
| Screen shows **Speicherfehler** (memory fault), “Reprogram parameter sets! Delete with ENTER?” Fault **EF40** at power-up, **EF41** when saving | Battery RAM (M48Z12) has lost its contents, usually a flat internal battery | Replace the M48Z12, press ENTER to clear, then re-enter the parameter sets. Keep a written copy of every set |
| Average power reading **blinks** and the laser **won’t fire** | The set asks for more average power than the laser allows (power × pulse length × frequency) | Not a fault. Lower the power, the pulse length or the frequency until the reading stops blinking |
| Fault **1801** | Laser light cable: fiber not seated or dirty | Clean and reseat the fiber connector; inspect the fiber |
| Console says **No HAAS-Bus connected** | CB1 powered on the bench with no laser attached | Normal on the bench. On a machine, check the CAN cable |

## Serial service console

The round 3-pin socket on the CB1 (X4) is a serial service port. Any USB-to-RS-232 adapter and a terminal program such as PuTTY will read it; no Trumpf software is needed.

| X4 pin | Signal | Note |
| --- | --- | --- |
| 1 | GND | Ground |
| 2 | RXD | Data into the CB1 |
| 3 | TXD | Data out of the CB1; idles at about −7 V |

**Settings:** 2400 baud, 8 data bits, no parity, 1 stop bit (8N1), no flow control. The adapter must be true RS-232, not a 3.3 V or 5 V TTL cable.

**Getting into the menus:**

1. Connect and open the terminal before powering up, so you see the boot self-tests.
2. During boot, press **Ctrl-V** (VT100 terminal), or **Ctrl-T** / **Ctrl-P**.
3. Press **Enter**. The **HAAS>** menu appears.

Nothing on screen? Swap pins 2 and 3 on the adapter side. The prints label this socket “interface to FGD board (only for LCU devices)”; on these lasers it is the service console.

## Replacement parts

All memory chips are socketed and can be read and written with a TL866 programmer. Read and save every chip before you change anything.

| Part on the board | What it holds | Replacement | Note |
| --- | --- | --- | --- |
| CB1 firmware EPROM, 27C512 (64 KB) | CB1 program | **Winbond W27C512** (erases electrically) or new 27C512 | Known-good image cb22934: TL866 checksum **0AE5** |
| Battery RAM, M48Z12 (2 KB) | Parameter sets | **M48Z12-150PC1** or **DS1220AD** | **Not** the M48Z02: different part |
| Settings EEPROM, NM24C05U (marked “2405U”, 512 bytes) | Switches and machine constants | Back it up; read on the TL866 as a 24C04 | Losing it loses the machine setup |
| Power supply controller EPROM, 27C1001 (128 KB) | Power supply program, “CLVK 2020” | New 27C1001 | Known-good image: TL866 checksum **CCB5** |

## Reflashing the CB1 EPROM

This cures the boot loop caused by a ROM checksum failure. It takes about 15 minutes with a TL866.

1. Power off and pull the EPROM. Note which way the notch faces.
2. Read the old chip and save the file, even though it is bad.
3. Put a W27C512 in the TL866 and run **Erase**, then **Blank check**. Every byte must read FF.
4. Load the known-good cb22934 image and **Program**, then **Verify**.
5. Confirm the TL866 checksum reads **0AE5**.
6. Fit the chip with the notch the same way as before; make sure no pins fold under.
7. Power up with the console connected. The boot must show **ROM checksum OK** and no SYSTEMFEHLER C010h.

Using an old UV EPROM instead: it must have a window, needs 15–20 minutes under a 254 nm eraser, and its window must be covered with an opaque label afterwards. A chip that has already lost a bit is best thrown away.

## Do not touch without a backup

These menu items and actions erase or change settings that are hard to get back. Save the EEPROM and battery RAM to files first.

- **Console menu 1.9, EEPROM init:** resets the switches and machine constants to defaults.
- **Console menu 4.3, RAM clear:** wipes all parameter sets.
- **Output test menus:** switch real outputs on the machine. Only use them with the laser made safe.
- **TL866 SRAM test, erase or blank check on the M48Z12:** destroys its contents. Use **Read** only.
- **Original chips:** keep the old EPROMs and their dump files, even bad ones. They can be used to rebuild or compare.
- **Interlocks:** never bypass them while testing. Safety stays hard-wired.
