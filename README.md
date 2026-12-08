# Ergotherapie Flöck – Website

Statische Website (kein Framework, kein JavaScript, keine Drittanbieter-Ressourcen) für https://www.ergotherapie-floeck.at.
Alle Seiten werden aus `build.py` erzeugt.

## Erster Start (lokal)

```bash
pip install pillow
python build.py          # lädt die Original-Fotos nach source-images/, optimiert sie und baut dist/
python -m http.server -d dist 8000   # Vorschau auf http://localhost:8000
```

**Wichtig:** `source-images/` danach mit committen, damit die Website nicht von der alten Seite abhängt.

## Veröffentlichen mit GitHub Pages

1. Repository auf GitHub anlegen und den Inhalt dieses Ordners pushen (Branch `main`).
2. *Settings → Pages → Source:* **GitHub Actions** wählen.
3. *Settings → Secrets and variables → Actions → Variables* anlegen:
   - `SITE_URL` = `https://www.ergotherapie-floeck.at` (oder `https://<benutzer>.github.io` zum Testen)
   - `BASE_PATH` = leer bei eigener Domain, sonst `/<repo-name>`
4. Eigene Domain: Datei `CNAME` mit dem Domainnamen (eine Zeile) im Hauptordner anlegen und beim Domain-Anbieter DNS auf GitHub Pages zeigen lassen.

Jeder Push auf `main` baut und veröffentlicht die Seite automatisch.

## Inhalte ändern

Texte, Preise, FAQs und Verknüpfungen („Das könnte Sie auch interessieren“) stehen im Abschnitt `INHALTE` in `build.py`.
Neue Bilder: Datei in `IMAGES` eintragen und in `source-images/` ablegen.
