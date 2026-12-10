> **Documentation historique :** architecture du paquet avant la séparation des dépôts. Ces informations sont conservées comme référence.

# Paquet YunoHost — 2.0.0~ynh5

Cible initiale : YunoHost 12.1.38 ou ultérieur sur Debian 12, helpers 2.1.
Le paquet n’est pas référencé dans le catalogue officiel. Le dépôt contient
à la fois le code autonome et le paquet (manifest.toml, conf/, scripts/).
Valider d’abord sur un environnement de test isolé et sauvegarder avant une migration.
Voir [VALIDATION.md](VALIDATION.md) pour les résultats observés et les limites restantes.

## Architecture

- Un paquet `peertube_runner_monitor` peut superviser plusieurs runners.
- Compte système du même nom, géré par YunoHost. Aucun accès SSH/SFTP.
- `/var/www/peertube_runner_monitor` : code root, configurations privées,
  site statique et seules copies JSON destinées au serveur web. Depuis ynh5,
  racine root:groupe applicatif 0750, ACL de traversée seule pour www-data.
  L’ACL est réappliquée à chaque configuration (install, upgrade, restore).
  Les configurations et historiques restent inaccessibles à www-data.
- `/var/lib/peertube_runner_monitor` : historique privé, un sous-répertoire
  par runner, conservé par YunoHost sauf purge explicite.
- Les unités `peertube_runner_monitor@<runner>.service/.timer` sont distinctes
  des unités de transcodage et du prototype autonome précédent.
- Accès web initialement réservé au groupe admins, permission protégée contre
  l'ajout de visiteurs. Pas de service HTTP ou port supplémentaire.
  `sso = "not_relevant"` indique l’absence de comptes propres à l’application ;
  SSOwat continue de contrôler l’accès via la permission principale.
- Nginx : liste blanche de chemins, pas de suivi des liens symboliques,
  pas de listing, cache interdit, CSP restrictive. URL sous un chemin non racine
  composé de lettres, chiffres, tirets, underscores (ex. /runner-monitor).
- Aucune police ni image téléchargée lors de l'installation. Le dépôt local
  doit contenir les assets et les deux licences ; contrôle SHA-256 avant copie.
- Le groupe supplémentaire systemd-journal est accordé seulement au service.
  Il donne accès au journal système entier : limite résiduelle documentée.

## Cycle de vie

Install/upgrade : découverte en lecture seule, provisionnement, index public,
collecte initiale, timers horaires. L’index contient aussi le nom d’hôte
local (même sans runner), relevé à chaque provisionnement. Une ancienne
version de l’index sans nom d’hôte reste lisible par l’interface. Un changement d'origine d'un runner est
refusé pour éviter de mélanger les historiques. Un runner retiré est masqué
lors de la prochaine redécouverte, son historique conservé. Entre deux
redécouvertes, une unité systemd explicitement absente (`LoadState=not-found`,
`inactive/dead`, PID 0 et invocation vide) est signalée comme absente, sans
perdre les événements ni interrompre la collecte. Les autres erreurs systemd
et de lecture du journal restent bloquantes. Le champ facultatif `service.load_state`
préserve la compatibilité des anciens instantanés. Pour l'instant la redécouverte a lieu à l'installation,
à la mise à jour et à la restauration ; pas de bouton de redécouverte.
Remove : uniquement unités et configuration Nginx du moniteur ; les ressources
YunoHost suppriment le code et éventuellement les données sur purge.
Backup/restore : helpers YunoHost ; les sauvegardes de sécurité avant upgrade
peuvent exclure data_dir. Une sauvegarde complète est nécessaire avant migration.
Les fichiers JSON sont atomiques individuellement mais la cohérence de la copie
pendant une collecte simultanée n'est pas encore démontrée. Tester d'abord
avec les timers arrêtés dans la VM ; ne pas prétendre que le backup à chaud est
validé. Les sources sont restaurées depuis install_dir, puis leurs propriétaires et
permissions spécifiques sont rétablis avant toute exécution du code restauré.
Les historiques privés des runners absents sont également remis au bon UID/GID,
sans modification de leur contenu. Les unités sont ensuite régénérées.
Le test de restauration de ynh2 a révélé une erreur HTTP 403 (modes génériques
750/640, propriétaire applicatif). ynh3 a corrigé ce défaut : restauration réelle validée sur Raspberry Pi,
avec historiques identiques et interface accessible sans intervention.
Le mode BACKUP_CORE_ONLY est conservé : YunoHost garde data_dir lors du retrait
sans purge. Le rollback natif après échec volontaire de ynh5 a réussi dans
Incus avec un runner simulé et un historique importé. Les journaux étaient
encore disponibles ; la préservation des données indépendamment du journal
n’a pas été démontrée par ce scénario.
Le logo Souverain (web/favicon.png) est enregistré pendant install, upgrade et
restore. Le hash d'un logo personnalisé différent est conservé. Le paquet
utilise `yunohost tools shell` et la fonction interne de gestion des permissions
`_update_app_permission_setting` (dépendante de la version de YunoHost), sans
modifier directement les fichiers de configuration. Un échec du logo est
non bloquant et signalé dans le journal ; le logo peut alors être enregistré
avec `yunohost user permission update peertube_runner_monitor.main --logo
/var/www/peertube_runner_monitor/web/favicon.png` hors du cycle de vie.
Installation neuve avec logo et mise à jour validées sur YunoHost 12.1.43.

