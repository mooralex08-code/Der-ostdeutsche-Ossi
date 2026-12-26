# Lumiro für GitHub Pages

## Schnellstart

1. Lege unter https://github.com/new ein leeres öffentliches Repository namens lumiro an. Verwende nur fiktive oder zur Veröffentlichung freigegebene Inhalte.
2. Lade die fertige Datei `index.html` über „uploading an existing file“ oder „Add file → Upload files“ direkt ins Hauptverzeichnis hoch. Bestätige mit „Commit changes“. Für die Website genügt diese eine Datei. Lade die ZIP-Datei selbst nicht hoch.
3. Öffne „Settings → Pages“. Unter „Build and deployment“ wählst du „Deploy from a branch“, dann „main“ und „/ (root)“. Klicke „Save“. Falls dein Standardbranch anders heißt, wähle diesen.
4. Öffne nach der Bereitstellung den Link unter „Settings → Pages“. Er sieht beispielsweise so aus: https://DEINNAME.github.io/lumiro/

## Plan bearbeiten und mit Schülern teilen

Im Startmodus sieht jeder die Beispielwoche und kann sie im eigenen Browser ändern. Änderungen bleiben auf diesem Gerät und unter dieser Webadresse. Beim Löschen der Browserdaten gehen lokale Änderungen verloren. Die bisherige private Website ist unabhängig davon. Es wurden keine persönlichen Daten übertragen.

- Klicke auf einen Tag und „Unterricht eintragen“. Ein Klick auf eine bestehende Stunde öffnet die Details zum Ändern und Löschen. Die Zeiten sind für eine wiederkehrende Woche gedacht.
- Unter „Fächer“ und „Professoren“ kannst du über „Kategorien verwalten“ neue Einträge hinzufügen. Über die Wappen änderst du die Punkte.
- Sichere über „Zugang → Bearbeitbare Kopie sichern“ deine eigene Fassung. Bewahre sie außerhalb des öffentlichen Repositorys auf. Öffne diese Kopie im Browser, um weiterzuarbeiten. Sichere nach Änderungen wieder eine neue Kopie.
- „Zugang → Schülerseite herunterladen“ erzeugt eine öffentliche Momentaufnahme. Ersetze die Datei im Repository durch diesen Export mit dem Namen index.html. Wiederhole den Export nach Änderungen. Schüler können in der Ansicht nichts ändern. Der Seiteninhalt ist öffentlich lesbar.
- Falls lokaler Dateizugriff den Browserspeicher blockiert, verwende die GitHub-Adresse für die Bearbeitung oder starte im entpackten Ordner mit Python 3 einen Server über `python -m http.server 8080 --bind 127.0.0.1` und öffne http://127.0.0.1:8080/.

## Optional für die gemeinsame Nutzung mit E-Mail-Code

GitHub Pages liefert die Oberfläche aus. Für eine gemeinsame Datenbank mit Login ist eine Anbindung an Supabase vorbereitet. Dafür wird ein eigenes, neues Supabase-Projekt benötigt. Verwende die ursprüngliche index.html aus dem Paket. Die Beispielwoche bleibt im öffentlichen Quellcode. Die gespeicherten Daten werden erst nach dem Login abgerufen. Dieser Modus beginnt unabhängig von lokalen Änderungen mit dem Beispielplan.

1. Lege im Supabase-Projekt unter Authentication die benötigten Nutzerkonten mit bestätigter E-Mail an. Deaktiviere öffentliche Neuregistrierungen. Nur bestehende Benutzer können einen Code anfordern. Verwende ein eigenes Projekt nur für diese Schule, da alle angemeldeten Konten den Plan lesen dürfen.
2. Kopiere die User UID der Schulleitung. Ersetze in einer lokalen Kopie von supabase.sql die Null-UUID durch diese UID und führe das Skript einmal im SQL Editor des neuen Projekts aus. Die Schulleitung darf speichern. Die anderen Konten erhalten Leserechte. Die angepasste SQL-Datei nicht hochladen.
3. Setze in der E-Mail-Vorlage „Magic Link“ als Inhalt beispielsweise „Dein Lumiro-Code lautet {{ .Token }}“. Stelle die gewünschte Gültigkeitsdauer und die Codelänge in den Auth-Einstellungen ein, beispielsweise zehn Minuten und sechs Ziffern. Für den Versand an Schüler einen eigenen SMTP-Dienst in Supabase konfigurieren. Teste mit einem zweiten Konto.
4. Öffne die fertige index.html in einem Texteditor. In der zweiten Zeile im Element mit id="config" trägst du URL und öffentlichen Publishable Key ein. Beispiel:
   `{"url":"https://PROJEKTID.supabase.co","key":"sb_publishable_DEINWERT"}`
   Keine geheimen Schlüssel, service_role-Keys oder SMTP-Passwörter in der Datei oder auf GitHub ablegen.
5. Lade nur die konfigurierte index.html hoch. Melde dich über „Zugang“ an. Der Login gilt im geöffneten Tab bis zum Neuladen oder Ablauf der Sitzung. Nach Änderungen aktualisieren Schüler die Seite und melden sich erneut an. Es gibt keine automatische Live-Aktualisierung. Prüfe mit einem Schülerkonto, dass die Bearbeitung gesperrt ist.

## Entwicklung

Für GitHub Pages ist kein Build nötig. Der Quellcode liegt in src. Für einen Neubau mit Node.js 22 oder neuer im entpackten Ordner erst `npm install`, dann `npm run build` ausführen. Der Build ersetzt index.html und setzt die Cloud-Konfiguration zurück. Nach dem Build die Konfiguration ggf. erneut eintragen. Bibliothekslizenzen stehen im HTML-Kommentar am Ende der Datei.

[GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Supabase E-Mail-Code](https://supabase.com/docs/guides/auth/auth-email-passwordless) · [Datenzugriff](https://supabase.com/docs/guides/database/postgres/row-level-security)
