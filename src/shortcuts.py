import re

from .i18n import _, shortcut


# -- atalhos do teclado ------------------------------------------------------
#
# A única lista de atalhos. Daqui saem as teclas ligadas, as dicas dos botões, a
# página inicial, os menus e a tabela da ajuda (HELP, em help_text.py, usa os
# nomes das ações). A primeira tecla é a principal, que se mostra nos botões e se
# usa nas fichas. As outras são alternativas para quem vem de outros editores ou
# tem um portátil em que as teclas F pedem Fn.

SHORTCUTS = {
    "run": ("Ctrl+R", "F5"),
    "tests": ("Ctrl+T", "F6"),
    "stop": ("Shift+F5",),               # em toda a janela
    "interrupt": ("Ctrl+C",),            # na consola
    "step": ("Alt+R",),                  # nunca Ctrl+Alt, que é o AltGr
    "step_first": ("Alt+Shift+R",),
    "next": ("Alt+→",),
    "back": ("Alt+←",),
    "out": ("Alt+↑",),
    "side": ("F4",),
    "classroom": ("F8",),
    "packages": ("F7",),
    "help": ("F1",),
    "save": ("Ctrl+S",),
    "new": ("Ctrl+N",),
    "open": ("Ctrl+O",),
    "find_open": ("Ctrl+P",),
    "close": ("Ctrl+W",),
    "tab_left": ("Ctrl+Shift+PgUp",),
    "tab_right": ("Ctrl+Shift+PgDn",),
    "quit": ("Ctrl+Q",),
    "find": ("Ctrl+F",),
    "replace": ("Ctrl+H",),
    "goto": ("Ctrl+G",),
    "select_all": ("Ctrl+A",),
    "duplicate": ("Ctrl+D",),            # no editor
    "undo": ("Ctrl+Z",),
    "redo": ("Ctrl+Y", "Ctrl+Shift+Z"),
    "complete": ("Ctrl+Space", "Ctrl+J"),
    "indent": ("Tab",),
    "unindent": ("Shift+Tab",),
    "comment": ("Ctrl+/",),
    "zoom_in": ("Ctrl+=",),
    "zoom_out": ("Ctrl+-",),
    "zoom_reset": ("Ctrl+0",),
    "clear": ("Ctrl+L",),
    "eof": ("Ctrl+D",),                  # na consola
}

_KEYSYMS = {"→": "Right", "←": "Left", "↑": "Up", "PgUp": "Prior", "PgDn": "Next",
            "Space": "space", "/": "slash", "=": "equal", "-": "minus"}


def key_sequence(keys):
    """O evento do Tk de uma tecla: «Ctrl+Shift+Z» é <Control-Shift-Z>."""
    *modifiers, key = keys.split("+")
    key = _KEYSYMS.get(key, key)
    if len(key) == 1:
        key = key.upper() if "Shift" in modifiers else key.lower()
    names = [{"Ctrl": "Control"}.get(name, name) for name in modifiers]
    return "<" + "-".join(names + [key]) + ">"


def bind_shortcut(widget, action, command):
    """Liga todas as teclas da ação. ``command`` recebe o evento."""
    for keys in SHORTCUTS[action]:
        widget.bind(key_sequence(keys), command)


def _key_name(keys):
    return shortcut(re.sub(r"\bSpace$", lambda m: _("Space"), keys))


def main_key(action):
    """A tecla principal, para os botões, os menus e a página inicial."""
    return _key_name(SHORTCUTS[action][0])


def with_keys(text, action):
    """Uma dica com as teclas no fim: «Guardar (Ctrl+S)»."""
    names = [_key_name(keys) for keys in SHORTCUTS[action]]
    keys = names[0] if len(names) == 1 else _("{main} or {other}").format(
        main=names[0], other=names[1])
    return f"{text} ({keys})"


def table_keys(actions):
    """As teclas de uma linha da ajuda. Pode juntar várias ações («next back»)."""
    return "  /  ".join(_key_name(keys) for action in actions.split()
                        for keys in SHORTCUTS[action])
