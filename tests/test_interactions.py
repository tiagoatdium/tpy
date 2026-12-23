"""Interações com a interface que os outros testes não cobrem: explorador,
teclas do editor, separadores, consola, painel de variáveis, fichas e menus."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from support import GuiTestCase, tk, tpy


def no_popup():
    """Os menus de contexto não abrem nos testes; guarda o menu pedido."""
    shown = []
    patch = mock.patch.object(tk.Menu, "tk_popup", lambda self, *a: shown.append(self))
    return patch, shown


def menu_entries(menu):
    """(texto, estado) de cada item de um menu, sem os separadores."""
    entries = []
    for i in range(menu.index("end") + 1):
        if menu.type(i) != "separator":
            entries.append((menu.entrycget(i, "label").strip(), menu.entrycget(i, "state")))
    return entries


class ExplorerTests(GuiTestCase):
    def select(self, path):
        tree = self.app.file_tree
        tree.reveal(path)
        tree.tree.selection_set(path)
        tree.tree.focus(path)
        self.root.update()

    def test_same_file(self):
        prog = os.path.join(self.folder, "prog.py")
        self.assertTrue(tpy.same_file(prog, prog))
        self.assertFalse(tpy.same_file(prog, os.path.join(self.folder, "outro.py")))
        self.assertFalse(tpy.same_file(prog, os.path.join(self.folder, "__pycache__")))

    def test_new_folder(self):
        self.select(self.folder)
        with mock.patch.object(tpy, "ask_string", return_value="dados"):
            self.app.file_tree.new_folder()
        path = os.path.join(self.folder, "dados")
        self.assertTrue(os.path.isdir(path))
        self.assertTrue(self.app.file_tree.tree.exists(path))
        errors = []
        with mock.patch.object(tpy, "ask_string", return_value="a/b"), \
                mock.patch.object(tpy.dialogs, "showerror", lambda *a, **k: errors.append(a)):
            self.app.file_tree.new_folder()
            self.assertEqual(len(errors), 1)
            self.select(self.folder)
            with mock.patch.object(tpy, "ask_string", return_value="dados"):
                self.app.file_tree.new_folder()            # já existe
            self.assertEqual(len(errors), 2)

    def test_rename_an_open_file(self):
        app = self.app
        prog = os.path.join(self.folder, "prog.py")
        tab = app.open_file(prog)
        tab.toggle_breakpoint(2)
        self.select(prog)
        with mock.patch.object(tpy, "ask_string", return_value="contas.py"):
            app.file_tree.rename()
        new = os.path.join(self.folder, "contas.py")
        self.assertTrue(os.path.exists(new))
        self.assertEqual(list(app.tabs), [new])
        self.assertEqual(tab.path, new)
        self.assertIn("contas.py", app.notebook.tab(tab, "text"))
        self.assertEqual(app.all_breakpoints(), {new: [2]})
        self.assertEqual(app.file_tree.tree.selection(), (new,))
        # Para um nome que já existe: erro e nada muda.
        self.write("outro.py", "")
        errors = []
        with mock.patch.object(tpy, "ask_string", return_value="outro.py"), \
                mock.patch.object(tpy.dialogs, "showerror", lambda *a, **k: errors.append(a)):
            app.file_tree.rename()
        self.assertEqual(len(errors), 1)
        self.assertTrue(os.path.exists(new))

    def test_rename_a_folder_with_open_files(self):
        app = self.app
        os.mkdir(os.path.join(self.folder, "semana1"))
        inner = self.write(os.path.join("semana1", "a.py"), "x = 1\n")
        tab = app.open_file(inner)
        tab.toggle_breakpoint(1)
        app.remember_breakpoints(tab)
        self.select(os.path.join(self.folder, "semana1"))
        with mock.patch.object(tpy, "ask_string", return_value="semana01"):
            app.file_tree.rename()
        moved = os.path.join(self.folder, "semana01", "a.py")
        self.assertEqual(tab.path, moved)
        self.assertEqual(list(app.config["breakpoints"]), [moved])

    def test_delete_a_folder_closes_its_files(self):
        app = self.app
        folder = os.path.join(self.folder, "velha")
        os.mkdir(folder)
        tab = app.open_file(self.write(os.path.join("velha", "a.py"), "x = 1\n"))
        tab.toggle_breakpoint(1)
        app.remember_breakpoints(tab)
        self.select(folder)
        with mock.patch.object(tpy.dialogs, "askyesno", return_value=False):
            app.file_tree.delete()                          # «Cancelar»
        self.assertTrue(os.path.isdir(folder))
        with mock.patch.object(tpy.dialogs, "askyesno", return_value=True):
            app.file_tree.delete()
        self.assertFalse(os.path.exists(folder))
        self.assertEqual(app.tabs, {})
        self.assertEqual(app.config["breakpoints"], {})
        self.assertFalse(app.file_tree.tree.exists(folder))

    def test_new_file_adds_the_extension(self):
        app = self.app
        self.select(self.folder)
        with mock.patch.object(tpy, "ask_string", return_value="exercicio"):
            app.new_file()
        path = os.path.join(self.folder, "exercicio.py")
        self.assertTrue(os.path.isfile(path))
        self.assertIs(app.current_tab(), app.tabs[path])
        errors = []
        with mock.patch.object(tpy, "ask_string", return_value="exercicio.py"), \
                mock.patch.object(tpy.dialogs, "showerror", lambda *a, **k: errors.append(a)):
            app.new_file()
        self.assertEqual(len(errors), 1)

    def test_enter_opens_the_selected_file(self):
        prog = os.path.join(self.folder, "prog.py")
        self.select(prog)
        self.app.file_tree.tree.focus_force()
        self.app.file_tree.tree.event_generate("<Return>")
        self.assertIn(prog, self.app.tabs)

    def test_subfolder_is_read_when_opened(self):
        tree = self.app.file_tree.tree
        sub = os.path.join(self.folder, "sub")
        os.mkdir(sub)
        self.app.file_tree.refresh()
        self.write(os.path.join("sub", "novo.py"), "")
        tree.focus(sub)
        tree.item(sub, open=True)
        tree.event_generate("<<TreeviewOpen>>")
        self.root.update()
        self.assertIn(os.path.join(sub, "novo.py"), tree.get_children(sub))

    def test_context_menu_states(self):
        files = self.app.file_tree
        patch, shown = no_popup()
        prog = os.path.join(self.folder, "prog.py")
        self.select(prog)
        x, y, w, h = files.tree.bbox(prog)
        with patch:
            files.tree.event_generate("<Button-3>", x=x + 5, y=y + h // 2)
        self.assertEqual(shown, [files.menu])
        self.assertEqual(files.menu.entrycget(files.menu_rename, "state"), "normal")
        x, y, w, h = files.tree.bbox(self.folder)
        with patch:
            files.tree.event_generate("<Button-3>", x=x + 5, y=y + h // 2)
        # A pasta aberta não muda de nome nem se elimina daqui; fecha-se.
        self.assertEqual(files.menu.entrycget(files.menu_rename, "state"), "disabled")
        self.assertEqual(files.menu.entrycget(files.menu_delete, "state"), "disabled")
        self.assertIn(os.path.basename(self.folder),
                      files.menu.entrycget(files.menu_close, "label"))

    def test_browse_folder(self):
        other = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, other, True)
        with mock.patch.object(tpy, "ask_directory", return_value=other):
            self.app.browse_folder()
        self.assertIn(other, self.app.file_tree.roots)
        with mock.patch.object(tpy, "ask_directory", return_value=""):
            self.app.browse_folder()                   # «Cancelar»
        self.assertEqual(len(self.app.file_tree.roots), 2)


class EditorKeyTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        self.text = self.tab.text
        self.text.focus_force()
        self.root.update()

    def set_text(self, content):
        self.text.delete("1.0", "end")
        self.text.insert("1.0", content)

    def key(self, sequence):
        self.text.event_generate(sequence)
        self.root.update()

    def test_tab_and_shift_tab_on_several_lines(self):
        self.set_text("a = 1\nb = 2\nc = 3\n")
        self.text.tag_add("sel", "1.0", "2.end")
        self.key("<Tab>")
        self.assertEqual(self.tab.content(), "  a = 1\n  b = 2\nc = 3\n")
        self.key("<Shift-Tab>")
        self.assertEqual(self.tab.content(), "a = 1\nb = 2\nc = 3\n")
        # Sem seleção, Tab escreve 2 espaços.
        self.text.tag_remove("sel", "1.0", "end")
        self.text.mark_set("insert", "3.0")
        self.key("<Tab>")
        self.assertEqual(self.text.get("3.0", "3.end"), "  c = 3")

    def test_backspace_removes_one_indent_level(self):
        self.set_text("if x:\n    y")
        self.text.mark_set("insert", "2.4")
        self.key("<BackSpace>")
        self.assertEqual(self.text.get("2.0", "2.end"), "  y")
        self.text.mark_set("insert", "2.end")
        self.key("<BackSpace>")                       # fora da indentação: um carácter
        self.assertEqual(self.text.get("2.0", "2.end"), "  ")

    def test_comment_and_uncomment_with_ctrl_slash(self):
        self.set_text("if x:\n    y = 1\n\n    z = 2\n")
        self.text.tag_add("sel", "1.0", "4.end")
        self.key("<Control-slash>")
        self.assertEqual(self.tab.content(), "# if x:\n#     y = 1\n\n#     z = 2\n")
        self.key("<Control-slash>")
        self.assertEqual(self.tab.content(), "if x:\n    y = 1\n\n    z = 2\n")
        self.text.tag_remove("sel", "1.0", "end")
        self.text.mark_set("insert", "2.3")
        self.key("<Control-slash>")                   # só a linha do cursor
        self.assertEqual(self.text.get("2.0", "2.end"), "    # y = 1")

    def test_select_all_undo_and_redo(self):
        self.text.edit_reset()
        self.key("<Control-a>")
        self.assertEqual(self.text.get("sel.first", "sel.last"), self.tab.content())
        self.text.delete("sel.first", "sel.last")
        self.text.edit_separator()
        self.assertEqual(self.tab.content(), "")
        self.text.edit_undo()
        self.assertIn("dobro", self.tab.content())
        self.key("<Control-y>")
        self.assertEqual(self.tab.content(), "")
        self.text.edit_undo()
        self.key("<Control-Z>")                       # Ctrl+Shift+Z
        self.assertEqual(self.tab.content(), "")
        self.key("<Control-y>")                       # nada para refazer: sem erro

    def test_find_next_and_replace_one(self):
        self.set_text("ab Ab ab\n")
        self.tab.show_replace()
        self.tab.find_var.set("AB")
        self.text.mark_set("insert", "1.0")
        self.tab.find_next()
        self.assertEqual(self.text.index("sel.first"), "1.3")      # sem distinguir maiúsculas
        self.tab.replace_var.set("cd")
        self.tab.replace_one()
        self.assertEqual(self.tab.content(), "ab cd ab\n")
        self.assertEqual(self.text.index("sel.first"), "1.6")      # passou à seguinte
        self.tab.replace_one()
        self.tab.replace_one()                                     # volta ao início
        self.assertEqual(self.tab.content(), "cd cd cd\n")
        self.tab.hide_find()
        self.assertFalse(self.tab.find_bar.winfo_manager())
        self.assertEqual(self.text.tag_ranges("found"), ())

    def test_cursor_position_in_the_status_bar(self):
        self.text.mark_set("insert", "2.4")
        self.text.event_generate("<KeyRelease>", keysym="Right")
        self.root.update()
        self.assertEqual(self.app.status_right.cget("text"), "Linha 2, coluna 5")

    def test_gutter_menu(self):
        tab = self.tab
        patch, shown = no_popup()
        self.root.update()
        y = tab.text.bbox("2.0")[1] + 2
        with patch:
            tab.gutter.event_generate("<Button-3>", x=5, y=y)
        self.assertEqual(shown, [tab.gutter_menu])
        self.assertEqual(menu_entries(tab.gutter_menu), [
            ("Pôr um ponto de paragem na linha 2", "normal"),
            ("Tirar os pontos de paragem deste ficheiro", "disabled"),
            ("Tirar todos os pontos de paragem (todos os ficheiros)", "disabled")])
        tab.gutter_menu.invoke(0)
        self.assertEqual(tab.breakpoint_lines(), [2])
        tab.fill_gutter_menu(2)
        self.assertEqual(menu_entries(tab.gutter_menu)[0],
                         ("Tirar o ponto de paragem da linha 2", "normal"))
        tab.gutter_menu.invoke(2)
        self.assertEqual(tab.breakpoint_lines(), [])


class TabOrderTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.paths = [self.write(name, f"# {name}\n") for name in ("a.py", "b.py", "c.py")]
        for path in self.paths:
            self.app.open_file(path)
        self.root.update()

    def order(self):
        nb = self.app.notebook
        return [os.path.basename(nb.nametowidget(name).path) for name in nb.tabs()]

    def tab_x(self, index):
        """Uma coordenada x por cima do separador ``index``."""
        nb = self.app.notebook
        y = self.tab_y()
        for x in range(2, nb.winfo_width(), 3):
            try:
                if nb.index(f"@{x},{y}") == index:
                    return x + 10
            except tk.TclError:
                continue
        self.fail(f"separador {index} não encontrado")

    def tab_y(self):
        return 8

    def test_drag_a_tab_to_the_end(self):
        nb = self.app.notebook
        self.root.update()
        y = self.tab_y()
        start, end = self.tab_x(0), self.tab_x(2)
        nb.event_generate("<ButtonPress-1>", x=start, y=y)
        for x in range(start, end + 1, 4):
            nb.event_generate("<B1-Motion>", x=x, y=y)
            self.root.update()
        nb.event_generate("<ButtonRelease-1>", x=end, y=y)
        self.root.update()
        self.assertEqual(self.order(), ["b.py", "c.py", "a.py"])
        # A ordem nova fica para a próxima sessão.
        self.app.quit()
        self.root = tk.Tk()
        self.app = tpy.App(self.root)          # sem pasta: usa a configuração
        self.wait(lambda: self.app.state == "idle")
        self.assertEqual(self.order(), ["b.py", "c.py", "a.py"])

    def test_drag_back_and_forth_without_bouncing(self):
        nb = self.app.notebook
        self.root.update()
        y = self.tab_y()
        start = self.tab_x(2)
        nb.event_generate("<ButtonPress-1>", x=start, y=y)
        for x in range(start, 2, -3):
            nb.event_generate("<B1-Motion>", x=x, y=y)
            self.root.update()
        nb.event_generate("<ButtonRelease-1>", x=3, y=y)
        self.assertEqual(self.order(), ["c.py", "a.py", "b.py"])
        # Um clique sem arrastar não muda nada.
        x = self.tab_x(1)
        nb.event_generate("<ButtonPress-1>", x=x, y=y)
        nb.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.root.update()
        self.assertEqual(self.order(), ["c.py", "a.py", "b.py"])

    def test_move_with_the_tab_menu(self):
        app = self.app
        nb = app.notebook
        patch, shown = no_popup()
        y = self.tab_y()
        with patch:
            nb.event_generate("<Button-3>", x=self.tab_x(0), y=y)
        labels = dict(menu_entries(app.tab_menu))
        self.assertEqual(labels["Mover para a esquerda"], "disabled")
        self.assertEqual(labels["Mover para a direita"], "normal")
        self.assertEqual(self.order()[nb.index("current")], "a.py")
        app.tab_menu.invoke(app._move_left_entry + 1)
        self.assertEqual(self.order(), ["b.py", "a.py", "c.py"])
        app.move_current_tab(1)
        self.assertEqual(self.order(), ["b.py", "c.py", "a.py"])
        app.move_current_tab(1)                        # já é o último
        self.assertEqual(self.order(), ["b.py", "c.py", "a.py"])
        with patch:
            nb.event_generate("<Button-3>", x=self.tab_x(2), y=y)
        labels = dict(menu_entries(app.tab_menu))
        self.assertEqual(labels["Mover para a esquerda"], "normal")
        self.assertEqual(labels["Mover para a direita"], "disabled")

    def test_move_with_the_keyboard(self):
        app = self.app
        text = app.current_tab().text                 # c.py, o último
        text.focus_force()
        text.mark_set("insert", "1.0")
        self.root.update()
        text.event_generate("<Control-Shift-Prior>")
        self.root.update()
        self.assertEqual(self.order(), ["a.py", "c.py", "b.py"])
        self.assertEqual(text.tag_ranges("sel"), ())   # o Text não selecionou nada
        text.event_generate("<Control-Shift-Prior>")
        text.event_generate("<Control-Shift-Prior>")  # já é o primeiro
        self.assertEqual(self.order(), ["c.py", "a.py", "b.py"])
        text.event_generate("<Control-Shift-Next>")
        self.assertEqual(self.order(), ["a.py", "c.py", "b.py"])
        self.assertIs(app.current_tab().text, text)

    def test_middle_click_closes_the_tab(self):
        nb = self.app.notebook
        nb.event_generate("<Button-2>", x=self.tab_x(1), y=self.tab_y())
        self.root.update()
        self.assertEqual(self.order(), ["a.py", "c.py"])

    def test_close_and_save_current(self):
        app = self.app
        tab = app.current_tab()
        tab.text.insert("end-1c", "x = 1\n")
        app.save_current()
        self.assertIn("Guardado: c.py", app.status_left.cget("text"))
        with open(self.paths[2], encoding="utf-8") as f:
            self.assertEqual(f.read(), "# c.py\nx = 1\n")
        app.close_current()
        self.assertEqual(self.order(), ["a.py", "b.py"])


class ConsoleKeyTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.console = self.app.console
        self.text = self.console.text
        self.text.focus_force()
        self.root.update()

    def test_home_tab_and_paste_stay_in_the_input(self):
        console, text = self.console, self.text
        console._move_to_input()
        text.insert("end-1c", "abc")
        text.event_generate("<Home>")
        self.assertEqual(text.index("insert"), text.index("iomark"))
        text.event_generate("<Tab>")
        self.assertEqual(console._input_text(), "  abc")
        # Colar com texto antigo selecionado: cola no fim, não apaga a saída.
        before = text.get("1.0", "iomark")
        text.tag_add("sel", "1.0", "1.3")
        self.root.clipboard_clear()
        self.root.clipboard_append("x")
        text.mark_set("insert", "1.1")
        text.event_generate("<<Paste>>")
        self.root.update()
        self.assertEqual(console._input_text(), "  abcx")
        self.assertEqual(text.get("1.0", "iomark"), before)

    def test_ctrl_c_copies_or_cancels(self):
        console, text = self.console, self.text
        text.tag_add("sel", "1.0", "1.5")
        selected = text.get("1.0", "1.5")
        text.event_generate("<Control-c>")
        self.root.update()
        self.assertEqual(self.root.clipboard_get(), selected)
        text.tag_remove("sel", "1.0", "end")
        console._move_to_input()
        text.insert("end-1c", "for i in")
        text.event_generate("<Control-c>")
        self.root.update()
        self.assertTrue(self.console_text().endswith("for i in\nKeyboardInterrupt\n>>> "))

    def test_context_menu(self):
        patch, shown = no_popup()
        with patch:
            self.text.event_generate("<Button-3>", x=10, y=10)
        self.assertEqual(shown, [self.console.menu])


class PanelTests(GuiTestCase):
    def test_double_click_writes_the_variable_name(self):
        self.write("v.py", "idade = 20\n")
        self.run_file("v.py")
        self.wait(lambda: self.app.console.variables.tree.get_children())
        tree = self.app.console.variables.tree
        item = next(i for i in tree.get_children() if tree.item(i, "values")[0] == "idade")
        self.root.update()
        x, y, w, h = tree.bbox(item)
        for event in ("<ButtonPress-1>", "<ButtonRelease-1>", "<ButtonPress-1>"):
            tree.event_generate(event, x=x + 5, y=y + h // 2)
        self.assertEqual(self.app.console._input_text(), "idade")

    def test_clicking_a_call_shows_its_line(self):
        app = self.app
        path = self.write("f.py", "def f(x):\n    y = x\n    return y\n\nz = 1\nf(z)\n")
        app.open_file(path)
        app.step_current()
        for count in range(1, 5):
            self.wait(lambda: len(app.steps) == count and not app.step_waiting)
            if app.steps[-1]["frames"][-1]["name"] == "f":
                break
            app.step_key("right")
        panel = app.console.variables
        self.assertEqual(panel.calls.get_children(), ("0", "1"))
        panel.calls.selection_set("0")
        self.root.update()
        self.assertEqual(panel.shown_frame, 0)
        self.assertEqual(app.current_tab().text.index("insert"), "6.0")
        self.assertIn(["z", "int", "1"], [list(tree_row) for tree_row in panel.frames[0]["rows"]])
        app.step_key("continue")
        self.wait(lambda: app.state == "idle")
        self.assertEqual(panel.calls.get_children(), ())


class LayoutTests(GuiTestCase):
    """Disposição lateral: as variáveis à direita, com a altura toda."""

    def setUp(self):
        super().setUp()
        self.resize(1200)

    def px(self, value):
        """``value`` px a 100 %, na escala do ecrã."""
        return int(value * self.app.ui_scale)

    def resize(self, width):
        self.root.maxsize(3000, 2000)
        self.root.geometry(f"{self.px(width)}x{self.px(800)}")
        self.wait(lambda: abs(self.root.winfo_width() - self.px(width)) < 2)
        self.root.update()

    def side_width(self):
        work = self.app.work_pane
        return work.winfo_width() - work.sashpos(0)

    def test_side_layout_keeps_the_rows_and_is_remembered(self):
        app = self.app
        panel = app.console.variables
        self.run_file("prog.py")
        self.wait(lambda: panel.tree.get_children())
        rows = [panel.tree.item(i, "values") for i in panel.tree.get_children()]
        self.assertIn(str(panel), app.console.split.panes())
        app.toggle_layout()
        self.root.update()
        self.assertNotIn(str(panel), app.console.split.panes())
        self.assertEqual(app.work_pane.panes()[-1], str(panel))
        self.assertEqual([panel.tree.item(i, "values") for i in panel.tree.get_children()], rows)
        self.assertEqual(self.side_width(), app.side_width)
        # A altura toda: tão alto como o código e a consola juntos.
        self.assertEqual(panel.winfo_height(), app.right_pane.winfo_height())
        self.assertIn(str(app.icons["layout_side"]), str(app.layout_button.cget("image")))
        self.assertEqual(app._layout_tip(), tpy._("Show the variables next to the console"))
        # O botão «Variáveis» não entra pela barra de deslocamento da consola.
        button, text = app.console.variables_button, app.console.text
        self.assertLessEqual(button.winfo_rootx() + button.winfo_width(),
                             text.winfo_rootx() + text.winfo_width())
        # Fica para a próxima sessão.
        app.quit()
        self.root = tk.Tk()
        self.app = app = tpy.App(self.root)
        self.wait(lambda: app.state == "idle")
        self.resize(1200)
        panel = app.console.variables
        self.assertTrue(app.variables_side)
        self.assertEqual(app.work_pane.panes()[-1], str(panel))
        self.assertEqual(self.side_width(), app.side_width)
        # E volta para o lado da consola, com largura para se ver.
        app.toggle_layout()
        self.root.update()
        self.assertEqual(app.work_pane.panes(), (str(app.right_pane),))
        self.assertIn(str(panel), app.console.split.panes())
        self.assertGreater(panel.winfo_width(), 200)
        self.assertFalse(app.config["variables_side"])

    def test_a_hidden_panel_shows_on_the_side(self):
        app = self.app
        panel = app.console.variables
        app.console.toggle_variables()                 # escondido na consola
        self.assertFalse(app.console.variables_shown())
        app.toggle_layout()                            # escolher o lado é querer vê-lo
        self.assertTrue(app.console.variables_shown())
        self.assertTrue(app.config["variables_panel"])
        app.console.toggle_variables()                 # o botão da consola esconde-o
        self.assertNotIn(str(panel), app.work_pane.panes())
        self.assertNotIn(str(panel), app.console.split.panes())
        # O passo a passo mostra-o outra vez, no lado.
        path = self.write("p.py", "x = 1\ny = 2\n")
        app.open_file(path)
        app.step_current()
        self.wait(lambda: app.steps and not app.step_waiting)
        self.assertEqual(app.work_pane.panes()[-1], str(panel))
        app.step_key("continue")
        self.wait(lambda: app.state == "idle")
        # Voltar à disposição normal com o painel escondido: continua escondido.
        app.console.toggle_variables()
        app.toggle_layout()
        self.assertFalse(app.console.variables_shown())

    def test_the_chosen_width_survives_a_narrow_window(self):
        app = self.app
        app.toggle_layout()
        self.root.update()
        work = app.work_pane
        # Arrastar a divisória: a nova largura passa a ser a escolhida.
        chosen = self.px(450)
        work.sashpos(0, work.winfo_width() - chosen)
        work.event_generate("<ButtonRelease-1>", x=work.sashpos(0), y=10)
        self.root.update()
        self.assertEqual(app.side_width, chosen)
        # A janela estreita: o painel encolhe, mas o código fica com espaço.
        self.resize(800)
        self.assertLess(self.side_width(), chosen)
        self.assertGreaterEqual(work.sashpos(0), self.px(tpy.EDITOR_MIN_WIDTH) - 1)
        self.assertEqual(app.side_width, chosen)
        # E volta à largura escolhida quando a janela alarga.
        self.resize(1400)
        self.assertEqual(self.side_width(), chosen)
        app.quit()
        self.assertEqual(tpy.load_config()["side_width"], chosen)
        self.root = tk.Tk()                    # para o tearDown
        self.app = tpy.App(self.root)


class MiscTests(GuiTestCase):
    def test_language_menu(self):
        patch, shown = no_popup()
        with patch:
            self.app.choose_language()
        entries = [label for label, _ in menu_entries(shown[0])]
        self.assertEqual(len(entries), len(tpy.LANGUAGES))
        self.assertTrue(any(label.startswith("✓") and "Português" in label for label in entries))

    def test_theme_button_tip(self):
        self.assertIn("escuro", self.app._theme_tip())

    def test_copy_diagnostic_information(self):
        self.app.show_help()
        self.app.help_tab._copy_info()
        info = self.root.clipboard_get()
        self.assertIn("tpy", info)
        self.assertIn(self.app.python_version, info)
        self.assertIn("Informação copiada", self.app.status_left.cget("text"))

    def test_offer_pytest(self):
        installs = []
        with mock.patch.object(self.app, "install_package",
                               lambda name, **k: installs.append(name)):
            self.app._offer_pytest(ask=lambda: False)
            self.assertEqual(installs, [])
            self.app._offer_pytest(ask=lambda: True)
        self.assertEqual(installs, ["pytest"])

    def test_fichas_from_a_local_folder(self):
        root = os.path.join(self.folder, "fichas")
        os.makedirs(os.path.join(root, "semana01"))
        with open(os.path.join(root, "semana01", "ficha.md"), "w", encoding="utf-8") as f:
            f.write("# Primeira ficha\n")
        self.app.show_fichas()
        with mock.patch.object(tpy, "ask_directory", return_value=root):
            self.app.fichas_tab.choose_local_source()
        self.assertEqual(self.app.config["fichas_source"], root)
        self.assertEqual(tpy.load_config()["fichas_source"], root)
        tab = self.app.fichas_tab
        self.assertIn("Primeira ficha", tab.text.get("1.0", "end"))
        # Depois, «Fichas de: … Mudar…» troca a pasta (a «Pasta do curso» é outra coisa).
        self.assertIn("Fichas de:", tab.text.get("1.0", "end"))
        tab.show_ficha("semana01")
        other = os.path.join(self.folder, "build", "fichas_tpy")
        os.makedirs(os.path.join(other, "semana02"))
        with open(os.path.join(other, "semana02", "ficha.md"), "w", encoding="utf-8") as f:
            f.write("# Ficha nova\n")
        with mock.patch.object(tpy, "ask_directory", return_value=other) as asked:
            tab.choose_local_source()
        self.assertEqual(asked.call_args.kwargs["initialdir"], root)     # começa na atual
        self.assertEqual(tpy.load_config()["fichas_source"], other)
        text = tab.text.get("1.0", "end")
        self.assertIn("Ficha nova", text)
        self.assertNotIn("Primeira ficha", text)
        # Com a variável TPY_FICHAS, é ela que manda: diz-se, em vez de «Mudar…».
        with mock.patch.dict(os.environ, {"TPY_FICHAS": root}):
            tab.refresh()
            text = tab.text.get("1.0", "end")
        self.assertIn("Primeira ficha", text)
        self.assertIn("TPY_FICHAS", text)

    def test_fichas_download_error_without_copy(self):
        self.app.show_fichas()
        tab = self.app.fichas_tab
        cache = tpy.fichas_cache_dir()
        shutil.rmtree(cache, ignore_errors=True)
        tab._fetch = None
        tab.current = None
        tab._wait_fetch({"error": "sem rede"})
        self.assertFalse(tab.loading)
        self.assertIn("sem rede", tab.note)
        self.assertIn("não foi possível descarregar", tab.note.lower())

    def test_formulas_with_roots_fences_and_matrices(self):
        def size(source):
            canvas = tpy.math_canvas(self.root, source, 16, "black", "white")
            self.assertIsNotNone(canvas, source)
            return int(canvas.cget("width")), int(canvas.cget("height"))
        x_width, x_height = size("x")
        root_width, _ = size(r"\sqrt{x}")
        self.assertGreater(root_width, x_width)
        self.assertGreater(size(r"\sqrt[3]{x}")[0], root_width)
        self.assertGreater(size(r"\left( \frac{a}{b} \right)")[1], x_height)
        matrix = size(r"\begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}")
        self.assertGreater(matrix[1], 2 * x_height)
        self.assertGreater(size(r"f(x) = \begin{cases} 1 & x > 0 \\ 0 & \text{senão} \end{cases}")[1],
                           2 * x_height)
        for source in (r"\begin{bmatrix} a \\ b \end{bmatrix}", r"\left[ x \right]",
                       r"\left\{ x \right.", r"\begin{smallmatrix} 1 & 0 \\ 0 & 1 \end{smallmatrix}"):
            size(source)

    # -- diálogos, dicas e temporizadores ----------------------------------

    def toplevels(self):
        return [w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel)]

    def press_in_dialog(self, key, text=None):
        """Daqui a pouco, no diálogo aberto: escrever ``text`` e carregar em ``key``."""
        def press():
            dialogs = [w for w in self.toplevels() if w.winfo_viewable()]
            if not dialogs:
                self.root.after(50, press)
                return
            widget = dialogs[-1].focus_get() or dialogs[-1]
            if text is not None:
                widget.delete(0, "end")
                widget.insert(0, text)
            widget.event_generate(key)
        self.root.after(200, press)

    def test_real_dialogs_answer_with_the_keyboard(self):
        self.press_in_dialog("<Return>", "dados.csv")
        self.assertEqual(tpy.ask_string(self.root, "Novo", "Nome:", "x"), "dados.csv")
        self.press_in_dialog("<Escape>")
        self.assertIsNone(tpy.ask_string(self.root, "Novo", "Nome:", "x"))
        self.press_in_dialog("<Return>")
        self.assertTrue(tpy.ask_choice(self.root, "Instalar", "Instalar o pytest?"))
        self.press_in_dialog("<Escape>")
        self.assertFalse(tpy.ask_choice(self.root, "Instalar", "Instalar o pytest?"))
        self.press_in_dialog("<Return>")
        tpy.dialogs.showinfo("Info", "Olá", parent=self.root)
        self.press_in_dialog("<Return>")
        tpy.dialogs.showerror("Erro", "Correu mal", parent=self.root)
        self.assertEqual([w for w in self.toplevels() if w.winfo_viewable()], [])

    def test_toolbar_tooltip(self):
        button = self.app.step_button
        button.event_generate("<Enter>")
        self.wait(lambda: button.winfo_children())   # a dica é filha do botão
        label = button.winfo_children()[0].winfo_children()[0]
        self.assertIn("Alt+R", label.cget("text"))
        button.event_generate("<Leave>")
        self.root.update()
        self.assertEqual(button.winfo_children(), [])

    def test_long_names_in_the_explorer_have_a_tip(self):
        files = self.app.file_tree
        name = "um_nome_de_ficheiro_muito_comprido_que_nao_cabe_no_explorador.py"
        path = self.write(name, "")
        files.refresh()
        files.reveal(path)
        self.app.main_pane.sashpos(0, int(tpy.EXPLORER_MIN_WIDTH * self.app.ui_scale))
        self.root.update()
        x, y, w, h = files.tree.bbox(path)
        files.tree.event_generate("<Motion>", x=x + 20, y=y + h // 2)
        self.wait(lambda: files._tip is not None)
        self.assertEqual(files._tip.winfo_children()[0].cget("text"), name)
        files.tree.event_generate("<Leave>")
        self.root.update()
        self.assertIsNone(files._tip)
        # Um nome que cabe não tem dica.
        prog = os.path.join(self.folder, "prog.py")
        x, y, w, h = files.tree.bbox(prog)
        files.tree.event_generate("<Motion>", x=x + 20, y=y + h // 2)
        self.root.after(700, self.root.quit)
        self.root.mainloop()
        self.assertIsNone(files._tip)

    def test_explorer_never_narrower_than_the_minimum(self):
        app = self.app
        self.wait(lambda: app._sash_done)
        app.main_pane.sashpos(0, 20)
        app.main_pane.event_generate("<B1-Motion>", x=20, y=50)
        self.root.update()
        minimum = int(tpy.EXPLORER_MIN_WIDTH * app.ui_scale)
        self.assertGreaterEqual(app.main_pane.sashpos(0), minimum)

    def test_answers_are_saved_shortly_after_typing(self):
        root = os.path.join(self.folder, "fichas")
        folder = os.path.join(root, "semana03")
        os.makedirs(folder)
        self.write(os.path.join(folder, "ficha.md"), "# Ficha 3\n\n## Parte 1\n\nA resposta é ____.\n")
        course = os.path.join(self.folder, "Curso")
        os.mkdir(course)
        self.app.set_course_folder(course)
        self.app.config["fichas_source"] = root
        self.app.show_fichas()
        tab = self.app.fichas_tab
        tab.show_ficha("semana03")
        self.root.update()
        entry = next(c for c in tab.text.winfo_children() if c.winfo_class() == "Entry")
        entry.insert(0, "42")
        answers = os.path.join(course, "semana03", tpy.ANSWERS_FILE)
        self.assertFalse(os.path.exists(answers))
        self.wait(lambda: os.path.exists(answers))
        with open(answers, encoding="utf-8") as f:
            self.assertIn("42", f.read())
        # O zoom volta a desenhar a ficha, com a resposta.
        self.app.zoom(2)
        self.wait(lambda: self.app._fichas_zoom_id is None)
        entry = next(c for c in tab.text.winfo_children() if c.winfo_class() == "Entry")
        self.assertEqual(entry.get(), "42")
        self.app.zoom(0)

    def test_step_mark_leaves_while_the_program_runs(self):
        app = self.app
        tab = app.open_file(self.write("ler.py", "x = input()\nprint(x)\n"))
        app.step_current()
        self.wait(lambda: len(app.steps) == 1 and not app.step_waiting)
        self.assertEqual(tab.step_line, 1)
        app.step_key("right")                       # input(): fica à espera
        self.wait(lambda: app.waiting_input)
        self.wait(lambda: tab.step_line is None)    # a marca sai ao fim de 300 ms
        self.type_in_console("ana")
        self.wait(lambda: len(app.steps) == 2 and not app.step_waiting)
        self.assertEqual(tab.step_line, 2)
        app.step_key("continue")
        self.wait(lambda: app.state == "idle")


if __name__ == "__main__":
    unittest.main()
