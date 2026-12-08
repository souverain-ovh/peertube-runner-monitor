# PeerTube Runner Monitor

**Version 2.0.0 — paquet YunoHost 2.0.0~ynh5.**
Application indépendante, non référencée dans le catalogue officiel YunoHost.

![PeerTube Runner Monitor dashboard](docs/screenshots/screenshot.png)

Tableau de bord indépendant pour suivre les contributions des runners distants
PeerTube installés sur un même serveur YunoHost. Il ne transcode aucune vidéo,
ne crée aucun runner et ne pilote pas les services de transcodage.

- Découverte des runners locaux lors de l'installation, de la mise à jour et de la restauration.
- Statistiques par runner : tâches terminées, types de tâches, vidéos identifiées,
  durée cumulée et activité quotidienne ; export CSV.
- Collecte horaire du journal systemd, historique persistant et interface statique.
- Interface en français, anglais, allemand, italien et espagnol.
- Ressources locales, sans CDN, suivi publicitaire ni requêtes externes automatiques du navigateur.
- Accès réservé aux administrateurs par défaut via YunoHost.

Les chiffres décrivent les événements observés, pas le temps CPU, les tâches en
cours ou les échecs. Une connexion observée ne garantit pas une connexion encore
active. Un runner absent peut rester affiché jusqu'à la prochaine redécouverte ;
son historique privé est conservé.

## Installation et documentation

Cible : YunoHost 12.1.38 ou ultérieur sur Debian 12, helpers 2.1 ; tests réels
réalisés sur YunoHost 12.1.43 (ARM64), sur Raspberry Pi et dans Incus.
Les quatre scénarios sélectionnés du Package Checker ont réussi. Tester
d’abord sur une installation isolée et sauvegarder avant toute migration.
Le [guide du paquet](docs/PACKAGING.md) décrit le cycle de vie, les chemins et
les limitations. Voir aussi les [résultats de validation](docs/VALIDATION.md),
les [contrôles de qualité](docs/QUALITY.md) et les [limites de sécurité](docs/SECURITY-DESIGN.md).
L’import natif d’un historique 1.1.0 issu d’événements simulés et le rollback
automatique YunoHost ont été testés avec succès. La bascule en production
reste à valider. Voir le [guide de migration](docs/MIGRATION.md).

## English

Independent dashboard for local PeerTube Remote Runner contributions, with
per-runner history, hourly journal collection, CSV export and five languages.
It does not register or control runners, measure CPU time or prove live
connectivity. Local static assets and YunoHost administrator-only access are
used by default. The selected Package Checker scenarios passed on ARM64. This is an independent
release, not a YunoHost catalog listing. Production migration remains untested.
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
