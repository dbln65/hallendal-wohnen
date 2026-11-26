"""Teilstudie B: ROI/TCO-Modell mit Einführungs- und Folgekosten (überarbeitete Fassung nach der Leseprobe).

Modellrechnung, keine Messung. Gemessen sind nur die variablen Kosten je Ticket, die Latenzdifferenz (Strang 1)
und die Verteilung der Korrektheitsurteile je Bedingung (Strang 2). Alle übrigen Eingangsgrößen sind
Sekundärdaten oder Annahmen. Sämtliche Ergebnisse sind Modellergebnisse und keine empirischen Messwerte.

Zwei Vergleiche:
- Vergleich A: RAG-gestütztes Agent-Assist gegenüber einem Kundenservice ohne KI-Unterstützung
  (alle Kosten, Betrachtungszeitraum 36 Monate einschließlich einmaliger Kosten).
- Vergleich B: RAG gegenüber LLM-only (nur die Unterschiede: RAG-spezifische Mehrkosten gegenüber dem
  Mehrnutzen aus der gemessenen Qualitätsdifferenz).

Der Nutzen je Entwurf folgt dem Rahmen von Howell et al. (2023): Ein Entwurf wird übernommen, bearbeitet oder
verworfen. Die Anteile stammen aus dem Korrektheitsurteil in Strang 2 (korrekt, teilweise korrekt, falsch).
Falsche Entwürfe ohne Rückfrage (Strang 4, C3 = nein) enthalten eine falsche Sachauskunft; nur für sie fällt bei
unbemerktem Versand neben dem Folgekontakt eine Kulanz an.

Aufruf im Repo-Hauptverzeichnis, nach auswertung/strang1.py, strang2.py und strang4.py:
    python auswertung/teilstudie_b.py

Ausgabe in auswertung/ergebnisse/teilstudie_b/:
- roi_modell.xlsx     Tabellenkalkulation mit Formeln: Hinweise, Parameter, Szenarien, Sensitivität
- bericht.md          Ergebnistabellen (deutsches Zahlenformat)
- szenarien.csv       Kennzahlen je Szenario
- sensitivitaet.csv   One-at-a-time-Variation ±20 % je Szenario
- break_even.png      Nutzen und Kosten über 36 Monate nach Ticketvolumen je Szenario
- tornado.png         Sensitivität des ROI je Szenario
- tornado_mittel.png  dasselbe nur für das praxisnahe Szenario
- meta.json           Herkunft: Eingabedateien mit Hash, Parameter, Git-Stand, Bibliotheksversionen
"""

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

AUSWERTUNG = Path(__file__).resolve().parent
ROOT = AUSWERTUNG.parent
sys.path.insert(0, str(ROOT / "rag"))
from common import git_info, now_iso  # noqa: E402

SZ = ("konservativ", "mittel", "optimistisch")
SZ_NAME = {"konservativ": "konservativ", "mittel": "praxisnah", "optimistisch": "optimistisch"}
FARBE_NUTZEN, FARBE_KOSTEN = "#2a78d6", "#eb6834"      # Kategorialpalette, Slots 1 und 2
FARBE_PLUS, FARBE_MINUS = "#2a78d6", "#eb6834"
TEXT, TEXT2, GRID = "#0b0b0b", "#52514e", "#e4e3df"

