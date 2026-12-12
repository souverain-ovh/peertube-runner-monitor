# PeerTube Runner Monitor

[![Woodpecker CI](https://ci.codeberg.org/api/badges/18550/status.svg?branch=main)](https://ci.codeberg.org/repos/18550)

* For [English](#english)

**Version applicative 2.1.0.**

Le code source et le paquet YunoHost sont désormais séparés. Le paquet est maintenu dans le dépôt peertube_runner_monitor_ynh.
Application indépendante, non référencée dans le catalogue officiel YunoHost.

![PeerTube Runner Monitor dashboard](docs/screenshots/screenshot.png)

Tableau de bord indépendant pour suivre les contributions des runners distants
PeerTube installés sur un même serveur Linux, avec ou sans YunoHost. Il ne transcode aucune vidéo,
ne crée aucun runner et ne pilote pas les services de transcodage.

- Découverte automatique des runners sous YunoHost et configuration manuelle en installation autonome.
- Statistiques par runner : tâches terminées, types de tâches, vidéos identifiées,
  durée cumulée et activité quotidienne ; export CSV.
- Collecte horaire du journal systemd, historique persistant et interface statique.
- Interface en français, anglais, allemand, italien et espagnol.
- Ressources locales, sans CDN, suivi publicitaire ni requêtes externes automatiques du navigateur.
- Accès authentifié via YunoHost ou via un serveur web configuré manuellement.

Les chiffres décrivent les événements observés, pas le temps CPU, les tâches en
cours ou les échecs. Une connexion observée ne garantit pas une connexion encore
active. Un runner absent peut rester affiché jusqu'à la prochaine redécouverte ;
son historique privé est conservé.

## Installation et documentation

Ce dépôt contient le code applicatif, utilisable indépendamment de YunoHost.

### Installation autonome

- [Guide d'installation](INSTALLATION.md) (anglais)
- [Guide d'utilisation](USAGE.md) (anglais)

### Installation sous YunoHost

Le paquet YunoHost est maintenu séparément :

- Codeberg : https://codeberg.org/souverain/peertube_runner_monitor_ynh
- GitHub : https://github.com/souverain-ovh/peertube_runner_monitor_ynh

Pour installer ou mettre à jour le Monitor sous YunoHost,
consulter le README du nouveau paquet.

La branche `legacy-ynh5` conserve le paquet historique.
Une sauvegarde complète est recommandée avant toute migration.

Voir le [rapport de validation 2.1.0](docs/VALIDATION-2.1.0.md)
et les [validations historiques](docs/VALIDATION.md).

## English

Independent dashboard for local PeerTube Remote Runner contributions, with
per-runner history, hourly journal collection, CSV export and five languages.
It does not register or control runners, measure CPU time or prove live
connectivity. The dashboard uses local static assets and authenticated access.
Standalone installations and YunoHost installations are supported through
separate installation procedures. YunoHost packaging is maintained separately.
This project is not listed in the official YunoHost catalog.

- [Standalone installation guide](INSTALLATION.md)
- [User guide](USAGE.md)
See [packaging notes](docs/PACKAGING.md), [validation](docs/VALIDATION.md) and
[development checks](docs/DEVELOPMENT.md).

## Développement / development

```sh
python3 -m unittest discover -s tests -p 'test_*.py'
node --check web/i18n.js
node --check web/runner.js
```

Full local quality and browser checks are described in [QUALITY.md](docs/QUALITY.md).
Canonical repository: https://codeberg.org/souverain/peertube-runner-monitor .
GitHub is intended as a mirror.

## Licences / licenses

Le code est proposé au choix du destinataire sous ALF à la French v1.789
([LICENSE-ALF.md](LICENSE-ALF.md)) ou GNU GPL v3 uniquement ([LICENSE](LICENSE)).
Le manifeste YunoHost déclare `GPL-3.0-only`. Le logo Souverain bénéficie d'une
autorisation distincte de redistribution avec le logiciel, sans modification.
Les ressources tierces conservent leurs licences propres. Voir les
[mentions de licences](NOTICE.md) et la [provenance des ressources](docs/ASSETS.md).
