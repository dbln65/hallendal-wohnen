# Teilstudie B: ROI/TCO-Modell (überarbeitete Fassung)

Erzeugt mit `auswertung/teilstudie_b.py` am 2026-11-26. **Alle Werte sind Modellergebnisse und keine empirischen Messwerte.** Gemessen sind nur die variablen Kosten je Ticket, die Latenzdifferenz (Strang 1) und die Verteilung der Korrektheitsurteile (Strang 2). Beträge netto.

## Eingangsgrößen

| Parameter | Einheit | Typ | konservativ | praxisnah | optimistisch |
| --- | --- | --- | --- | --- | --- |
| Ticketvolumen je Monat | Tickets | Annahme | 2.000 | 10.000 | 30.000 |
| Adoptionsrate | Anteil der Tickets | Annahme | 40 % | 60 % | 80 % |
| Zeitersparnis je übernommenem Entwurf | min | Annahme | 0,5 | 1,5 | 3,0 |
| Zeitersparnis bei bearbeitetem Entwurf (Anteil an t) | Anteil | Sekundärdaten | 80 % | 80 % | 80 % |
| Mehraufwand bei verworfenem Entwurf (Anteil an t) | Anteil | Sekundärdaten | 20 % | 20 % | 20 % |
| Anteil korrekter Entwürfe (RAG) | Anteil | Messwert | 54,2 % | 54,2 % | 54,2 % |
| Anteil teilweise korrekter Entwürfe (RAG) | Anteil | Messwert | 29,2 % | 29,2 % | 29,2 % |
| Anteil falscher Entwürfe (RAG) | Anteil | Messwert | 16,7 % | 16,7 % | 16,7 % |
| Anteil falscher Entwürfe mit falscher Sachauskunft (RAG) | Anteil | Messwert | 10,8 % | 10,8 % | 10,8 % |
| Anteil korrekter Entwürfe (LLM-only) | Anteil | Messwert | 3,3 % | 3,3 % | 3,3 % |
| Anteil teilweise korrekter Entwürfe (LLM-only) | Anteil | Messwert | 39,2 % | 39,2 % | 39,2 % |
| Anteil falscher Entwürfe (LLM-only) | Anteil | Messwert | 57,5 % | 57,5 % | 57,5 % |
| Anteil falscher Entwürfe mit falscher Sachauskunft (LLM-only) | Anteil | Messwert | 4,2 % | 4,2 % | 4,2 % |
| Anteil unbemerkt übernommener falscher Entwürfe | Anteil | Annahme | 10 % | 5 % | 2 % |
| Reduktion der Eskalationsquote | Prozentpunkte | Annahme | 0,0 % | 2,0 % | 5,0 % |
| Zusatzzeit je Eskalation | min | Annahme | 10 | 15 | 20 |
| Personalkostensatz Kundenservice | €/h | Sekundärdaten | 33,20 | 33,20 | 33,20 |
| IT-Stundensatz (Software- und Webentwicklung) | €/h | Sekundärdaten | 90,00 | 90,00 | 90,00 |
| Arbeitsstunden je Personenmonat | h | Annahme | 160 | 160 | 160 |
| Entwicklung und Systemintegration | Entwicklermonate | Annahme | 4,5 | 3,0 | 1,5 |
| Artikel der Knowledge Base | Artikel | Datenbasis | 40 | 40 | 40 |
| Aufwand je Artikel beim Aufbau der Knowledge Base | h | Annahme | 2,0 | 1,0 | 0,5 |
| Tickets je Servicekraft und Monat | Tickets | Annahme | 1.000 | 1.000 | 1.000 |
| Schulung je Servicekraft | h | Annahme | 8 | 4 | 2 |
| Wartung und Weiterentwicklung | Entwicklermonate je Jahr | Annahme | 4,5 | 3,0 | 1,5 |
| Aufwand KB-Pflege | h/Monat | Annahme | 10 | 5 | 2 |
| Aufwand Qualitätssicherung (Stichprobenprüfung) | h/Monat | Annahme | 4 | 2 | 1 |
| Serverpreis Hetzner CX33 (4 vCPU, 8 GB RAM, 80 GB) | €/Monat | Sekundärdaten | 8,49 | 8,49 | 8,49 |
| Primäre IPv4-Adresse | €/Monat | Sekundärdaten | 0,50 | 0,50 | 0,50 |
| Backup-Aufschlag | Anteil am Serverpreis | Sekundärdaten | 20 % | 20 % | 20 % |
| Variable Kosten je Ticket (RAG) | € | Messwert | 0,000635 | 0,000635 | 0,000635 |
| Bearbeitungszeit eines Folgekontakts | min | Annahme | 20 | 15 | 10 |
| Kulanz je unbemerkter falscher Sachauskunft | € | Annahme | 39,00 | 4,95 | 0,00 |
| Betrachtungszeitraum | Monate | Annahme | 36 | 36 | 36 |
| RAG-spezifischer Anteil an Entwicklung und Wartung | Anteil | Annahme | 33 % | 33 % | 33 % |
| Variable Kosten je Ticket (LLM-only) | € | Messwert | 0,000322 | 0,000322 | 0,000322 |
| Latenzdifferenz RAG minus LLM-only | s | Messwert | 1,02 | 1,02 | 1,02 |