HOWELL = "Howell et al. (2023)"
# Kürzel, Bezeichnung, Einheit, Typ, Werte (konservativ, praxisnah, optimistisch) oder None (Messwert), Quelle, Format
PARAMETER = [
    # Nutzen
    ("V", "Ticketvolumen je Monat", "Tickets", "Annahme", (2000, 10000, 30000),
     "DEMI, Tabelle 14; für den Break-even variiert", "#,##0"),
    ("a", "Adoptionsrate", "Anteil der Tickets", "Annahme", (0.40, 0.60, 0.80),
     "DEMI, Tabelle 14; gestützt auf Adhärenzbefunde (Brynjolfsson et al., 2025)", "0%"),
    ("t", "Zeitersparnis je übernommenem Entwurf", "min", "Annahme", (0.5, 1.5, 3.0),
     "DEMI, Tabelle 14; abgeleitet aus Brynjolfsson et al. (2025) und Xu et al. (2024)", "0.0"),
    ("ge", "Zeitersparnis bei bearbeitetem Entwurf (Anteil an t)", "Anteil", "Sekundärdaten", (0.8, 0.8, 0.8),
     f"{HOWELL}, Abschnitt 4.4.3: 20 s statt 25 s Ersparnis bei bearbeiteter Antwort", "0%"),
    ("gv", "Mehraufwand bei verworfenem Entwurf (Anteil an t)", "Anteil", "Sekundärdaten", (0.2, 0.2, 0.2),
     f"{HOWELL}, Abschnitt 4.4.3: 5 s Mehraufwand gegenüber 25 s Ersparnis", "0%"),
    ("pk", "Anteil korrekter Entwürfe (RAG)", "Anteil", "Messwert", None,
     "Strang 2, referenzbasierte Korrektheit; gilt als übernommen", "0.0%"),
    ("pt", "Anteil teilweise korrekter Entwürfe (RAG)", "Anteil", "Messwert", None,
     "Strang 2; gilt als bearbeitet", "0.0%"),
    ("pf", "Anteil falscher Entwürfe (RAG)", "Anteil", "Messwert", None,
     "Strang 2; gilt als verworfen, sofern der Fehler bemerkt wird", "0.0%"),
    ("pfs", "Anteil falscher Entwürfe mit falscher Sachauskunft (RAG)", "Anteil", "Messwert", None,
     "Strang 2 und 4: falsch und ohne Rückfrage oder Enthaltung (C3 = nein)", "0.0%"),
    ("pkl", "Anteil korrekter Entwürfe (LLM-only)", "Anteil", "Messwert", None,
     "Strang 2; nur für Vergleich B", "0.0%"),
    ("ptl", "Anteil teilweise korrekter Entwürfe (LLM-only)", "Anteil", "Messwert", None,
     "Strang 2; nur für Vergleich B", "0.0%"),
    ("pfl", "Anteil falscher Entwürfe (LLM-only)", "Anteil", "Messwert", None,
     "Strang 2; nur für Vergleich B", "0.0%"),
    ("pfsl", "Anteil falscher Entwürfe mit falscher Sachauskunft (LLM-only)", "Anteil", "Messwert", None,
     "Strang 2 und 4: falsch und ohne Rückfrage oder Enthaltung (C3 = nein); nur für Vergleich B", "0.0%"),
    ("u", "Anteil unbemerkt übernommener falscher Entwürfe", "Anteil", "Annahme", (0.10, 0.05, 0.02),
     "Annahme; unbelegte Antworten wirken überzeugend (Abschnitt 5.4)", "0%"),
    ("r", "Reduktion der Eskalationsquote", "Prozentpunkte", "Annahme", (0.0, 0.02, 0.05),
     "DEMI, Tabelle 14; gestützt auf Mgbeahuruike et al. (2025)", "0.0%"),
    ("e", "Zusatzzeit je Eskalation", "min", "Annahme", (10, 15, 20),
     "DEMI, Tabelle 14; keine belastbare Referenz verfügbar", "0"),
    ("p", "Personalkostensatz Kundenservice", "€/h", "Sekundärdaten", (33.20, 33.20, 33.20),
     "Destatis, Pressemitteilung Nr. 148 vom 29.04.2026: Arbeitskosten je geleistete Stunde 2025, "
     "Abschnitt N „Sonstige wirtschaftliche Dienstleistungen“ (B-03)", "#,##0.00"),
    # Einmalige Kosten
    ("w", "IT-Stundensatz (Software- und Webentwicklung)", "€/h", "Sekundärdaten", (90, 90, 90),
     "freelancermap, Pressemitteilung vom 23.07.2026 (Freelancer-Kompass 2026): Median Software- und "
     "Webentwicklung, netto", "#,##0.00"),
    ("hpm", "Arbeitsstunden je Personenmonat", "h", "Annahme", (160, 160, 160),
     "20 Arbeitstage zu 8 Stunden; für Entwicklermonate und für die Plausibilitätsprüfung", "0"),
    ("ma", "Entwicklung und Systemintegration", "Entwicklermonate", "Annahme", (4.5, 3.0, 1.5),
     f"praxisnah nach {HOWELL}, Tabelle 10: 3 Entwicklermonate für den Aufbau; konservativ +50 %, "
     "optimistisch −50 %", "0.0"),
    ("nart", "Artikel der Knowledge Base", "Artikel", "Datenbasis", (40, 40, 40),
     "Knowledge Base der Untersuchung (Anhang C)", "0"),
    ("hart", "Aufwand je Artikel beim Aufbau der Knowledge Base", "h", "Annahme", (2.0, 1.0, 0.5),
     "Annahme", "0.0"),
    ("tfte", "Tickets je Servicekraft und Monat", "Tickets", "Annahme", (1000, 1000, 1000),
     "Annahme; bestimmt die Zahl der zu schulenden Servicekräfte und dient der Plausibilitätsprüfung", "#,##0"),
    ("hsch", "Schulung je Servicekraft", "h", "Annahme", (8, 4, 2), "Annahme", "0"),
    # Laufende Kosten
    ("mw", "Wartung und Weiterentwicklung", "Entwicklermonate je Jahr", "Annahme", (4.5, 3.0, 1.5),
     f"praxisnah nach {HOWELL}, Tabelle 10: 3 Entwicklermonate je Jahr; konservativ +50 %, optimistisch −50 %",
     "0.0"),
    ("hk", "Aufwand KB-Pflege", "h/Monat", "Annahme", (10, 5, 2),
     "DEMI, Tabelle 14; konservativ = höchster Aufwand (B-02)", "0"),
    ("hm", "Aufwand Qualitätssicherung (Stichprobenprüfung)", "h/Monat", "Annahme", (4, 2, 1),
     "DEMI, Tabelle 14 („Monitoring“); konservativ = höchster Aufwand (B-02)", "0"),
    ("s", "Serverpreis Hetzner CX33 (4 vCPU, 8 GB RAM, 80 GB)", "€/Monat", "Sekundärdaten", (8.49, 8.49, 8.49),
     "Hetzner Docs, „Hetzner Price Adjustment 15 June 2026“, Preis ab 15.06.2026, netto, abgerufen am 20.10.2026 (B-04)",
     "0.00"),
    ("ip", "Primäre IPv4-Adresse", "€/Monat", "Sekundärdaten", (0.50, 0.50, 0.50),
     "Hetzner Docs, „IPv4 pricing“, netto, abgerufen am 20.10.2026 (B-04)", "0.00"),
    ("bk", "Backup-Aufschlag", "Anteil am Serverpreis", "Sekundärdaten", (0.20, 0.20, 0.20),
     "Hetzner Docs, Cloud Billing FAQ, abgerufen am 20.10.2026 (B-04)", "0%"),
    ("c", "Variable Kosten je Ticket (RAG)", "€", "Messwert", None,
     "Strang 1, Lauf haupt-01: Mittelwert RAG (B-05)", "0.000000"),
    ("f", "Bearbeitungszeit eines Folgekontakts", "min", "Annahme", (20, 15, 10),
     "Annahme in Anlehnung an die Zusatzzeit je Eskalation; konservativ = höchster Wert", "0"),
    ("k", "Kulanz je unbemerkter falscher Sachauskunft", "€", "Annahme", (39.00, 4.95, 0.00),
     "Annahme: Höhe einer typischen Zusage nach dem Firmensteckbrief (Anhang B): Speditionspauschale DE (39 €) "
     "bzw. Standardversand DE (4,95 €); optimistisch keine Kulanz", "0.00"),
    ("hz", "Betrachtungszeitraum", "Monate", "Annahme", (36, 36, 36),
     f"Amortisation über drei Jahre wie bei {HOWELL}, Tabelle 10; ohne Abzinsung", "0"),
    # Nur Vergleich B
    ("srag", "RAG-spezifischer Anteil an Entwicklung und Wartung", "Anteil", "Annahme", (1 / 3, 1 / 3, 1 / 3),
     "Annahme: Indexierung, Vektorsuche und Reranking als zusätzliche Komponenten; nur für Vergleich B", "0%"),
    ("cl", "Variable Kosten je Ticket (LLM-only)", "€", "Messwert", None,
     "Strang 1, Lauf haupt-01: Mittelwert LLM-only; nur für Vergleich B (B-09)", "0.000000"),
    ("dl", "Latenzdifferenz RAG minus LLM-only", "s", "Messwert", None,
     "Strang 1, Lauf haupt-01: Mittelwert der Differenzen je Ticket; nur für Vergleich B (B-09)", "0.00"),
]
PKEYS = [p[0] for p in PARAMETER]
P_ZEILE = {k: 5 + i for i, k in enumerate(PKEYS)}                      # Zeile im Blatt „Parameter“
P_SPALTE = dict(zip(SZ, "EFG"))                                         # Spalte im Blatt „Parameter“
S_SPALTE = dict(zip(SZ, "CDE"))                                         # Spalte im Blatt „Szenarien“

