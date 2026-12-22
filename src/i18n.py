import os

from .translations import PLURALS, TRANSLATIONS


# -- línguas -----------------------------------------------------------------
#
# Os textos da interface estão em inglês no código e passam por _(). As
# traduções estão em TRANSLATIONS (translations.py), com todas as línguas lado a
# lado. Para acrescentar uma língua: um código em LANGUAGES e uma coluna em
# cada entrada de TRANSLATIONS, PLURALS e HELP.

LANGUAGES = {"en": "English (US)", "pt": "Português", "es": "Español",
             "fr": "Français", "de": "Deutsch"}
_LANG = {"code": "en"}


def detect_language():
    """Língua do sistema, se for uma das disponíveis; senão, inglês."""
    if os.name == "nt":
        try:
            import ctypes
            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            code = {0x09: "en", 0x16: "pt", 0x0A: "es", 0x0C: "fr", 0x07: "de"}.get(primary)
            if code:
                return code
        except Exception:
            pass
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable, "")
        for item in value.split(":"):
            code = item[:2].lower()
            if code in LANGUAGES:
                return code
        if value:
            break
    return "en"


def set_language(code):
    _LANG["code"] = code if code in LANGUAGES else "en"


def current_language():
    return _LANG["code"]


def _localize_keys(text):
    # Nos teclados alemães, Ctrl chama-se Strg.
    return text.replace("Ctrl+", "Strg+") if _LANG["code"] == "de" else text


def _(text):
    """Texto na língua atual (a chave é o texto em inglês)."""
    code = _LANG["code"]
    if code != "en":
        text = TRANSLATIONS.get(text, {}).get(code, text)
    return _localize_keys(text)


def _n(singular, plural, n, **fields):
    """Singular ou plural na língua atual; {n} é substituído pelo número
    (e os outros campos, se os houver)."""
    forms = PLURALS.get(singular, {}).get(_LANG["code"], (singular, plural))
    return _localize_keys(forms[0 if n == 1 else 1].format(n=n, **fields))


def shortcut(keys):
    """Atalho como se escreve na língua atual (por exemplo, Strg+S em alemão)."""
    return _localize_keys(keys)
