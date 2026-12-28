"""Logique de synchronisation Calibre -> Ludobase. Sans import Calibre : testable seul.

Un livre Calibre est un dict : {'id', 'titre', 'isbn', 'statut' ('EN_COURS' | 'TERMINE' | None), 'pages' (int | None)}.
`planifier` ne fait que lire ; `appliquer` exécute les actions du plan.
"""
import re
from collections import namedtuple

try:
    from calibre_plugins.ludobase.api import ErreurApi
except ImportError:  # hors Calibre (tests)
    from api import ErreurApi

Action = namedtuple('Action', 'livre genre edition message total', defaults=(None,))
# genre : 'ENREGISTRER' (statut), 'PROGRESSION', 'PROPOSER', 'IGNORER', 'RAS'


def normaliser_isbn(valeur):
    """ISBN-10 ou ISBN-13 sans tirets ni espaces, majuscule ; None si la forme est impossible. La clé est vérifiée par l'API."""
    if not valeur:
        return None
    isbn = re.sub(r'[\s-]', '', valeur).upper()
    return isbn if re.fullmatch(r'\d{13}|\d{9}[\dX]', isbn) else None


def planifier(livres, client, ajouter_sans_statut=False, proposer_absents=False, progression=lambda i, n: True):
    """Renvoie la liste des Action. `progression(i, n)` renvoie False pour annuler."""
    bibliotheque = client.lister_bibliotheque()
    plan = []
    for i, livre in enumerate(livres):
        if not progression(i, len(livres)):
            break
        isbn = normaliser_isbn(livre.get('isbn'))
        if not isbn:
            plan.append(Action(livre, 'IGNORER', None, 'sans ISBN valide (isbn lu : %s ; identifiants : %s)' % (
                livre.get('isbn') or 'aucun', livre.get('identifiants') or 'aucun')))
            continue
        if not livre.get('statut') and not ajouter_sans_statut and not livre.get('ajouter'):
            continue
        try:
            edition = client.chercher_edition(isbn)
        except ErreurApi as e:
            plan.append(Action(livre, 'IGNORER', None, 'recherche impossible (%s)' % e))
            continue
        if not edition:
            if proposer_absents:
                plan.append(Action(livre, 'PROPOSER', None, 'absent du catalogue : demande d\'ajout au staff'))
            else:
                plan.append(Action(livre, 'IGNORER', None, 'absent du catalogue'))
            continue
        plan.extend(_actions_livre(livre, edition, bibliotheque.get(edition)))
    return plan


def _actions_livre(livre, edition, entree):
    statut = livre.get('statut')
    actuel = entree.get('statut') if entree else None
    actions = []
    if statut == 'EN_COURS' and actuel == 'TERMINE':
        return [Action(livre, 'IGNORER', edition, 'déjà terminé sur Ludobase (pas de relecture automatique)')]
    if statut and statut != actuel:
        actions.append(Action(livre, 'ENREGISTRER', edition, 'statut %s -> %s' % (actuel or 'absent', statut)))
    elif not statut and not entree:  # 0 % sur la liseuse : on ajoute seulement le livre
        actions.append(Action(livre, 'ENREGISTRER', edition, 'ajout à la bibliothèque'))
    progression = (entree or {}).get('progression') or {}
    deja = progression.get('valeur') if actuel == 'EN_COURS' else 0
    total = progression.get('total')
    pages = livre.get('pages')
    if pages is None and livre.get('pourcentage') is not None and total:
        pages = pages_depuis_pourcentage(livre['pourcentage'], total)
    if statut == 'EN_COURS' and pages is not None:
        if deja != pages:
            actions.append(Action(livre, 'PROGRESSION', edition, 'pages lues %s -> %s' % (deja or 0, pages), total))
    elif statut == 'EN_COURS' and livre.get('pourcentage') is not None:
        # total des pages inconnu tant que l'édition n'est pas « en cours » : calculé à l'application
        actions.append(Action(livre, 'PROGRESSION', edition, 'avancement %s %%' % livre['pourcentage'], total))
    return actions


def pages_depuis_pourcentage(pourcentage, total):
    return round(total * min(max(pourcentage, 0), 100) / 100)


def appliquer(plan, client, progression=lambda i, n: True, journal=None):
    """Exécute le plan. Renvoie (nombre d'actions réussies, liste d'erreurs). Une erreur n'arrête pas le reste."""
    reussies, erreurs = 0, []
    a_faire = [a for a in plan if a.genre in ('ENREGISTRER', 'PROGRESSION', 'PROPOSER')]
    totaux = {}
    for i, action in enumerate(a_faire):
        if not progression(i, len(a_faire)):
            break
        livre = action.livre
        try:
            if action.genre == 'ENREGISTRER':
                entree = client.enregistrer_entree(action.edition, livre.get('statut'))
                if journal is not None:
                    journal.append('%s : réponse de Ludobase, statut %s, édition %s' % (
                        livre.get('titre'), (entree or {}).get('statut') or 'aucun', action.edition))
                totaux[action.edition] = ((entree or {}).get('progression') or {}).get('total')
            elif action.genre == 'PROGRESSION':
                pages = livre.get('pages')
                if pages is None:
                    total = totaux.get(action.edition) or action.total
                    if not total:
                        raise ErreurApi(0, "nombre de pages de l'édition inconnu : pourcentage impossible à convertir")
                    pages = pages_depuis_pourcentage(livre['pourcentage'], total)
                client.enregistrer_progression(action.edition, pages)
            else:
                apercu = client.apercevoir_isbn(normaliser_isbn(livre['isbn']))
                if not apercu or not apercu.get('proposition'):
                    raise ErreurApi(0, "ni le catalogue ni les sources externes (Google Books, BnF) ne connaissent cet ISBN : à proposer à la main sur le site")
                client.proposer_oeuvre(apercu['proposition'])
            reussies += 1
        except ErreurApi as e:
            erreurs.append('%s : %s' % (livre.get('titre'), e))
    return reussies, erreurs
