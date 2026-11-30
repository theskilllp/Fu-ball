# Fußball-KI V3
1. Alle Dateien inklusive .github/workflows/update.yml ins Repository hochladen (ZIP vorher entpacken). Bei Browser-Upload den Workflow ggf. über Add file > Create new file mit dem vollständigen Pfad separat anlegen.
2. Settings > Secrets and variables > Actions > New repository secret: Name API_FOOTBALL_KEY, Wert eigener API-Schlüssel.
3. Actions > Prognosen aktualisieren > Run workflow. Bei Schreibfehlern Settings > Actions > General > Workflow permissions prüfen.
4. Nach erfolgreichem Lauf sollte predictions.json im Repository erscheinen.
5. https://share.streamlit.io/ öffnen, GitHub verbinden, Repository und Branch auswählen, Main file path app.py, Deploy.
Der Workflow läuft täglich um 05:17 UTC (Verzögerungen möglich). Die App benötigt keinen API-Schlüssel. Private Repositories können zusätzliche Freigaben erfordern.
Modell: zeitgewichtetes Poisson-Modell mit geschrumpften Heim-/Auswärtsraten, Top 5 exakte Ergebnisse. Keine xG-, Verletzungs- oder Aufstellungsdaten, keine validierte Trefferquote. API-Zugriff auf aktuelle und historische Saisons ist tarifabhängig. Bis zu 15 API-Anfragen pro Lauf. Bei vollständigem API-Ausfall bleibt die letzte Datei erhalten. Teilfehler werden angezeigt. Keine Live-Tests mit API-Schlüssel durchgeführt.
