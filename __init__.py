from calibre.customize import InterfaceActionBase


class LudobasePlugin(InterfaceActionBase):
    name = 'Ludobase'
    description = 'Envoie vers Ludobase les livres en cours, terminés, les pages lues et les nouveaux livres.'
    supported_platforms = ['windows', 'osx', 'linux']
    author = 'Alexane'
    version = (1, 0, 0)
    minimum_calibre_version = (6, 0, 0)

    actual_plugin = 'calibre_plugins.ludobase.ui:ActionLudobase'

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.ludobase.config import WidgetConfig
        return WidgetConfig()

    def save_settings(self, widget):
        widget.enregistrer()
