"""
German -> English translation for the Haas/Trumpf CB1 and CLV service consoles.

Used by serial_logger.py for the live display and the _en.txt log. The raw .log and
.bin files are never changed.

How it works:
  1. whole phrases (menu lines, prompts) are replaced first, longest first;
  2. remaining German words are replaced one by one;
  3. signal / variable names (anything with an underscore or a leading *, e.g. *ZWK_EIN,
     U_ZWK, P_SCHW) are left exactly as they are, so they still match schematics and docs.

The firmware writes umlauts as ae/oe/ue/ss (Menue, Zurueck, loeschen), so the tables use
those spellings. Add your own entries to PHRASES or WORDS at the bottom of each table.
"""
import re

# ---------------------------------------------------------------- phrases (exact text)
PHRASES = {
    # 1.2 other switches (switch descriptions)
    "all Hauptmen.punkte durch den Fuss-Sch. selektierbar": "all main menu items selectable with the foot switch",
    "alle Hauptmen.punkte durch den Fuss-Sch. selektierbar": "all main menu items selectable with the foot switch",
    "Hauptmen.punkte durch den Fuss-Sch. selektierbar": "main menu items selectable with the foot switch",
    "Betrieb ohne VG": "operation without VG",
    "Pulspakete erlaubt": "pulse packets allowed",
    "Pulspakete allowed": "pulse packets allowed",
    "Parallelschnittstelle aktiviert": "parallel interface activated",
    "Parallelschnittstelle activated": "parallel interface activated",
    "Hauptverschluss im System": "main shutter in system",
    "EEProm wurde initialisiert!": "EEPROM was initialised!",
    "EEProm was initialised!": "EEPROM was initialised!",
    # navigation and prompts
    "Zurueck zum Menue": "Back to menu",
    "zurueck zum Hauptprogramm": "back to main program",
    "<ENTER> zur naechsten Seite": "<ENTER> next page",
    "<ENTER>  naechste Konstante": "<ENTER>  next constant",
    "<ENTER> zum Menue": "<ENTER> to menu",
    "<0..F>   Konstante eingeben (mit <ENTER> abschliessen)": "<0..F>   enter constant (finish with <ENTER>)",
    "Konstante eingeben (mit <ENTER> abschliessen)": "enter constant (finish with <ENTER>)",
    "<SPACE> umschalten (0: aus, 1: ein)": "<SPACE> toggle (0: off, 1: on)",
    "<SPACE> Kanalauswahl des Multiplexers": "<SPACE> select multiplexer channel",
    "<1..3> Zustand veraendern": "<1..3> change state",
    "<+> Schalter schliessen": "<+> close switch",
    "< -> Schalter oeffnen": "< -> open switch",
    "<+/-> veraendern": "<+/-> change",
    "Eingabe:": "Input:",
    "Auswahl": "Select",
    "Hauptmenue": "Main menu",
    "Progamm starten": "Start program",
    "Programm starten": "Start program",
    "Prg ist aktiv": "Prog active",
    # menu titles
    "SOFTWARE SCHALTER": "SOFTWARE SWITCHES",
    "Software-Schalter": "Software switches",
    "Standard Schalter": "Standard switches",
    "sonstige Schalter": "other switches",
    "weitere Schalter": "more switches",
    "EEProm - Konstanten Defokussierung": "EEPROM constants - defocusing",
    "EEProm - Konstanten": "EEPROM constants",
    "EEPROM Konstanten einstellen": "Set EEPROM constants",
    "CLV-EEPROM Konstanten einstellen": "Set CLV EEPROM constants",
    "CLV-EEPROM Zeiten einstellen": "Set CLV EEPROM times",
    "CLV-Kuehlungs Grenzwerte einstellen": "Set CLV cooling limits",
    "Kuehlungs Grenzwerte einstellen": "Set cooling limits",
    "Konstanten fuer Geraet 54P einstellen": "Set constants for unit 54P",
    "Konstanten fuer CLVK einstellen": "Set constants for CLVK",
    "CLVK einstellen": "Set CLVK",
    "Konstanten Defokussierung": "Defocusing constants",
    "EEProm initialisieren": "Initialise EEPROM",
    "Parametersatz-RAM initialisieren": "Initialise parameter-set RAM",
    "EEProm Schalter und Konstanten ruecksetzen": "Reset EEPROM switches and constants",
    "Standard Testprogramme": "Standard test programs",
    "sonstige Testprogramme": "Other test programs",
    "SPEZIELLE TESTPROGRAMME": "SPECIAL TEST PROGRAMS",
    "CLV  TESTPROGRAMME": "CLV  TEST PROGRAMS",
    "CLV-Testprogramme": "CLV test programs",
    "CAN-Testprogramme": "CAN test programs",
    "IKN-Testprogramme": "IKN test programs",
    "IKN - TESTPROGRAMME": "IKN - TEST PROGRAMS",
    "RAM-Testprogramme": "RAM test programs",
    "AD Wandler Testprogramme": "A/D converter test programs",
    "A/D-Wandler-Testprogramme": "A/D converter test programs",
    "Test der D/A Wandler": "D/A converter test",
    "Test von Ausgangssignalen": "Output signal test",
    "Test von Eingangssignalen": "Input signal test",
    "Test von EEProm Signalen": "EEPROM signal test",
    "Test von EEProm-Zuleitung und seriellem Bus": "Test EEPROM lines and serial bus",
    "Test des 16-Kanal Multiplexers": "Test 16-channel multiplexer",
    "Test des  8-Kanal Multiplexers": "Test 8-channel multiplexer",
    "Test des 8-Kanal Multiplexers": "Test 8-channel multiplexer",
    "Test des Multiplexers der IKN": "Test IKN multiplexer",
    "Auswahl der Testfrequenz": "Select test frequency",
    "Test - Frequenz": "Test frequency",
    "Read-Zugriff von 0000H bis FFFFH": "Read access 0000H to FFFFH",
    "Telegramm zyklisch (1ms) versenden": "Send telegram cyclically (1 ms)",
    "Zeichen auf das Display schreiben": "Write characters to display",
    "Tastatur Einlesen": "Read keyboard",
    "Motorische Defokussierung": "Motorized defocusing",
    "Kanal 0-7 unkalibriert einlesen": "Read channels 0-7 uncalibrated",
    "Pulszaehler editieren": "Edit pulse counters",
    "RAM loeschen (00 in alle Adressen)": "Clear RAM (00 to all addresses)",
    "RAM loeschen": "Clear RAM",
    "RAM testen": "Test RAM",
    "ACHTUNG: Das RAM wird dabei geloescht !!!": "WARNING: this ERASES the RAM !!!",
    "Inbetriebnahme LSV": "LSV commissioning",
    "SB1 Ausgangstest": "SB1 output test",
    "SB1 Eingangstest": "SB1 input test",
    "Blendschutz mit 5 Hz aktivieren": "Activate anti-dazzle at 5 Hz",
    "Blendschutz voll bestromen": "Drive anti-dazzle at full current",
    "Die IKN ist nicht angeschlossen !!!": "The IKN is not connected !!!",
    "LOW-aktives Signal": "active-LOW signal",
    "Zuenden ein/aus je 6 Sekunden": "Ignition on/off, 6 s each",
    "Langzeitentladung Speicher": "Long-term discharge of storage capacitor",
    "Leistungs-Puls geformt": "power pulse shaped",
    # status and faults
    "ROM Checksum failed!": "ROM checksum failed!",
    "Speicherfehler": "Memory fault",
    "Parametersaetze neu programmieren!": "Reprogram parameter sets!",
    "Loeschen mit ENTER?": "Delete with ENTER?",
    "Verbindungsaufbau": "Connecting",
    "Pumpleistungskontrolle": "Pump power check",
    "Analoge Temperaturueberwachung": "Analog temperature monitoring",
    "Slaveueberwachung": "Slave monitoring",
    "Fehler von Kuehlung und LLK": "Cooling and laser-cable faults",
    "Fehler-Pieps": "Error beep",
    "Tasten-Pieps": "Key beep",
    "nicht da": "not fitted",
    "Kein Netzschuetz bei Geraet 54P": "No mains contactor on unit 54P",
    "DUMMY-Telegr. als NOT-AUS Check": "Dummy telegram as E-stop check",
    # constants pages
    "Maximaler Lampenfaktor": "Maximum lamp factor",
    "Laser Arbeits Temp. max.": "Laser working temp max",
    "Laser Arbeits Temp. min.": "Laser working temp min",
    "Schrank Arbeits Temp. max.": "Cabinet working temp max",
    "Minimale Laser Temperatur": "Minimum laser temperature",
    "Einschalttemp. MV Laser": "Switch-on temp, laser solenoid valve",
    "Einschalttemp. MV Schrank": "Switch-on temp, cabinet solenoid valve",
    "Ausschalttemp. MV Schrank": "Switch-off temp, cabinet solenoid valve",
    "Zwischenkreis aufladen": "Charge DC link",
    "Ladewiderstaende ueberbr.": "Bypass charging resistors",
    "Speicher voll aufladen": "Fully charge storage capacitor",
    "Speicher Sollspannung": "Storage capacitor set voltage",
    "Elko Spannungsdifferenz": "Electrolytic cap voltage difference",
    "Zeit bis zur Brennsp.kontr.": "Time to burn-voltage check",
    "Brennsp. Ueberwachungsgr.": "Burn-voltage monitoring limit",
    "Minimale Brennspannung": "Minimum burn voltage",
    "No Brennsp. Kontr. Pulsende": "No burn-voltage check at pulse end",
    "Brennsp. Kontr. am Pulsende": "Burn-voltage check at pulse end",
    "Entladekontr. des Speichers": "Storage capacitor discharge check",
    "Maximale Pulsdauer": "Maximum pulse duration",
    "Grenze Pumpleist. Kontr.": "Pump power check limit",
    "Prellzeit Weiche": "Debounce time, beam switch",
    "Bewegung  Weiche": "Travel time, beam switch",
    "Prellzeit Verschl.": "Debounce time, shutter",
    "Sollzeit:": "Set time:",
    "Dauer der": "duration of", "Dauer des": "duration of", "bis zum": "until",
    "naechster Schalter": "next switch", "SYSTEMFEHLER": "SYSTEM FAULT",
    "Display Beleuchtung": "display backlight",
    "Zwischenkreissp.": "DC link voltage",
}

