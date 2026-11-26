# Auswertung (EVI)

Skripte für die Auswertung der Untersuchung nach DEMI 3.6 und Tabelle 15. Jedes Skript liest die eingefrorenen Daten aus `rag/`, `umfrage/` und `kodierung/`, schreibt seine Ergebnisse nach `ergebnisse/<teil>/` und hält die Herkunft in `meta.json` fest (Hashes, Git-Stand, Bibliotheksversionen).

## Einrichtung

```bash
pip install -r auswertung/requirements.txt
```

Die Versionen sind nicht fest vorgegeben; jedes Skript schreibt die tatsächlich verwendeten Versionen in seine `meta.json`.

## Stand

| Teil | Skript | Liefert | Status |
| --- | --- | --- | --- |
| Strang 1 Protokollierung | `strang1.py` | Tokens, Kosten, Latenz je Bedingung; Retrieval-Trefferquote; variable Kosten je Ticket für Teilstudie B | erledigt (2026-10-20) |
| API-Nutzung | `api_nutzung.py` | alle protokollierten OpenAI- und Anthropic-Aufrufe je Tag und Modell, zum Abgleich mit den Nutzungsseiten | Skript fertig |
| Strang 2 automatisierte Bewertung | `strang2.py` (Erhebung: `judge/judge.py`) | H1, H3, Diagnosemetriken, Stabilität des Judge | Skript fertig (2026-10-26) |
| Strang 3 Online-Befragung | `strang3.py` | Stichprobe, H2, ICC, Erfahrung im Kundenservice, H6 | Skript fertig (2026-10-26) |
| Strang 4 Kodierung | `strang4.py` (Kappa: `kodierung/kappa.py`) | C1, C2, H4, H5, Vergleich C1 mit KB-Supportedness | Skript fertig (2026-10-26) |
| Teilstudie B | `teilstudie_b.py` | Szenarien; Vergleich A (RAG gegenüber Service ohne KI) und B (RAG gegenüber LLM-only); ROI über 36 Monate, Amortisationsdauer, Break-even, Sensitivität | überarbeitet (2026-11-26) |

## Strang 1

```bash
python auswertung/strang1.py --usd-eur <EZB-Kurs>
```

Beschreibende Auswertung des Hauptlaufs `haupt-01`; DEMI Tabelle 15 sieht für Strang 1 keine Tests vor. Ausgabe: `ergebnisse/strang1/bericht.md` (Tabellen für das EVI), `strang1.png`, `kennzahlen.csv`, `paare.csv`, `retrieval.csv`, `meta.json`.

## Stränge 2 bis 4

```bash
python auswertung/strang2.py     # H1, H3, Diagnosemetriken, Stabilität des Judge
python auswertung/strang3.py     # Stichprobe, H2, ICC, Erfahrung im Kundenservice, H6 (rund 30 s wegen Bootstrap)
python auswertung/strang4.py     # C1, C2, C3, H4, H5, Vergleich C1 mit KB-Supportedness
```

Gemeinsame Verfahren in `statistik.py` (exakter Wilcoxon-Test mit Bindungen, Stuart-Maxwell, exakter McNemar-Test mit Odds Ratio, Chi-Quadrat- und exakter Multinomialtest, Spearman mit Bootstrap-Intervall, Mann-Whitney-U, ICC aus gemischtem Modell). Jedes Skript prüft seine Eingaben (Vollständigkeit, Zuordnung zu Tickets und Bedingungen) und bricht bei Fehlern ab. Ausgabe je Strang in `ergebnisse/strang<n>/`: `bericht.md`, `entwuerfe.csv`, `tests.csv`, Abbildungen (Strang 2 und 3), `meta.json`.