## Périmètre des validations et contrôles complémentaires

1. Validation réelle du manifeste par YunoHost et son package checker.
2. Installation locale sur VM avec zéro, un puis plusieurs runners.
3. Vérifier permissions, refus des visiteurs et accès JSON via SSOwat, CSP et
   export CSV, aucun accès aux fichiers privés, liens symboliques refusés.
4. Vérifier le confinement systemd, lecture du journal, droits Nginx et timers.
5. Mise à jour, changement de configuration, rollback, backup/restore (dont
   cohérence à chaud et remappage UID/GID), remove et purge ; vérifier que le
   runner et l'installation v1.1.0 ne sont jamais modifiés.
6. Documentation et tests de package complets, inclusion des mentions
   [NOTICE.md](../NOTICE.md) dans les distributions, publication. L'autorisation
   de redistribution du favicon avec le logiciel a été confirmée.

Références : https://doc.yunohost.org/dev/packaging/manifest/ ;
https://doc.yunohost.org/dev/packaging/resources/ ;
https://doc.yunohost.org/dev/packaging/scripts/helpers_v2.1/ .

## Package Checker

`tests.toml` déclare les scénarios standards. L'installation à la racine du
domaine est exclue car le paquet exige un sous-chemin ; `change_url` est exclu
car ce script n'est pas implémenté. Le linter, l'installation sous-chemin,
la sauvegarde/restauration et la mise à jour de la même version restent actifs.
L'appel Nginx est explicite dans les scripts install, upgrade et restore pour
permettre au Package Checker de reconnaître l'application web. Aucun résultat
du Package Checker n'est revendiqué sans exécution effective.

Premier passage ynh4 sur YunoHost 12.1.43 ARM64 : installation et
réinstallation fonctionnelles, avertissement sur la racine 0755 ;
backup/restore (dont restauration sur système vierge) et upgrade réussis.
Linter initial bloqué par jsonschema, puis exécuté avec signalements nom,
NGINX et SSO. ynh5 traite ces points, conserve le confinement systemd
existant et le README autonome, et installe NOTICE.md. La validation
des nouvelles permissions a réussi lors du second passage : linter,
installation/réinstallation sous-chemin, sauvegarde/restauration (dont système
vierge) et mise à jour vers la même version sont tous OK. Le niveau global
reste 0 avec des erreurs relatives à l’absence du catalogue ; aucun niveau
officiel de qualité n’est revendiqué. Voir [VALIDATION.md](VALIDATION.md).
