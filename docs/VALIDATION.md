# Validation du candidat 2.0.0-dev / 2.0.0~ynh4

État au 8 décembre 2026. Ce bilan distingue les essais effectués et les limites
restantes ; il ne constitue ni une certification ni une acceptation au catalogue.
Les données et adresses privées des machines de test ne sont pas publiées.

## Essais réalisés

| Contrôle | Résultat et périmètre |
| --- | --- |
| Python | 47 tests réussis sous macOS et Debian 12 ARM64 pour ynh4. |
| Qualité | Ruff, ESLint, Prettier, intégrité des huit ressources et git diff --check conformes lors du dernier commit testé. |
| Navigateur | Chromium : cinq langues, états normal/inactif/absent/incident/obsolescence, isolation de l'affichage par runner, reflow 320 px, graphique et clavier. |
| YunoHost | Installation, mise à jour, sauvegarde, suppression sans purge et restauration testées sur la série ynh3 ; mise à jour ynh4 réussie. |
| Restauration | ynh3 : disparition de l'erreur HTTP 403, droits remis automatiquement, deux historiques SHA-256 identiques après restauration. |
| Logo | ynh3 : installation neuve avec empreinte correspondant au fichier fourni ; conservation du logo observée en mise à jour. Préservation d'un logo personnalisé testée en simulation. |
| Accès | Accès SSO, redirection des requêtes non authentifiées et lecture Nginx vérifiés sur le prototype. |
| Multi-runner | Deux unités simulées distinctes, collectes et affichages séparés. |
| Runner réel | Découverte et collecte en lecture seule, sans installer le nouveau paquet sur le serveur du runner ; six tâches identiques à la version 1.1.0. |
| Historique autonome | Reprise de copies 1.1.0 avec et sans anciens journaux ; aucune perte parmi les six tâches observées. |
| Timers | Déclenchement automatique de démarrage et déclenchement calendaire avec surcharge temporaire ; planification horaire observée. Pas d'observation du déclenchement à l'heure pleine avec la configuration originale. |
| État du runner | Actif, unité chargée en échec, unité absente, réapparition : validés avec des unités simulées. ynh4 publie un état absent sans échec, puis reprend la collecte. |
| Coexistence | Aucun service en échec après nettoyage de la simulation ; interface VPN toujours présente. Le moniteur autonome 1.1.0 reste en production. |

## Points restant avant publication

- Exécuter le Package Checker officiel dans un environnement isolé et documenter ses résultats.
- Tester sauvegarde/restauration de ynh4, rollback après échec d'une mise à jour,
  purge et sauvegarde pendant une collecte. Le backup automatique de mise à jour
  peut exclure data_dir ; une sauvegarde complète préalable reste nécessaire.
- Valider l'import de l'historique 1.1.0 dans le paquet natif avec un runner réel,
  sans écraser un historique existant. Les formats sont compatibles pour les
  données testées, mais aucun import de production n'a été exécuté.
- Vérifier l'accessibilité manuellement sur les ressources réelles et avec une
  technologie d'assistance. Aucune conformité WCAG/RGAA n'est déclarée.
- Autorisation de redistribution du favicon avec le logiciel confirmée par
  le responsable du projet le 8 décembre 2026. Mentions réunies dans
  [NOTICE.md](../NOTICE.md). Vérifier leur inclusion dans les archives finales,
  ainsi que les textes de licences et les attributions des ressources tierces.
  Activer et exécuter la CI Codeberg.
- Mettre à jour la version affichée et les documents lors de la publication ;
  conserver le dépôt de référence Codeberg et le miroir GitHub synchronisés.

## Politique de migration envisagée

L'ancien moniteur autonome utilise un historique `state.json` et un instantané
`monitor.json`. Le paquet natif utilise un répertoire privé par runner. Avant
import, contrôler le schéma et l'identité exacte de la source (unité et URL),
sauvegarder les deux installations et arrêter temporairement les collecteurs
concernés, jamais le runner de transcodage. Ne pas écraser un historique natif
contenant des événements non présents dans l'ancien état. La copie doit être
privée, avec le propriétaire du service natif et des modes restrictifs. Le
nouveau collecteur doit régénérer l'instantané web ; ne pas copier l'état privé
ni les journaux bruts dans la racine web. Comparer les identifiants des tâches
et les compteurs avant d'arrêter définitivement l'ancien moniteur. Conserver
les sauvegardes pour le retour arrière.

Ce plan n'est pas encore une procédure de migration validée sur une installation
native réelle. Ne pas l'utiliser comme une migration automatique.

## Premier passage Package Checker (ynh4, 8 décembre 2026)

Sur Debian 12 ARM64 / YunoHost 12.1.43 en conteneur Incus : installation
et réinstallation fonctionnelles avec signalement de la racine 0755 ;
sauvegarde/restauration (y compris sur système vierge) et mise à jour
vers la même version réussies. Linter initialement bloqué par jsonschema,
puis exécuté avec signalements nom, Nginx, SSO et absence du catalogue.
Le scénario n'incluait aucun runner actif. Le candidat ynh5 corrige
les permissions, le manifeste et les en-têtes ; son passage complet
reste à réaliser. Les anciens résultats ci-dessus ne sont pas une
validation du nouveau candidat.
