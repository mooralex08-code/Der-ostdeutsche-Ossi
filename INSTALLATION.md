# NEXUS CONTROL – Installation und Einrichtung

## 1. PC vorbereiten

- Windows 10/11: Python 3.10–3.13 installieren, Startdatei anklicken.
- macOS: Python installieren; Terminal im Ordner, `sh start-unix.sh`. AppleScript kann beim ersten Zugriff auf Spotify eine Berechtigung unter Datenschutz & Sicherheit > Automation verlangen.
- Linux: Python 3.10+ installieren; für optionale virtuelle Umgebung ggf. python3-venv. Auf Ubuntu/Debian für Desktop-Audio und Links: `sudo apt install playerctl pulseaudio-utils xdg-utils`. Andere Distributionen haben eigene Paketmanager. PipeWire benötigt die PulseAudio-kompatible Schnittstelle.
- Starte niemals als root/Administrator. Ein angemeldeter Desktop und laufende Programme sind nötig. Der PC darf beim Fernzugriff nicht schlafen/aus sein.
- Ältere Betriebssysteme/Browser sind nicht garantiert.

## 2. Ein einziges Panel öffnen

Am PC in Chrome, Edge, Firefox oder Safari den lokalen Link öffnen: http://127.0.0.1:8765. Der zufällige Zugangscode erscheint im Terminal. Auf dem Tablet nach Schritt 3 denselben Zugangscode eingeben.

- Tippe eine Kachel für eine Aktion am PC.
- „Bearbeiten“ aktiviert Umordnen per Ziehen von der Kachelfläche oder per Pfeiltasten. Der kleine Stift öffnet den Editor. Änderungen werden sofort am PC gespeichert.
- „＋ Button“ ergänzt Kacheln. Bei einem Makro zuerst die Einzelaktionen anlegen, dann im Makro auswählen.
- Die Vollbild-Taste ⛶ funktioniert in Browsern mit Fullscreen-API. iPad/iPhone Safari: Teilen > Zum Home-Bildschirm; das Panel kann als App-Verknüpfung geöffnet werden, ohne zusätzliche Tablet-App außer dem VPN.
- Kein Offline-Modus: ohne Verbindung zum Host gibt es keine PC-Steuerung.

## 3. Sicheres WLAN + unterwegs (empfohlen, kostenloser persönlicher VPN-Tarif)

