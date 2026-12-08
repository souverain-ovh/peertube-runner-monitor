# PeerTube Runner Monitor

**Development snapshot — 2.0.0-dev. Not ready for deployment or publication.**

Lightweight multilingual dashboard for local PeerTube Remote Runner contributions.
Canonical repository: https://codeberg.org/souverain/peertube-runner-monitor

This standalone development core has no third-party runtime Python dependencies.
The collector normalizes selected journal events into a JSON snapshot. The web
interface consumes only the filtered snapshot, never the raw journal or runner
credentials. French is the default, with English, German, Italian and Spanish.
The statistics describe observed completed jobs, not CPU usage or live connectivity.

## Local checks

From the repository root, with Python 3.11+ and Node.js:

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
node --check web/i18n.js
node --check web/runner.js
```

Browser checks require Playwright and Chromium (development only). See
[development notes](docs/DEVELOPMENT.md). No installation on a production server
is supported by this snapshot.

## Français

Socle de développement autonome, non installable en production à ce stade.
Le collecteur lit les événements pertinents du journal systemd et publie un
instantané JSON filtré. L’interface ne lit ni le journal brut ni les jetons.
Le dépôt de référence est Codeberg ; GitHub est un miroir.
Voir [les notes de développement](docs/DEVELOPMENT.md) pour les limites et tests.

## Licence

Le projet est destiné à être distribué sous double licence ALF à la French
v1.789 / GNU GPL v3, au choix du destinataire. Le texte ALF original est disponible dans LICENSE-ALF.md. La licence GPL initiale du dépôt est conservée.
Les ressources tierces conservent leurs licences propres.
