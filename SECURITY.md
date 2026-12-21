# Sicherheitsmodell

NEXUS ist eine private Fernbedienung für den eigenen PC. Jede angemeldete Person hat die absichtlich weitreichende Möglichkeit, lokale Dateien/Anwendungen zu starten sowie Stream-Aktionen auszulösen. Deshalb keinen Zugang an Fremde weitergeben und niemals öffentlich hosten.

- Standard: 127.0.0.1, kein unverschlüsselter externer Listener. Fernzugriff bevorzugt via Tailscale Serve HTTPS im privaten Tailnet; direkte LAN-Bindung verlangt TLS und expliziten Host-Header. Kein Funnel/Router-Portforwarding.
- Zufälliger Zugangscode, undurchsichtige serverseitige Sitzungen (7 Tage, bis Neustart), HttpOnly/SameSite-Strict-Cookie, Secure bei HTTPS, CSRF-Token, Host-/Origin-/Fetch-Site-Prüfung, Login-Rate-Limit.
- Keine Shell-Interpretation, keine freien Script-/Command-Endpunkte. App-/Soundpfade müssen absolut sein; URL-Schemata sind eingeschränkt. Authentifizierte Benutzer dürfen aber absichtlich beliebige reguläre lokale Programme/Dateien öffnen, also nur vertrauenswürdige Geräte.
- OBS nur localhost; Twitch-Aufrufe nur zu offiziellen HTTPS-Endpunkten. Geheimnisse werden nicht im State-API-Response ausgegeben.
- Konfiguration enthält Zugangscode, OBS-Passwort und ggf. Twitch-Token in lokalem Klartext. Unter Unix wird die Datei mit Modus 0600 angelegt; unter Windows gelten Benutzerprofilberechtigungen. Nicht teilen/committen. Kein OS-Keychain-Backend.
- Keine öffentlich erreichbare Produktions-Infrastruktur, kein externes Audit, keine Mehrbenutzerrollen, keine MFA innerhalb der App. VPN-Zugriffsregeln zusätzlich absichern. HTTP ist nur am Loopback vorgesehen; Python http.server ist für diesen kleinen privaten Einsatz gedacht.
- Nach Verdacht auf Missbrauch: NEXUS und Serve stoppen, Zugangscode erneuern, Twitch-Token widerrufen, OBS-Passwort wechseln, VPN-Geräte/Zugriffsregeln prüfen.