# Modellzeilen: Schlüssel, Bezeichnung, Einheit, Ausdruck (nur + − * / und Klammern), Format.
# Ausdrücke verweisen auf Parameterkürzel und auf vorher definierte Zeilen. Abschnitte als (None, Titel).
ZEILEN = [
    (None, "Vergleich A: RAG-gestütztes Agent-Assist gegenüber Kundenservice ohne KI"),
    ("n", "Unterstützte Tickets", "Tickets/Monat", "V*a", "#,##0"),
    ("fq", "Nutzenfaktor RAG (qualitätsgewichtet)", "Anteil an t", "pk+ge*pt+pf*(u-(1-u)*gv)", "0.000"),
    ("nutzen_zeit", "Nutzen aus Zeitersparnis (netto nach Prüfung und Korrektur)", "€/Monat", "n*t*fq/60*p",
     "#,##0.00"),
    ("nutzen_esk", "Nutzen aus vermiedenen Eskalationen", "€/Monat", "n*r*e/60*p", "#,##0.00"),
    ("nutzen", "Nutzen gesamt", "€/Monat", "nutzen_zeit+nutzen_esk", "#,##0.00"),
    ("wartung", "Wartung und Weiterentwicklung", "€/Monat", "mw*hpm*w/12", "#,##0.00"),
    ("kb_pflege", "KB-Pflege", "€/Monat", "hk*p", "#,##0.00"),
    ("qs", "Qualitätssicherung", "€/Monat", "hm*p", "#,##0.00"),
    ("hosting", "Hosting (Server, IPv4, Backup)", "€/Monat", "s*(1+bk)+ip", "#,##0.00"),
    ("variabel", "Variable Kosten (Tokens, Embeddings)", "€/Monat", "n*c", "#,##0.00"),
    ("kfk", "Kosten je Folgekontakt", "€", "f/60*p", "#,##0.00"),
    ("fehler", "Fehlerfolgekosten (Folgekontakte und Kulanz)", "€/Monat", "n*u*(pf*kfk+pfs*k)", "#,##0.00"),
    ("lauf", "Laufende Kosten gesamt", "€/Monat", "wartung+kb_pflege+qs+hosting+variabel+fehler", "#,##0.00"),
    ("netto_lauf", "Laufender Nettonutzen", "€/Monat", "nutzen-lauf", "#,##0.00"),
    ("entw", "Entwicklung und Systemintegration (einmalig)", "€", "ma*hpm*w", "#,##0.00"),
    ("kb_aufbau", "Aufbau der Knowledge Base (einmalig)", "€", "nart*hart*p", "#,##0.00"),
    ("sk", "Zu schulende Servicekräfte", "Personen", "V/tfte", "0.0"),
    ("schulung", "Schulung (einmalig)", "€", "sk*hsch*p", "#,##0.00"),
    ("einmal", "Einmalige Kosten gesamt", "€", "entw+kb_aufbau+schulung", "#,##0.00"),
    ("nutzen_h", "Nutzen im Betrachtungszeitraum", "€", "hz*nutzen", "#,##0.00"),
    ("kosten_h", "Kosten im Betrachtungszeitraum (TCO)", "€", "einmal+hz*lauf", "#,##0.00"),
    ("netto_h", "Nettonutzen im Betrachtungszeitraum", "€", "nutzen_h-kosten_h", "#,##0.00"),
    ("roi_h", "Modellierter ROI im Betrachtungszeitraum", "Anteil", "netto_h/kosten_h", "0.0%"),
    ("amort", "Amortisationsdauer der einmaligen Kosten", "Monate", None, "0.0"),
    ("db", "Deckungsbeitrag je unterstütztem Ticket", "€/Ticket", "(t*fq+r*e)/60*p-c-u*(pf*kfk+pfs*k)", "0.0000"),
    ("be", "Break-even-Ticketvolumen im Betrachtungszeitraum", "Tickets/Monat", None, "#,##0"),
    ("be_ok", "Break-even beim angenommenen Volumen erreicht", "", None, "@"),
    ("be_kontrolle", "Kontrolle: Nettonutzen beim Break-even-Volumen (soll 0)", "€", None, "0.00"),
    (None, "Plausibilitätsprüfung"),
    ("bz", "Implizite Bearbeitungszeit je Ticket ohne KI", "min", "hpm*60/tfte", "0.0"),
    ("anteil_t", "Zeitersparnis je übernommenem Entwurf in % der Bearbeitungszeit", "Anteil", "t/bz", "0.0%"),
    ("anteil_netto", "Mittlere Netto-Zeitersparnis je unterstütztem Ticket in % der Bearbeitungszeit", "Anteil",
     "t*fq/bz", "0.0%"),
    ("anteil_nutzen", "Nutzen in % der Personalkosten des Serviceteams", "Anteil", "nutzen/(sk*hpm*p)", "0.0%"),
    (None, "Vergleich B: RAG gegenüber LLM-only (Unterschiede)"),
    ("fql", "Nutzenfaktor LLM-only (qualitätsgewichtet)", "Anteil an t", "pkl+ge*ptl+pfl*(u-(1-u)*gv)", "0.000"),
    ("mn_zeit", "Mehrnutzen aus Zeitersparnis", "€/Monat", "n*t*(fq-fql)/60*p", "#,##0.00"),
    ("mn_fehler", "Vermiedene Fehlerfolgekosten", "€/Monat", "n*u*((pfl-pf)*kfk+(pfsl-pfs)*k)", "#,##0.00"),
    ("mn", "Mehrnutzen RAG gesamt", "€/Monat", "mn_zeit+mn_fehler", "#,##0.00"),
    ("mk_wartung", "RAG-Anteil an Wartung und Weiterentwicklung", "€/Monat", "srag*wartung", "#,##0.00"),
    ("mk_variabel", "Mehrkosten Tokens und Embeddings", "€/Monat", "n*(c-cl)", "#,##0.00"),
    ("mk_latenz", "Wartezeit durch längere Antwortzeit", "€/Monat", "n*dl/3600*p", "#,##0.00"),
    ("mk_lauf", "Laufende Mehrkosten RAG gesamt", "€/Monat", "mk_wartung+kb_pflege+hosting+mk_variabel+mk_latenz",
     "#,##0.00"),
    ("mk_einmal", "Einmalige Mehrkosten RAG", "€", "srag*entw+kb_aufbau", "#,##0.00"),
    ("mn_netto", "Laufender Netto-Mehrnutzen", "€/Monat", "mn-mk_lauf", "#,##0.00"),
    ("mn_amort", "Amortisationsdauer der einmaligen Mehrkosten", "Monate", None, "0.0"),
    ("mn_roi_h", "ROI der Mehrinvestition im Betrachtungszeitraum", "Anteil",
     "(hz*mn_netto-mk_einmal)/(mk_einmal+hz*mk_lauf)", "0.0%"),
]
ZKEYS = [z[0] for z in ZEILEN if z[0]]
EXPR = {z[0]: z[3] for z in ZEILEN if z[0]}
FIXL = "wartung+kb_pflege+qs+hosting"
BE_NENNER = "hz*a*db-hsch*p/tfte"
BE_ZAEHLER = f"hz*({FIXL})+entw+kb_aufbau"