| Hypothese | Skript | Verfahren (DEMI Tabelle 15) |
| --- | --- | --- |
| H1 Korrektheit | `strang2.py` | exakter Wilcoxon-Test, Median und IQR, r; Stuart-Maxwell |
| H2 Gesamtqualität | `strang3.py` | Wilcoxon-Test (exakt), Median und IQR, r; Sensitivitätsanalyse (AW-07) |
| H3 KB-Supportedness | `strang2.py` | Wilcoxon-Test (exakt), Median und IQR, r |
| H4 Rückfragen bei KB-Gap | `strang4.py` | exakter McNemar-Test, Odds Ratio mit KI, Häufigkeiten |
| H5 Fehlertypen | `strang4.py` | Chi-Quadrat-Anpassungstest, ergänzend exakter Multinomialtest (AW-09) |
| H6 Mensch und Judge | `strang3.py` | Spearman, primär Q1 und Korrektheit (AW-10) |
| Übereinstimmung | `strang3.py`, `kodierung/kappa.py` | ICC(2,1), ICC(2,3) (AW-11); Cohens Kappa |

## Teilstudie B

```bash
python auswertung/teilstudie_b.py        # nach strang1.py, strang2.py und strang4.py
```

Modellrechnung nach DEMI 1.5, 3.5 und Tabelle 14, nach der Leseprobe erweitert (B-10 bis B-16). **Alle Ergebnisse sind Modellergebnisse und keine empirischen Messwerte.** Gemessen sind nur die variablen Kosten je Ticket und die Latenzdifferenz (`ergebnisse/strang1/kennzahlen.csv`), die Verteilung der Korrektheitsurteile je Bedingung (`ergebnisse/strang2/entwuerfe.csv`) und die Rückfrage oder Enthaltung (C3) der falschen Entwürfe (`ergebnisse/strang4/entwuerfe.csv`). Alle übrigen Eingangsgrößen stehen mit Typ und Quelle in `teilstudie_b.py` (Liste `PARAMETER`) und im Blatt „Parameter“ der Tabellenkalkulation.

Ausgabe in `ergebnisse/teilstudie_b/`: `roi_modell.xlsx` (Formeln, nachrechenbar; Blätter Hinweise, Parameter, Szenarien, Sensitivität), `bericht.md`, `szenarien.csv`, `sensitivitaet.csv`, `break_even.png`, `tornado.png`, `tornado_mittel.png`, `meta.json`. Das mittlere Szenario heißt in den Ausgaben „praxisnah“ (Schlüssel `mittel`).

Modell (Zeitangaben in Minuten, daher ÷ 60; Betrachtungszeitraum 36 Monate ohne Abzinsung):

- Nutzenfaktor = Anteil korrekt + 0,8 × Anteil teilweise korrekt + Anteil falsch × (Anteil unbemerkt − 0,2 × (1 − Anteil unbemerkt))
- Nutzen je Monat = Ticketvolumen × Adoptionsrate × (Zeitersparnis je übernommenem Entwurf × Nutzenfaktor + Reduktion der Eskalationsquote × Zusatzzeit je Eskalation) ÷ 60 × Personalkostensatz
- Laufende Kosten je Monat = Wartung und Weiterentwicklung + KB-Pflege + Qualitätssicherung + Hosting + variable Kosten + Fehlerfolgekosten
- Einmalige Kosten = Entwicklung und Systemintegration + Aufbau der Knowledge Base + Schulung
- ROI = (36 × Nutzen − Kosten) ÷ Kosten mit Kosten = einmalige Kosten + 36 × laufende Kosten; Break-even = monatliches Ticketvolumen, bei dem Nutzen und Kosten in 36 Monaten gleich sind
- Vergleich B: Mehrnutzen aus der Differenz der Nutzenfaktoren und der Fehlerfolgekosten gegenüber RAG-spezifischen Mehrkosten (B-15)

Quellen der Sekundärdaten (Destatis und Hetzner abgerufen am 2026-10-20, Howell et al., freelancermap und Moffatt v. Air Canada am 2026-11-26):

