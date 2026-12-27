from calibre.gui2.actions import InterfaceAction

class KokoroPronunciationsAction(InterfaceAction):
    name = "Kokoro Pronunciations"
    action_spec = ("Kokoro Pronunciations", None, None, None)
    dont_add_to = frozenset([
        "menubar", "toolbar", "context-menu",
        "menubar-device", "toolbar-device", "context-menu-device",
        "toolbar-child"
    ])
