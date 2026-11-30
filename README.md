# Fußball-KI V4
Kostenlose Daten: football-data.org, aktuelle Saison, fünf Ligen.
1. Kostenlos registrieren: https://www.football-data.org/client/register
2. GitHub Settings > Secrets and variables > Actions: FOOTBALL_DATA_KEY anlegen.
3. update.py und app.py ersetzen; .github/workflows/update.yml am richtigen Pfad ersetzen.
4. Actions > Prognosen aktualisieren > Run workflow.
5. Streamlit: https://share.streamlit.io/ öffnen, Repository, main, app.py wählen.
Modell: zeitgewichtetes Poisson-Modell, aktuelle Saison; mindestens 30 abgeschlossene Ligaspiele nötig. Keine Ergebnisgarantie. Daten können verzögert sein.