- Destatis (2026, 29. April): *Eine Arbeitsstunde kostete im Jahr 2025 durchschnittlich 45,00 Euro* (Pressemitteilung Nr. 148). https://www.destatis.de/DE/Presse/Pressemitteilungen/2026/04/PD26_148_624.html
- Destatis: *Durchschnittliche Bruttoverdienste und Arbeitszeiten April 2025* (Stand 09.01.2026; Kontrollwert B-03). https://www.destatis.de/DE/Themen/Arbeit/Verdienste/Verdienste-Branche-Berufe/Tabellen/bruttomonats-verdienste-stichmonat.html
- Destatis: *Lohnnebenkosten in Deutschland* (Kontrollwert B-03). https://www.destatis.de/DE/Themen/Arbeit/Arbeitskosten-Lohnnebenkosten/Tabellen/lohnkosten-deutschland.html
- Hetzner Online: *Hetzner Price Adjustment 15 June 2026* (zuletzt geändert 08.07.2026). https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/
- Hetzner Online: *IPv4 pricing*. https://docs.hetzner.com/general/infrastructure-and-availability/ipv4-pricing
- Hetzner Online: *Cloud Billing FAQ* (Backups). https://docs.hetzner.com/cloud/billing/faq/
- Howell, K. et al. (2023): *The economic trade-offs of large language models: A case study*. ACL 2023 Industry Track, S. 248–267 (Abschnitt 4.4.3 und Anhang K, Tabelle 10). https://doi.org/10.18653/v1/2023.acl-industry.24
- freelancermap (2026, 23. Juli): *Freelancer-Kompass 2026: SAP- und ERP-Spezialist:innen erzielen in der IT die höchsten Stundensätze* (Pressemitteilung; Median Software- und Webentwicklung 90 €). https://www.freelancermap.at/media/press_release/2026-07-23-IT-Freelancer.pdf
- Moffatt v. Air Canada, 2024 BCCRT 149 (Haftung für Chatbot-Auskünfte; Begründung der Kulanzkosten, kein Rechenwert). https://decisions.civilresolutionbc.ca/crt/crtd/en/525448/1/document.do

## Entscheidungen

