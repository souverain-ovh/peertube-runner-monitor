> **Document historique — conception initiale.**
>
> Pour une installation autonome actuelle, consulter
> [INSTALLATION.md](../INSTALLATION.md).
> Les essais et leurs limites sont documentes dans
> [VALIDATION-2.1.0.md](VALIDATION-2.1.0.md).

# Modèle de sécurité Linux — conception initiale

Ce document décrit le socle historique autonome, pas les chemins du paquet
natif 2.0.0. Pour les droits, chemins et tests de celui-ci, voir
[PACKAGING.md](PACKAGING.md) et [VALIDATION.md](VALIDATION.md).
Les unités systemd autonomes sont un socle de test, pas un installateur.
Ne pas copier les unités sur un serveur de production. Les unités existantes
PeerTube Remote Runner restent indépendantes et ne sont jamais modifiées.

## Identités et accès

Le futur installateur privilégié crée un compte système dédié `prm-collector`,
sans connexion interactive. Les unités de collecte s'exécutent avec ce compte,
sans capacités Linux, sans accès réseau IP, et avec le système de fichiers en
lecture seule sauf les deux répertoires propres à l'instance. Le serveur web
ne doit jamais utiliser ce compte ni rejoindre `systemd-journal`.

La lecture du journal nécessite des droits que `journalctl -u` ne limite pas
au niveau du noyau : `SupplementaryGroups=systemd-journal` accorde au processus
un accès en lecture aux journaux système, potentiellement sensibles. Le filtre
par unité sélectionne les données traitées, pas les droits de lecture. Ce choix
réduit les privilèges par rapport à root mais n'est pas une isolation parfaite.
Il est à réévaluer avant la diffusion ; une séparation privilégiée de la lecture
pourrait réduire l'exposition du parseur. Aucun journal brut n'est publié.
Le groupe est attribué au service, pas ajouté au compte de manière permanente.

## Arborescence à provisionner par le futur installateur

| Chemin | Propriétaire:groupe | Mode |
|---|---|---|
| `/opt/peertube-runner-monitor` (code) | root:root | 0755, fichiers 0644 |
| `/etc/peertube-runner-monitor` | root:prm-collector | 0750 |
| `/etc/peertube-runner-monitor/<instance>.json` | root:prm-collector | 0640 |
| `/var/lib/peertube-runner-monitor` | root:prm-collector | 0750 |
| `/var/lib/peertube-runner-monitor/<instance>` | prm-collector:prm-collector | 0700 |
| `/var/lib/peertube-runner-monitor-public` | root:www-data | 0755 |
| `/var/lib/peertube-runner-monitor-public/<instance>` | prm-collector:www-data | 2750 |
| `monitor.json` publié | prm-collector:www-data | 0640 |

Le bit setgid du répertoire public fait hériter son groupe aux fichiers créés
atomiquement. Le serveur web ne possède aucun droit d'écriture. Le répertoire
public n'est pas un site public : Nginx devra servir uniquement le JSON prévu,
derrière une permission YunoHost authentifiée, sans listing ni fichiers cachés.
Les sources statiques seront installées séparément, non modifiables par le
collecteur. Les droits de traversée et le groupe effectif de Nginx sont à
vérifier sur une VM Debian 12.

`<instance>` désigne l'identifiant local validé du runner, par exemple
`peertube_remote_runner` ou `peertube_remote_runner__2`. Le futur installateur
choisira des identifiants strictement conformes et un fichier de configuration
contenant `unit` et `instance`. La découverte YunoHost est effectuée séparément
par l'installateur, jamais par le serveur web et jamais à chaque collecte.
Le compte dédié est commun aux instances ; il ne s'agit pas d'une frontière
contre une compromission entre deux collectes du même moniteur.

## Validation restant nécessaire

- Tester `systemd-analyze verify` et démarrage réel sur Debian 12.
- Vérifier lecture du journal et publication avec le compte dédié, sans root.
- Vérifier l'accès Nginx au JSON et son refus d'accès à l'état privé.
- Vérifier le refus des connexions IP et des écritures hors répertoires autorisés.
- Vérifier que la désinstallation ne touche jamais au runner.
- Tester la rotation des journaux, les sauvegardes et la restauration.
- Le sélecteur multi-runner est implémenté ; le provisionnement des index,
  des répertoires et des unités ainsi que le packaging restent à valider.

Le timer reste horaire, avec une collecte deux minutes après le démarrage.
