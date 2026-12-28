# Contribuer au plugin Calibre Ludobase

Merci de l'intérêt que tu portes au projet ! Les contributions sont les bienvenues : signalements de bugs, idées, corrections et améliorations.

## Signaler un bug ou proposer une idée

Ouvre une [issue](../../issues/new/choose) avec le modèle qui correspond. Plus elle est précise (version du plugin, version de Calibre, système, étapes pour reproduire), plus vite on peut agir. Ne publie jamais ton mot de passe ni de jeton de connexion.

## Proposer une modification

1. Fais un fork du dépôt, puis crée une branche à partir de `main` : `git switch -c ma-modification`.
2. Fais ta modification, en gardant le changement petit et centré sur un sujet.
3. Teste-la (voir plus bas), puis pousse ta branche et ouvre une pull request qui explique le **pourquoi** du changement.

Pour un changement important, ouvre d'abord une issue afin d'en discuter.

## Organisation du code

- `__init__.py` : déclaration du plugin (nom, version, Calibre minimal) ;
- `config.py` : préférences et écran de configuration ;
- `api.py` : client de l'API Ludobase (`urllib` uniquement) ;
- `sync.py` : planification et application de la synchronisation ;
- `ui.py` : action Calibre, boîtes de dialogue et lecture des colonnes.

`api.py` et `sync.py` n'importent rien de Calibre : garde-les ainsi, pour qu'ils restent testables hors de Calibre. N'ajoute pas de dépendance Python externe, le plugin n'utilise que ce que Calibre fournit.

## Tester

- Charge ta version dans Calibre : crée l'archive comme indiqué dans le [README](README.md#installation), puis `calibre-customize -a Ludobase.zip`, et redémarre Calibre.
- Pour voir les erreurs, lance Calibre en mode debug : `calibre-debug -g`.
- Teste de préférence sur une bibliothèque de test : le plugin ne modifie jamais Calibre, mais il envoie des changements vers un vrai compte Ludobase.

## Style

- Python 3, compatible avec Calibre 6.0 et plus récent.
- Noms, commentaires et messages affichés en français, comme dans le reste du code.
- Respecte le style des fichiers existants.

## Licence

En contribuant, tu acceptes que ta contribution soit publiée sous la [licence MIT](LICENSE) du projet.
