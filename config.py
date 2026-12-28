from calibre.utils.config import JSONConfig
from qt.core import QCheckBox, QFormLayout, QLineEdit, QWidget

# Fichier de config de Calibre, dans le dossier de l'utilisateur. Il contient le jeton de rafraîchissement
# (jamais le mot de passe) : se déconnecter depuis le plugin ou « Me déconnecter partout » sur le site le révoque.
prefs = JSONConfig('plugins/ludobase')
prefs.defaults['url_api'] = 'https://ludobase.fr/api'
prefs.defaults['identifiant'] = ''
prefs.defaults['jeton_rafraichissement'] = None
prefs.defaults['colonne_statut'] = '#statut_lecture'
prefs.defaults['valeur_en_cours'] = 'En cours'
prefs.defaults['valeur_termine'] = 'Terminé'
prefs.defaults['colonne_pages'] = '#pages_lues'
prefs.defaults['colonne_pourcentage'] = ''
prefs.defaults['ajouter_sans_statut'] = False
prefs.defaults['proposer_absents'] = False


class WidgetConfig(QWidget):
    def __init__(self):
        super().__init__()
        form = QFormLayout(self)
        self.champs = {}
        for cle, libelle in [
            ('url_api', "Adresse de l'API (avec /api)"),
            ('identifiant', 'Email ou pseudo Ludobase'),
            ('colonne_statut', 'Colonne de statut (texte, ex. #statut_lecture)'),
            ('valeur_en_cours', 'Valeur « en cours »'),
            ('valeur_termine', 'Valeur « terminé »'),
            ('colonne_pourcentage', 'Colonne du pourcentage lu, ex. liseuse Kobo (entier, facultatif ; prioritaire sur le statut)'),
            ('colonne_pages', 'Colonne des pages lues (entier, ex. #pages_lues)'),
        ]:
            champ = QLineEdit(prefs[cle])
            self.champs[cle] = champ
            form.addRow(libelle, champ)
        self.sans_statut = QCheckBox('Ajouter aussi à ma bibliothèque les livres sans statut (possédés)')
        self.sans_statut.setChecked(prefs['ajouter_sans_statut'])
        self.proposer = QCheckBox("Proposer au staff les livres absents du catalogue (envoie une demande d'ajout)")
        self.proposer.setChecked(prefs['proposer_absents'])
        form.addRow(self.sans_statut)
        form.addRow(self.proposer)

    def enregistrer(self):
        for cle, champ in self.champs.items():
            prefs[cle] = champ.text().strip()
        prefs['ajouter_sans_statut'] = self.sans_statut.isChecked()
        prefs['proposer_absents'] = self.proposer.isChecked()