# One-at-a-time-Variation: Parameter oder Modellzeile (Hosting als Summe)
SENS = [("V", "Ticketvolumen"), ("a", "Adoptionsrate"), ("t", "Zeitersparnis je übernommenem Entwurf"),
        ("ge", "Ersparnis bei bearbeitetem Entwurf"), ("gv", "Mehraufwand bei verworfenem Entwurf"),
        ("u", "Anteil unbemerkter Fehler"), ("p", "Personalkostensatz"), ("r", "Reduktion der Eskalationsquote"),
        ("e", "Zusatzzeit je Eskalation"), ("w", "IT-Stundensatz"), ("ma", "Entwicklung und Integration"),
        ("hart", "Aufwand je KB-Artikel"), ("hsch", "Schulung je Servicekraft"), ("tfte", "Tickets je Servicekraft"),
        ("mw", "Wartung und Weiterentwicklung"), ("hk", "Aufwand KB-Pflege"), ("hm", "Aufwand Qualitätssicherung"),
        ("hosting", "Hostingkosten"), ("c", "Variable Kosten je Ticket"), ("f", "Bearbeitungszeit Folgekontakt"),
        ("k", "Kulanz je falscher Sachauskunft")]
IDENT = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")


def de(x, nd=1) -> str:
    """Zahl im deutschen Format (Tausenderpunkt, Dezimalkomma, typografisches Minus)."""
    s = f"{x:,.{nd}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return s.replace("-", "−")


def eur(x, nd=2) -> str:
    return f"{de(x, nd)} €"


def pct(x, nd=0) -> str:
    return f"{de(x * 100, nd)} %"


def pp(x) -> str:
    """Spannweite des ROI in Prozentpunkten; kleine Werte mit einer Nachkommastelle."""
    return de(x * 100, 1 if x * 100 < 10 else 0)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def lies_messwerte(kennzahlen: Path, entwuerfe: Path, kodierung: Path) -> dict:
    """Mittelwerte aus strang1.py, Korrektheitsurteile aus strang2.py und C3 aus strang4.py."""
    for pth in (kennzahlen, entwuerfe, kodierung):
        if not pth.exists():
            sys.exit(f"FEHLER: {pth} fehlt. Zuerst auswertung/strang1.py, strang2.py und strang4.py ausführen.")
    with kennzahlen.open(encoding="utf-8") as f:
        tab = {(r["bedingung"], r["groesse"]): r for r in csv.DictReader(f)}
    benoetigt = {"c": ("rag", "kosten_eur"), "cl": ("llm", "kosten_eur"), "dl": ("differenz_rag_minus_llm", "latenz_s")}
    werte = {}
    for k, key in benoetigt.items():
        if key not in tab:
            sys.exit(f"FEHLER: Zeile {key} fehlt in {kennzahlen}")
        werte[k] = float(tab[key]["mittel"])
    if not (werte["c"] > 0 and werte["cl"] > 0):
        sys.exit("FEHLER: Kosten je Anfrage müssen positiv sein")
    with entwuerfe.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with kodierung.open(encoding="utf-8") as f:
        c3 = {(r["ticket_id"], r["bedingung"]): r["c3"] for r in csv.DictReader(f)}
    for bed, (kk, kt, kf, kfs) in {"rag": ("pk", "pt", "pf", "pfs"), "llm": ("pkl", "ptl", "pfl", "pfsl")}.items():
        sub = [r for r in rows if r["bedingung"] == bed]
        urteile = [r["korrektheit"] for r in sub]
        n = len(urteile)
        if n == 0 or set(urteile) - {"korrekt", "teilweise", "falsch"}:
            sys.exit(f"FEHLER: unerwartete Korrektheitsurteile für {bed}")
        if any((r["ticket_id"], bed) not in c3 or c3[(r["ticket_id"], bed)] not in ("ja", "nein") for r in sub):
            sys.exit(f"FEHLER: C3 fehlt oder ist ungültig für {bed}")
        sach = sum(1 for r in sub if r["korrektheit"] == "falsch" and c3[(r["ticket_id"], bed)] == "nein")
        werte[kk], werte[kt], werte[kf] = (urteile.count(x) / n for x in ("korrekt", "teilweise", "falsch"))
        werte[kfs] = sach / n
        werte[f"anzahl_{bed}"] = {**{x: urteile.count(x) for x in ("korrekt", "teilweise", "falsch")},
                                  "falsch_ohne_rueckfrage": sach, "n": n}
    return werte


# --------------------------------------------------------------------------- Rechnung

def rechne(w: dict, f: dict | None = None) -> dict:
    """Wertet alle Modellzeilen aus; f enthält optional Faktoren je Parameter oder Zeile (Sensitivität)."""
    f = f or {}
    env = {k: w[k] * f.get(k, 1.0) for k in PKEYS}
    for key in ZKEYS:
        ex = EXPR[key]
        if ex is None:
            continue
        env[key] = eval(ex, {"__builtins__": {}}, env) * f.get(key, 1.0)  # noqa: S307 (feste Ausdrücke)
    env["amort"] = env["einmal"] / env["netto_lauf"] if env["netto_lauf"] > 0 else math.inf
    nenner = eval(BE_NENNER, {"__builtins__": {}}, env)
    env["be"] = eval(BE_ZAEHLER, {"__builtins__": {}}, env) / nenner if nenner > 0 else math.inf
    env["be_ok"] = env["V"] >= env["be"]
    if math.isfinite(env["be"]):
        b = env["be"]
        env["be_kontrolle"] = (env["hz"] * (b * env["a"] * env["db"] - eval(FIXL, {"__builtins__": {}}, env))
                               - (env["entw"] + env["kb_aufbau"] + b / env["tfte"] * env["hsch"] * env["p"]))
    else:
        env["be_kontrolle"] = math.nan
    env["mn_amort"] = env["mk_einmal"] / env["mn_netto"] if env["mn_netto"] > 0 else math.inf
    return {k: env[k] for k in ZKEYS}


