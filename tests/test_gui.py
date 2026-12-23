"""Testes da interface: precisam de um ecrã (no Linux, por exemplo Xvfb)."""

import os
import shutil
import subprocess
import sys
import time
import unittest

from unittest.mock import patch

from support import GuiTestCase, tk, tpy, ttk


class GuiTests(GuiTestCase):
    def test_a_long_last_line_does_not_make_the_bar_flicker(self):
        """A barra horizontal tapava a linha comprida, desaparecia e voltava, sem fim. Só
        acontece com algumas alturas da janela."""
        text = "x = 1\n" * 60
        tab = self.app.open_file(self.write("longo.py", text))
        redraw, calls = tab.gutter.delete, []
        tab.gutter.delete = lambda *a: (calls.append(1), redraw(*a))

        def spin(seconds):
            limit = time.monotonic() + seconds
            while time.monotonic() < limit:
                self.root.dooneevent(2)        # sem esperar por novos eventos

        for height in range(780, 800, 3):
            self.root.geometry(f"1150x{height}")
            tab.text.delete("1.0", "end")      # sem a barra, antes de medir
            tab.text.insert("1.0", text)
            tab.text.yview("1.0")
            spin(0.7)
            bottom = int(tab.text.index(f"@0,{tab.text.winfo_height() - 1}").split(".")[0])
            lines = text.splitlines()
            lines[bottom - 1] = "# " + "x" * 400
            tab.text.delete("1.0", "end")
            tab.text.insert("1.0", "\n".join(lines))
            tab.text.yview("1.0")
            calls.clear()
            spin(0.2)
            with self.subTest(height):
                self.assertLess(len(calls), 40)

    def test_tree_hides_pycache(self):
        tree = self.app.file_tree.tree
        self.assertEqual(tree.get_children(""), (self.folder,))
        names = [tree.item(i, "text").strip() for i in tree.get_children(self.folder)]
        self.assertEqual(names, ["prog.py"])

    def test_several_folders(self):
        files = self.app.file_tree
        tree = files.tree
        fichas = os.path.join(os.path.dirname(self.folder),
                              os.path.basename(self.folder) + "-fichas")
        os.makedirs(os.path.join(fichas, "semana04"))
        self.addCleanup(shutil.rmtree, fichas, True)
        self.write(os.path.join(fichas, "semana04", "ficha.md"), "# Ficha\n")
        self.app.set_folder(fichas)
        self.assertEqual(tree.get_children(""), (self.folder, fichas))
        self.assertTrue(tree.item(self.folder, "open"))
        self.assertEqual(self.app.folder, fichas)
        # Uma subpasta de uma pasta aberta só é revelada.
        sub = os.path.join(fichas, "semana04")
        self.app.set_folder(sub)
        self.assertEqual(self.app.folders, [self.folder, fichas])
        self.assertEqual(files.selected_path(), sub)
        self.assertEqual(self.app.display_path(os.path.join(sub, "ficha.md")),
                         os.path.join(os.path.basename(fichas), "semana04", "ficha.md"))
        # Menu do botão direito: «Fechar a pasta «…»» (e não eliminar a pasta).
        tree.selection_set(fichas)
        files.menu.entryconfigure(files.menu_close, label="?")
        self.root.update()
        x, y, w, h = tree.bbox(fichas)
        files.menu.tk_popup = lambda *a: None
        files._on_menu(type("E", (), {"y": y + h // 2, "x_root": 0, "y_root": 0})())
        self.assertIn(os.path.basename(fichas), files.menu.entrycget(files.menu_close, "label"))
        self.assertEqual(str(files.menu.entrycget(files.menu_delete, "state")), "disabled")
        # Fechar a pasta fecha os ficheiros dela; a consola volta à outra pasta.
        tab = self.app.open_file(os.path.join(sub, "ficha.md"))
        tab.text.insert("end-1c", "mais\n")
        tab.refresh_now()
        original = tpy.dialogs.askyesnocancel
        tpy.dialogs.askyesnocancel = lambda *a, **k: None       # «Cancelar»
        try:
            self.assertFalse(self.app.close_folder(fichas))
            self.assertIn(fichas, self.app.folders)
            tpy.dialogs.askyesnocancel = lambda *a, **k: False  # «Não guardar»
            files.close_root()
        finally:
            tpy.dialogs.askyesnocancel = original
        self.assertEqual(self.app.folders, [self.folder])
        self.assertEqual(tree.get_children(""), (self.folder,))
        self.assertEqual(self.app.tabs, {})
        self.assertEqual(self.app.folder, self.folder)
        self.assertEqual(tpy.load_config()["folders"], [self.folder])
        # Abrir a pasta acima de uma aberta: fica no lugar dela.
        parent = os.path.dirname(self.folder)
        self.app.set_folder(fichas)
        self.app.set_folder(parent, restart=False)
        self.assertEqual(self.app.folders, [parent])
        self.app.set_folder(self.folder, restart=False, replace=True)
        # Sem pastas: o explorador mostra «Abrir pasta».
        self.app.close_folder(self.folder)
        self.assertEqual(tree.get_children(""), ())
        self.assertTrue(files.empty.winfo_manager())

    def test_folders_are_restored(self):
        other = os.path.join(self.folder, "..", os.path.basename(self.folder) + "-outra")
        other = os.path.abspath(other)
        os.mkdir(other)
        self.addCleanup(shutil.rmtree, other, True)
        self.app.set_folder(other)
        self.app.quit()
        self.root = tk.Tk()
        self.app = tpy.App(self.root)
        self.assertEqual(self.app.folders, [self.folder, other])
        self.assertEqual(self.app.folder, other)

    def test_long_names_are_not_cut(self):
        sub = os.path.join(self.folder, "Introdução à Programação", "semana01")
        os.makedirs(sub)
        long_name = "exercicio_01_conversao_de_unidades_de_velocidade.py"
        path = self.write(os.path.join(sub, long_name), "")
        files = self.app.file_tree
        files.refresh()
        files.reveal(path)
        self.wait(lambda: files._fit_id is None)
        needed = files.item_font.measure(" " + long_name)
        self.assertGreaterEqual(int(files.tree.column("#0", "minwidth")), needed)
        row_height = int(str(ttk.Style().lookup("Files.Treeview", "rowheight")))
        self.assertGreaterEqual(row_height, files.item_font.metrics("linespace"))

    def test_switch_theme_reloads_in_dark(self):
        self.assertEqual(self.app.theme_button.cget("text").strip(), "Claro")
        self.app.open_file(os.path.join(self.folder, "prog.py"))
        self.app.switch_theme(ask=lambda: True)
        self.assertTrue(self.app.restart_requested)
        self.assertEqual(tpy.load_config().get("theme"), "dark")
        self.root = tk.Tk()
        self.app = tpy.App(self.root)            # como main() faz ao recarregar
        try:
            self.wait(lambda: self.app.state == "idle")
            self.assertEqual(self.app.theme_mode, "dark")
            self.assertEqual(self.app.theme_button.cget("text").strip(), "Escuro")
            self.assertEqual(self.app.console.text.cget("bg"), tpy.COLORS_DARK["console_bg"])
            self.assertEqual(str(self.app.file_tree.menu.cget("background")),
                             tpy.THEME_DARK["panel"])
            tab = self.app.tabs[os.path.join(self.folder, "prog.py")]
            self.assertEqual(tab.text.cget("bg"), tpy.COLORS_DARK["bg"])
        finally:
            self.app.config["theme"] = "light"
            tpy.save_config(self.app.config)
            tpy.set_palette("light")

    def test_cancelled_theme_switch_keeps_window(self):
        self.app.switch_theme(ask=lambda: False)
        self.assertFalse(self.app.restart_requested)
        self.assertEqual(self.app.theme_mode, "light")

    def test_about_shows_project_page(self):
        texts = []

        def inspect():
            for name in self.root.tk.splitlist(self.root.tk.call("winfo", "children", ".")):
                widget = self.root.nametowidget(name)
                if isinstance(widget, tk.Toplevel):
                    stack = [widget]
                    while stack:
                        w = stack.pop()
                        stack.extend(w.winfo_children())
                        if isinstance(w, tk.Label):
                            texts.append(str(w.cget("text")))
                    widget.destroy()

        self.root.after(300, inspect)
        self.app.show_about()
        joined = "\n".join(texts)
        self.assertIn("github.com/tiagoatdium", joined)
        self.assertIn(tpy.VERSION, joined)

    def test_quit_asks_for_confirmation(self):
        self.assertTrue(self.root.bind("<Control-q>"))
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.insert("end-1c", "# por guardar\n")
        tab.refresh_now()
        self.app.request_quit(ask=lambda: False)          # "Cancelar": nada muda
        self.assertTrue(self.root.winfo_exists())
        self.assertIn(tab.path, self.app.tabs)
        asked = []
        original = tpy.dialogs.askyesnocancel
        tpy.dialogs.askyesnocancel = lambda *a, **k: asked.append(a) or None
        try:
            self.app.request_quit(ask=lambda: True)       # sair, mas cancelar ao guardar
        finally:
            tpy.dialogs.askyesnocancel = original
        self.assertEqual(len(asked), 1)
        self.assertTrue(self.root.winfo_exists())
        self.assertTrue(tab.dirty)

    def test_completion_in_editor(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        t = tab.text
        t.insert("end-1c", "import math\npri")
        t.mark_set("insert", "end-1c")
        tab.completer.trigger()                       # uma só sugestão: completa logo
        self.assertTrue(tab.content().endswith("print"))
        t.insert("end-1c", "\nx = math.")
        t.mark_set("insert", "end-1c")
        tab.completer.trigger()                       # várias: aparece a lista
        self.assertIsNotNone(tab.completer.popup)
        t.insert("insert", "s")                       # filtrar enquanto se escreve
        import types
        tab.completer._refilter(types.SimpleNamespace(keysym="s"))
        words = [w.strip() for w in tab.completer.listbox.get(0, "end")]
        self.assertTrue(words and all(w.startswith("s") for w in words), words)
        index = words.index("sqrt")
        tab.completer._move(index)
        tab.completer._accept()
        self.assertTrue(tab.content().endswith("x = math.sqrt"))
        self.assertIsNone(tab.completer.popup)
        t.insert("end-1c", "\nzzz_nada")
        t.mark_set("insert", "end-1c")
        tab.completer.trigger()
        self.assertIn("Sem sugestões", str(self.app.status_left.cget("text")))

    def test_completion_in_console_with_real_keys(self):
        self.type_in_console('texto = "abc"')
        self.wait(lambda: self.app.state == "idle" and self.console_text().endswith(">>> "))
        text = self.app.console.text
        text.focus_force()
        keys = list("texto.up")

        def press():
            if keys:
                key = keys.pop(0)
                text.event_generate("<KeyPress>", keysym={".": "period"}.get(key, key))
                self.root.after(15, press)
            else:
                text.event_generate("<Control-space>")
                self.root.after(500, self.root.quit)

        self.root.after(100, press)
        self.root.after(8000, self.root.quit)
        self.root.mainloop()
        self.assertTrue(self.console_text().endswith(">>> texto.upper"), self.console_text()[-60:])

    def test_completion_can_be_disabled(self):
        self.app.config["autocomplete"] = False
        tpy.save_config(self.app.config)
        self.app.shutdown()
        self.root = tk.Tk()
        self.app = tpy.App(self.root, folder=self.folder)
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        self.assertFalse(hasattr(tab, "completer"))
        self.assertFalse(tab.text.bind("<Control-space>"))

    def test_run_and_test_shortcuts(self):
        for sequence in ("<Control-r>", "<F5>", "<Control-t>", "<F6>"):
            self.assertTrue(self.root.bind(sequence), sequence)
        # O Tk troca duas letras com Ctrl+T (Emacs): não pode acontecer.
        self.assertFalse(self.root.bind_class("Text", "<Control-t>"))
        self.assertIn("Ctrl+R", self.app.run_button.cget("text"))

    def test_help_follows_zoom(self):
        self.app.show_help()
        body = self.app.help_fonts["body"]
        before = body.actual("size")
        self.app.zoom(+2)
        self.assertEqual(body.actual("size"), before + 2)
        self.app.zoom(0)
        self.assertEqual(body.actual("size"), before)

    def test_wheel_zooms_only_the_panel_under_the_mouse(self):
        app = self.app
        app.show_help()
        tab = app.open_file(self.write("longo.py", "x = 1\n" * 300))
        tab.text.yview("100.0")
        self.root.update()

        def sizes():
            return {name: fonts[0][0].actual("size") for name, fonts in app.panel_fonts.items()}

        for panel, widget in (("editor", tab.text), ("editor", tab.gutter),
                              ("console", app.console.text), ("text", app.help_tab.text),
                              ("explorer", app.file_tree.tree),
                              ("variables", app.console.variables.tree)):
            with self.subTest(panel):
                before, top = sizes(), tab.text.index("@0,0")
                for sequence in ("<Control-Button-4>", "<Control-Button-4>", "<Control-Button-5>"):
                    widget.event_generate(sequence, x=5, y=5)
                    self.root.update()
                after = sizes()
                self.assertEqual({k for k in after if after[k] != before[k]}, {panel})
                self.assertEqual(after[panel], before[panel] + 1)
                self.assertEqual(tab.text.index("@0,0"), top)      # sem deslocar o texto
        style = ttk.Style(self.root)
        self.assertGreaterEqual(int(style.lookup("Explorer.Files.Treeview", "rowheight")),
                                app.explorer_font.metrics("linespace"))
        app.zoom(-1, "console")
        app.quit()
        saved = tpy.load_config()
        self.assertEqual((saved["font_size"], saved["zoom"]),
                         (14, {"console": 0, "text": 1, "explorer": 1, "variables": 1}))
        self.root = tk.Tk()                    # para o tearDown
        self.app = tpy.App(self.root)
        self.assertEqual(self.app.zooms["explorer"], 1)

    def test_keys_zoom_every_panel(self):
        app = self.app
        before = {k: v[0][0].actual("size") for k, v in app.panel_fonts.items()}
        app.console.variables.set_view("boxes")
        app.zoom(+1)
        self.assertEqual({k: v[0][0].actual("size") for k, v in app.panel_fonts.items()},
                         {k: v + 1 for k, v in before.items()})
        self.assertGreater(app.console.variables.boxes.zoom, 1)
        app.zoom(0)
        self.assertEqual({k: v[0][0].actual("size") for k, v in app.panel_fonts.items()}, before)
        self.assertEqual(app.console.variables.boxes.zoom, 1)

    def test_the_about_button_keeps_its_name(self):
        self.root.geometry(f"{int(1180 * self.app.ui_scale)}x700")
        self.wait(lambda: self.app._toolbar_compact)
        button = self.app.about_button
        self.assertEqual(str(button.cget("compound")), "left")
        self.assertLess(button.winfo_x() + button.winfo_width(), self.root.winfo_width())
        titles = []

        def inspect():
            for widget in self.root.winfo_children():
                if isinstance(widget, tk.Toplevel):
                    titles.append(widget.title())
                    widget.destroy()

        self.root.after(300, inspect)
        button.invoke()
        self.assertEqual(titles, [tpy._("About") + " tpy"])

    def test_toolbar_becomes_compact_when_narrow(self):
        full = self.app._toolbar_full_width or self.app.toolbar.winfo_reqwidth()
        if full + 40 < self.root.winfo_screenwidth():
            self.root.geometry(f"{full + 40}x780")
            self.wait(lambda: self.app.toolbar.winfo_width() >= full)
            self.app._fit_toolbar()
            self.assertFalse(self.app._toolbar_compact)
        self.root.geometry("800x600")
        self.wait(lambda: self.app.toolbar.winfo_width() < 900)
        self.app._fit_toolbar()
        self.assertTrue(self.app._toolbar_compact)
        self.assertEqual(str(self.app.run_button.cget("compound")), "left")

    def test_toolbar_follows_the_work(self):
        """Preparar, executar e testar, investigar. A consola tem os seus botões."""
        buttons = [b for b in self.app.toolbar.winfo_children() if isinstance(b, ttk.Button)]
        self.root.update()
        order = [b.tpy_key for b in sorted(buttons, key=lambda b: b.winfo_x())]
        self.assertEqual(order, ["book", "open", "new", "save", "run_white", "stop", "tests",
                                 "step", "count", "package", "layout", "globe", "theme", "help", "about"])
        self.assertIn("Ctrl+T", self.app.tests_button.cget("text"))
        console = self.app.console
        self.assertEqual(console.clear_button.cget("text"), "Limpar")
        console.write("lixo\n", "out")
        console.clear_button.invoke()
        self.assertNotIn("lixo", console.text.get("1.0", "end"))

    def test_tests_keep_the_text_in_a_laptop(self):
        self.root.geometry("1366x700")
        self.wait(lambda: self.app.toolbar.winfo_width() == 1366)
        self.app._fit_toolbar()
        if self.app.ui_scale <= 1.05:
            self.assertEqual(str(self.app.tests_button.cget("compound")), "left")

    def test_stop_is_only_active_while_something_runs(self):
        stop = self.app.stop_button
        self.wait(lambda: self.app.state == "idle")
        self.assertTrue(stop.instate(["disabled"]))
        path = os.path.join(self.folder, "ciclo.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write("while True:\n  pass\n")
        self.app.open_file(path)
        self.app.run_current()
        self.wait(lambda: stop.instate(["!disabled"]))
        stop.invoke()
        self.wait(lambda: self.app.state == "idle")
        self.assertTrue(stop.instate(["disabled"]))

    def test_first_start_asks_for_the_language(self):
        """Num processo à parte, como o aluno: a janela da língua fecha e abre o editor."""
        config = os.path.join(self.folder, "novo.json")
        script = self.write("arranque.py", """
import sys
sys.path.insert(0, sys.argv[1])
from support import tk, tpy
del tpy.os.environ["TPY_LANG"]
answer, original = sys.argv[2], tk.Tk.mainloop

def mainloop(window):
    if hasattr(window, "language_buttons"):
        print("pergunta")
        button = window.language_buttons.get(answer)
        window.after(1, button.invoke if button else window.destroy)
    original(window)

class FakeApp:
    restart_requested = False

    def __init__(self, root, folder=None):
        print("editor", tpy.load_config().get("language"))
        root.after(1, root.destroy)

tk.Tk.mainloop, tpy.App = mainloop, FakeApp
tpy.main([])
print("fim")
""")

        def start(answer):
            done = subprocess.run(
                [sys.executable, script, os.path.dirname(os.path.abspath(__file__)), answer],
                env=dict(os.environ, TPY_CONFIG=config), capture_output=True, text=True, timeout=60)
            return done.stdout.split() or done.stderr

        self.assertEqual(start("fechar"), ["pergunta", "fim"])       # não abre
        self.assertFalse(os.path.exists(config))
        self.assertEqual(start("pt"), ["pergunta", "editor", "pt", "fim"])
        self.assertEqual(start("en"), ["editor", "pt", "fim"])       # só pergunta uma vez

    def test_offer_course_folder(self):
        documents = os.path.join(self.folder, "Documents")
        os.mkdir(documents)
        original = tpy.default_folder
        tpy.default_folder = lambda: documents
        try:
            self.app.offer_course_folder(ask=lambda title, message: False)
            self.assertEqual(self.app.folder, documents)
            self.assertFalse(os.path.exists(os.path.join(documents, tpy.COURSE_FOLDER)))
            questions = []
            self.app.offer_course_folder(ask=lambda title, message: questions.append(message) or True)
            course = os.path.join(documents, tpy.COURSE_FOLDER)
            self.assertTrue(os.path.isdir(course))
            self.assertEqual(self.app.folder, course)
            self.assertIn(f"«{tpy.COURSE_FOLDER}»", questions[0])
            self.assertEqual(tpy.load_config().get("folder"), course)
            self.assertEqual(self.app.course_folder(), course)
            # Se a pasta já existe, abre-a sem perguntar.
            self.app.offer_course_folder(ask=lambda title, message: self.fail("perguntou"))
            # «Escolher outra pasta…»: a pasta do curso passa a ser a escolhida.
            self.app.backend.kill()
            os.rmdir(course)
            mine = os.path.join(self.folder, "exemplo")
            os.mkdir(mine)
            self.app.offer_course_folder(ask=lambda title, message: "choose",
                                         browse=lambda: mine)
            self.assertEqual(self.app.course_folder(), mine)
            self.assertEqual(self.app.folder, mine)
        finally:
            tpy.default_folder = original

    def test_explorer_width_is_restored(self):
        self.root.geometry("1200x780")
        self.root.update()
        self.wait(lambda: self.app._sash_done)
        self.app.main_pane.sashpos(0, 300)
        self.app._on_sash_release()
        self.app.classroom_layout()             # F8 só estreita até fechar
        self.app.quit()
        self.assertEqual(tpy.load_config()["chosen_explorer_width"], 300)
        self.root = tk.Tk()
        self.app = tpy.App(self.root)
        self.root.geometry("1200x780")
        self.wait(lambda: self.app._sash_done)
        self.assertAlmostEqual(self.app.main_pane.sashpos(0), 300, delta=8)

    def test_explorer_follows_the_window_until_dragged(self):
        """Ao maximizar, o explorador ficava com a largura da janela pequena."""
        app, scale = self.app, self.app.ui_scale

        def resize(width):
            self.root.geometry(f"{width}x700")
            self.wait(lambda: abs(app.main_pane.winfo_width() - width) < 30)
            app._on_main_configure()
            self.root.update()
            return app.main_pane.sashpos(0)

        small, large = resize(int(1100 * scale)), resize(int(1900 * scale))
        self.assertAlmostEqual(small, 1100 * scale * 0.2, delta=8)
        self.assertAlmostEqual(large, 1900 * scale * 0.2, delta=8)
        app.main_pane.event_generate("<ButtonRelease-1>", x=large, y=10)   # só um clique
        self.assertIsNone(app.explorer_width)
        self.assertAlmostEqual(resize(int(1100 * scale)), small, delta=3)
        app.quit()
        self.assertNotIn("chosen_explorer_width", tpy.load_config())
        self.root = tk.Tk()                    # para o tearDown
        self.app = tpy.App(self.root)

    def test_clear_console(self):
        self.type_in_console("print('linha antiga')")
        self.wait(lambda: self.app.state == "idle" and "linha antiga\n" in self.console_text())
        self.app.console.text.insert("end-1c", "x = 1")
        self.root.event_generate("<Control-l>")
        self.app.console.clear()
        self.assertEqual(self.console_text(), ">>> x = 1")

    def test_explorer_keeps_width_when_window_resizes(self):
        pane = self.app.main_pane

        def resize(width):
            self.root.geometry(f"{width}x700")
            self.wait(lambda: abs(pane.winfo_width() - width) < 30)
            self.app._on_main_configure()
            self.root.update()
            return pane.sashpos(0)

        minimum = int(tpy.EXPLORER_MIN_WIDTH * self.app.ui_scale)
        resize(1400)
        pane.sashpos(0, 330)                                   # a largura escolhida
        self.app._on_sash_release()
        wide = pane.sashpos(0)
        self.assertAlmostEqual(resize(1100), wide, delta=2)
        self.assertGreaterEqual(resize(420), minimum - 2)      # nunca desaparece
        self.assertAlmostEqual(resize(1400), wide, delta=2)    # volta ao que era
        pane.sashpos(0, 10)                                    # arrastar demasiado
        self.app._clamp_sash()
        self.app._on_sash_release()
        self.assertGreaterEqual(pane.sashpos(0), minimum - 2)

    # -- testes, pacotes e separadores ----------------------------------------

    def banners(self):
        text = self.app.console.text
        found = []
        for kind in tpy.BANNER_KINDS:
            ranges = text.tag_ranges(f"banner_{kind}")
            for a, b in zip(ranges[0::2], ranges[1::2]):
                found.append((float(text.index(a)), kind, text.get(a, b).strip()))
        return [(kind, label) for _, kind, label in sorted(found)]

    def wait_job(self):
        self.wait(lambda: self.app.job is None and self.app.state == "idle", timeout=60)

    def fake_command(self, name, code):
        """Substitui pytest_command ou pip_command por um programa simulado."""
        import sys
        original = getattr(tpy, name)
        setattr(tpy, name, lambda *args, **kw: [sys.executable, "-c", code])
        self.addCleanup(setattr, tpy, name, original)

    def use_test_env(self):
        """O Python dos testes como se fosse o ambiente do tpy."""
        import sys
        self.app.env = tpy.PythonEnv("managed", sys.executable, "/ambiente/de/teste")
        from unittest.mock import patch
        env = patch.object(tpy, "select_environment", return_value=self.app.env)
        env.start()
        self.addCleanup(env.stop)

    def test_run_tests_with_pytest(self):
        import importlib.util
        if importlib.util.find_spec("pytest") is None:
            self.skipTest("pytest não instalado")
        self.use_test_env()
        self.write("conta.py", "def dobro(x):\n    return 2 * x\n")
        self.write("test_conta.py", "from conta import dobro\n\n"
                                    "def test_ok():\n    assert dobro(2) == 4\n\n"
                                    "def test_falha():\n    assert dobro(2) == 5\n")
        self.app.open_file(os.path.join(self.folder, "test_conta.py"))
        self.app.run_tests()
        self.assertIsNotNone(self.app.job)
        self.wait_job()
        self.assertIn(("fail", "Testes: 1 falhou, 1 passou"), self.banners())
        self.assertTrue(self.console_text().endswith(">>> "))
        # a ligação "test_conta.py:7:" abre o ficheiro nessa linha
        links = [v for v in self.app.console._links.values()
                 if v[0].endswith("test_conta.py")]
        self.assertTrue(links, self.console_text())
        self.assertEqual(links[-1][1], 7)
        # lista dos testes, com o obtido/esperado
        text = self.console_text()
        self.assertIn("Resultados dos testes\n  \u2714 test_ok\n  \u2718 test_falha  test_conta.py:7\n"
                      "      Obtido:   4   (dobro(2))\n      Esperado: 5\n", text)
        self.assertIn((os.path.join(self.folder, "test_conta.py"), 7),
                      self.app.console._links.values())
        # a pasta temporária do relatório foi apagada
        self.assertIsNone(self.app.job_report_dir)

    def test_test_results_point_to_the_students_code(self):
        import importlib.util
        if importlib.util.find_spec("pytest") is None:
            self.skipTest("pytest não instalado")
        self.use_test_env()
        self.write("conta.py", "def inverso(x):\n    return 1 / x\n")
        self.write("test_conta.py", "from conta import inverso\n\n"
                                    "def test_zero():\n    assert inverso(0) == 0\n")
        self.app.open_file(os.path.join(self.folder, "test_conta.py"))
        self.app.run_tests()
        self.wait_job()
        text = self.console_text()
        self.assertIn("\u2718 test_zero  test_conta.py:4  conta.py:2\n"
                      "      ZeroDivisionError: division by zero\nDica: ", text)
        self.assertIn((os.path.join(self.folder, "conta.py"), 2),
                      self.app.console._links.values())

    def test_missing_pytest_offers_installation(self):
        self.fake_command("pytest_command",
                          "import sys; print('No module named pytest'); sys.exit(1)")
        self.use_test_env()
        offered = []
        self.app._offer_pytest = lambda: offered.append(True)
        self.app.run_tests()
        self.wait_job()
        self.assertEqual(offered, [True])
        self.assertIn(("info", "O pytest não está instalado"), self.banners())

    def test_install_package_restarts_interpreter(self):
        self.fake_command("pip_command", "print('Successfully installed numpy')")
        self.use_test_env()
        self.app.install_package("numpy")
        self.wait_job()
        self.assertIn(("ok", "Instalação concluída"), self.banners())
        self.wait(lambda: self.app.state == "idle"
                  and "para usar o pacote instalado" in self.console_text())

    def test_install_rejects_invalid_names(self):
        errors = []
        original = tpy.dialogs.showerror
        tpy.dialogs.showerror = lambda *a, **k: errors.append(a)
        try:
            self.app.install_package("numpy; rm -rf /")
        finally:
            tpy.dialogs.showerror = original
        self.assertTrue(errors)
        self.assertIsNone(self.app.job)

    def test_stop_interrupts_tests(self):
        self.fake_command("pytest_command", "import time; print('a correr'); time.sleep(30)")
        self.use_test_env()
        self.app.run_tests()
        self.wait(lambda: "a correr" in self.console_text())
        self.app.interrupt()
        self.wait_job()
        self.assertIn(("fail", "Testes interrompidos"), self.banners())

    def test_first_tests_prepare_environment(self):
        """Sem ambiente: Testes cria o ambiente do tpy, instala o pytest,
        reinicia o interpretador com esse Python e só depois testa."""
        import sys
        venv = tpy.managed_venv_dir()
        # Sem ligações simbólicas, que podem exigir privilégios em Windows.
        create = ("import venv; venv.EnvBuilder(with_pip=False).create("
                  f"{venv!r}); print('ambiente criado')")
        original = tpy.venv_create_command
        tpy.venv_create_command = lambda path: [sys.executable, "-c", create]
        self.addCleanup(setattr, tpy, "venv_create_command", original)
        self.addCleanup(lambda: __import__("shutil").rmtree(venv, True))
        self.fake_command("pip_command", "print('Successfully installed pytest')")
        self.fake_command("pytest_command", "print('=== 3 passed in 0.01s ==='); raise SystemExit(0)")
        self.assertEqual(self.app.env.kind, "base")
        from unittest.mock import patch
        with patch.object(tpy, "launcher_has", return_value=False):
            self.app.run_tests()
        self.wait(lambda: ("ok", "Testes: 3 passaram") in self.banners(), timeout=60)
        kinds = [label for kind, label in self.banners()]
        self.assertEqual(kinds[0], "Preparar o ambiente Python  (só na primeira vez)")
        self.assertIn("Instalar  pytest", kinds)
        self.assertEqual(self.app.env.kind, "managed")
        self.assertEqual(self.app.backend.python, tpy.venv_python(venv))
        self.assertIn("ambiente do tpy", self.app.status_python.cget("text"))

    def test_real_environment_is_used_by_the_interpreter(self):
        import importlib.util
        import subprocess
        import sys
        check = subprocess.run([sys.executable, "-c", "import ensurepip, venv"],
                               capture_output=True)
        if check.returncode != 0:
            self.skipTest("este Python não cria ambientes virtuais (sem ensurepip)")
        venv = tpy.managed_venv_dir()
        self.addCleanup(lambda: __import__("shutil").rmtree(venv, True))
        self.app._prepare_environment(packages=())
        self.wait(lambda: self.app.env.kind == "managed" and self.app.state == "idle"
                  and self.app.job is None
                  and "ambiente do tpy" in self.console_text(), timeout=120)
        self.wait(lambda: self.app.state == "idle")
        self.type_in_console("import sys; print(sys.prefix)")
        self.wait(lambda: os.path.realpath(venv) in self.console_text()
                  or venv in self.console_text(), timeout=20)

    def test_open_tabs_are_reopened(self):
        self.write("outro.py", "x = 1\n")
        self.app.open_file(os.path.join(self.folder, "prog.py"))
        self.app.open_file(os.path.join(self.folder, "outro.py"))
        self.app.open_file(os.path.join(self.folder, "prog.py"))   # ativo
        self.app.quit()
        self.root = tk.Tk()
        self.app = tpy.App(self.root)          # sem pasta: usa a configuração
        self.wait(lambda: self.app.state == "idle")
        self.assertEqual(sorted(os.path.basename(p) for p in self.app.tabs),
                         ["outro.py", "prog.py"])
        self.assertEqual(os.path.basename(self.app.current_tab().path), "prog.py")

    def test_dialogs_and_menus_follow_theme(self):
        # Eliminar: Enter escolhe "Cancelar" (opção segura); Eliminar a vermelho.
        answers = []

        def press(key):
            for name in self.root.tk.splitlist(self.root.tk.call("winfo", "children", ".")):
                if self.root.tk.call("winfo", "class", name) == "Toplevel":
                    self.root.nametowidget(name).focus_get().event_generate(key)

        self.root.after(300, lambda: press("<Return>"))
        answers.append(tpy.dialogs.askyesno("Eliminar", "Eliminar «x»?", parent=self.root,
                                            yes="Eliminar", no="Cancelar", danger=True))
        self.root.after(300, lambda: press("<Return>"))
        answers.append(tpy.dialogs.askyesnocancel("Guardar", "Guardar «x»?", parent=self.root))
        self.assertEqual(answers, [False, True])
        menu = self.app.file_tree.menu
        self.assertEqual(str(menu.cget("background")), tpy.THEME_LIGHT["panel"])

    def test_switch_language_reloads_in_english(self):
        self.app.open_file(os.path.join(self.folder, "prog.py"))
        self.app.switch_language("en", ask=lambda: True)
        self.assertTrue(self.app.restart_requested)
        self.assertEqual(tpy.load_config().get("language"), "en")
        self.root = tk.Tk()
        self.app = tpy.App(self.root)            # como main() faz ao recarregar
        try:
            self.wait(lambda: self.app.state == "idle")
            self.assertEqual(tpy.current_language(), "en")
            self.assertEqual(self.app.run_button.cget("text").strip(), "Run  Ctrl+R")
            self.assertEqual(str(self.app.language_button.cget("text")).strip(), "EN")
            self.assertIn("prog.py", [os.path.basename(p) for p in self.app.tabs])
            self.assertIn("Ready", str(self.app.status_left.cget("text")))
        finally:
            self.app.config["language"] = "pt"
            tpy.save_config(self.app.config)
            tpy.set_language("pt")

    def test_cancelled_language_switch_keeps_window(self):
        self.app.switch_language("de", ask=lambda: False)
        self.assertFalse(self.app.restart_requested)
        self.assertEqual(tpy.current_language(), "pt")

    def test_cyclic_gc_runs_only_on_main_thread(self):
        # Com o recolector automático ligado, um __del__ de um objeto Tk
        # podia correr na thread de leitura e bloquear a consola.
        import gc
        self.assertFalse(gc.isenabled())

    def test_typing_real_keys_in_console(self):
        # Teclas a sério (bindings do Tk), não inserções diretas: o Tk faz
        # verificações internas que falham de propósito (por exemplo,
        # "compare sel.first" sem seleção) e não podem fechar o editor.
        # O tkinter só relança estes erros dentro do mainloop: correr um.
        text = self.app.console.text
        text.focus_force()
        keys = ["p", "r", "i", "n", "t", "parenleft", "4", "2", "parenright",
                "BackSpace", "parenright", "Return"]

        def press():
            if keys:
                text.event_generate("<KeyPress>", keysym=keys.pop(0))
                self.root.after(20, press)
            elif "print(42)\n42\n>>> " in self.console_text():
                # Selecionar texto antigo e escrever: não pode apagar a saída.
                text.tag_add("sel", "1.0", "1.3")
                text.event_generate("<KeyPress>", keysym="x")
                self.root.after(100, self.root.quit)
            else:
                self.root.after(20, press)

        self.root.after(100, press)
        self.root.after(10000, self.root.quit)   # salvaguarda
        self.root.mainloop()
        self.assertIn("print(42)\n42\n", self.console_text())
        self.assertTrue(self.console_text().endswith(">>> x"))

    def test_shell_prompt_on_start(self):
        self.assertTrue(self.console_text().endswith(">>> "))

    def test_step_by_step(self):
        path = self.write("media.py", (
            "def media(valores):\n"          # 1
            "    total = 0\n"                # 2
            "    for v in valores:\n"        # 3
            "        total = total + v\n"    # 4
            "    return total / len(valores)\n"  # 5
            "\n"
            "m = media([4, 6])\n"            # 7
            "print('Média:', m)\n"           # 8
        ))
        app = self.app
        tab = app.open_file(path)
        app.step_current()

        def pause(count):
            self.wait(lambda: len(app.steps) == count and not app.step_waiting)

        pause(1)
        tab.toggle_breakpoint(8)          # conta a partir do passo seguinte
        self.assertTrue(app.step_bar.winfo_manager())
        self.assertEqual(tab.step_line, 1)
        self.assertIn("ponto de paragem", app.status_left.cget("text"))
        self.assertIn("disabled", app.step_bar.buttons["back"].state())
        self.assertIn("disabled", app.step_bar.buttons["forward"].state())
        # «Até ao fim da função» só faz sentido dentro de uma função.
        self.assertIn("disabled", app.step_bar.buttons["out"].state())
        self.assertEqual(app.step_key("out"), "break")
        self.assertEqual(len(app.steps), 1)
        for count, line in ((2, 7), (3, 2), (4, 3), (5, 4)):
            app.step_key("right")             # Alt+→
            pause(count)
            self.assertEqual(tab.step_line, line)
        self.assertNotIn("disabled", app.step_bar.buttons["out"].state())
        # Dentro de media(): a linha anterior fica marcada e as chamadas aparecem.
        self.assertEqual(tab.text.tag_ranges("step_done")[0].string, "3.0")
        variables = app.console.variables
        self.assertTrue(variables.calls_box.winfo_manager())
        labels = [variables.calls.item(i, "text") for i in variables.calls.get_children()]
        self.assertEqual(labels, ["programa principal  ·  linha 7", "media()  ·  linha 4"])
        rows = {variables.tree.item(i, "values")[0]: variables.tree.item(i, "tags")
                for i in variables.tree.get_children()}
        self.assertEqual(set(rows), {"total", "v", "valores"})
        self.assertIn("changed", rows["v"])
        # Clicar na chamada de fora mostra as variáveis do programa principal.
        variables.calls.selection_set("0")
        self.root.update()
        names = [variables.tree.item(i, "values")[0] for i in variables.tree.get_children()]
        self.assertEqual(names, ["media"])

        app.step_key("back")                  # Alt+←
        self.assertEqual(tab.step_line, 3)
        self.assertIn("A rever o passo 4 de 5", app.status_left.cget("text"))
        self.assertIn("disabled", app.step_bar.buttons["into"].state())
        app.step_command("into")          # no passado, os passos não correm
        self.assertEqual(len(app.steps), 5)
        app.step_key("right")                 # ao rever, Alt+→ avança
        self.assertEqual(len(app.steps), 5)
        self.assertEqual(tab.step_line, 4)
        self.assertNotIn("disabled", app.step_bar.buttons["into"].state())

        app.step_command("continue")
        pause(6)
        self.assertEqual(tab.step_line, 8)
        self.assertEqual(tab.text.tag_ranges("step_done"), ())
        self.assertIn("media() devolveu 5.0", app.status_left.cget("text"))
        self.assertFalse(variables.calls_box.winfo_manager())

        app.step_key("continue")              # Alt+R
        self.wait(lambda: app.state == "idle")
        self.assertIn("Média: 5.0", self.console_text())
        self.assertFalse(app.step_bar.winfo_manager())
        self.assertIsNone(tab.step_line)
        self.assertEqual(tab.text.tag_ranges("step_next"), ())

    def test_step_to_the_end_of_a_function(self):
        path = self.write("f.py", "def f():\n    a = 1\n    b = 2\n    return a + b\n\nx = f()\ny = x\n")
        app = self.app
        app.open_file(path)
        self.assertEqual(app.step_key("right"), None)   # sem passo a passo: nada
        self.assertEqual(app.step_key("continue"), "break")   # Alt+R começa
        for count in (1, 2, 3, 4):
            self.wait(lambda: len(app.steps) == count and not app.step_waiting)
            if count < 4:
                app.step_key("right")
        self.assertEqual(app.steps[-1]["line"], 3)        # dentro de f()
        app.step_key("out")                               # Alt+↑
        self.wait(lambda: len(app.steps) == 5 and not app.step_waiting)
        self.assertEqual(app.steps[-1]["line"], 7)
        self.assertIn("f() devolveu 3", app.status_left.cget("text"))
        for sequence in ("<Alt-r>", "<Alt-Right>", "<Alt-Left>", "<Alt-Up>"):
            self.assertTrue(self.root.bind(sequence))
        app.step_key("continue")
        self.wait(lambda: app.state == "idle")

    def test_step_by_step_runs_to_the_first_breakpoint(self):
        app = self.app
        tab = app.open_file(os.path.join(self.folder, "prog.py"))
        tab.toggle_breakpoint(4)
        app.step_current()
        self.wait(lambda: len(app.steps) == 1 and not app.step_waiting)
        self.assertEqual(tab.step_line, 4)
        self.assertEqual(tab.text.tag_ranges("step_done"), ())
        self.assertNotIn("ponto de paragem", app.status_left.cget("text"))
        app.step_key("continue")
        self.wait(lambda: app.state == "idle")
        self.assertIn("início", self.console_text())

    def test_breakpoints_are_remembered_and_cleared(self):
        app = self.app
        path = os.path.join(self.folder, "prog.py")
        other = self.write("outro.py", "x = 1\ny = 2\n")
        tab = app.open_file(path)
        tab.toggle_breakpoint(2)
        self.assertEqual(app.config["breakpoints"], {path: [2]})
        app.close_tab(tab)
        tab = app.open_file(path)
        self.assertEqual(tab.breakpoint_lines(), [2])
        # Recarregar do disco (mudou fora do tpy) mantém as linhas.
        with open(path, "a", encoding="utf-8") as f:
            f.write("print('fim')\n")
        os.utime(path, (time.time() + 5, time.time() + 5))
        tab.reload_if_changed()
        self.assertIn("fim", tab.content())
        self.assertEqual(tab.breakpoint_lines(), [2])
        # Um ficheiro fechado com pontos de paragem guardados.
        app.open_file(other).toggle_breakpoint(1)
        app.close_tab(app.tabs[other])
        self.assertEqual(app.all_breakpoints(), {path: [2], other: [1]})

        tab.fill_gutter_menu(2)
        menu = tab.gutter_menu
        self.assertIn("Tirar o ponto de paragem da linha 2", menu.entrycget(0, "label"))
        tab.fill_gutter_menu(3)
        self.assertIn("Pôr um ponto de paragem na linha 3", menu.entrycget(0, "label"))
        menu.invoke(2)                    # só deste ficheiro
        self.assertEqual(tab.breakpoint_lines(), [])
        self.assertEqual(app.all_breakpoints(), {other: [1]})
        tab.fill_gutter_menu(1)
        self.assertEqual(str(menu.entrycget(2, "state")), "disabled")
        menu.invoke(3)                    # todos
        self.assertEqual(app.all_breakpoints(), {})
        tab.fill_gutter_menu(1)
        self.assertEqual(str(menu.entrycget(3, "state")), "disabled")

    def test_breakpoints_follow_the_text(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        self.root.update()
        info = tab.text.dlineinfo("2.0")
        tab._on_gutter_click(type("E", (), {"y": info[1] + 2})())
        self.assertEqual(tab.breakpoint_lines(), [2])
        tab.text.insert("1.0", "# comentário\n")
        self.assertEqual(tab.breakpoint_lines(), [3])
        tab.toggle_breakpoint(3)
        self.assertEqual(tab.breakpoint_lines(), [])

    def test_run_then_use_functions(self):
        self.run_file("prog.py")
        self.assertIn("início", self.console_text())
        self.type_in_console("dobro(21)")
        self.wait(lambda: self.app.state == "idle" and "42" in self.console_text())
        self.assertTrue(self.console_text().endswith("42\n>>> "))

    def test_continuation_prompt_and_auto_indent(self):
        self.type_in_console("for i in range(2):")
        self.assertTrue(self.console_text().endswith("... " + "  "))
        self.type_in_console("print(i * 10)")
        self.type_in_console("")
        self.wait(lambda: self.app.state == "idle" and "10\n>>> " in self.console_text())

    def test_input_through_console(self):
        self.write("nome.py", 'n = input("Nome? ")\nprint("Olá", n)\n')
        self.app.open_file(os.path.join(self.folder, "nome.py"))
        self.app.run_current()
        self.wait(lambda: self.app.waiting_input)
        self.type_in_console("Ana")
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("Nome? Ana\nOlá Ana\nPrograma terminado em ", self.console_text())
        self.assertTrue(self.console_text().endswith(">>> "))

    def test_console_trim_drops_old_links(self):
        console = self.app.console
        path = os.path.join(self.folder, "prog.py")
        for n in range(30):
            console.write(f'  File "{path}", line 1, in <module>\n', "err")
        self.assertEqual(len(console._links), 30)
        console.write("x\n" * (tpy.MAX_CONSOLE_LINES + 300))
        self.assertEqual(console._links, {})
        self.assertFalse([t for t in console.text.tag_names() if t.startswith("link") and t != "link"])

    def test_console_history_is_read_only(self):
        before = self.console_text()
        self.app.console.text.insert("1.0", "XYZ")
        self.app.console.text.delete("1.0", "1.3")
        self.assertEqual(self.console_text(), before)

    def test_edit_save_and_run_saves_first(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.insert("end-1c", 'print("novo")\n')
        tab.refresh_now()
        self.assertTrue(tab.dirty)
        self.assertIn("●", self.app.notebook.tab(tab, "text"))
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle" and "novo" in self.console_text())
        self.assertFalse(tab.dirty)
        with open(os.path.join(self.folder, "prog.py"), encoding="utf-8") as f:
            self.assertIn('print("novo")', f.read())

    def test_error_link_opens_file_at_line(self):
        self.write("erro.py", "a = 1\nb = a / 0\n")
        tab = self.run_file("erro.py")
        console = self.app.console.text
        ranges = console.tag_ranges("link")
        self.assertTrue(ranges, self.console_text())
        tab.goto_line(1)
        console.see(ranges[0])
        self.root.update()
        x, y, _, _ = console.bbox(ranges[0])
        console.event_generate("<Motion>", x=x + 2, y=y + 2)
        console.event_generate("<Button-1>", x=x + 2, y=y + 2)
        self.root.update()
        self.assertEqual(tab.text.index("insert"), "2.0")
        self.assertTrue(tab.text.tag_ranges("error_line"))

    def test_error_tip_and_finished_banner(self):
        self.write("erro.py", "total = 3\nprint(totl)\n")
        self.run_file("erro.py")
        text = self.console_text()
        self.assertIn("NameError", text)
        self.assertIn("Dica: O nome «totl» não existe. Querias escrever «total»?", text)
        self.assertIn(("fail", "Programa terminado com erro ao fim de"),
                      [(k, l[:37]) for k, l in self.banners()])

    def test_syntax_error_is_marked_while_typing(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.insert("end-1c", "if x == 3\n    print(x)\n")
        tab.check_syntax()
        self.assertTrue(tab.text.tag_ranges("syntax_error"))
        self.assertEqual(tab.syntax_error[0], 5)
        status = str(self.app.status_left.cget("text"))
        self.assertTrue(status.startswith("Linha 5:"), status)
        self.assertIn("(:)", status)                       # a dica do erro
        tab.text.insert("5.end", ":")
        tab.check_syntax()
        self.assertFalse(tab.text.tag_ranges("syntax_error"))
        self.assertIsNone(tab.syntax_error)

    def test_matching_brackets_are_highlighted(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.delete("1.0", "end")
        tab.text.insert("1.0", "x = soma([1, 2], (3, 4)\n")
        tab.refresh_now()
        tab.text.mark_set("insert", "1.10")                # depois do [ (coluna 9)
        tab.match_brackets()
        ranges = [str(i) for i in tab.text.tag_ranges("bracket")]
        self.assertEqual(ranges, ["1.9", "1.10", "1.14", "1.15"])
        tab.text.mark_set("insert", "1.9")                 # depois do ( de soma, sem par
        tab.match_brackets()
        self.assertEqual([str(i) for i in tab.text.tag_ranges("bracket_bad")], ["1.8", "1.9"])

    def test_tabs_are_converted_on_open(self):
        path = self.write("tabs.py", "def f():\n\treturn 1\n")
        tab = self.app.open_file(path)
        self.assertEqual(tab.content(), "def f():\n  return 1\n")
        self.assertTrue(tab.dirty)                          # por guardar
        self.assertIn("tabulações", str(self.app.status_left.cget("text")))
        with open(path, encoding="utf-8") as f:
            self.assertIn("\t", f.read())                   # o disco não muda sozinho

    def test_find_replace_duplicate_and_go_to_line(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        t = tab.text
        t.delete("1.0", "end")
        t.insert("1.0", "x = 1\ny = x + x\n")
        tab.show_replace()
        self.assertTrue(tab.replace_row.winfo_manager())
        tab.find_var.set("x")
        tab.replace_var.set("valor")
        tab.replace_all()
        self.assertEqual(tab.content(), "valor = 1\ny = valor + valor\n")
        self.assertIn("3 substituições", str(self.app.status_left.cget("text")))
        t.edit_undo()                                       # desfazer tudo de uma vez
        self.assertEqual(tab.content(), "x = 1\ny = x + x\n")
        t.mark_set("insert", "1.2")
        tab._duplicate()
        self.assertEqual(tab.content(), "x = 1\nx = 1\ny = x + x\n")
        self.assertEqual(t.index("insert"), "2.2")
        original = tpy.ask_string
        tpy.ask_string = lambda *a, **k: "3"
        try:
            tab.go_to_line()
        finally:
            tpy.ask_string = original
        self.assertEqual(t.index("insert"), "3.0")
        self.root.clipboard_clear()
        self.root.clipboard_append("if x:\n\tprint(x)\n")
        t.mark_set("insert", "end-1c")
        tab._paste()
        self.assertTrue(tab.content().endswith("if x:\n  print(x)\n"))

    def test_recent_folders_menu(self):
        other = os.path.join(self.folder, "semana02")
        os.mkdir(other)
        opened = []
        self.app.browse_folder = lambda: opened.append(True)
        self.app.choose_folder()                    # só a pasta atual: abre o diálogo
        self.assertEqual(opened, [True])
        self.app.set_folder(other)
        self.app.set_folder(self.folder)
        self.app.choose_folder()
        menu = self.app.folder_menu
        labels = [menu.entrycget(i, "label").strip() for i in range(menu.index("end") + 1)
                  if menu.type(i) == "command"]
        self.assertEqual(len(labels), 2)
        self.assertTrue(labels[0].startswith("semana02   ("), labels)
        self.assertEqual(labels[1], "Escolher outra pasta…")
        menu.invoke(0)
        self.assertEqual(self.app.folder, other)
        self.assertEqual(self.app.config["recent_folders"][:2], [other, self.folder])

    def _make_fichas(self):
        root = os.path.join(self.folder, "fichas")
        files = {"semana04/t/ficha.md": "# Ficha 4\n\nTexto com `codigo` e **negrito**.\n\n"
                                        "```python\n>>> 2 + 2\n```\n\n| a | b |\n|---|---|\n"
                                        "| 1 | 2 |\n\n![sem imagem](imagens/x.png)\n",
                 "semana04/t/main.py": "import operacao\n",
                 "semana04/t/operacao.py": "# funções\n",
                 "semana04/t/test_operacao.py": "import operacao\n",
                 "semana05/t/ficha.md": "# Ficha 5\n"}
        for rel, text in files.items():
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        self.app.config["fichas_source"] = root
        return root

    def test_fichas_list_and_start(self):
        root = self._make_fichas()
        course = os.path.join(self.folder, "Curso")
        self.app.show_fichas()
        tab = self.app.fichas_tab
        text = tab.text.get("1.0", "end")
        self.assertIn("Ficha 4", text)
        self.assertIn("Ficha 5", text)
        self.assertIn("Ainda não escolheste a pasta", text)
        tab.show_ficha("semana04/t")
        text = tab.text.get("1.0", "end")
        self.assertIn("Texto com codigo e negrito.", text)
        self.assertIn("main.py, operacao.py, test_operacao.py", text)
        self.assertIn("[sem imagem]", text)
        # Clicar numa linha >>> copia-a para a consola.
        self.root.update()
        x, y, w, h = tab.text.bbox(f"{tab.text.tag_ranges('try')[0]} + 3c")
        tab.text.event_generate("<Motion>", x=x + 1, y=y + h // 2)
        tab.text.event_generate("<Button-1>", x=x + 1, y=y + h // 2)
        self.root.update()
        self.assertEqual(self.app.console._input_text(), "2 + 2")
        # Começar sem pasta do curso: pergunta qual é; cancelar não faz nada.
        self.app.choose_course_folder = lambda **kw: None
        tab.start()
        self.assertFalse(os.path.exists(course))
        os.mkdir(course)
        self.app.set_course_folder(course)
        tab.start(ask=lambda *a: self.fail("perguntou"))
        target = os.path.join(course, "semana04", "t")
        self.assertEqual(sorted(os.listdir(target)),
                         ["main.py", "operacao.py", "test_operacao.py"])
        self.assertEqual(self.app.folder, target)
        self.assertEqual(self.app.current_tab().path, os.path.join(target, "main.py"))
        self.assertEqual(list(self.app.tabs), [os.path.join(target, "main.py")])
        self.app.open_file(os.path.join(target, "test_operacao.py"))
        self.assertIn("Ficha preparada", self.console_text())
        # O aluno trabalha; o autor da ficha corrige os testes e o main.py inicial.
        main_tab = self.app.tabs[os.path.join(target, "main.py")]
        main_tab.text.insert("end-1c", "print(operacao)\n")
        main_tab.save()
        with open(os.path.join(root, "semana04", "t", "test_operacao.py"), "w") as f:
            f.write("import operacao\n\ndef test_x():\n    assert True\n")
        with open(os.path.join(root, "semana04", "t", "main.py"), "w") as f:
            f.write("import operacao  # novo\n")
        questions = []
        tab.start(ask=lambda title, message, detail: questions.append(message) or False)
        self.assertEqual(len(questions), 1)
        self.assertIn("test_operacao.py", questions[0])
        with open(os.path.join(target, "test_operacao.py")) as f:
            self.assertEqual(f.read(), "import operacao\n")          # «Manter a minha»
        tab.start(ask=lambda title, message, detail: True)
        with open(os.path.join(target, "test_operacao.py")) as f:
            self.assertIn("def test_x", f.read())
        test_tab = self.app.tabs[os.path.join(target, "test_operacao.py")]
        self.assertIn("def test_x", test_tab.content())
        versions = [tpy.read_version(p)
                    for _m, p in tpy.list_versions(os.path.join(target, "test_operacao.py"))]
        self.assertIn("import operacao\n", versions)              # a versão do aluno
        with open(os.path.join(target, "main.py")) as f:
            self.assertIn("print(operacao)", f.read())                # nunca por cima
        tab.show_list()
        self.assertIn("começada", tab.text.get("1.0", "end"))
        self.assertTrue(self.app.close_tab(tab))
        self.assertIsNone(self.app.fichas_tab)

    def test_fichas_student_answers(self):
        import json
        root = os.path.join(self.folder, "fichas")
        folder = os.path.join(root, "semana02", "t")
        os.makedirs(folder)
        self.write(os.path.join(folder, "ficha.md"),
                   "# Ficha 2\n\n## Exercício 1\n\nA potência é $P = U \\times I$.\n\n"
                   "$$I_{sp} = \\frac{F}{\\dot{m} g_0}$$\n\n"
                   "| Expressão | Tipo |\n|---|---|\n| `35` |  |\n\n"
                   "A unidade é o ____.\n\n___\n\n```python\nprint(1)\n```\n\n"
                   "## Verificação final\n\n- [ ] percebi\n")
        self.write(os.path.join(folder, "ficha.en.md"), "# Worksheet 2\n")
        self.assertEqual(tpy.ficha_markdown(folder, "en"), os.path.join(folder, "ficha.en.md"))
        self.assertEqual(tpy.ficha_markdown(folder, "fr"), os.path.join(folder, "ficha.md"))
        self.assertEqual(tpy.ficha_files(folder), [])
        course = os.path.join(self.folder, "Curso")
        os.mkdir(course)
        self.app.set_course_folder(course)
        self.app.config["fichas_source"] = root
        self.app.show_fichas()
        tab = self.app.fichas_tab
        tab.show_ficha("semana02/t")
        self.root.update()
        t = tab.text
        self.assertIn("P = U × I", t.get("1.0", "end"))
        children = t.winfo_children()
        kinds = [c.winfo_class() for c in children]
        self.assertIn("Canvas", kinds)            # a fórmula em bloco
        table = next(c for c in children if c.winfo_class() == "Frame")
        cell = next(c for c in table.winfo_children() if c.winfo_class() == "Entry")
        blank = next(c for c in children if c.winfo_class() == "Entry")
        box = next(c for c in children if c.winfo_class() == "Text")
        cell.insert(0, "int")
        blank.insert(0, "watt")
        box.insert("1.0", "Porque sim.")
        self.root.update()
        # Clicar na caixa ☐ marca-a.
        tag = next(tag for tag in t.tag_names() if tag.startswith("task") and ":" in tag)
        t.see(t.tag_ranges(tag)[0])
        self.root.update()
        x, y, w, h = t.bbox(t.tag_ranges(tag)[0])
        t.event_generate("<Motion>", x=x + 1, y=y + h // 2)
        t.event_generate("<Button-1>", x=x + 1, y=y + h // 2)
        self.assertIn("☑", t.get("1.0", "end"))
        # Copiar o código.
        copy = next(c for c in children if c.winfo_class() == "Label")
        copy.event_generate("<Button-1>")
        self.assertEqual(self.root.clipboard_get(), "print(1)")
        tab.save_answers()
        path = os.path.join(course, "semana02", "t", tpy.ANSWERS_FILE)
        with open(path, encoding="utf-8") as f:
            answers = json.load(f)["answers"]
        self.assertEqual(answers, {"cell:1:1:1:1": "int", "blank:1:1": "watt",
                                   "answer:1:1": "Porque sim.", "task:2:1": True})
        # Uma ficha de leitura também conta como começada.
        tab.show_list()
        self.assertIn("começada", t.get("1.0", "end"))
        tab.show_ficha("semana02/t")
        self.root.update()
        children = t.winfo_children()
        table = next(c for c in children if c.winfo_class() == "Frame")
        cell = next(c for c in table.winfo_children() if c.winfo_class() == "Entry")
        self.assertEqual(cell.get(), "int")
        box = next(c for c in children if c.winfo_class() == "Text")
        self.assertEqual(box.get("1.0", "end-1c"), "Porque sim.")
        self.assertIn("☑", t.get("1.0", "end"))
        self.app.zoom(+1)
        tab.rerender()
        self.assertTrue(self.app.close_tab(tab))

    def test_course_folder_not_inside_fichas(self):
        root = self._make_fichas()
        inside = os.path.join(root, "semana04")
        mine = os.path.join(self.folder, "Curso")
        os.mkdir(mine)
        errors = []
        original = tpy.dialogs.showerror
        tpy.dialogs.showerror = lambda *a, **k: errors.append(a)
        try:
            # Escolher uma pasta dentro das fichas: recusa, explica e volta a perguntar.
            choices = iter([inside, mine])
            self.assertEqual(self.app.choose_course_folder(force=True,
                                                           browse=lambda: next(choices)), mine)
            self.assertEqual(len(errors), 1)
            # Uma pasta antiga, guardada dentro das fichas, deixa de contar.
            self.app.config["course_folder"] = inside
            self.assertIsNone(self.app.course_folder())
            self.app.show_fichas()
            tab = self.app.fichas_tab
            self.assertIn("está dentro da pasta das fichas", tab.text.get("1.0", "end"))
            tab.show_ficha("semana04/t")
            self.app.choose_course_folder = lambda **kw: None
            tab.start()
            self.assertEqual(len(errors), 2)
            self.assertFalse(os.path.exists(os.path.join(inside, "semana04")))
        finally:
            tpy.dialogs.showerror = original
        self.app.set_course_folder(mine)
        tab.show_ficha("semana04/t")
        self.assertIn(os.path.join(os.path.basename(mine), "semana04", "t"),
                      tab.text.get("1.0", "end"))

    def test_folder_dialog_creates_folders(self):
        base = os.path.join(self.folder, "Documentos")
        os.makedirs(os.path.join(base, "antiga"))
        dialog = tpy.FolderDialog(self.root, "Escolher", base)
        try:
            names = [dialog.tree.item(i, "text").strip() for i in dialog.tree.get_children()]
            self.assertEqual(names, ["antiga"])
            self.assertEqual(dialog.selected(), base)
            path = dialog.new_folder("Curso")
            self.assertTrue(os.path.isdir(path))
            self.assertEqual(dialog.selected(), path)       # a pasta nova fica escolhida
            dialog.up()
            self.assertEqual(dialog.current, self.folder)
            dialog.go(base)
            dialog.tree.selection_set(os.path.join(base, "Curso"))
            dialog._enter()
            self.assertEqual(dialog.current, os.path.join(base, "Curso"))
            # Num ecrã pequeno a janela encolhe, mas os botões continuam visíveis.
            dialog.dialog.deiconify()
            dialog.dialog.geometry("560x260")
            self.root.update()
            ok = dialog.ok
            bottom = ok.winfo_rooty() + ok.winfo_height() - dialog.dialog.winfo_rooty()
            self.assertTrue(ok.winfo_ismapped())
            self.assertLessEqual(bottom, dialog.dialog.winfo_height())
            dialog.accept()
            self.assertEqual(dialog.result, os.path.join(base, "Curso"))
        finally:
            if dialog.dialog.winfo_exists():
                dialog.dialog.destroy()

    def test_fichas_wheel_scrolls_by_pixels(self):
        root = os.path.join(self.folder, "fichas")
        folder = os.path.join(root, "semana04", "t")
        os.makedirs(folder)
        rows = "".join(f"| `{n}` |  |\n" for n in range(40))
        self.write(os.path.join(folder, "ficha.md"),
                   "# Ficha\n\n" + "Texto.\n\n" * 5 + "| a | b |\n|---|---|\n" + rows +
                   "\n" + "Fim.\n\n" * 30)
        self.app.config["fichas_source"] = root
        self.app.show_fichas()
        tab = self.app.fichas_tab
        tab.show_ficha("semana04/t")
        self.root.update()
        t = tab.text
        grid = next(c for c in t.winfo_children() if c.winfo_class() == "Frame")
        t.see(grid)
        self.root.update()
        cell = grid.winfo_children()[0]
        # A tabela ocupa a largura da ficha; o texto das células seleciona-se e copia-se.
        self.assertGreater(grid.winfo_width(), tab._table_width() * 0.9)
        self.assertEqual(cell.winfo_class(), "Text")
        self.assertEqual(cell.get("1.0", "end-1c"), "a")
        cell.tag_add("sel", "1.0", "end-1c")
        self.assertEqual(cell.get("sel.first", "sel.last"), "a")
        code = grid.grid_slaves(row=1, column=0)[0]
        self.assertIn("code", code.tag_names("1.0"))            # `0` em letra de código
        before = grid.winfo_rooty()
        # Por cima da tabela, um passo da roda desloca uns píxeis, não a tabela inteira.
        cell.event_generate("<MouseWheel>", delta=-120)
        self.root.update()
        moved = before - grid.winfo_rooty()
        self.assertGreater(moved, 0)
        self.assertLess(moved, grid.winfo_height() / 4)

    def test_fichas_code_background_stays_on_the_text(self):
        root = os.path.join(self.folder, "fichas")
        folder = os.path.join(root, "semana04", "t")
        os.makedirs(folder)
        self.write(os.path.join(folder, "ficha.md"),
                   "# Ficha\n\n## Blocos com `if`\n\nUm `if` sem `else`.\n\n"
                   "- item com `x`\n- item\n\nSem código.\n")
        self.app.config["fichas_source"] = root
        self.app.show_fichas()
        tab = self.app.fichas_tab
        tab.show_ficha("semana04/t")
        self.root.update()
        t = tab.text
        # O fundo do `código` ocupa a linha toda: as linhas com código não têm
        # espaço acima nem abaixo (passa para linhas finas próprias).
        for start, end in zip(t.tag_ranges("icode")[::2], t.tag_ranges("icode")[1::2]):
            line = t.index(f"{start} linestart")
            self.assertIn("flush", t.tag_names(line), t.get(line, f"{line} lineend"))
        heading = t.search("Blocos com", "1.0")
        plain = t.search("Sem código", "1.0")
        self.assertNotIn("flush", t.tag_names(plain))
        self.assertIn("Um if sem else.\n", t.get(heading, "end"))

    def test_document_reading_layout(self):
        self.app.show_help()
        self.root.geometry("1600x900")
        self.root.update()
        t = self.app.help_tab.text
        body = self.app.help_fonts["body"]
        # Linhas de cerca de 72 carateres, centradas numa janela larga.
        column = t.winfo_width() - 2 * int(t.cget("padx"))
        chars = column / (body.measure(tpy.READING_SAMPLE) / len(tpy.READING_SAMPLE))
        self.assertLess(abs(chars - tpy.READING_CHARS), 2)
        # Entrelinha de cerca de 1,5 e mais espaço entre parágrafos do que entre linhas.
        em = tpy.document_em(t, body)
        line = body.metrics("linespace") + int(t.cget("spacing2"))
        self.assertAlmostEqual(line / em, 1.5, delta=0.1)
        self.assertGreater(int(t.tag_cget("p", "spacing3")), int(t.cget("spacing2")))
        self.assertGreater(int(t.tag_cget("h2", "spacing1")), int(t.tag_cget("h2", "spacing3")))
        # O zoom aumenta a letra, os espaços e a coluna.
        before = int(t.tag_cget("p", "spacing3")), column
        self.app.zoom(4)
        self.root.update()
        column = t.winfo_width() - 2 * int(t.cget("padx"))
        self.assertGreater(int(t.tag_cget("p", "spacing3")), before[0])
        self.assertGreater(column, before[1])
        self.app.zoom(0)

    def test_fichas_without_source(self):
        self.app.config.pop("fichas_source", None)
        with patch.object(tpy, "bundled_course", return_value=""):
            self.app.show_fichas()
        text = self.app.fichas_tab.text.get("1.0", "end")
        self.assertIn("Extrai o ZIP.", text)
        self.assertNotIn("Docentes:", text)

    def test_the_course_comes_with_tpy(self):
        """Quem descarrega a pasta inteira vê as fichas sem configurar nada."""
        self.assertEqual(self.app.config.get("fichas_source"), None)
        self.app.show_fichas()
        text = self.app.fichas_tab.text.get("1.0", "end")
        self.assertIn("01 · Variáveis, expressões e tipos de dados", text)
        self.assertIn("28 · Projeto final", text)
        self.addCleanup(tpy.set_language, "pt")
        tpy.set_language("fr")                 # sem tradução, em português
        self.assertTrue(tpy.bundled_course().endswith(os.path.join("tutorials", "pt")))

    def test_choose_course_folder(self):
        chosen = os.path.join(self.folder, "minha_pasta")
        os.mkdir(chosen)
        self.assertIsNone(self.app.choose_course_folder(ask=lambda: False,
                                                        browse=lambda: self.fail("abriu")))
        self.assertIsNone(self.app.choose_course_folder(ask=lambda: True, browse=lambda: ""))
        self.assertEqual(self.app.choose_course_folder(ask=lambda: True, browse=lambda: chosen),
                         chosen)
        self.assertEqual(tpy.load_config()["course_folder"], chosen)

    def test_unsaved_changes_are_kept_for_recovery(self):
        import json
        path = os.path.join(self.folder, "prog.py")
        tab = self.app.open_file(path)
        record = tpy._recovery_file(path)
        tab.text.insert("end-1c", "x = 1\n")
        tab.refresh_now()
        self.assertIsNotNone(tab._recovery_id)          # cópia agendada
        tab._write_recovery()
        with open(record, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["text"], tab.content())
        tab.save()
        self.assertFalse(os.path.exists(record))        # guardado: cópia apagada
        tab.text.insert("end-1c", "y = 2\n")
        tab.refresh_now()
        tab._write_recovery()
        self.assertTrue(os.path.exists(record))
        self.app.close_tab(tab, ask=False)             # fechado sem guardar
        self.assertFalse(os.path.exists(record))

    def _dead_pid(self):
        import subprocess
        import sys
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        proc.wait()
        return proc.pid

    def _leave_recovery(self, path, text, pid):
        import json
        tpy.write_recovery(path, text)
        record = tpy._recovery_file(path)
        with open(record, encoding="utf-8") as f:
            data = json.load(f)
        data["pid"] = pid
        with open(record, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return record

    def test_recovery_after_crash(self):
        lost = self.write("perdido.py", "a = 1\n")
        same = self.write("igual.py", "b = 2\n")
        dead = self._dead_pid()
        record = self._leave_recovery(lost, "a = 1\nnovo = 3\n", dead)
        self._leave_recovery(same, "b = 2\n", dead)
        # outra janela do tpy ainda aberta: as cópias dela não são tocadas
        other = self.write("outra.py", "c = 3\n")
        live = self._leave_recovery(other, "c = 4\n", os.getppid())
        self.assertEqual(tpy.pending_recoveries(), [(lost, "a = 1\nnovo = 3\n")])
        self.assertFalse(os.path.exists(tpy._recovery_file(same)))
        self.app.offer_recovery(ask=lambda: None)        # Escape: fica para depois
        self.assertTrue(os.path.exists(record))
        self.assertNotIn(lost, self.app.tabs)
        self.app.offer_recovery(ask=lambda: True)
        tab = self.app.tabs[lost]
        self.assertEqual(tab.content(), "a = 1\nnovo = 3\n")
        self.assertTrue(tab.dirty)
        with open(lost, encoding="utf-8") as f:
            self.assertEqual(f.read(), "a = 1\n")         # o disco só muda ao guardar
        tab.text.edit_undo()                              # um Ctrl+Z volta ao disco
        self.assertEqual(tab.content(), "a = 1\n")
        self.app.close_tab(tab, ask=False)
        self._leave_recovery(lost, "descartar\n", dead)
        self.app.offer_recovery(ask=lambda: False)
        self.assertEqual(tpy.pending_recoveries(), [])
        self.assertTrue(os.path.exists(live))
        os.remove(live)

    def test_previous_versions_can_be_restored(self):
        path = self.write("versoes.py", "x = 1\n")
        tab = self.app.open_file(path)                     # versão do disco ao abrir
        tab.text.insert("end-1c", "y = 2\n")
        tab.save()                                         # segunda versão
        versions = tpy.list_versions(path)
        self.assertEqual([tpy.read_version(p) for _, p in versions], ["x = 1\ny = 2\n", "x = 1\n"])
        win = self.app.show_versions(tab)
        self.wait(lambda: win.winfo_ismapped())            # eventos só com a janela visível
        widgets = []
        stack = [win]
        while stack:
            w = stack.pop()
            stack.extend(w.winfo_children())
            widgets.append(w)
        listbox = next(w for w in widgets if isinstance(w, tk.Listbox))
        preview = next(w for w in widgets if isinstance(w, tk.Text))
        self.assertEqual(listbox.size(), 2)
        self.assertEqual(preview.get("1.0", "end-1c"), "x = 1\ny = 2\n")
        listbox.selection_clear(0, "end")
        listbox.selection_set(1)                           # a mais antiga
        listbox.event_generate("<<ListboxSelect>>")
        self.assertEqual(preview.get("1.0", "end-1c"), "x = 1\n")
        restore = next(w for w in widgets if isinstance(w, ttk.Button)
                       and str(w.cget("text")) == "Restaurar esta versão")
        self.assertTrue(restore.winfo_ismapped())          # os botões cabem na janela
        restore.invoke()
        self.assertEqual(tab.content(), "x = 1\n")
        self.assertTrue(tab.dirty)
        self.assertIn("restaurada", str(self.app.status_left.cget("text")))
        tab.text.edit_undo()                               # Ctrl+Z volta atrás
        self.assertEqual(tab.content(), "x = 1\ny = 2\n")

    def test_variables_panel(self):
        panel = self.app.console.variables
        self.run_file("prog.py")
        self.wait(lambda: panel.tree.get_children())
        names = [panel.tree.item(i, "values")[0] for i in panel.tree.get_children()]
        self.assertIn("dobro", names)
        self.type_in_console("x = 1")
        self.wait(lambda: self.app.state == "idle" and "x" in panel.previous)
        self.type_in_console("x = 2")
        self.wait(lambda: self.app.state == "idle" and panel.previous.get("x") == ("int", "2"))
        changed = [panel.tree.item(i, "values")[0] for i in panel.tree.get_children()
                   if "changed" in panel.tree.item(i, "tags")]
        self.assertEqual(changed, ["x"])
        self.app.console.toggle_variables()
        self.assertNotIn(str(panel), self.app.console.split.panes())
        self.assertFalse(self.app.config["variables_panel"])
        self.app.console.toggle_variables()
        self.assertIn(str(panel), self.app.console.split.panes())

    def test_stop_interrupts_infinite_loop(self):
        self.write("ciclo.py", "while True:\n    pass\n")
        self.app.open_file(os.path.join(self.folder, "ciclo.py"))
        self.app.run_current()
        self.wait(lambda: self.app.state == "busy")
        time.sleep(0.3)
        self.app.interrupt()
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("KeyboardInterrupt", self.console_text())

    def test_exit_restarts_interpreter(self):
        self.type_in_console("exit()")
        self.wait(lambda: "Interpretador reiniciado" in self.console_text()
                  and self.app.state == "idle")
        self.assertTrue(self.console_text().endswith(">>> "))

    def test_history_recall(self):
        self.type_in_console("1 + 1")
        self.wait(lambda: self.app.state == "idle" and "2\n>>> " in self.console_text())
        self.app.console._history_move(-1)
        self.assertEqual(self.app.console._input_text(), "1 + 1")

    def test_smart_indent_in_editor(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.delete("1.0", "end")
        tab.text.insert("1.0", "if True:")
        tab.text.mark_set("insert", "1.end")
        tab._on_return(None)
        self.assertEqual(tab.content(), "if True:\n  ")
        tab._on_backspace(None)
        self.assertEqual(tab.content(), "if True:\n")

    def test_file_changed_outside_is_reloaded(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        time.sleep(0.02)
        path = self.write("prog.py", "x = 1\n")
        os.utime(path, (time.time() + 5, time.time() + 5))
        tab.reload_if_changed()
        self.assertEqual(tab.content(), "x = 1\n")


if __name__ == "__main__":
    unittest.main()