Anzahl Urteile RAG: {'korrekt': 65, 'teilweise': 35, 'falsch': 20, 'falsch_ohne_rueckfrage': 13, 'n': 120}; LLM-only: {'korrekt': 4, 'teilweise': 47, 'falsch': 69, 'falsch_ohne_rueckfrage': 5, 'n': 120}.

## Vergleich A: RAG-gestütztes Agent-Assist gegenüber Kundenservice ohne KI

| Größe | konservativ | praxisnah | optimistisch |
| --- | --- | --- | --- |
| Unterstützte Tickets | 800 | 6.000 | 24.000 |
| Nutzenfaktor RAG (qualitätsgewichtet) | 0,762 | 0,752 | 0,746 |
| Nutzen aus Zeitersparnis (netto nach Prüfung und Korrektur) | 168,58 € | 3.743,30 € | 29.707,36 € |
| Nutzen aus vermiedenen Eskalationen | 0,00 € | 996,00 € | 13.280,00 € |
| Nutzen gesamt | 168,58 € | 4.739,30 € | 42.987,36 € |
| Wartung und Weiterentwicklung | 5.400,00 € | 3.600,00 € | 1.800,00 € |
| KB-Pflege | 332,00 € | 166,00 € | 66,40 € |
| Qualitätssicherung | 132,80 € | 66,40 € | 33,20 € |
| Hosting (Server, IPv4, Backup) | 10,69 € | 10,69 € | 10,69 € |
| Variable Kosten (Tokens, Embeddings) | 0,51 € | 3,81 € | 15,24 € |
| Kosten je Folgekontakt | 11,07 € | 8,30 € | 5,53 € |
| Fehlerfolgekosten (Folgekontakte und Kulanz) | 485,56 € | 575,88 € | 442,67 € |
| Laufende Kosten gesamt | 6.361,55 € | 4.422,77 € | 2.368,19 € |
| Laufender Nettonutzen | −6.192,97 € | 316,53 € | 40.619,17 € |
| Entwicklung und Systemintegration (einmalig) | 64.800,00 € | 43.200,00 € | 21.600,00 € |
| Aufbau der Knowledge Base (einmalig) | 2.656,00 € | 1.328,00 € | 664,00 € |
| Zu schulende Servicekräfte | 2,0 | 10,0 | 30,0 |
| Schulung (einmalig) | 531,20 € | 1.328,00 € | 1.992,00 € |
| Einmalige Kosten gesamt | 67.987,20 € | 45.856,00 € | 24.256,00 € |
| Nutzen im Betrachtungszeitraum | 6.068,96 € | 170.614,80 € | 1.547.544,96 € |
| Kosten im Betrachtungszeitraum (TCO) | 297.003,05 € | 205.075,80 € | 109.510,88 € |
| Nettonutzen im Betrachtungszeitraum | −290.934,09 € | −34.461,00 € | 1.438.034,08 € |
| Modellierter ROI im Betrachtungszeitraum | −98,0 % | −16,8 % | 1.313,1 % |
| Amortisationsdauer der einmaligen Kosten | keine | 144,9 | 0,6 |
| Deckungsbeitrag je unterstütztem Ticket | −0,3969 | 0,6933 | 1,7721 |
| Break-even-Ticketvolumen im Betrachtungszeitraum | nicht erreichbar | 12.322 | 1.787 |
| Break-even beim angenommenen Volumen erreicht | nein | nein | ja |
| Kontrolle: Nettonutzen beim Break-even-Volumen (soll 0) | – | 0,00 € | −0,00 € |

## Plausibilitätsprüfung

