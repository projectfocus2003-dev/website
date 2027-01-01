# Website

Minimalistische Portfolio-Website (Konzeptfotografie).

- Inhalte bearbeiten: über [Pages CMS](https://app.pagescms.org) mit GitHub anmelden und dieses Repository wählen.
- Projekte: `content/projects.json` · Name, Konzepttext, E-Mail: `content/site.json` · Bilder: `images/`
- Impressum & Datenschutz: `content/rechtliches.json` (im Editor unter "Impressum & Datenschutz")
- Aussehen: `index.html`
- Veröffentlichen: passiert automatisch bei jeder Änderung auf `main` (`.github/workflows/pages.yml`). Dabei werden die Inhalte fest ins HTML geschrieben, damit Suchmaschinen und KI-Tools sie ohne JavaScript lesen können. GitHub Pages muss dafür unter Settings → Pages → Source auf "GitHub Actions" stehen.
- Offline nehmen: im Editor unter "Allgemein" den Schalter "Website offline nehmen" einschalten und speichern (Ausschalten = wieder online). Der Text dafür steht direkt darunter im Feld "Offline-Text". Nach etwa ein bis zwei Minuten ist es wirksam. Die Inhalte bleiben im Repository erhalten.
