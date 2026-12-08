# Ressources graphiques / graphical assets

Les ressources sont hébergées localement. Le moniteur ne dépend d'aucun CDN,
service de polices distant ou pixel de suivi. Les liens externes ne sont ouverts
qu'à l'initiative de l'utilisateur.

## Provenance et droits

| Ressource | Provenance | Licence |
| --- | --- | --- |
| Libre Caslon Display | [Google Fonts](https://github.com/google/fonts/tree/1179807583d55291a13604e30b6affd988d08bb4/ofl/librecaslondisplay) | SIL OFL 1.1 |
| Libre Baskerville | [Google Fonts](https://github.com/google/fonts/tree/1179807583d55291a13604e30b6affd988d08bb4/ofl/librebaskerville) | SIL OFL 1.1 |
| Source Sans 3 | [Google Fonts](https://github.com/google/fonts/tree/1179807583d55291a13604e30b6affd988d08bb4/ofl/sourcesans3) | SIL OFL 1.1 |
| Logo PeerTube | [SVG original](https://joinpeertube.org/img/logo.svg), [documentation officielle](https://docs.joinpeertube.org/#logo) | © Framasoft, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Favicon Souverain | Fichier fourni par le responsable du projet | Autorisation distincte de redistribution avec le logiciel ([NOTICE.md](../NOTICE.md)) |

Les trois fichiers OFL d'origine, avec mentions de copyright, accompagnent les
polices dans `web/fonts/`. Les polices et le logo sont conservés sans modification
binaire ; les dimensions du logo sont réglées par CSS. L'usage du logo ne signifie
pas que Framasoft approuve ou maintient cette application indépendante.
La double licence du code ne remplace pas les licences de ces ressources.
Le responsable du projet a confirmé le 8 décembre 2026 la redistribution du
logo Souverain avec le logiciel, y compris par des tiers. Les conditions
sont précisées dans [NOTICE.md](../NOTICE.md).

## Importation et vérification

Depuis la racine du dépôt, sur la machine de développement :

```sh
python3 scripts/prepare_assets.py
python3 scripts/prepare_assets.py --check
```

La première commande télécharge les polices et licences à une révision Git
immuable. Les empreintes de blobs Git sont vérifiées avant installation. Le logo
est téléchargé une fois depuis l'URL officielle HTTPS, validé, puis figé par son
empreinte SHA-256. Sa source ne fournit pas ici d'identifiant de version ni
d'empreinte publiée : contrôler visuellement le fichier avant de le versionner.
Le favicon existant est conservé. Le manifeste `docs/assets-lock.json` enregistre
les empreintes SHA-256 et tailles des huit ressources. Les contrôles suivants ne
nécessitent aucun réseau. Un manifeste existant n'est jamais régénéré implicitement.

Versionner les fichiers importés, les licences et le manifeste dans le même commit.
Les futures archives de publication devront inclure ces fichiers ; l'installation
YunoHost ne devra pas appeler le script de téléchargement. Après un clonage de ce
commit, `--check` doit réussir sans réseau. Les mises à jour de ressources doivent
faire l'objet d'une révision explicite des sources, licences et empreintes.

## English summary

Fonts are pinned to an upstream Git revision and include their original OFL
notices. The unmodified PeerTube logo is credited to Framasoft (CC BY-SA 4.0).
All eight files are checksum-locked locally; the project release must include
them, with no asset downloads at installation or browser runtime. Favicon
redistribution with the software is permitted under the separate terms in
[NOTICE.md](../NOTICE.md).
