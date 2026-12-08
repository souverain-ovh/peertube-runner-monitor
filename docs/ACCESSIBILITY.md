# Accessibilité — contrôles initiaux

Objectif : WCAG 2.2 niveau AA. Ce document décrit des vérifications ciblées,
non une déclaration de conformité. Référentiel : https://www.w3.org/TR/WCAG22/.

## Modifications

- Graphique quotidien : 14 valeurs avec date complète et quantité dans le
  nom accessible, date courte visible, redistribution sur deux rangées sur
  écran étroit. Dates calculées dans le fuseau du navigateur ; les étiquettes
  des jours calendaires sont formatées en UTC pour éviter un décalage de jour.
- Tableau : région de défilement nommée et accessible au clavier, titre
  associé, identifiants vidéo non tronqués. Défilement horizontal limité au
  tableau sur écran étroit, sans défilement horizontal de la page.
- Pagination : numéro de page traduit, annonce des résultats et conservation
  du focus lors de la désactivation d'un bouton en limite de pagination.
- Notifications : région de statut persistante, pas de réécriture du même
  message toutes les dix secondes. Les alertes visibles restent inchangées.
- Contraste : bordure des sélecteurs renforcée, focus visible de 3 px,
  prise en compte du mode de couleurs forcées. Aucun changement de palette
  générale ni ajout de dépendance de production.

## Contrôles reproductibles

Le test `tests/browser_check.py` exerce les cinq langues, des données
synthétiques, les états d'alerte, la sélection des runners, les noms
accessibles des 14 valeurs du graphique, le défilement clavier du tableau,
le reflow à 320 pixels CSS, la pagination et quelques contrastes calculés
(4,5:1 pour les textes testés, 3:1 pour la bordure du sélecteur).

Avec l'environnement de développement déjà installé :

```sh
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser_check.py
```

Les tests injectent le CSS et les scripts, et simulent les réponses JSON.
Les polices et images sont exclues de ce scénario, qui n'interroge aucun
serveur réel. Ces tests ne remplacent ni un audit exhaustif ni les tests
avec technologies d'assistance. Les commandes de lint habituelles restent
applicables. La dépendance Playwright reste optionnelle ; elle n'est pas
installée par le pipeline CI léger actuel.

## Contrôles complémentaires (non réalisés exhaustivement)

- Rejouer les tests sur une installation YunoHost avec les ressources réelles.
  Les vérifications manuelles de navigation, focus et zoom 200 % / 400 %
  ont été réalisées sur l’état vide ; elles ne couvrent pas tous les états.
- Examiner toutes les pages et tous les états avec VoiceOver/Safari, et si
  possible NVDA/Firefox : annonces, ordre de lecture, tableaux et graphique.
- Vérifier visuellement les contrastes restants, le focus à l'actualisation
  automatique, le zoom 200 % et 400 %, l'espacement des textes et les modes
  de contraste élevé. Tester sur mobile réel.
- Effectuer un audit complet WCAG 2.2 AA et documenter les écarts restants.

Ne pas annoncer de conformité WCAG ou RGAA à ce stade.