# ---------------------------------------------------------------- single words
WORDS = {
    "aus": "off", "ein": "on", "ja": "yes", "nein": "no", "und": "and", "oder": "or",
    "mit": "with", "von": "from", "bis": "to", "fuer": "for", "der": "the", "die": "the",
    "das": "the", "des": "of the", "zum": "to", "zur": "to the", "auf": "to", "bei": "at",
    "nach": "after", "nicht": "not", "ist": "is", "wird": "is", "wurde": "was",
    "werden": "be", "alle": "all", "keine": "no", "sonst": "else", "je": "each",
    "Menue": "menu", "Schalter": "switches", "Konstanten": "constants", "Konstante": "constant",
    "Testprogramme": "test programs", "TESTPROGRAMME": "TEST PROGRAMS", "Fehler": "fault",
    "Warnung": "warning", "Zeit": "time", "Zeiten": "times", "Frequenz": "frequency",
    "Kanal": "channel", "Eingang": "input", "Eingaenge": "inputs", "Ausgang": "output",
    "Ausgangssignal": "output signal", "Eingangssignal": "input signal",
    "Temperatur": "temperature", "Temp": "temp", "Grad": "deg C", "Spannung": "voltage",
    "Strom": "current", "Leistung": "power", "Energie": "energy", "Puls": "pulse",
    "Pulse": "pulses", "Pulsdauer": "pulse duration", "Pulszeit": "pulse time",
    "Pulsleistung": "pulse power", "Pulszaehler": "pulse counter",
    "Geraetepulszaehler": "unit pulse counter", "Lampenpulszaehler": "lamp pulse counter",
    "Pulsvorwahlzaehler": "pulse preset counter", "Pulsende": "pulse end",
    "Pulsverlaengerung": "pulse extension", "Pulsverzoegerung": "pulse delay",
    "Lampe": "lamp", "Blitzlampe": "flash lamp", "Lampenfaktor": "lamp factor",
    "Blendschutz": "anti-dazzle", "Verschluss": "shutter", "Weiche": "beam switch",
    "Linse": "lens", "Brennweite": "focal length", "Fokusdurchmesser": "focus diameter",
    "Defokussierung": "defocusing", "Kabel": "cable", "Schrank": "cabinet",
    "Kuehlung": "cooling", "Wasser": "water", "Niveau": "level", "Absaugung": "extraction",
    "Pedal": "pedal", "Fussschalter": "foot switch", "Tastatur": "keyboard",
    "Sprache": "language", "Adresse": "address", "Speicher": "storage capacitor",
    "Zwischenkreis": "DC link", "Ladeteil": "charging unit", "Ladeschuetz": "charging contactor",
    "Netzschuetz": "mains contactor", "Steller": "regulator", "Wandler": "converter",
    "Verstaerker": "amplifier", "Geraet": "unit", "Geraetetyp": "unit type",
    "Sonstiges": "other", "sonstige": "other", "weitere": "more", "Standard": "standard",
    "Parametersatz": "parameter set", "Parametersaetze": "parameter sets",
    "Parameter": "parameter", "einstellen": "set", "eingeben": "enter",
    "veraendern": "change", "loeschen": "clear", "geloescht": "cleared",
    "initialisieren": "initialise", "initialisiert": "initialised", "testen": "test",
    "aktivieren": "activate", "aktiviert": "activated", "aktiv": "active",
    "blockiert": "blocked", "erlaubt": "allowed", "verwenden": "use",
    "angeschlossen": "connected", "Ausgeben": "Report", "Ignorieren": "Ignore",
    "Eingabe": "Input", "Auswahl": "select", "Anzahl": "count", "Dauer": "duration",
    "Grenze": "limit", "Grenzwerte": "limits", "Referenz": "reference",
    "langsam": "slow", "mittel": "medium", "schnell": "fast", "voll": "full",
    "Diagnose": "diagnosis", "Inbetriebnahme": "commissioning", "Handbuch": "manual",
    "Zustand": "state", "Seite": "page", "Weiter": "Next", "Zurueck": "Back",
    "zurueck": "back", "Hauptmenue": "main menu", "Checksumme": "checksum",
    "Telegramm": "telegram", "zyklisch": "cyclically", "versenden": "send",
    "Zugriff": "access", "Leitungen": "lines", "Signal": "signal", "Signalen": "signals",
    "Knotens": "node", "Baudrate": "baud rate", "Uhr": "clock", "Datum": "date",
    "Stunden": "hours", "Sekunden": "seconds", "minimal": "minimum", "maximal": "maximum",
    "Minimale": "Minimum", "Maximale": "Maximum", "Maximaler": "Maximum",
    "Upper": "Upper", "Lower": "Lower", "Word": "word", "Bereit": "ready", "BEREIT": "READY",
    "Stoerung": "fault", "STOERUNG": "FAULT", "Achtung": "warning", "ACHTUNG": "WARNING",
    "Kontr": "check", "Kontrolle": "check", "Ueberwachung": "monitoring",
    "kontrollieren": "check", "tauschen": "replace", "groesser": "greater",
    "kleiner": "smaller", "Wert": "value", "Werte": "values", "Laser": "laser",
    "Optikkomponente": "optical component", "Verschl": "shutter", "Zusatzbit": "extra bit",
    "Einschalttemp": "switch-on temp", "Ausschalttemp": "switch-off temp",
    "Temperaturmessung": "temperature measurement", "Parametergrenzen": "parameter limits",
    "austauschen": "replace", "auswechseln": "replace", "Betriebsspannung": "operating voltage",
    "Brennspannung": "burn voltage", "Brennsp": "burn volt.", "Entladen": "discharge",
    "zuenden": "ignite", "Zuenden": "Ignition", "Simmer": "simmer", "Lampenstrom": "lamp current",
    "Betriebsstunden": "operating hours", "Einlesen": "read", "einlesen": "read",
    "Motorische": "motorized", "Bewegung": "travel", "Schweissfackel": "flash",
    "volles": "full", "Bestromen": "energising", "bestromen": "energise",
    "Kontrast": "contrast", "Minuten": "minutes", "Abschalten": "switch-off",
    "Beleuchtung": "backlight", "LG": "laser unit", "Pulsfrequenz": "pulse frequency",
    "Entprellzeit": "debounce time", "SPS": "PLC", "Verfahrzeit": "travel time",
    "Editieren": "edit", "editieren": "edit", "naechster": "next",
    "Bytefehler": "byte errors", "Checksummenfehler": "checksum errors",
    "Fehlercode": "fault code", "zusammengesetzt": "combined", "Kanalauswahl": "channel select", "naechste": "next", "Zaehler": "counter", "Pulszeit": "pulse time",
}

