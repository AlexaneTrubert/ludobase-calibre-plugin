"""Client minimal de l'API Ludobase (urllib, sans dépendance). Sans import Calibre : testable seul."""
import json
import urllib.error
import urllib.parse
import urllib.request

API_VERSION = '1.0'


class ErreurApi(Exception):
    def __init__(self, statut, detail=''):
        super().__init__('HTTP %s : %s' % (statut, detail) if detail else 'HTTP %s' % statut)
        self.statut = statut
        self.detail = detail


class SessionExpiree(Exception):
    """Le jeton de rafraîchissement est refusé : il faut ressaisir le mot de passe."""


def transport_urllib(methode, url, entetes, corps):
    requete = urllib.request.Request(url, data=corps, method=methode, headers=entetes)
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            return reponse.status, reponse.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


class ClientLudobase:
    """`jeton_rafraichissement` est celui gardé dans la config ; `sauver_jeton(jeton)` est appelé à chaque rotation."""

    def __init__(self, url_base, jeton_rafraichissement=None, sauver_jeton=None, transport=transport_urllib):
        self.url_base = url_base.rstrip('/')
        self.jeton_rafraichissement = jeton_rafraichissement
        self.sauver_jeton = sauver_jeton or (lambda jeton: None)
        self.jeton_acces = None
        self.transport = transport

    # -- bas niveau ---------------------------------------------------------
    def _appel(self, methode, chemin, params=None, corps=None, authentifie=True):
        url = self.url_base + chemin
        if params:
            url += '?' + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        entetes = {'Accept': 'application/json', 'API-Version': API_VERSION}
        donnees = None
        if corps is not None:
            donnees = json.dumps(corps).encode('utf-8')
            entetes['Content-Type'] = 'application/json'
        if authentifie:
            if not self.jeton_acces:
                self._rafraichir()
            entetes['Authorization'] = 'Bearer ' + self.jeton_acces
        statut, brut = self.transport(methode, url, entetes, donnees)
        if statut == 401 and authentifie:
            self._rafraichir()
            entetes['Authorization'] = 'Bearer ' + self.jeton_acces
            statut, brut = self.transport(methode, url, entetes, donnees)
        if statut >= 400:
            raise ErreurApi(statut, '%s %s — %s' % (methode, chemin, self._detail(brut)))
        return json.loads(brut) if brut else None

    @staticmethod
    def _detail(brut):
        try:
            probleme = json.loads(brut)
            detail = probleme.get('detail') or probleme.get('title') or ''
            champs = '; '.join('%s : %s' % (e.get('champ'), e.get('message')) for e in probleme.get('erreurs') or [])
            return '%s (%s)' % (detail, champs) if champs else detail
        except (ValueError, AttributeError):
            return ''

    def _prendre_session(self, session):
        self.jeton_acces = session['jetonAcces']
        self.jeton_rafraichissement = session.get('jetonRafraichissement') or self.jeton_rafraichissement
        self.sauver_jeton(self.jeton_rafraichissement)

    # -- authentification ---------------------------------------------------
    def se_connecter(self, identifiant, mot_de_passe):
        """Ouvre la connexion de cet appareil (client MOBILE). Le mot de passe n'est jamais gardé."""
        try:
            session = self._appel('POST', '/authentification/connexion', authentifie=False,
                                  corps={'identifiant': identifiant, 'motDePasse': mot_de_passe, 'client': 'MOBILE'})
        except ErreurApi as e:
            if e.statut in (401, 429):
                raise SessionExpiree(str(e))
            raise
        self._prendre_session(session)

    def _rafraichir(self):
        if not self.jeton_rafraichissement:
            raise SessionExpiree('pas de connexion')
        try:
            session = self._appel('POST', '/authentification/rafraichir', authentifie=False,
                                  corps={'jetonRafraichissement': self.jeton_rafraichissement})
        except ErreurApi as e:
            if e.statut == 401:
                self.jeton_rafraichissement = None
                self.sauver_jeton(None)
                raise SessionExpiree('connexion expirée')
            raise
        self._prendre_session(session)

    def se_deconnecter(self):
        if self.jeton_rafraichissement:
            self._appel('POST', '/authentification/deconnexion')
        self.jeton_acces = None
        self.jeton_rafraichissement = None
        self.sauver_jeton(None)

    # -- catalogue ----------------------------------------------------------
    def chercher_edition(self, isbn):
        """Identifiant de l'édition du catalogue qui porte cet ISBN, ou None."""
        page = self._appel('GET', '/catalogue/oeuvres', params={'recherche': isbn, 'taille': 5})
        for resultat in page.get('contenu', []):
            if resultat.get('identifiantEdition'):
                return resultat['identifiantEdition']
        return None

    def apercevoir_isbn(self, isbn):
        try:
            return self._appel('GET', '/imports/livres/' + urllib.parse.quote(isbn))
        except ErreurApi as e:
            if e.statut in (404, 503):
                return None
            raise

    def proposer_oeuvre(self, proposition):
        return self._appel('POST', '/demandes/oeuvres', corps=proposition)

    # -- bibliothèque -------------------------------------------------------
    def lister_bibliotheque(self):
        """Toute la bibliothèque du membre, indexée par identifiant d'édition."""
        resultat, page = {}, 0
        while True:
            reponse = self._appel('GET', '/bibliotheque', params={'page': page, 'taille': 100})
            for element in reponse.get('contenu', []):
                resultat[element['identifiantEdition']] = element
            page += 1
            if page >= reponse.get('nombreTotalPages', 0):
                return resultat

    def enregistrer_entree(self, id_edition, statut, possede=True):
        corps = {'possede': possede}
        if statut:
            corps['statut'] = statut
        return self._appel('PUT', '/bibliotheque/editions/%s' % id_edition, corps=corps)

    def enregistrer_progression(self, id_edition, valeur):
        return self._appel('PUT', '/bibliotheque/editions/%s/progression' % id_edition, corps={'valeur': valeur})