# --------------------------------------------------------------------------- Tabellenkalkulation

def ref(k: str, sz: str) -> str:
    return f"Parameter!${P_SPALTE[sz]}${P_ZEILE[k]}"


def excel(ex: str, sz: str, zeile_von: dict) -> str:
    """Ausdruck mit Bezügen auf das Blatt „Parameter“ und auf Zeilen des Blatts „Szenarien“."""
    def rep(m):
        name = m.group(0)
        if name in P_ZEILE:
            return ref(name, sz)
        if name in zeile_von:
            return f"{S_SPALTE[sz]}{zeile_von[name]}"
        raise KeyError(name)
    return IDENT.sub(rep, ex)


def inline(key: str, sz: str, fac_key: str | None, fac: str) -> str:
    """Geschlossene Formel einer Modellzeile allein aus Parameterbezügen (für die Sensitivität)."""
    def rep(m):
        name = m.group(0)
        if name in P_ZEILE:
            r = ref(name, sz)
        elif name in EXPR:
            r = inline(name, sz, fac_key, fac)
        else:
            raise KeyError(name)
        return f"({r}*{fac})" if name == fac_key else r
    return "(" + IDENT.sub(rep, EXPR[key]) + ")"


def schreibe_xlsx(path: Path, werte_sz: dict, variation: float, stand: dict) -> dict:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    F = "Arial"
    f_norm, f_bold = Font(name=F, size=10), Font(name=F, size=10, bold=True)
    f_titel, f_input = Font(name=F, size=12, bold=True), Font(name=F, size=10, color="0000FF")
    f_grau = Font(name=F, size=9, color="52514E")
    kopf_fill = PatternFill("solid", fgColor="EEEEEC")
    linie = Border(bottom=Side(style="thin", color="999999"))
    wrap = Alignment(wrap_text=True, vertical="top")

    wb = Workbook()
    ws = wb.active
    ws.title = "Hinweise"
    zeilen = [
        ("ROI/TCO-Modell – Teilstudie B (überarbeitete Fassung)", f_titel),
        ("Alle Ergebnisse sind Modellergebnisse und keine empirischen Messwerte.", f_bold),
        ("", f_norm),
        ("Blatt „Parameter“: Eingangsgrößen je Szenario mit Typ und Quelle. Blaue Zahlen sind Eingabewerte, "
         "schwarze Zahlen Formeln.", f_norm),
        ("Blatt „Szenarien“: Vergleich A (RAG-gestütztes Agent-Assist gegenüber Kundenservice ohne KI) mit Nutzen, "
         "laufenden und einmaligen Kosten, ROI im Betrachtungszeitraum, Amortisationsdauer und Break-even; "
         "Vergleich B (RAG gegenüber LLM-only) mit Mehrnutzen und Mehrkosten.", f_norm),
        ("Nutzen je Entwurf nach Howell et al. (2023): korrekt = übernommen (Ersparnis t), teilweise korrekt = "
         "bearbeitet (Anteil ge von t), falsch = verworfen (Mehraufwand gv·t), sofern der Fehler bemerkt wird; "
         "unbemerkte Fehler (Anteil u) gelten als übernommen und verursachen einen Folgekontakt; enthält der "
         "falsche Entwurf eine falsche Sachauskunft statt einer Rückfrage, fällt zusätzlich eine Kulanz an.", f_norm),
        (f"Blatt „Sensitivität“: One-at-a-time-Variation jedes Parameters um ±{de(variation * 100, 0)} % "
         "(Zelle C3 änderbar).", f_norm),
        ("", f_norm),
        (f"Erzeugt mit auswertung/teilstudie_b.py am {stand['erzeugt']}; Git-Stand {stand['git']}.", f_grau),
        (f"Messwerte aus {stand['eingabe']}.", f_grau),
    ]
    for i, (txt, font) in enumerate(zeilen, start=1):
        c = ws.cell(row=i, column=1, value=txt)
        c.font, c.alignment = font, Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 120

    wp = wb.create_sheet("Parameter")
    wp["A1"], wp["A1"].font = "Parameter des ROI/TCO-Modells", f_titel
    wp["A2"], wp["A2"].font = "Blau: Eingabewert. Schwarz: Formel (Wert gilt in allen Szenarien).", f_grau
    kopf = ["Kürzel", "Parameter", "Einheit", "Typ", "konservativ", "praxisnah", "optimistisch", "Quelle bzw. Annahme"]
    for j, h in enumerate(kopf, start=1):
        c = wp.cell(row=4, column=j, value=h)
        c.font, c.fill, c.border, c.alignment = f_bold, kopf_fill, linie, wrap
    for k, name, einheit, typ, _vals, quelle, fmt in PARAMETER:
        r = P_ZEILE[k]
        for j, v in enumerate([k, name, einheit, typ], start=1):
            wp.cell(row=r, column=j, value=v).font = f_norm
        gleich = len({werte_sz[sz][k] for sz in SZ}) == 1
        for j, sz in enumerate(SZ, start=5):
            c = wp.cell(row=r, column=j)
            if gleich and sz != "konservativ":
                c.value, c.font = f"=$E${r}", f_norm
            else:
                c.value, c.font = werte_sz[sz][k], f_input
            c.number_format = fmt
        q = wp.cell(row=r, column=8, value=quelle)
        q.font, q.alignment = f_norm, wrap
    for col, wdt in zip("ABCDEFGH", (8, 48, 22, 14, 13, 13, 13, 90)):
        wp.column_dimensions[col].width = wdt
    wp.freeze_panes = "E5"

    wsz = wb.create_sheet("Szenarien")
    wsz["A1"], wsz["A1"].font = "Modellrechnung je Szenario (Modellergebnisse, keine Messwerte)", f_titel
    wsz["A2"], wsz["A2"].font = "Zeitangaben werden von Minuten in Stunden umgerechnet (/60).", f_grau
    for j, h in enumerate(["Größe", "Einheit", "konservativ", "praxisnah", "optimistisch"], start=1):
        c = wsz.cell(row=4, column=j, value=h)
        c.font, c.fill, c.border = f_bold, kopf_fill, linie
    zeile_von, plan, r = {}, [], 5
    for z in ZEILEN:
        if z[0] is None:
            r += 1 if r > 5 else 0
            plan.append((r, None, z[1]))
            r += 1
            continue
        zeile_von[z[0]] = r
        plan.append((r, z, None))
        r += 1
    fett = {"nutzen", "lauf", "einmal", "netto_h", "roi_h", "amort", "be", "mn", "mk_lauf", "mk_einmal", "mn_netto",
            "mn_amort", "mn_roi_h"}
    for r, z, titel in plan:
        if z is None:
            wsz.cell(row=r, column=1, value=titel).font = f_bold
            continue
        key, name, einheit, ex, fmt = z
        wsz.cell(row=r, column=1, value=name).font = f_bold if key in fett else f_norm
        wsz.cell(row=r, column=2, value=einheit).font = f_norm
        for sz in SZ:
            def X(e, sz=sz):
                return excel(e, sz, zeile_von)
            if key == "amort":
                fx = f'=IF({X("netto_lauf")}>0,{X("einmal")}/{X("netto_lauf")},"keine")'
            elif key == "be":
                fx = f'=IF({X(BE_NENNER)}>0,({X(BE_ZAEHLER)})/({X(BE_NENNER)}),"nicht erreichbar")'
            elif key == "be_ok":
                fx = f'=IF(ISNUMBER({X("be")}),IF({X("V")}>={X("be")},"ja","nein"),"nein")'
            elif key == "be_kontrolle":
                b = X("be")
                fx = (f'=IF(ISNUMBER({b}),{X("hz")}*({b}*{X("a")}*{X("db")}-({X(FIXL)}))'
                      f'-({X("entw")}+{X("kb_aufbau")}+{b}/{X("tfte")}*{X("hsch")}*{X("p")}),"–")')
            elif key == "mn_amort":
                fx = f'=IF({X("mn_netto")}>0,{X("mk_einmal")}/{X("mn_netto")},"keine")'
            else:
                fx = "=" + X(ex)
            c = wsz.cell(row=r, column="CDE".index(S_SPALTE[sz]) + 3, value=fx)
            c.font, c.number_format = f_norm, fmt
            c.alignment = Alignment(horizontal="right")
    for col, wdt in zip("ABCDE", (62, 18, 16, 16, 16)):
        wsz.column_dimensions[col].width = wdt
    wsz.freeze_panes = "C5"

    wse = wb.create_sheet("Sensitivität")
    wse["A1"], wse["A1"].font = "Sensitivitätsanalyse des modellierten ROI im Betrachtungszeitraum (One-at-a-time)", f_titel
    wse["A3"], wse["A3"].font = "Variationsbreite", f_norm
    wse["C3"], wse["C3"].font, wse["C3"].number_format = variation, f_input, "0%"
    wse["D3"], wse["D3"].font = "jeder Parameter einzeln, alle übrigen auf dem Szenariowert", f_grau
    r = 5
    for sz in SZ:
        wse.cell(row=r, column=1, value=f"Szenario {SZ_NAME[sz]}").font = f_bold
        r += 1
        for j, h in enumerate(["Parameter", "ROI bei −Variation", "ROI Basis", "ROI bei +Variation",
                               "Spannweite", "Rang"], start=1):
            c = wse.cell(row=r, column=j, value=h)
            c.font, c.fill, c.border = f_bold, kopf_fill, linie
        r += 1
        start = r
        for k, name in SENS:
            wse.cell(row=r, column=1, value=name).font = f_norm
            for j, fx in ((2, "=" + inline("roi_h", sz, k, "(1-$C$3)")),
                          (3, f"=Szenarien!{S_SPALTE[sz]}{zeile_von['roi_h']}"),
                          (4, "=" + inline("roi_h", sz, k, "(1+$C$3)")),
                          (5, f"=ROUND(ABS(D{r}-B{r}),9)")):
                c = wse.cell(row=r, column=j, value=fx)
                c.font, c.number_format = f_norm, "0.0%"
            wse.cell(row=r, column=6, value=f"=RANK(E{r},$E${start}:$E${start + len(SENS) - 1})").font = f_norm
            r += 1
        r += 1
    for col, wdt in zip("ABCDEF", (38, 20, 14, 20, 14, 8)):
        wse.column_dimensions[col].width = wdt

    wb["Hinweise"].sheet_view.showGridLines = False
    wb.save(path)
    return zeile_von


