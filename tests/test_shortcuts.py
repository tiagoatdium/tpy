"""Os atalhos ligados, os documentados e os pedidos nas fichas são os mesmos."""

import os
import re
from pathlib import Path

from support import GuiTestCase, ROOT, tpy

# Outras formas da mesma tecla: teclado numérico, Caps Lock e Shift+Tab em Linux.
SAME_KEY = {"<Control-plus>", "<Control-KP_Add>", "<Control-KP_Subtract>", "<Control-R>",
            "<Control-T>", "<Control-Q>", "<Control-Z>", "<Control-J>", "<Alt-R>",
            "<ISO_Left_Tab>"}


def ordered(sequence):
    """A mesma tecla escrita sempre da mesma forma. O Tk pode trocar a ordem dos
    modificadores, e o Tk 9 escreve «=» onde o Tk 8.6 escreve «equal»."""
    names = {"=": "equal", "-": "minus", "+": "plus", "/": "slash"}
    body = sequence[1:-1]
    key = "-" if body.endswith("-") else body.rsplit("-", 1)[-1]
    modifiers = [part for part in body[:-len(key)].split("-") if part]
    return "<" + "-".join(sorted(modifiers) + [names.get(key, key)]) + ">"


def sequences(widget):
    """As teclas ligadas com Ctrl, Alt ou F1 a F12, sem as repetidas pelo Caps Lock."""
    found = {ordered(s.replace("Key-", "")) for s in widget.bind() if not s.startswith("<<")}
    return {s for s in found if re.search(r"Control|Alt|<(Shift-)?F\d", s)
            and "Lock" not in s and "Mouse" not in s and "Button" not in s}


class ShortcutTest(GuiTestCase):
    def widgets(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        return self.root, tab.text, self.app.console.text

    def test_bindings_match_the_list(self):
        listed = {ordered(tpy.key_sequence(keys)) for group in tpy.SHORTCUTS.values() for keys in group}
        bound = set()
        for widget in self.widgets():
            bound |= sequences(widget)
        self.assertEqual(bound - listed - SAME_KEY, set(), "ligadas e fora de SHORTCUTS")
        missing = listed - bound
        self.assertEqual(missing, {"<Control-z>", "<Tab>", "<Shift-Tab>"})  # Tk e _on_tab

    def test_help_lists_every_shortcut_once(self):
        for language, content in tpy.HELP.items():
            actions = [name for names, _text in dict(content)["keys"] for name in names.split()]
            self.assertEqual(sorted(actions), sorted(tpy.SHORTCUTS), language)
            prose = " ".join(text for kind, text in content if kind in ("p", "li"))
            self.assertNotRegex(prose, r"\bF[56]\b", language)     # só as principais

    def test_tips_show_the_main_key_and_the_alternative(self):
        self.assertEqual(tpy.with_keys("Executar", "run"), "Executar (Ctrl+R ou F5)")
        self.assertEqual(tpy.with_keys("Guardar", "save"), "Guardar (Ctrl+S)")
        self.assertEqual(tpy.table_keys("complete"), "Ctrl+Espaço  /  Ctrl+J")
        self.addCleanup(tpy.set_language, "pt")
        tpy.set_language("de")
        self.assertEqual(tpy.with_keys("Start", "tests"), "Start (Strg+T oder F6)")
        self.assertEqual(tpy.main_key("complete"), "Strg+Leertaste")

    def test_worksheets_ask_for_the_main_keys(self):
        main = {keys[0] for keys in tpy.SHORTCUTS.values()}
        others = {key for keys in tpy.SHORTCUTS.values() for key in keys[1:]}
        for path in sorted(Path(ROOT, "tutorials", "pt").rglob("*.md")):
            for line in path.read_text(encoding="utf-8").splitlines():
                for key in re.findall(r"\*\*((?:Ctrl\+|Alt\+|Shift\+|F\d)[^*]*)\*\*", line):
                    # Uma alternativa só aparece quando se apresenta a tecla principal.
                    self.assertTrue(key in main or (key in others and "também" in line),
                                    f"{path}: {key}")

    def test_stop_from_the_editor(self):
        path = os.path.join(self.folder, "ciclo.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write("print('a correr')\nwhile True:\n  pass\n")
        tab = self.app.open_file(path)
        self.wait(lambda: self.app.state == "idle")
        before = self.console_text()
        tab.text.focus_force()
        tab.text.event_generate("<Shift-F5>")
        self.assertEqual(self.console_text(), before)        # sem nada a correr
        self.app.run_current()
        self.wait(lambda: "a correr" in self.console_text())
        tab.text.focus_force()
        tab.text.event_generate("<Shift-F5>")
        self.wait(lambda: self.app.state == "idle")
