# Qualité du code et intégration continue

Le dépôt de référence est Codeberg. Les contrôles sont indépendants de la
forge et exécutables localement. Les outils de développement ne sont ni
nécessaires ni installés en production. Les versions directes de Ruff,
ESLint et Prettier sont figées ; `package-lock.json` doit être versionné
avec `package.json` pour figer aussi les dépendances npm transitives.

## Préparation locale

Depuis la racine, avec Python 3.11 ou supérieur et une version de Node.js
compatible avec ESLint 10 (Node 22.13+ sur la branche 22) :

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
npm ci --ignore-scripts --no-audit --no-fund
```

Lors de l'introduction initiale de ces fichiers seulement, créer le fichier
`package-lock.json` avec `npm install --ignore-scripts --no-audit --no-fund`
à la place de `npm ci`. Examiner puis versionner le verrou. Ne pas versionner
`.venv/` ou `node_modules/`. Les téléchargements concernent exclusivement le
développement.

## Contrôles et formatage

```sh
PYTHON=.venv/bin/python bash scripts/check_quality.sh
```

Cette commande s'arrête sur la première erreur. Elle contrôle le Python,
les tests unitaires, l'intégrité des huit ressources, la syntaxe JavaScript,
les règles ESLint et le format du JavaScript et du CSS. Aucun téléchargement
n'est réalisé par cette commande après installation des outils. Les tests
n'interrogent ni les serveurs de production ni un runner réel.

Pour formater explicitement les sources avant un commit :

```sh
.venv/bin/python -m ruff format collector.py discover.py scripts tests
npm run format
PYTHON=.venv/bin/python bash scripts/check_quality.sh
```

Le formatage exclut les licences originales, les polices, le SVG, le favicon
et le manifeste d'intégrité. Le HTML est exclu de Prettier pour le moment afin
de ne pas modifier la gestion des espaces du texte inline sans test visuel.
Les règles de lint sont un premier socle ciblé, pas un audit de sécurité exhaustif.
La version Python minimale ciblée est 3.11, celle de Debian 12.

Les tests Chromium existants restent exécutables séparément selon
[DEVELOPMENT.md](DEVELOPMENT.md). Ils devront être rejoués après formatage.
Les tests Linux réels et la restauration YunoHost ont été effectués ; voir
[VALIDATION.md](VALIDATION.md). Un audit exhaustif d’accessibilité et
l’exécution du pipeline hébergé restent à réaliser.

## Codeberg CI

`.woodpecker/quality.yaml` reprend ces contrôles sur Linux. L'accès à la CI
hébergée nécessite une demande et l'activation du dépôt sur
<https://ci.codeberg.org/> (voir <https://docs.codeberg.org/ci/>).
Aucun secret, déploiement ou privilège n'est nécessaire. Les images sont
sélectionnées par branche de version, pas encore par digest immuable ; les
versions exactes des outils sont contrôlées dans les fichiers de dépendances.
Le pipeline ne sera considéré validé qu'après une exécution réelle sur la CI.
Les tests de navigateur ne sont pas inclus dans ce premier pipeline léger.

GitHub reste un miroir. Aucun workflow spécifique à GitHub n'est nécessaire
pour développer, vérifier ou publier le projet depuis Codeberg.