# --------------------------------------------------------------------------- Abbildungen

def abbildungen(out: Path, werte_sz: dict, erg: dict, sens: dict) -> list:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("Hinweis: matplotlib fehlt, Abbildungen übersprungen (pip install matplotlib)")
        return []
    plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT2,
                         "xtick.color": TEXT2, "ytick.color": TEXT2, "text.color": TEXT})
    fmt_ganz = matplotlib.ticker.FuncFormatter(lambda v, _: de(v, 0))

    # Nutzen und Kosten im Betrachtungszeitraum nach Ticketvolumen
    fig, axes = plt.subplots(1, 3, figsize=(6.3, 2.9), dpi=300, sharey=True)
    x = np.logspace(2, 5.3, 400)
    for ax, sz in zip(axes, SZ):
        w = werte_sz[sz]
        nu = np.array([rechne({**w, "V": v})["nutzen_h"] for v in x])
        ko = np.array([rechne({**w, "V": v})["kosten_h"] for v in x])
        ax.plot(x, nu, color=FARBE_NUTZEN, lw=1.6, label="Nutzen")
        ax.plot(x, ko, color=FARBE_KOSTEN, lw=1.6, label="Kosten (TCO)")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.axvline(w["V"], color=TEXT2, lw=0.9, ls=(0, (3, 3)))
        ax.text(w["V"] * 1.12, 1.2e3, f"Szenario-\nvolumen\n{de(w['V'], 0)}", color=TEXT2, fontsize=7,
                va="bottom")
        be = erg[sz]["be"]
        if math.isfinite(be) and be < x[-1]:
            yb = rechne({**w, "V": be})["kosten_h"]
            ax.plot([be], [yb], "o", ms=5.5, color=TEXT, mec="white", mew=1.2, zorder=5)
            links = math.log10(be / x[0]) < 1.5          # Punkt nahe am linken Rand: Beschriftung rechts darunter
            ax.annotate(f"Break-even\n{de(math.ceil(be), 0)}", (be, yb), xytext=(6, -6) if links else (-5, 8),
                        textcoords="offset points", ha="left" if links else "right", va="top" if links else "bottom",
                        fontsize=7, color=TEXT, zorder=6,
                        bbox={"boxstyle": "square,pad=0.15", "facecolor": "white", "edgecolor": "none"})
        ax.set_title(SZ_NAME[sz], fontsize=9, color=TEXT, loc="left")
        ax.set_xlim(x[0], x[-1])
        ax.set_ylim(1e3, 3e7)
        ax.grid(True, which="major", color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.xaxis.set_major_formatter(fmt_ganz)
        ax.yaxis.set_major_formatter(fmt_ganz)
        ax.tick_params(axis="x", labelsize=7)
        ax.tick_params(axis="y", labelsize=7)
    axes[0].set_ylabel("€ in 36 Monaten (log. Skala)")
    axes[1].set_xlabel("Ticketvolumen je Monat (log. Skala)")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=2, frameon=False, fontsize=7.5, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out / "break_even.png", facecolor="white")
    plt.close(fig)

    def tornado(ax, sz, rows):
        basis = erg[sz]["roi_h"] * 100
        y = np.arange(len(rows))[::-1]
        for yi, s in zip(y, rows):
            lo, hi = s["roi_minus"] * 100, s["roi_plus"] * 100
            ax.barh(yi + 0.17, lo - basis, left=basis, height=0.32, color=FARBE_MINUS,
                    label="Parameter −20 %" if yi == y[0] else None)
            ax.barh(yi - 0.17, hi - basis, left=basis, height=0.32, color=FARBE_PLUS,
                    label="Parameter +20 %" if yi == y[0] else None)
        ax.axvline(basis, color=TEXT, lw=0.9)
        ax.set_yticks(y, [s["name"] for s in rows], fontsize=7.5)
        ax.xaxis.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{de(v, 0)} %"))
        lo_all = min(min(s["roi_minus"], s["roi_plus"]) for s in rows) * 100
        hi_all = max(max(s["roi_minus"], s["roi_plus"]) for s in rows) * 100
        pad = (hi_all - lo_all) * 0.06 or 1
        ax.set_xlim(lo_all - pad, hi_all + pad)
        return basis

    fig, axes = plt.subplots(3, 1, figsize=(6.3, 11.5), dpi=300)
    for ax, sz in zip(axes, SZ):
        rows = sorted(sens[sz], key=lambda s: -s["spannweite"])
        basis = tornado(ax, sz, rows)
        ax.set_title(f"{SZ_NAME[sz]} (Basis-ROI {de(basis, 0)} %)", fontsize=9, color=TEXT, loc="left")
    axes[0].legend(loc="lower right", frameon=False, fontsize=7.5)
    axes[-1].set_xlabel("modellierter ROI in 36 Monaten")
    fig.tight_layout()
    fig.savefig(out / "tornado.png", facecolor="white")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.3, 3.4), dpi=300)
    rows = sorted(sens["mittel"], key=lambda s: -s["spannweite"])[:12]
    basis = tornado(ax, "mittel", rows)
    ax.set_xlabel(f"modellierter ROI in 36 Monaten im praxisnahen Szenario (Basis {de(basis, 0)} %)")
    ax.legend(loc="lower right", frameon=False, fontsize=7.5)
    fig.tight_layout()
    fig.savefig(out / "tornado_mittel.png", facecolor="white")
    plt.close(fig)
    return ["break_even.png", "tornado.png", "tornado_mittel.png"]


