> Document historique antérieur à la séparation du code applicatif et du paquet YunoHost.

# Migration depuis le moniteur autonome 1.1.0

Procédure pour la version 2.0.0 (paquet 2.0.0~ynh5). La compatibilité des
copies d’historique a été vérifiée avec et sans anciens journaux systemd.
L’import natif a ensuite réussi dans Incus avec le collecteur original 1.1.0
et des événements simulés ; la bascule réelle et la coexistence prolongée
restent à valider. Ce document ne constitue pas une migration automatique.

## Architecture et prérequis

Le collecteur autonome 1.1.0 tourne sur le serveur du runner et peut publier
son instantané par SFTP vers une interface web hébergée sur un autre serveur.
Le paquet natif est installé sur le serveur du runner, et non sur celui de
l'ancienne interface distante. Il publie ses propres instantanés localement.
Les unités et les chemins des deux collecteurs sont distincts.

| Élément | Autonome 1.1.0 | Paquet natif |
| --- | --- | --- |
| Unité de collecte | `peertube-runner-monitor.service` | `peertube_runner_monitor@<runner>.service` |
| Timer | `peertube-runner-monitor.timer` | `peertube_runner_monitor@<runner>.timer` |
| Données privées | `/var/lib/peertube-runner-monitor/` | `/var/lib/peertube_runner_monitor/<runner>/` |
| Interface | Publication SFTP éventuelle | Nginx et SSO YunoHost locaux |

Le runner est l'identifiant local sans suffixe `.service`, par exemple
`peertube_remote_runner`. Pour plusieurs runners, identifier sans ambiguïté
la source de chaque ancien historique ; ne jamais la déduire du seul nom de
l'instance distante.

## 1. Préparation et sauvegardes

- Vérifier l'activité du runner, du collecteur autonome et de son timer.
- Relever les compteurs, les identifiants de tâches et le champ `source`
  de l'ancien `state.json` (unité et URL). Ne pas publier ces données.
- Sauvegarder les données, les scripts, les unités de l'ancien collecteur et
  l'ancienne interface web, ainsi que sa configuration de synchronisation.
  Conserver ces sauvegardes hors du serveur, avec accès restreint.
- Vérifier que le domaine et le chemin choisis pour le paquet natif sont libres.
- Installer le paquet natif seulement après validation du candidat et accord
  explicite de l'administrateur. Garder l'ancien collecteur et son interface.
- Vérifier la découverte et l'accès SSO au nouveau tableau de bord, puis créer
  une sauvegarde native complète (pas uniquement le backup de sécurité upgrade).

## 2. Import contrôlé (validé en laboratoire, pas en production)

1. Arrêter temporairement les deux timers de collecte, puis vérifier que les
   collecteurs sont inactifs. Si une collecte ou synchronisation est en cours,
   la laisser finir ; ne jamais arrêter le service de transcodage PeerTube.
2. Créer une copie privée et indépendante des états et instantanés des deux
   collecteurs, et relever leurs empreintes SHA-256. Ne pas copier le verrou.
3. Vérifier `schema_version == 1`, l'identité exacte de `source` par rapport à
   la configuration native, la validité des événements et du dernier horodatage.
   Refuser un historique invalide, une origine différente ou un fichier inattendu.
4. Comparer les événements par curseur journal (contenu compris). Si le nouvel
   état contient un événement absent ou différent dans l'ancien état, interrompre
   l'import : une simple copie écraserait un historique natif. Une fusion
   contrôlée serait alors nécessaire et n'est pas couverte par ce guide.
5. Sur une copie isolée de l'état ancien, faire tourner le collecteur natif et
   vérifier qu'il restitue toutes les tâches des deux instantanés. La première
   collecte peut reprendre les événements récents grâce au recouvrement temporel.
6. Importer seulement l'état validé dans le répertoire privé du runner natif,
   par remplacement atomique, propriétaire `peertube_runner_monitor`, mode 0600.
   Préserver l'instantané natif privé comme garde-fou contre la perte de tâches.
   Ne pas placer `state.json` dans la racine web. Le collecteur régénère lui-même
   les instantanés privé et web. Aucun accès SFTP nouveau n'est requis.
7. Lancer le service natif et vérifier le code de sortie, les compteurs, la date
   initiale d'historique et la présence de tous les anciens identifiants de tâches.
   Des tâches nouvellement observées sont possibles ; les anciennes ne doivent
   pas disparaître. Vérifier l'interface et réactiver les deux timers pour la
   période de coexistence. En cas d'échec, restaurer les copies natives et
   réactiver l'ancien timer, sans modifier l'ancien état.

L’import direct n’est pas automatisé par le paquet. Le 8 décembre 2026,
une copie atomique dans un répertoire natif sans historique préexistant a été
testée dans Incus : deux tâches, 7,013 secondes cumulées, une vidéo identifiée,
origine et date initiale identiques. Les fichiers de la v1.1.0 sont restés
identiques par SHA-256. Le service natif a régénéré son instantané web.
Le test ne couvre pas une fusion de deux historiques divergents.

Un échec volontaire après remplacement du code pendant une mise à jour a
déclenché la restauration automatique YunoHost, sans recours à un snapshot
Incus : code, historique, ACL, timer et redirection SSO ont été retrouvés.
Les journaux d’origine étaient toujours disponibles ; ce test ne démontre pas
la récupération d’événements dont les journaux ont disparu. Une sauvegarde
complète préalable reste indispensable, notamment avec BACKUP_CORE_ONLY.

## 3. Bascule et retour arrière

Après validation de la collecte native et de son déclenchement automatique,
choisir explicitement le moment de la bascule. Désactiver uniquement le timer
historique et vérifier que son service est inactif. L'ancien site distant reste
consultable mais ses chiffres ne sont plus actualisés. Conserver son accès et
ses fichiers pendant la période de retour arrière.

Pour revenir en arrière, réactiver l'ancien timer et vérifier une collecte et
une synchronisation réussies. Les événements du journal intervenus depuis sa
mise en pause peuvent être repris si le journal les contient encore ; ne pas
promettre une récupération si les journaux ont tourné. Ne jamais purger les
données natives ou autonomes avant d'avoir validé les sauvegardes et la bascule.

Voir [PACKAGING.md](PACKAGING.md) et [VALIDATION.md](VALIDATION.md) pour le cycle
de vie et le périmètre des tests.
