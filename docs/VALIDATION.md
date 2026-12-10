> Document historique antérieur à la séparation du code applicatif et du paquet YunoHost.

# Validation de la version 2.0.0 / paquet 2.0.0~ynh5

État au 8 décembre 2026. Ce bilan distingue les essais effectués et les limites
restantes ; il ne constitue ni une certification ni une acceptation au catalogue.
Les données et adresses privées des machines de test ne sont pas publiées.

## Essais réalisés

| Contrôle | Résultat et périmètre |
| --- | --- |
| Python | 47 tests réussis pour ynh4 ; 51 tests réussis sous macOS pour ynh5. |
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

## Limites et travaux complémentaires

- Migration en production et coexistence prolongée des deux installations :
  non réalisées. La fusion d’historiques divergents n’est pas prise en charge.
- Cohérence d’une sauvegarde pendant une collecte, purge explicite et rollback
  lorsque les événements historiques ne figurent plus dans le journal : non
  démontrés. Le backup automatique peut exclure data_dir ; effectuer une
  sauvegarde complète avant toute migration ou mise à jour sensible.
- Le niveau du catalogue n’est pas acquis. Les scénarios `install.root` et
  `change_url` sont exclus par conception ; l’environnement de validation
  est ARM64, pas une matrice de toutes les architectures déclarées.
- Les vérifications d’accessibilité sont ciblées ; un audit complet et les
  technologies d’assistance restent à tester. Aucune conformité WCAG/RGAA
  n’est déclarée.
- Autorisation de redistribution du favicon confirmée le 8 décembre 2026 ;
  mentions réunies dans [NOTICE.md](../NOTICE.md), inclus dans le paquet ynh5.
  Contrôler l’intégrité des ressources et licences dans les archives finales.
- La CI hébergée Codeberg n’a pas encore été activée et exécutée. Codeberg
  reste le dépôt de référence, GitHub son miroir.

## Politique de migration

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

Le scénario d’import natif a été validé en laboratoire (voir ci-dessous).
Ne pas utiliser ce guide comme une migration automatique en production.

## Premier passage Package Checker (ynh4, 8 décembre 2026)

Sur Debian 12 ARM64 / YunoHost 12.1.43 en conteneur Incus : installation
et réinstallation fonctionnelles avec signalement de la racine 0755 ;
sauvegarde/restauration (y compris sur système vierge) et mise à jour
vers la même version réussies. Linter initialement bloqué par jsonschema,
puis exécuté avec signalements nom, Nginx, SSO et absence du catalogue.
Le scénario n'incluait aucun runner actif. Le candidat ynh5 corrige
les permissions, le manifeste et les en-têtes.


## Second passage Package Checker (ynh5, 8 décembre 2026)

Référence de code : commit `6095b8a` (avant finalisation éditoriale).
YunoHost 12.1.43 stable, Debian 12 ARM64, Incus 6.0.4 sur hôte Debian 13.
L’image locale a été reconstruite à partir de Debian Bookworm ARM64 ; le
script de reconstruction du checker a été adapté localement pour l’alias
`arm64` (architecture native `aarch64`). Aucun changement aux critères des tests.

| Scénario | Résultat |
| --- | --- |
| Package linter | OK (2 avertissements, 3 améliorations possibles dans le résumé) |
| Installation sous-chemin et réinstallation | OK |
| Sauvegarde/restauration, dont système vierge | OK |
| Mise à jour vers la même version | OK |

Durée globale 4 min 43 s. Pic RAM de l’installation 82 Mo ; variation RAM
après installation 18 Mo ; variation disque 4,4 Mo ; sauvegarde 1,1 Mo.
Mesures propres à ce scénario sans runner actif, pas un benchmark général.
Le contrôle des droits du répertoire d’installation ne signale plus d’erreur.
Le résumé affiche néanmoins `Global level: 0 (Broken)` et le linter relève
l’absence du catalogue. Ce niveau n’est pas masqué ni présenté comme une
certification ; les quatre scénarios sélectionnés ont réussi.

Empreinte SHA-256 du rapport complet conservé localement :
`91df9343c1dd4527516e18261a04f32d1ec60e58f143580373fd4c1c1b21a786`.
Le rapport brut n’est pas publié.

## Import natif et rollback (ynh5, 8 décembre 2026)

Dans un conteneur Incus distinct : le collecteur original 1.1.0 (empreinte
identique au collecteur en production) a lu six événements systemd simulés.
Aucun transcodage réel ni connexion à une instance externe. Import atomique
vers un état natif neuf, puis service natif exécuté sans modification du code.
Les deux tâches (HLS et Web), une vidéo identifiée, les 7,013 secondes cumulées,
les identifiants, l’origine et la date initiale ont été conservés à l’identique.
Les deux fichiers originaux ont conservé leurs empreintes SHA-256. Instantané
privé et web identiques ; www-data peut lire l’instantané web mais pas l’état
privé ; la requête HTTP non authentifiée renvoie 302.

Après enregistrement d’une application runner fictive, la découverte normale
YunoHost a réussi. Une copie de test du paquet provoquait volontairement un
échec après le remplacement du code. YunoHost a créé sa sauvegarde de sécurité
(BACKUP_CORE_ONLY), retiré le paquet défectueux et restauré automatiquement
ynh5. Aucun snapshot Incus n’a été utilisé pour le retour arrière. Empreinte du
collecteur, compteurs, tâches, événements par curseur, origine, date initiale,
publication web et ACL vérifiés ; timer réactivé et aucun service en échec.
La redirection HTTP 302 et les empreintes des fichiers 1.1.0 sont inchangées.
Les journaux étaient toujours disponibles : ce scénario ne prouve pas la
conservation indépendante du journal. Les serveurs de production sont restés
inchangés.

Chromium, dernier contrôle macOS du commit `6095b8a` : cinq langues, liens,
états normal/inactif/absent/incident/obsolescence, sélection et isolation des
runners, reflow 320 px, graphique et clavier : OK.
