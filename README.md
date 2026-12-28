# Ludobase pour Calibre

Plugin Calibre qui envoie vers votre compte [Ludobase](https://ludobase.fr) l'état de lecture de vos livres : livres en cours, livres terminés, pages lues, et ajout des livres que vous possédez à votre bibliothèque.

La synchronisation va **dans un seul sens : de Calibre vers Ludobase**. Le plugin ne modifie jamais votre bibliothèque Calibre.

## Prérequis

- Calibre **6.0 ou plus récent** (Windows, macOS ou Linux). Le plugin utilise le Python et l'interface Qt fournis avec Calibre : il n'y a rien d'autre à installer, aucune dépendance Python supplémentaire.
- Un compte Ludobase (email ou pseudo, et mot de passe).
- Des livres Calibre qui portent un **ISBN** (10 ou 13 chiffres) dans leurs identifiants. C'est l'ISBN qui permet de retrouver le livre dans le catalogue Ludobase.
- Une ou plusieurs **colonnes personnalisées** pour porter l'état de lecture (voir plus bas).

## Installation

Le dépôt contient directement les fichiers du plugin. Calibre attend une archive `.zip`, à créer à la racine du dépôt :

```bash
zip Ludobase.zip __init__.py api.py config.py sync.py ui.py plugin-import-name-ludobase.txt images/icon.png
```

Puis, au choix :

- en ligne de commande : `calibre-customize -a Ludobase.zip` ;
- ou dans Calibre : **Préférences → Extensions → Charger l'extension depuis un fichier**, et choisir `Ludobase.zip`.

Redémarrez Calibre. Pour que le bouton apparaisse dans la barre d'outils, allez dans **Préférences → Interface → Barres d'outils et menus**, choisissez la barre voulue (ex. « La barre d'outils principale ») et ajoutez l'action **Synchroniser avec Ludobase**.

## Préparer Calibre : les colonnes

Le plugin lit l'état de lecture dans des colonnes personnalisées (**Préférences → Ajouter vos propres colonnes**). Par défaut il attend :

| Rôle | Nom de colonne par défaut | Type |
|---|---|---|
| Statut de lecture | `#statut_lecture` | Texte |
| Pages lues | `#pages_lues` | Entier |
| Pourcentage lu (facultatif) | *(vide)* | Entier |

Le nom de recherche (« nom de colonne ») commence par `#`. Les trois noms sont modifiables dans la configuration du plugin, si vos colonnes s'appellent autrement.

Pour la colonne de statut, saisissez dans chaque livre la valeur `En cours` ou `Terminé` (ces deux valeurs sont modifiables dans la configuration). Toute autre valeur, ou une cellule vide, signifie « pas de statut ».

## Configuration

**Préférences → Extensions → Ludobase → Personnaliser l'extension.**

| Champ | Rôle | Valeur par défaut |
|---|---|---|
| Adresse de l'API (avec /api) | Adresse de l'API Ludobase | `https://ludobase.fr/api` |
| Email ou pseudo Ludobase | Votre identifiant de connexion | *(vide, obligatoire)* |
| Colonne de statut | Colonne texte contenant le statut | `#statut_lecture` |
| Valeur « en cours » | Texte qui signifie « en cours » | `En cours` |
| Valeur « terminé » | Texte qui signifie « terminé » | `Terminé` |
| Colonne du pourcentage lu | Colonne entière, par ex. alimentée par une liseuse Kobo ; prioritaire sur le statut | *(vide)* |
| Colonne des pages lues | Colonne entière du nombre de pages lues | `#pages_lues` |
| Ajouter aussi les livres sans statut | Ajoute à votre bibliothèque Ludobase les livres possédés, même sans statut | désactivé |
| Proposer au staff les livres absents du catalogue | Envoie une demande d'ajout pour les livres que Ludobase ne connaît pas | désactivé |

Le **mot de passe n'est pas dans la configuration** : il vous est demandé lors de la première synchronisation (ou quand la connexion a expiré), et n'est jamais conservé.

## Utilisation

1. Dans Calibre, sélectionnez les livres à synchroniser. **Si rien n'est sélectionné, toute la bibliothèque est examinée.**
2. Cliquez sur **Synchroniser avec Ludobase**.
3. À la première utilisation, saisissez votre mot de passe.
4. Le plugin calcule d'abord ce qu'il y a à envoyer, sans rien modifier, puis vous affiche la liste des changements et demande confirmation (« Envoyer N changement(s) vers Ludobase ? »). Le détail est disponible dans la zone de détails de la boîte de dialogue, y compris la liste des livres ignorés et la raison.
5. Après confirmation, les changements sont envoyés. Un bilan indique le nombre de changements envoyés, les erreurs éventuelles, et la taille de votre bibliothèque Ludobase avant et après. Une erreur sur un livre n'empêche pas les autres d'être traités. Le bouton **Annuler** de la barre de progression interrompt l'opération.

### Ce qui est envoyé

Pour chaque livre qui a un ISBN valide, le plugin cherche l'édition correspondante dans le catalogue Ludobase, puis :

- **Statut En cours / Terminé** : le statut est enregistré sur votre bibliothèque Ludobase (le livre y est marqué comme possédé), s'il diffère de celui déjà présent.
- **Pages lues** : pour un livre « en cours », la progression est envoyée si elle diffère de celle de Ludobase.
- **Pourcentage** (si la colonne est configurée), il prend le pas sur la colonne de statut :
  - 100 % ou plus : terminé ;
  - entre 1 et 99 % : en cours ; si la colonne des pages lues est vide, le pourcentage est converti en nombre de pages d'après le nombre de pages de l'édition Ludobase ;
  - 0 % : le livre est seulement ajouté à votre bibliothèque, sans statut.
- **Livres sans statut** : ignorés, sauf si l'option « Ajouter aussi les livres sans statut » est activée (ils sont alors ajoutés comme possédés).
- **Livres absents du catalogue** : ignorés, sauf si l'option « Proposer au staff… » est activée. Le plugin interroge alors l'aperçu d'import de Ludobase (Google Books, BnF) et envoie une demande d'ajout au staff.

### Cas où un livre est ignoré

Le bilan indique toujours la raison. Les cas courants :

- pas d'ISBN valide dans les identifiants du livre (le message affiche ce que le plugin a lu) ;
- recherche impossible dans le catalogue (erreur de l'API) ;
- livre absent du catalogue ;
- livre « en cours » dans Calibre mais déjà **terminé** sur Ludobase : le plugin ne repasse jamais un livre terminé en cours.

## Connexion et sécurité

- Le plugin ouvre une session « mobile » sur votre compte.
- Si la session est refusée ou expirée, le message « Connexion refusée ou expirée » s'affiche ; relancez la synchronisation pour saisir à nouveau votre mot de passe.
- Pour révoquer l'accès du plugin, utilisez « Me déconnecter partout » sur le site Ludobase.

## Limites connues

- **Sens unique** : Calibre → Ludobase. Les changements faits sur Ludobase ne reviennent pas dans Calibre.
- Pas de suppression : le plugin n'ajoute et ne met à jour que ; il ne retire jamais un livre de Ludobase.
- Un livre sans ISBN valide ne peut pas être synchronisé. L'ISBN doit être saisi dans le champ identifiants de Calibre (`isbn:978…`).
- Seuls les statuts « en cours » et « terminé » existent : pas de « à lire », d'abandon ou de note.
- Les pages lues ne sont envoyées que pour les livres « en cours ».
- Un livre déjà terminé sur Ludobase ne peut pas être repassé en cours (pas de relecture automatique).
- La recherche d'un livre dans le catalogue regarde les 5 premiers résultats de l'API pour l'ISBN.
- Il n'y a pas de bouton « Se déconnecter » dans le plugin : la déconnexion passe par le site.
- Il n'y a pas de synchronisation automatique : elle se lance à la main.

## Développement

Le code est réparti en cinq modules Python :

- `__init__.py` : déclaration du plugin (nom, version 0.1.0, Calibre ≥ 6.0.0) ;
- `config.py` : préférences et écran de configuration ;
- `api.py` : client de l'API Ludobase (urllib uniquement, sans import Calibre) ;
- `sync.py` : planification et application de la synchronisation (sans import Calibre) ;
- `ui.py` : action Calibre, boîtes de dialogue et lecture des colonnes ;
- `images/icon.png` : icône du bouton (logo Ludobase).

`api.py` et `sync.py` n'importent rien de Calibre, ils peuvent donc être testés hors de Calibre.