| Nr. | Datum | Entscheidung |
| --- | --- | --- |
| AW-01 | 2026-10-19 | **Währung:** Die Protokolle enthalten Kosten in US-Dollar (Preisliste zum Stichtag 2026-10-10, E-08). DEMI Tabelle 13 verlangt Euro. Umgerechnet wird mit dem EZB-Referenzkurs; da der Stichtag ein Samstag ist, gilt der Kurs vom Freitag, 2026-10-09. |
| AW-02 | 2026-10-19 | **Lage- und Streuungsmaße in Strang 1:** Median und Interquartilsbereich wie in DEMI 3.6, ergänzt um das 90. Perzentil der Latenz. Für die Kosten wird zusätzlich der Mittelwert berichtet, weil er als variable Kosten je Ticket in Teilstudie B eingeht und sich Kosten über das Ticketvolumen aufsummieren. |
| AW-03 | 2026-10-19 | **Retrieval-Trefferquote:** Anteil der KB-gedeckten Tickets (n = 96), bei denen mindestens ein bzw. alle Belegartikel der Musterantwort unter den übergebenen Top-3 (und den Top-5-Kandidaten) waren. Ergänzt F2, das nur Retrieval-Fehler mit Folgen erfasst (kodierung/README.md, Limitationen). |
| AW-04 | 2026-10-26 | **Zweiseitige Tests:** Alle Tests zweiseitig mit α = 0,05, wie in der Poweranalyse (DEMI 1.4.5); die Richtung des Effekts wird angegeben. Eine Korrektur für multiples Testen sieht die DEMI nicht vor; sie wird nicht vorgenommen und in den Limitationen genannt. |
| AW-05 | 2026-10-26 | **Wilcoxon-Test und Effektstärke:** Nulldifferenzen werden ausgeschlossen (Verfahren nach Wilcoxon). Der p-Wert wird exakt berechnet, bedingt auf die beobachteten mittleren Ränge; das gilt auch bei Bindungen und wird einheitlich für H1, H2 und H3 verwendet. r = \|z\| / √N mit N = Anzahl aller Ticketpaare einschließlich Nulldifferenzen; z aus der Normalapproximation mit Bindungskorrektur. Einordnung nach Cohen (1988): 0,1 klein, 0,3 mittel, 0,5 groß. |
| AW-06 | 2026-10-26 | **H3, fehlende Werte:** Entwürfe ohne Sachaussage haben keine KB-Supportedness (DEMI 2.3); das Ticketpaar fällt aus (paarweiser Ausschluss). Die Zahl der Entwürfe ohne Sachaussage wird je Bedingung berichtet. |
| AW-07 | 2026-10-26 | **Bearbeitungszeit der Befragung (Sensitivitätsanalyse):** 12 von 36 Personen brauchten weniger als 5 Minuten (Median 13,4 Minuten, angekündigt waren etwa 20). Das sind weniger als 25 Sekunden je Entwurf für Anfrage, Antwort und sechs Urteile. Eine Ausschlussregel war nicht vorab festgelegt; die Hauptanalyse umfasst deshalb wie geplant alle vollständigen Teilnahmen. Die Grenze von 5 Minuten wurde nach Sichtung der Daten festgelegt und wird nur als Sensitivitätsanalyse berichtet (H2, ICC von Q6, H6, Vergleich nach Erfahrung). Eine relative Grenze von einem Drittel des Medians (4,5 Minuten) ergäbe fast dieselbe Gruppe (11 Personen). |
| AW-08 | 2026-10-26 | **Vergleich nach Erfahrung im Kundenservice:** Analyseeinheit ist die Person, weil die zwölf Urteile einer Person nicht unabhängig sind. Verglichen werden die mittlere Gesamtqualität (Q6) und der wahrgenommene RAG-Vorteil (Mittel Q6 RAG minus LLM-only) mit dem Mann-Whitney-U-Test; S4 „ja, aktuell“ und „ja, früher“ bilden die Gruppe mit Erfahrung. |
| AW-09 | 2026-10-26 | **H5, kleine Häufigkeiten:** Bei wenigen Fehlern liegen die erwarteten Häufigkeiten unter 5, sodass die Voraussetzung des Chi-Quadrat-Tests verletzt ist. Zusätzlich zum Chi-Quadrat-Test aus der DEMI wird der exakte Multinomialtest gegen Gleichverteilung berichtet; er ist in diesem Fall maßgeblich. |
| AW-10 | 2026-10-26 | **H6:** Primär Spearmans ρ zwischen Q1 (Mittel je Entwurf) und der referenzbasierten Korrektheit des Judge über alle 120 bewerteten Entwürfe (DEMI Tabelle 15). Ergänzend und als solche gekennzeichnet: Q6 mit Korrektheit, Q6 mit KB-Supportedness, Q2 mit Answer Relevance sowie ρ innerhalb jeder Bedingung, weil ein Zusammenhang über beide Bedingungen auch allein aus dem Bedingungsunterschied entstehen kann. Konfidenzintervalle per Bootstrap (10.000 Ziehungen, fester Seed). |
| AW-11 | 2026-10-26 | **ICC:** Varianzkomponenten für Entwurf, Person und Rest aus einem linearen gemischten Modell mit gekreuzten Zufallseffekten (REML), da das Blockdesign nicht vollständig gekreuzt ist (DEMI 2.4). ICC(2,3) wie in der DEMI für drei Urteile; 72 Entwürfe haben vier Urteile, für sie unterschätzt ICC(2,3) die Zuverlässigkeit des Mittelwerts leicht. Einordnung nach Koo und Li (2016). |
| B-01 | 2026-10-20 | **Annahmen vor der Entblindung festgelegt.** Alle Szenariowerte stehen fest, bevor Ergebnisse der Stränge 2 bis 4 angesehen werden (K-07). Die Qualitätsdifferenz aus Teilstudie A geht nicht als Parameter ein; einziger Messwert des Modells sind nach DEMI 3.5 die variablen Kosten je Ticket. Sie dient in der Diskussion dazu, einzuordnen, welches Szenario plausibel ist. |
| B-02 | 2026-10-20 | **Richtung der Pflegeannahmen.** DEMI Tabelle 14 nennt für KB-Pflege 2/5/10 h und für Monitoring 1/2/4 h je Monat ohne Zuordnung zu den Szenarien. Da „konservativ“ für ungünstige Annahmen steht, erhält das konservative Szenario den höchsten Aufwand (10 h, 4 h) und das optimistische den niedrigsten (2 h, 1 h). |
| B-03 | 2026-10-20 | **Personalkostensatz 33,20 € je Stunde:** Arbeitskosten je geleistete Stunde 2025 im Abschnitt N „Sonstige wirtschaftliche Dienstleistungen“, dem die Call Center (WZ 82.2) angehören (Destatis, Pressemitteilung Nr. 148 vom 29.04.2026; Jahresschätzung auf Basis der Arbeitskostenerhebung 2020). Abweichung von DEMI Tabelle 14 (Verdiensterhebung): Gesucht ist der Wert einer eingesparten Arbeitsstunde für den Arbeitgeber, also Bruttoverdienst einschließlich Lohnnebenkosten je tatsächlich geleistete Stunde. Die Verdiensterhebung weist nur Bruttoverdienste je bezahlte Stunde aus, eine Gliederung nach Call Centern ist nur über GENESIS-Online abrufbar. Kontrollwerte: Bruttostundenverdienst im Abschnitt N (Vollzeit, April 2025) 22,70 €, mit 29 € Lohnnebenkosten je 100 € Bruttoverdienst (2025) rund 29,28 €; Arbeitskosten im Abschnitt G „Handel“ (Serviceteam beim Händler selbst) 37,20 €. Beide liegen in der Sensitivitätsspanne von ±20 % (26,56 bis 39,84 €). Der Satz gilt in allen Szenarien und auch für die Stunden der KB-Pflege und des Monitorings. |
| B-04 | 2026-10-20 | **Hosting 10,69 € je Monat:** ein Cloud-Server für Qdrant, Anwendung und Reranker wie im Prototyp (`rag/docker-compose.yml`), Hetzner CX33 (4 vCPU, 8 GB RAM, 80 GB) für 8,49 € nach der Preisanpassung vom 15.06.2026, zuzüglich primärer IPv4-Adresse (0,50 €) und Backups (20 % des Serverpreises, 1,70 €); Standort Deutschland, Nettopreise, da ein Unternehmen die Vorsteuer abzieht. Ersetzt die Annahme einer kostenfreien Vektordatenbank (DEMI 3.5, E-02). Grenzen: Die Servergröße ist eine Annahme; Speicherbedarf und Latenz des Rerankers auf diesem Server wurden nicht gemessen; keine Hochverfügbarkeit; die Produktseite zeigte beim Abruf den Hinweis „currently unavailable“. Der Wert gilt in allen Szenarien. |
| B-05 | 2026-10-20 | **Variable Kosten je Ticket:** Mittelwert der Kosten je Anfrage der RAG-Bedingung aus Strang 1 (AW-02), automatisch aus `ergebnisse/strang1/kennzahlen.csv` gelesen; wie in DEMI 3.5 nur für unterstützte Tickets (Ticketvolumen × Adoptionsrate). Die Latenz wird im Vergleich mit einem Betrieb ohne System nicht von der Zeitersparnis abgezogen, weil die Annahmen zur Zeitersparnis aus Einsatzstudien abgeleitet sind, die Gesamteffekte im Betrieb messen. |
| B-06 | 2026-10-20 | **Break-even geschlossen berechnet:** Ticketvolumen = Fixkosten ÷ (Adoptionsrate × Deckungsbeitrag je unterstütztem Ticket), mit Deckungsbeitrag = (Zeitersparnis + Reduktion der Eskalationsquote × Zusatzzeit) ÷ 60 × Personalkostensatz − variable Kosten je Ticket. Da das Modell im Ticketvolumen linear ist, entspricht das Ergebnis der Zielwertsuche aus DEMI 3.5. Die Tabellenkalkulation enthält eine Kontrollzeile (Nettonutzen beim Break-even = 0) und eine Anleitung zur Zielwertsuche. |
| B-07 | 2026-10-20 | **Sensitivität:** One-at-a-time-Variation um ±20 % (DEMI 1.5) für zehn Parameter in jedem Szenario; Zielgröße ist der ROI, Rangfolge nach der Spannweite zwischen −20 % und +20 %, gleiche Spannweite ergibt denselben Rang. Die Fixkosten aus DEMI Tabelle 14 werden in Hosting, KB-Pflege und Monitoring aufgeteilt. Der Personalkostensatz wirkt zugleich auf den Nutzen und auf die Pflegekosten; Ticketvolumen und Adoptionsrate wirken nur als Produkt und daher gleich stark. |
| B-08 | 2026-10-20 | **Amortisationssicht (Ergänzung zur DEMI):** Das Modell enthält nur laufende Kosten; einmalige Kosten für Einführung, Integration und Schulung fehlen, und belastbare Beträge liegen nicht vor. Statt einen Betrag anzunehmen, wird die höchste Einmalinvestition ausgewiesen, die der monatliche Nettonutzen in 12, 24 bzw. 36 Monaten zurückverdient (Nettonutzen × Monate, ohne Abzinsung). *Ersetzt durch B-10 und B-12 (2026-11-26).* |
| B-09 | 2026-10-20 | **Schwelle RAG gegenüber LLM-only (Ergänzung zur DEMI):** zusätzliche Zeitersparnis je unterstütztem Ticket, die RAG gegenüber LLM-only erbringen muss, damit sich die Mehrkosten tragen. Mehrkosten = Hosting + KB-Pflege + unterstützte Tickets × (Kosten je Anfrage RAG − LLM-only). Monitoring fällt bei beiden Varianten an. Hosting wird vollständig RAG zugerechnet, obwohl auch LLM-only einen kleinen Anwendungsserver bräuchte. Hinzu kommt die gemessene Latenzdifferenz (Mittelwert der Differenzen je Ticket) als Wartezeit. Beide Festlegungen gehen zulasten von RAG. Die Schwelle wird in der Diskussion der Qualitätsdifferenz aus Teilstudie A gegenübergestellt. *Ersetzt durch B-15 (2026-11-26).* |
| B-10 | 2026-11-26 | **Überarbeitung nach der Leseprobe:** Auf Hinweis der Betreuerin erfasst das Modell zusätzlich einmalige Kosten (Entwicklung und Systemintegration, Aufbau der Knowledge Base, Schulung), Wartung und Weiterentwicklung, Qualitätssicherung, Prüf- und Korrekturaufwand der Servicekräfte und Fehlerfolgekosten. Zielgröße ist der ROI über 36 Monate einschließlich der einmaligen Kosten statt eines Monats-ROI ohne sie; dazu Amortisationsdauer und Break-even im Betrachtungszeitraum. Das mittlere Szenario heißt „praxisnah“ und stützt Entwicklung und Wartung auf Sekundärdaten (B-12). Abweichend von B-01 geht die Qualität aus Teilstudie A nun als Messwert ein (B-11). Die neuen Kostenarten und ihre Werte wurden nach Kenntnis der Ergebnisse festgelegt; die ursprünglichen Szenariowerte (B-02 bis B-05) bleiben unverändert. Die Bezeichnung „Monitoring“ wird zu „Qualitätssicherung (Stichprobenprüfung)“. |
| B-11 | 2026-11-26 | **Nutzenfaktor nach Howell et al. (2023):** Ein Entwurf wird übernommen, bearbeitet oder verworfen. Ein bearbeiteter spart 80 % der Zeit eines übernommenen (20 s statt 25 s), ein verworfener verursacht 20 % dieser Zeit als Mehraufwand (5 s). Zuordnung zum Korrektheitsurteil aus Strang 2: korrekt = übernommen, teilweise korrekt = bearbeitet, falsch = verworfen, sofern der Fehler bemerkt wird. Unbemerkte falsche Entwürfe (Anteil 10/5/2 %, Annahme) gelten als übernommen und verursachen Fehlerfolgekosten (B-13). Die Zeitersparnis aus B-02 gilt nun je übernommenem Entwurf; die Werte bleiben 0,5/1,5/3,0 min. Plausibilitätsprüfung: Bei 1.000 Tickets je Servicekraft und Monat und 160 h entspricht das einer Bearbeitungszeit von 9,6 min; die mittlere Netto-Zeitersparnis beträgt dann 4,0/11,7/23,3 % (Brynjolfsson et al., 2025: +15 % Produktivität; Xu et al., 2024: −28,6 % Bearbeitungszeit). |
| B-12 | 2026-11-26 | **Entwicklung und Wartung:** Howell et al. (2023, Tabelle 10) schätzen 3 Entwicklermonate für den Aufbau und 3 Entwicklermonate je Jahr für die Wartung eines Antwortvorschlagssystems. Diese Werte gelten im praxisnahen Szenario; konservativ +50 % (4,5), optimistisch −50 % (1,5). Ein Entwicklermonat = 160 h (20 Tage zu 8 h). Bewertung mit dem IT-Stundensatz von 90 € (Median Software- und Webentwicklung, freelancermap, Pressemitteilung vom 23.07.2026, Freelancer-Kompass 2026; netto). Das PDF des Freelancer-Kompass nennt auf S. 33 91 € ohne Angabe, ob Mittelwert oder Median; verwendet wird der ausdrücklich als Median bezeichnete Wert. Howell et al. beziehen sich auf ein selbst trainiertes Modell; für eine API-basierte Lösung ist der Wartungsaufwand eher eine Obergrenze. |
| B-13 | 2026-11-26 | **Fehlerfolgekosten:** Jeder unbemerkt übernommene falsche Entwurf verursacht einen Folgekontakt (20/15/10 min zum Personalkostensatz). Enthält er eine falsche Sachauskunft statt einer Rückfrage oder Enthaltung (Strang 2 falsch und Strang 4 C3 = nein; RAG 13, LLM-only 5 von je 120), fällt zusätzlich eine Kulanz an: konservativ 39 € (Speditionspauschale DE), praxisnah 4,95 € (Standardversand DE), optimistisch 0 € (Firmensteckbrief). Begründung, dass Unternehmen für falsche Chatbot-Auskünfte einstehen: Moffatt v. Air Canada, 2024 BCCRT 149. |
| B-14 | 2026-11-26 | **Aufbau der Knowledge Base und Schulung:** 40 Artikel zu 2/1/0,5 h zum Personalkostensatz. Schulung 8/4/2 h je Servicekraft; die Zahl der Servicekräfte ergibt sich aus 1.000 Tickets je Servicekraft und Monat (Annahme). Qualitätssicherung und KB-Pflege bleiben bei den Werten aus B-02. |
| B-15 | 2026-11-26 | **Vergleich B (RAG gegenüber LLM-only), ersetzt B-09:** Mehrnutzen = Differenz der Nutzenfaktoren × Zeitersparnis plus Differenz der Fehlerfolgekosten. Mehrkosten = ein Drittel von Entwicklung und Wartung (Indexierung, Vektorsuche, Reranking; Annahme), Aufbau und Pflege der Knowledge Base, Hosting, höhere Tokenkosten und Wartezeit durch die gemessene Latenzdifferenz. Schulung, Qualitätssicherung und Eskalationseffekt gelten für beide gleich und entfallen; das geht zulasten von RAG, falls LLM-only keinen Eskalationseffekt erzielt. |
| B-16 | 2026-11-26 | **Sensitivität:** One-at-a-time ±20 % für 21 Parameter, Zielgröße ROI über 36 Monate; nicht variiert werden die Anteile der Korrektheitsurteile, der Betrachtungszeitraum, die Zahl der Artikel, die Stunden je Personenmonat und die nur in Vergleich B verwendeten Parameter. Hosting wird als Summe variiert. Ticketvolumen und Adoptionsrate wirken nicht mehr exakt gleich, weil die Schulungskosten vom Ticketvolumen abhängen. |