# --------------------------------------------------------------------------- Hauptprogramm

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kennzahlen", type=Path, default=AUSWERTUNG / "ergebnisse" / "strang1" / "kennzahlen.csv")
    ap.add_argument("--entwuerfe", type=Path, default=AUSWERTUNG / "ergebnisse" / "strang2" / "entwuerfe.csv")
    ap.add_argument("--kodierung", type=Path, default=AUSWERTUNG / "ergebnisse" / "strang4" / "entwuerfe.csv")
    ap.add_argument("--out", type=Path, default=AUSWERTUNG / "ergebnisse" / "teilstudie_b")
    ap.add_argument("--variation", type=float, default=0.20, help="Variationsbreite der Sensitivitätsanalyse")
    args = ap.parse_args()

    mess = lies_messwerte(args.kennzahlen, args.entwuerfe, args.kodierung)
    werte_sz = {}
    for i, sz in enumerate(SZ):
        werte_sz[sz] = {k: (mess[k] if vals is None else vals[i]) for k, _n, _e, _t, vals, _q, _f in PARAMETER}
    erg = {sz: rechne(werte_sz[sz]) for sz in SZ}

    sens = {}
    for sz in SZ:
        sens[sz] = []
        for k, name in SENS:
            lo = rechne(werte_sz[sz], {k: 1 - args.variation})["roi_h"]
            hi = rechne(werte_sz[sz], {k: 1 + args.variation})["roi_h"]
            sens[sz].append({"kuerzel": k, "name": name, "roi_minus": lo, "roi_basis": erg[sz]["roi_h"],
                             "roi_plus": hi, "spannweite": abs(hi - lo)})
        for s in sens[sz]:   # Wettkampfrang wie RANK() in der Tabellenkalkulation
            s["rang"] = 1 + sum(round(o["spannweite"], 9) > round(s["spannweite"], 9) for o in sens[sz])

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    git_state = git_info()

    def rel(pth):
        try:
            return str(pth.resolve().relative_to(ROOT))
        except ValueError:
            return str(pth)
    stand = {"erzeugt": now_iso(), "git": (git_state.get("commit") or "unbekannt")[:12]
             + (" (nicht committete Änderungen)" if git_state.get("dirty") else ""),
             "eingabe": f"{rel(args.kennzahlen)} (SHA-256 {file_hash(args.kennzahlen)}), "
                        f"{rel(args.entwuerfe)} (SHA-256 {file_hash(args.entwuerfe)}) und "
                        f"{rel(args.kodierung)} (SHA-256 {file_hash(args.kodierung)})"}

    zeile_von = schreibe_xlsx(out / "roi_modell.xlsx", werte_sz, args.variation, stand)

    def zahl(v):
        if isinstance(v, bool):
            return "ja" if v else "nein"
        return round(v, 8) if math.isfinite(v) else ""
    with (out / "szenarien.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["groesse"] + list(SZ))
        for key in ZKEYS:
            w.writerow([key] + [zahl(erg[sz][key]) for sz in SZ])
    with (out / "sensitivitaet.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["szenario", "kuerzel", "parameter", "roi_minus", "roi_basis", "roi_plus", "spannweite", "rang"])
        for sz in SZ:
            for s in sorted(sens[sz], key=lambda s: s["rang"]):
                w.writerow([sz, s["kuerzel"], s["name"]] + [round(s[k], 6) for k in
                                                            ("roi_minus", "roi_basis", "roi_plus", "spannweite")]
                           + [s["rang"]])

    bilder = abbildungen(out, werte_sz, erg, sens)

    namen = {z[0]: z[1] for z in ZEILEN if z[0]}
    L = ["# Teilstudie B: ROI/TCO-Modell (überarbeitete Fassung)", "",
         f"Erzeugt mit `auswertung/teilstudie_b.py` am {stand['erzeugt'][:10]}. **Alle Werte sind Modellergebnisse "
         "und keine empirischen Messwerte.** Gemessen sind nur die variablen Kosten je Ticket, die Latenzdifferenz "
         "(Strang 1) und die Verteilung der Korrektheitsurteile (Strang 2). Beträge netto.", "",
         "## Eingangsgrößen", "",
         "| Parameter | Einheit | Typ | konservativ | praxisnah | optimistisch |",
         "| --- | --- | --- | --- | --- | --- |"]

    def pfmt(k, v):
        fmt = next(p[6] for p in PARAMETER if p[0] == k)
        if fmt.endswith("%"):
            nd = len(fmt.split(".")[1]) - 1 if "." in fmt else 0
            return pct(v, nd)
        nd = len(fmt.split(".")[1]) if "." in fmt else 0
        return de(v, nd)
    for k, name, einheit, typ, _v, _q, _f in PARAMETER:
        L.append(f"| {name} | {einheit} | {typ} | " + " | ".join(pfmt(k, werte_sz[sz][k]) for sz in SZ) + " |")
    L += ["", f"Anzahl Urteile RAG: {mess['anzahl_rag']}; LLM-only: {mess['anzahl_llm']}.", ""]

    def tabelle(titel, keys):
        L.extend([f"## {titel}", "", "| Größe | konservativ | praxisnah | optimistisch |", "| --- | --- | --- | --- |"])
        for key in keys:
            fmt = next(z[4] for z in ZEILEN if z[0] == key)
            werte = []
            for sz in SZ:
                v = erg[sz][key]
                if isinstance(v, bool):
                    werte.append("ja" if v else "nein")
                elif not math.isfinite(v):
                    werte.append("nicht erreichbar" if key == "be" else ("–" if key == "be_kontrolle" else "keine"))
                elif fmt.endswith("%"):
                    werte.append(pct(v, 1))
                elif key == "be":
                    werte.append(de(math.ceil(v), 0))
                elif fmt == "#,##0":
                    werte.append(de(v, 0))
                elif fmt in ("0.000", "0.0000"):
                    werte.append(de(v, len(fmt) - 2))
                elif fmt == "0.0":
                    werte.append(de(v, 1))
                else:
                    werte.append(eur(v))
            L.append(f"| {namen[key]} | " + " | ".join(werte) + " |")
        L.append("")
    tabelle("Vergleich A: RAG-gestütztes Agent-Assist gegenüber Kundenservice ohne KI",
            ZKEYS[:ZKEYS.index("be_kontrolle") + 1])
    tabelle("Plausibilitätsprüfung", ZKEYS[ZKEYS.index("bz"):ZKEYS.index("anteil_nutzen") + 1])
    tabelle("Vergleich B: RAG gegenüber LLM-only", ZKEYS[ZKEYS.index("fql"):])
    L += [f"## Sensitivität (One-at-a-time, ±{de(args.variation * 100, 0)} %)", "",
          "Rangfolge nach der Spannweite des ROI im Betrachtungszeitraum; alle übrigen Parameter auf dem "
          "Szenariowert. Pp. = Prozentpunkte.", "",
          "| konservativ | praxisnah | optimistisch |", "| --- | --- | --- |"]
    reihenfolge = [x[0] for x in SENS]
    geordnet = {sz: sorted(sens[sz], key=lambda s: (s["rang"], reihenfolge.index(s["kuerzel"]))) for sz in SZ}
    for i in range(len(SENS)):
        L.append("| " + " | ".join(
            f"{geordnet[sz][i]['rang']}. {geordnet[sz][i]['name']} ({pp(geordnet[sz][i]['spannweite'])} Pp.)"
            for sz in SZ) + " |")
    L += ["", "Praxisnahes Szenario im Einzelnen:", "",
          "| Parameter | ROI bei −20 % | ROI bei +20 % | Spannweite (Pp.) |", "| --- | --- | --- | --- |"]
    for s in geordnet["mittel"]:
        L.append(f"| {s['name']} | {pct(s['roi_minus'], 1)} | {pct(s['roi_plus'], 1)} | {pp(s['spannweite'])} |")
    L.append("")
    for b in bilder:
        L += [f"![{b}]({b})", ""]
    (out / "bericht.md").write_text("\n".join(L), encoding="utf-8")

    versionen = {"python": sys.version.split()[0]}
    for mod in ("openpyxl", "matplotlib", "numpy"):
        try:
            versionen[mod] = __import__(mod).__version__
        except ImportError:
            pass
    meta = {"erzeugt": stand["erzeugt"], "skript": "auswertung/teilstudie_b.py", "git": git_state,
            "eingabe": {"kennzahlen": {"datei": rel(args.kennzahlen), "sha256": file_hash(args.kennzahlen)},
                        "entwuerfe": {"datei": rel(args.entwuerfe), "sha256": file_hash(args.entwuerfe)},
                        "kodierung": {"datei": rel(args.kodierung), "sha256": file_hash(args.kodierung)},
                        "anzahl_urteile": {"rag": mess["anzahl_rag"], "llm": mess["anzahl_llm"]}},
            "variation": args.variation, "parameter": werte_sz, "szenario_namen": SZ_NAME,
            "zeilen_szenarien": zeile_von, "versionen": versionen}
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("ROI 36 Monate: " + ", ".join(f"{SZ_NAME[sz]} {pct(erg[sz]['roi_h'], 1)}" for sz in SZ))
    print("Break-even: " + ", ".join(
        f"{SZ_NAME[sz]} {de(math.ceil(erg[sz]['be']), 0) if math.isfinite(erg[sz]['be']) else 'nicht erreichbar'}"
        for sz in SZ))
    print(f"Geschrieben: {rel(out)}/ (roi_modell.xlsx, bericht.md, szenarien.csv, sensitivitaet.csv, "
          f"{', '.join(bilder)}, meta.json)")


if __name__ == "__main__":
    main()