Die einfachste sichere Variante nutzt [Tailscale](https://tailscale.com/download) sowohl im Heim-WLAN als auch unterwegs. Tailscale Personal bietet einen Gratis-Tarif für private Nutzung (siehe [Tarife](https://tailscale.com/pricing)).

1. Tailscale auf dem PC und auf dem Tablet/Handy installieren.
2. Beide Geräte mit deinem eigenen Tailscale-Konto verbinden. Die Geräte müssen in deinem privaten Tailnet liegen.
3. NEXUS starten. Auf dem PC im Terminal ausführen:
   ```sh
   tailscale serve --bg 8765
   ```
   Unter Windows ggf. PowerShell öffnen; falls `tailscale` nicht im PATH liegt, das installierte CLI gemäß Herstelleranleitung verwenden.
4. Falls Tailscale danach zum Aktivieren von HTTPS in deinem Tailnet auffordert, dem offiziellen Link folgen. Die App liefert dann eine HTTPS-Adresse mit deiner Tailscale-Domain. Mit `tailscale serve status` kannst du sie erneut anzeigen.
5. Öffne genau diese HTTPS-Adresse auf dem Tablet im Browser. Das funktioniert im heimischen WLAN und auch über Mobilfunk/anderes WLAN, solange beide Geräte verbunden sind.
6. Vertraue nur deinen eigenen Geräten; prüfe Zugriffsregeln im Tailnet.

Keine öffentliche Portfreigabe am Router einrichten, kein Tailscale Funnel einsetzen, den Host nicht als öffentliches Webhosting betreiben. Du kannst Serve mit `tailscale serve reset` abschalten (beendet auch andere Serve-Konfigurationen dieses Gerätes).

Offizielle Anleitung: https://tailscale.com/docs/reference/tailscale-cli/serve

### Alternative für erfahrene Nutzer: direktes WLAN ohne VPN

Du brauchst ein TLS-Zertifikat und dessen privaten Schlüssel für einen bekannten DNS-Namen oder die LAN-IP, dem dein Tablet vertraut. Beispiel (Host/IP/Zertifikat ersetzen):

```sh
python3 nexus.py --bind 192.168.1.20 --port 8765 --cert server.crt --key server.key --host-header 192.168.1.20:8765
```

Auf dem Tablet `https://192.168.1.20:8765` öffnen. Das Zertifikat muss genau diesen Namen/diese IP abdecken. Nur den LAN-Zugriff über die Host-Firewall zulassen. Keine Zertifikatsprüfung umgehen. Die Zertifikatsgenerierung/-verteilung ist nicht automatisiert. Standardmäßig ist NEXUS nur an 127.0.0.1 gebunden; unverschlüsseltes LAN-HTTP ist bewusst nicht verfügbar.

## 4. Spiele / Programme

- Windows: Im Explorer Rechtsklick auf die EXE oder Verknüpfung > Pfad kopieren. Anführungszeichen entfernen. Z. B. `C:\Games\Game\Game.exe`.
- macOS: z. B. `/Applications/Discord.app`.
- Linux: z. B. `/usr/bin/firefox`. Bei einem Ordner oder einer Datei öffnet der PC seine zugeordnete Anwendung.
- Steam: Button Typ Webseite/Launcher, z. B. `steam://rungameid/730` (Spiel-ID entsprechend ersetzen; installiertes Steam und Spiel/Lizenz erforderlich).
- Epic/Riot/andere Launcher: vorhandene lokale Startverknüpfung oder vom jeweiligen Launcher unterstützten Startlink verwenden. Nicht alle Launcher erlauben dieselben Startmechanismen.
- YouTube/Twitch: URL-Button öffnet Webseite im PC-Browser. Bei Bedarf dort anmelden.
- Kein beliebiges Terminal-Scripting oder Umgehen von Anti-Cheat/DRM. Das Programm muss regulär startbar sein.

## 5. Spotify und PC-Audio

- Spotify am PC starten und Musik abspielen. Unter Windows werden Standard-Medientasten gesendet; Windows bestimmt, welcher aktive Player die Eingaben erhält (Spotify oder eine andere Medien-App). Kein direkter Spotify-API-Zugriff, kein Premium für diese Steuerungsart erforderlich. Bei Web-Spotify hängt es vom Browser ab.
- macOS: Spotify-Desktop-App und Automationsrechte. Linux: MPRIS-kompatibler Spotify-Client/playerctl. Ohne Spotify wird unter Linux ein verfügbarer Player gewählt.
- Lauter/leiser/stumm beziehen sich auf das Systemausgabegerät. Linux benutzt pactl; macOS AppleScript; Windows Medientasten.
- Windows-Systemmikrofon erfordert pycaw/comtypes aus den optionalen Paketen. macOS setzt Eingangslautstärke auf 0 und stellt den vorherigen gespeicherten Wert wieder her (kein Hardware-Mute). Linux nutzt das Default-Source-Mute. Bei nicht unterstützten Treibern OBS-Quellen-Mute verwenden.
- Keine Titeldaten/Cover oder genaue Lautstärkeanzeige integriert; die Oberfläche behauptet keinen Zustand, den sie nicht ausliest.

## 6. OBS Studio

1. Optionales Setup-Skript ausführen (installiert obsws-python und weitere Zusatzpakete). NEXUS neu starten.
2. OBS Studio 28+ starten. Unter Werkzeuge > WebSocket-Server-Einstellungen den WebSocket aktivieren, Authentifizierung eingeschaltet lassen und Passwort setzen.
3. Im NEXUS-Panel ⚙ > OBS WebSocket Port (typisch 4455) und Passwort speichern.
4. „Verbinden“ zeigt Szenen, aktive Szene und Audioquellen. Tippe auf die gewünschte Szene/Quelle. Eingangs-Buttons schalten Mute um; je nach OBS-Input kann die Aktion ungültig sein.
5. Stream/Aufnahme verlangen eine Bestätigung; die Kacheln schalten tatsächliche OBS-Ausgaben um, wenn OBS konfiguriert ist. Der Live-/Aufnahmestatus wird vom OBS-Host gelesen und bei bestehender Verbindung regelmäßig aktualisiert.
6. Eigene OBS-Szenen-Buttons: Aktion „Szene wechseln“ und den exakten OBS-Szenennamen eintragen. Analog für Mikrofonquellen.

OBS nur auf demselben PC; WebSocket-Port nicht öffentlich freigeben. Ein erfolgreiches Umschalten bedeutet nicht automatisch, dass Twitch den Stream empfangen hat.

## 7. Twitch-API (optional)

Das Öffnen des Creator Dashboards funktioniert ohne API-Token. Für Chat und Streamtitel brauchst du eigene Twitch-Autorisierung.

1. In der offiziellen [Twitch Developer Console](https://dev.twitch.tv/console/apps) eine eigene Anwendung registrieren. Entsprechend der Twitch-CLI-Anleitung als Redirect-URL `http://localhost:3000` hinzufügen.
2. [Offizielle Twitch CLI](https://dev.twitch.tv/docs/cli/) installieren.
3. Im Terminal `twitch configure` starten und Client ID / Client Secret deiner App nur lokal eingeben.
4. Benutzer-Token anfordern:
   ```sh
   twitch token -u -s "user:write:chat channel:manage:broadcast"
   ```
   In Twitch anmelden und Zustimmung erteilen. Access-Token (nicht Refresh-Token, nicht Client Secret) kopieren.
5. NEXUS > ⚙ > Twitch-Konto > Token prüfen & speichern.
6. Chat-Nachricht / Streamtitel im Panel antippen, Text eingeben und senden. Standardziel ist der eigene Kanal des autorisierten Kontos. Bei Shared Chat gelten Twitch-Regeln.
7. Wenn der Token abläuft, erneut erzeugen und ersetzen. Automatische Token-Erneuerung ist noch nicht integriert. Zum Widerrufen die Twitch-Konto-Verbindungen oder offizielle CLI verwenden; „Trennen“ löscht nur den lokal gespeicherten Token.

Quellen: https://dev.twitch.tv/docs/cli/token-command/ · https://dev.twitch.tv/docs/api/reference/chat · https://dev.twitch.tv/docs/api/reference/channels

## 8. Soundboard & Makros

- Soundboard: „＋ Button“ > Soundboard > absolute lokale WAV-Datei (empfohlen). Ausgabe erfolgt über das normale PC-Audiogerät, nicht automatisch als Mikrofon. Zum Streamen OBS-Desktop-Audio oder passendes Audio-Routing verwenden.
- Weitere Formate hängen vom Betriebssystem und optionalen pygame-Paket ab. Keine Audio-Aufnahme oder virtuelle Audio-Treiber enthalten.
- Makro: wähle bis zu acht zuvor erstellte Buttons in Reihenfolge; Wiederholungen sind möglich. Verschachtelte Makros sind begrenzt, Zyklen werden blockiert. Maximaltiefe und Gesamtschrittzahl schützen vor Endlosschleifen.
- Makros starten Aktionen nacheinander (kurze Pause zwischen Befehlen), warten jedoch nicht darauf, dass gestartete Spiele vollständig geladen sind. Für Twitch-Makros einen festen Text im betreffenden Button speichern. Makros mit Stream-/Aufnahme-/Chat-Aktionen können echte externe Auswirkungen haben und verlangen eine Bestätigung.

## 9. Automatischer Start (optional)

Windows: Win+R > `shell:startup` > eine Verknüpfung auf `start-windows.bat` ablegen. Das Terminal zeigt den Code und muss offen bleiben.
macOS: Systemeinstellungen > Allgemein > Anmeldeobjekte: ein eigenes Startobjekt/Terminal-Skript für `start-unix.sh` einrichten.
Linux: Desktop-Autostart mit einem absoluten Pfad zu `start-unix.sh` einrichten (Desktop-Umgebung abhängig).
Keine automatische Systemdienst-Installation, da Medien- und Desktop-Aktionen das angemeldete Benutzerkonto benötigen.

## 10. Fehlerbehebung

- PC offline: NEXUS-Terminal, VPN-Verbindung, richtigen HTTPS-Link und PC-Energiesparmodus prüfen.
- OBS offline: optionales Setup, OBS-Version und WebSocket-Passwort/Port prüfen.
- Keine Spotify-Steuerung: Spotify aktiv abspielen, unter Linux playerctl prüfen, unter macOS Automationsrechte.
- Zugangscode vergessen: NEXUS neu starten, er steht im Terminal. Code ändern: Host stoppen und `python nexus.py --reset-code` bzw. `python3 nexus.py --reset-code` im Projektordner starten; mit optionaler venv deren Python nutzen. Neustart beendet alle alten Sitzungen.
- Tastenbefehle werden an das System weitergegeben; ein bestätigter HTTP-Aufruf beweist nicht, dass die externe App den Befehl ausgeführt hat.

## GitHub-Pages-Startseite (ab 1.0.1)

Wenn du GitHub Pages mit main / root aktivierst, öffnet sich die neue Verbindungsseite. Am Gaming-PC startest du start-windows.bat; der Browser öffnet automatisch NEXUS. Auf dem Tablet gibst du auf der Verbindungsseite die Tailscale-Serve-HTTPS-Adresse ein. GitHub nimmt keine Zugangscodes entgegen. Der lokale PC-Host muss laufen.