_SKIP = re.compile(r"_|^\*[A-Z0-9]+$")   # signal names: *ZWK_EIN, U_ZWK, *NETZ ...
_WORD = re.compile(r"\*?[A-Za-z\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df][A-Za-z0-9\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df_]*")
_PHRASES = sorted(PHRASES.items(), key=lambda kv: -len(kv[0]))
_WORDS_LC = {k.lower(): v for k, v in WORDS.items()}


def _match_case(src, dst):
    if src.isupper() and len(src) > 1:
        return dst.upper()
    if src[:1].isupper():
        return dst[:1].upper() + dst[1:]
    return dst


def _word(m):
    w = m.group(0)
    if _SKIP.search(w):
        return w
    if w.startswith("*"):            # emphasis like *nicht*
        return "*" + _word(re.match(r".*", w[1:]))
    t = WORDS.get(w) or _WORDS_LC.get(w.lower())
    return _match_case(w, t) if t else w


def translate(text):
    """Translate one chunk of console text (no control characters inside)."""
    done = []                                   # phrase results are not translated again
    for de, en in _PHRASES:
        if de in text:
            text = text.replace(de, "\ue000%d\ue001" % len(done))
            done.append(en)
    text = _WORD.sub(_word, text)
    return re.sub("\ue000(\\d+)\ue001", lambda m: done[int(m.group(1))], text)


if __name__ == "__main__":
    for s in ["(0) Zurueck zum Menue", "(1) *ZWK_EIN       (Ladeschuetz)                  aus",
              "- - - -   1.3  EEProm - Konstanten  - - - -", "ROM Checksum failed!",
              "(3) STarbmax: Schrank Arbeits Temp. max. xxx.x Grad",
              "Eingabe:      <0..9> Auswahl       <+/-> veraendern"]:
        print(f"{s!r}\n  -> {translate(s)!r}")
