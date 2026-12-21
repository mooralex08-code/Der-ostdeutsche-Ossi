# NEXUS CONTROL 1.0.4

## GitHub
ZIP in einen leeren Ordner entpacken. Den gesamten Inhalt vor dem ersten Start über Add file → Upload files hochladen. index.html und nexus.py müssen direkt oben im Repository erscheinen. Commit changes wählen. GitHub Pages veröffentlicht beim nächsten Push in den konfigurierten Branch automatisch. Unter Settings → Pages kann entweder / (root) oder /docs ausgewählt werden. Beide enthalten dieselbe eigenständige Startseite.

## Gaming-PC
Alten NEXUS-Dienst beenden. Im neuen Ordner START-NEXUS.bat doppelklicken oder auf macOS/Linux sh start-unix.sh ausführen. Python 3.10–3.13 erforderlich. Der Browser öffnet das lokale Panel automatisch. Terminal während der Nutzung geöffnet lassen. Die Oberfläche ist direkt in nexus.py enthalten. Alte static-Dateien werden nicht benötigt. Optionales Setup und Tailscale stehen in INSTALLATION.md.

## Tablet
Auf dem PC NEXUS starten und gemäß INSTALLATION.md Tailscale Serve einrichten. Die private HTTPS-Adresse auf dem Tablet in die GitHub-Startseite eingeben. Auf dem eigenen Gerät das Häkchen zum automatischen Öffnen setzen und verbinden. Beim nächsten Besuch öffnet sich die gespeicherte Adresse nach vier Sekunden. Über „Hier bleiben“ oder den URL-Zusatz #setup lässt sich die automatische Weiterleitung abschalten. Der Browser muss lokalen Speicher erlauben. GitHub bekommt keinen Zugangscode. Das Panel öffnet sich auch direkt über die private HTTPS-Adresse, unabhängig von GitHub.

## Tests
python -m unittest discover -s tests -p test_link.py -v