| Größe | konservativ | praxisnah | optimistisch |
| --- | --- | --- | --- |
| Implizite Bearbeitungszeit je Ticket ohne KI | 9,6 | 9,6 | 9,6 |
| Zeitersparnis je übernommenem Entwurf in % der Bearbeitungszeit | 5,2 % | 15,6 % | 31,2 % |
| Mittlere Netto-Zeitersparnis je unterstütztem Ticket in % der Bearbeitungszeit | 4,0 % | 11,7 % | 23,3 % |
| Nutzen in % der Personalkosten des Serviceteams | 1,6 % | 8,9 % | 27,0 % |

## Vergleich B: RAG gegenüber LLM-only

| Größe | konservativ | praxisnah | optimistisch |
| --- | --- | --- | --- |
| Nutzenfaktor LLM-only (qualitätsgewichtet) | 0,301 | 0,266 | 0,245 |
| Mehrnutzen aus Zeitersparnis | 102,03 € | 2.417,79 € | 19.927,97 € |
| Vermiedene Fehlerfolgekosten | 153,51 € | 917,75 € | 1.084,53 € |
| Mehrnutzen RAG gesamt | 255,55 € | 3.335,54 € | 21.012,50 € |
| RAG-Anteil an Wartung und Weiterentwicklung | 1.800,00 € | 1.200,00 € | 600,00 € |
| Mehrkosten Tokens und Embeddings | 0,25 € | 1,88 € | 7,50 € |
| Wartezeit durch längere Antwortzeit | 7,53 € | 56,48 € | 225,92 € |
| Laufende Mehrkosten RAG gesamt | 2.150,47 € | 1.435,05 € | 910,52 € |
| Einmalige Mehrkosten RAG | 24.256,00 € | 15.728,00 € | 7.864,00 € |
| Laufender Netto-Mehrnutzen | −1.894,92 € | 1.900,49 € | 20.101,98 € |
| Amortisationsdauer der einmaligen Mehrkosten | keine | 8,3 | 0,4 |
| ROI der Mehrinvestition im Betrachtungszeitraum | −91,0 % | 78,2 % | 1.761,2 % |

## Sensitivität (One-at-a-time, ±20 %)

Rangfolge nach der Spannweite des ROI im Betrachtungszeitraum; alle übrigen Parameter auf dem Szenariowert. Pp. = Prozentpunkte.

