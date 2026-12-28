from calibre.gui2 import error_dialog, info_dialog, question_dialog
from calibre.gui2.actions import InterfaceAction
from qt.core import QApplication, QInputDialog, QLineEdit, QProgressDialog, Qt

from calibre_plugins.ludobase.api import ClientLudobase, ErreurApi, SessionExpiree
from calibre_plugins.ludobase.config import prefs
from calibre_plugins.ludobase.sync import appliquer, planifier


class ActionLudobase(InterfaceAction):
    name = 'Ludobase'
    action_spec = ('Synchroniser avec Ludobase', None, 'Envoie vers Ludobase les statuts et pages lues', None)

    def genesis(self):
        # `get_icons` est fourni par Calibre : il lit l'image dans l'archive du plugin.
        self.qaction.setIcon(get_icons('images/icon.png', 'Ludobase'))  # noqa: F821
        self.qaction.triggered.connect(self.synchroniser)

    def _client(self):
        client = ClientLudobase(prefs['url_api'], prefs['jeton_rafraichissement'],
                                sauver_jeton=lambda jeton: prefs.__setitem__('jeton_rafraichissement', jeton))
        if not prefs['jeton_rafraichissement']:
            self._connecter(client)
        return client

    def _connecter(self, client):
        mot_de_passe, ok = QInputDialog.getText(
            self.gui, 'Ludobase', 'Mot de passe de %s (non conservé) :' % prefs['identifiant'], QLineEdit.EchoMode.Password)
        if not ok:
            raise SessionExpiree('annulé')
        client.se_connecter(prefs['identifiant'], mot_de_passe)

    def _livres(self):
        db = self.gui.current_db.new_api
        ids = [self.gui.library_view.model().id(r.row()) for r in self.gui.library_view.selectionModel().selectedRows()]
        if not ids:
            ids = list(db.all_book_ids())
        livres = []
        for id_livre in ids:
            mi = db.get_metadata(id_livre)
            valeur = (mi.get(prefs['colonne_statut']) or '') if prefs['colonne_statut'] else ''
            statut = {prefs['valeur_en_cours']: 'EN_COURS', prefs['valeur_termine']: 'TERMINE'}.get(valeur)
            pages = mi.get(prefs['colonne_pages']) if prefs['colonne_pages'] else None
            pourcentage = mi.get(prefs['colonne_pourcentage']) if prefs['colonne_pourcentage'] else None
            ajouter = False
            if pourcentage is not None:
                # Liseuse : 100 % terminé, entre 0 et 100 % en cours, 0 % le livre est seulement ajouté.
                pourcentage = int(pourcentage)
                statut = 'TERMINE' if pourcentage >= 100 else 'EN_COURS' if pourcentage > 0 else None
                ajouter = pourcentage <= 0
            livres.append({'id': id_livre, 'titre': mi.title, 'isbn': (mi.identifiers or {}).get('isbn'),
                           'statut': statut, 'pages': int(pages) if pages is not None else None,
                           'pourcentage': pourcentage, 'ajouter': ajouter,
                           'identifiants': ', '.join('%s:%s' % kv for kv in (mi.identifiers or {}).items())})
        return livres

    def synchroniser(self):
        if not prefs['identifiant']:
            return error_dialog(self.gui, 'Ludobase', 'Renseigne ton identifiant dans la configuration du plugin.', show=True)
        dialogue = QProgressDialog('Synchronisation…', 'Annuler', 0, 100, self.gui)
        dialogue.setWindowModality(Qt.WindowModality.WindowModal)
        dialogue.setMinimumDuration(1500)  # n'apparaît pas pour une synchro rapide

        def fermer():
            # La barre doit disparaître avant tout message : elle n'atteint jamais son maximum toute seule.
            dialogue.reset()
            dialogue.hide()
            QApplication.processEvents()

        def avancer(i, n):
            dialogue.setMaximum(max(n, 1))
            dialogue.setValue(i)
            QApplication.processEvents()
            return not dialogue.wasCanceled()

        try:
            client = self._client()
            livres = self._livres()
            sans_statut = [l for l in livres if not l['statut'] and not l['ajouter'] and not prefs['ajouter_sans_statut']]
            plan = planifier(livres, client, prefs['ajouter_sans_statut'], prefs['proposer_absents'], avancer)
            fermer()
            a_faire = [a for a in plan if a.genre != 'IGNORER']
            ignores = [a for a in plan if a.genre == 'IGNORER']
            resume = '\n'.join('• %s : %s' % (a.livre['titre'], a.message) for a in a_faire) or 'Rien à envoyer.'
            if ignores:
                resume += '\n\nIgnorés (%d) :\n' % len(ignores) + '\n'.join(
                    '• %s : %s' % (a.livre['titre'], a.message) for a in ignores)
            bilan = '%d livre(s) examiné(s), %d sans statut ni pourcentage (ignorés), %d ignoré(s) pour une autre raison.' % (
                len(livres), len(sans_statut), len(ignores))
            if not a_faire:
                aide = ''
                if len(sans_statut) == len(livres):
                    aide = ("\n\nAucun livre n'a de statut ou de pourcentage lisible : vérifie les noms de colonnes "
                            "(avec le #) et les valeurs « en cours » / « terminé » dans la config du plugin, "
                            "et que les livres sélectionnés ont bien une valeur dans ces colonnes.")
                return info_dialog(self.gui, 'Ludobase', 'Rien à envoyer.\n' + bilan + aide, det_msg=resume, show=True)
            if not question_dialog(self.gui, 'Ludobase', 'Envoyer %d changement(s) vers Ludobase ?' % len(a_faire),
                                   det_msg=resume):
                return
            avant = len(client.lister_bibliotheque())
            journal = []
            reussies, erreurs = appliquer(plan, client, avancer, journal)
            fermer()
            apres = len(client.lister_bibliotheque())
            bilan = ('%d changement(s) envoyé(s), %d erreur(s).\nBibliothèque Ludobase de %s : %d édition(s) avant, %d après.'
                     % (reussies, len(erreurs), prefs['identifiant'], avant, apres))
            info_dialog(self.gui, 'Ludobase', bilan,
                        det_msg='\n'.join(erreurs + [''] + journal), show=True)
        except SessionExpiree:
            fermer()
            error_dialog(self.gui, 'Ludobase', 'Connexion refusée ou expirée. Relance la synchronisation pour te reconnecter.', show=True)
        except ErreurApi as e:
            fermer()
            error_dialog(self.gui, 'Ludobase', str(e), show=True)
        finally:
            dialogue.close()
