# Revue de sécurité du code — développement 2.0.0

Revue interne de code, non certification ni test d'intrusion. Sources
reconstituées à partir des archives successives, avant le formatage local.
Aucun serveur de production ni dépôt distant n'est utilisé.

## Corrections

| Constat | Mesure |
|---|---|
| Le navigateur lisait des réponses JSON sans limite de taille. | Limites de 1 Mio pour l'index, 64 Mio pour un instantané, sur les octets effectivement lus ; délai de 15 s, MIME JSON exigé. |
| Les redirections étaient suivies par défaut. | Requêtes de même origine, redirections refusées. |
| La validation des instantanés ne couvrait pas tous les champs. | Validation des UUID, types, dates, compteurs, état, doublons et cohérence des compteurs par type et de couverture. |
| Les clés de traduction pouvaient atteindre des propriétés héritées. | Recherche des seules propriétés propres, test avec le type `constructor`. |
| Le collecteur acceptait certaines URL ambiguës. | Rejet des identifiants, caractères de contrôle, antislash, query/fragment et échappements ; identifiants d'unités bornés. |
| La taille du journal était vérifiée après écriture du fichier temporaire. | `LimitFSIZE=64M` dans systemd, en plus de la vérification logicielle. La limite concerne chaque fichier, non le total du disque. |
| La publication se faisait après libération du verrou. | Publication atomique sous le même verrou que la collecte. |

## Protections déjà présentes

- DOM construit avec `textContent` et des éléments explicites, sans insertion
  HTML issue des journaux ; liens vidéo limités aux UUID et aux origines HTTP(S).
- Export CSV : guillemets échappés et neutralisation des préfixes de formule.
- Exécution de commandes par liste d'arguments, sans shell ; aucune lecture
  du jeton d'enregistrement pendant la découverte.
- Données privées distinctes, JSON publié en 0640, répertoires à provisionner
  par l'installateur, publication atomique. Aucun code applicatif côté serveur web.
- Dépendances d'exécution limitées à Python standard et au navigateur ; outils
  de développement séparés. Les empreintes de ressources sont contrôlées.

## Conditions de publication non encore satisfaites

- `systemd-journal` donne accès à l'ensemble des journaux système, pas seulement
  à ceux du runner. Le compte commun n'isole pas les runners entre eux. Évaluer
  une séparation privilégiée ou documenter et accepter cette exposition avant
  publication. Les permissions ne constituent pas une frontière contre root.
- Vérifier les unités, la limite de taille, les permissions et l'absence de
  réseau IP sur Debian/YunoHost ; vérifier le comportement si la collecte échoue
  ou dépasse ses limites. Sans rotation/compaction, les plafonds peuvent finir
  par bloquer la collecte ; aucune suppression silencieuse d'historique.
- Configurer Nginx pour servir uniquement les ressources statiques prévues,
  l'index et les instantanés authentifiés, sans liste de fichiers, accès aux
  fichiers privés, liens symboliques indésirables, ni contenu exécutable.
  Vérifier la permission YunoHost pour chaque URL (y compris les alias JSON),
  et les refus pour visiteurs non autorisés. `noindex` n'est pas un contrôle d'accès.
- En-têtes HTTP à tester lors du packaging : Content-Security-Policy avec
  `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self';
  font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none';
  form-action 'none'; frame-ancestors 'none'` comme point de départ, à valider
  notamment avec les styles graphiques dynamiques et les exports CSV ;
  `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` et
  `Cache-Control: no-store` pour les JSON. Ne pas modifier globalement Nginx
  ou la politique de sécurité YunoHost. Servir `application/json` pour les JSON.
- Auditer les dépendances de développement avec `npm audit` et un outil
  d'audit PyPI avant diffusion ; aucun résultat d'audit distant n'est acquis.
  Vérifier les images et dépendances CI et l'activation réelle de Woodpecker.
- Tests de restauration, cycle de vie, rétention, droits du favicon, audit
  manuel d'accessibilité et contrôle final de la licence restent nécessaires.

## Tests

`tests/test_security.py` vérifie les URL, identifiants, verrou et présence de la
limite systemd (pas son application par le noyau). Le test Chromium vérifie aussi
le rejet de données malformées et d'un index trop volumineux, les paramètres
fetch et le traitement d'un nom de type correspondant à une propriété héritée.
Les réponses HTTP sont simulées, les protections Nginx ne sont pas testées.