| konservativ | praxisnah | optimistisch |
| --- | --- | --- |
| 1. Zeitersparnis je übernommenem Entwurf (0,8 Pp.) | 1. Adoptionsrate (30 Pp.) | 1. Adoptionsrate (481 Pp.) |
| 2. Adoptionsrate (0,8 Pp.) | 2. Ticketvolumen (30 Pp.) | 2. Ticketvolumen (470 Pp.) |
| 3. Ticketvolumen (0,8 Pp.) | 3. Personalkostensatz (29 Pp.) | 3. IT-Stundensatz (457 Pp.) |
| 4. Personalkostensatz (0,7 Pp.) | 4. IT-Stundensatz (29 Pp.) | 4. Personalkostensatz (452 Pp.) |
| 5. IT-Stundensatz (0,7 Pp.) | 5. Zeitersparnis je übernommenem Entwurf (26 Pp.) | 5. Zeitersparnis je übernommenem Entwurf (391 Pp.) |
| 6. Wartung und Weiterentwicklung (0,5 Pp.) | 6. Wartung und Weiterentwicklung (21 Pp.) | 6. Wartung und Weiterentwicklung (339 Pp.) |
| 7. Ersparnis bei bearbeitetem Entwurf (0,3 Pp.) | 7. Ersparnis bei bearbeitetem Entwurf (8,2 Pp.) | 7. Reduktion der Eskalationsquote (175 Pp.) |
| 8. Entwicklung und Integration (0,2 Pp.) | 8. Entwicklung und Integration (7,0 Pp.) | 7. Zusatzzeit je Eskalation (175 Pp.) |
| 9. Kulanz je falscher Sachauskunft (0,0 Pp.) | 9. Reduktion der Eskalationsquote (7,0 Pp.) | 9. Ersparnis bei bearbeitetem Entwurf (122 Pp.) |
| 10. Aufwand KB-Pflege (0,0 Pp.) | 9. Zusatzzeit je Eskalation (7,0 Pp.) | 10. Entwicklung und Integration (112 Pp.) |
| 11. Mehraufwand bei verworfenem Entwurf (0,0 Pp.) | 11. Anteil unbemerkter Fehler (3,0 Pp.) | 11. Bearbeitungszeit Folgekontakt (82 Pp.) |
| 12. Anteil unbemerkter Fehler (0,0 Pp.) | 12. Bearbeitungszeit Folgekontakt (2,4 Pp.) | 12. Anteil unbemerkter Fehler (80 Pp.) |
| 13. Bearbeitungszeit Folgekontakt (0,0 Pp.) | 13. Mehraufwand bei verworfenem Entwurf (1,1 Pp.) | 13. Mehraufwand bei verworfenem Entwurf (17 Pp.) |
| 14. Aufwand Qualitätssicherung (0,0 Pp.) | 14. Aufwand KB-Pflege (1,0 Pp.) | 14. Aufwand KB-Pflege (12 Pp.) |
| 15. Aufwand je KB-Artikel (0,0 Pp.) | 15. Kulanz je falscher Sachauskunft (0,9 Pp.) | 15. Tickets je Servicekraft (11 Pp.) |
| 16. Tickets je Servicekraft (0,0 Pp.) | 16. Aufwand Qualitätssicherung (0,4 Pp.) | 16. Schulung je Servicekraft (10 Pp.) |
| 17. Schulung je Servicekraft (0,0 Pp.) | 17. Tickets je Servicekraft (0,2 Pp.) | 17. Aufwand Qualitätssicherung (6,2 Pp.) |
| 18. Hostingkosten (0,0 Pp.) | 18. Aufwand je KB-Artikel (0,2 Pp.) | 18. Aufwand je KB-Artikel (3,4 Pp.) |
| 19. Variable Kosten je Ticket (0,0 Pp.) | 18. Schulung je Servicekraft (0,2 Pp.) | 19. Variable Kosten je Ticket (2,8 Pp.) |
| 20. Reduktion der Eskalationsquote (0,0 Pp.) | 20. Hostingkosten (0,1 Pp.) | 20. Hostingkosten (2,0 Pp.) |
| 20. Zusatzzeit je Eskalation (0,0 Pp.) | 21. Variable Kosten je Ticket (0,0 Pp.) | 21. Kulanz je falscher Sachauskunft (0,0 Pp.) |

Praxisnahes Szenario im Einzelnen:

| Parameter | ROI bei −20 % | ROI bei +20 % | Spannweite (Pp.) |
| --- | --- | --- | --- |
| Adoptionsrate | −32,1 % | −2,2 % | 30 |
| Ticketvolumen | −32,0 % | −2,3 % | 30 |
| Personalkostensatz | −31,7 % | −2,6 % | 29 |
| IT-Stundensatz | 0,1 % | −28,8 % | 29 |
| Zeitersparnis je übernommenem Entwurf | −29,9 % | −3,7 % | 26 |
| Wartung und Weiterentwicklung | −4,8 % | −26,1 % | 21 |
| Ersparnis bei bearbeitetem Entwurf | −20,9 % | −12,7 % | 8,2 |
| Entwicklung und Integration | −13,1 % | −20,2 % | 7,0 |
| Reduktion der Eskalationsquote | −20,3 % | −13,3 % | 7,0 |
| Zusatzzeit je Eskalation | −20,3 % | −13,3 % | 7,0 |
| Anteil unbemerkter Fehler | −15,3 % | −18,3 % | 3,0 |
| Bearbeitungszeit Folgekontakt | −15,6 % | −18,0 % | 2,4 |
| Mehraufwand bei verworfenem Entwurf | −16,3 % | −17,4 % | 1,1 |
| Aufwand KB-Pflege | −16,3 % | −17,3 % | 1,0 |
| Kulanz je falscher Sachauskunft | −16,3 % | −17,3 % | 0,9 |
| Aufwand Qualitätssicherung | −16,6 % | −17,0 % | 0,4 |
| Tickets je Servicekraft | −16,9 % | −16,7 % | 0,2 |
| Aufwand je KB-Artikel | −16,7 % | −16,9 % | 0,2 |
| Schulung je Servicekraft | −16,7 % | −16,9 % | 0,2 |
| Hostingkosten | −16,8 % | −16,8 % | 0,1 |
| Variable Kosten je Ticket | −16,8 % | −16,8 % | 0,0 |

![break_even.png](break_even.png)

![tornado.png](tornado.png)

![tornado_mittel.png](tornado_mittel.png)
