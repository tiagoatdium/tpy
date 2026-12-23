"""Ficha e código lado a lado, usando o mesmo formulário nas duas vistas."""

from pathlib import Path
from unittest.mock import patch

from support import GuiTestCase, tpy


class WorksheetPaneTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.root.geometry("1220x720")
        self.root.update()
        self.pane = self.app.worksheet_pane
        source = Path(self.folder) / "fichas"
        sheet = source / "semana02" / "t"
        sheet.mkdir(parents=True)
        self.course = Path(self.folder) / "Curso"
        self.course.mkdir()
        (sheet / "ficha.md").write_text(
            "# Previsões\n\n___\n\n" + "Um parágrafo para ler.\n\n" * 50 +
            "![Mapa](imagens/mapa.png)\n", encoding="utf-8")
        (sheet / "main.py").write_text("print(42)\n")
        (sheet / "imagens").mkdir()
        image = tpy.tk.PhotoImage(master=self.root, width=600, height=20)
        image.write(str(sheet / "imagens" / "mapa.png"), format="png")
        self.app.config["fichas_source"] = str(source)
        self.app.set_course_folder(str(self.course))
        self.editor = self.app.open_file(str(Path(self.folder) / "prog.py"))
        self.app.config["worksheet_side"] = False    # os testes passam de uma vista à outra
        self.app.show_fichas()
        self.page = self.app.fichas_tab
        self.page.show_ficha("semana02/t")
        self.root.update()

    def test_side_by_side_unless_the_window_is_narrow(self):
        self.page.close_button.invoke()
        del self.app.config["worksheet_side"]
        self.app.show_fichas()
        self.root.update()
        self.assertTrue(self.pane.split)
        self.assertIs(self.app.current_tab(), self.editor)       # o código continua à vista
        self.root.geometry(f"{int(620 * self.app.ui_scale)}x720")
        self.wait(lambda: not self.pane.split)
        self.assertIn(str(self.app.fichas_tab), self.app.notebook.tabs())

    def file_sheet(self):
        sheet = Path(self.folder) / "fichas" / "semana03" / "a"
        sheet.mkdir(parents=True)
        (sheet / "ficha.md").write_text(
            "# Ficheiros\n\nAbre `ola.py`, que usa `random.py` e `x = 2.0`. Cria `novo.py`. O programa "
            "escreve `saida.txt`.\n\n| Ficheiro | Valor |\n| --- | --- |\n| `dados.txt` | `x` |\n\n"
            "<details><summary>Consultar dica</summary>\n\nVê `ola.py`.\n\n</details>\n",
            encoding="utf-8")
        (sheet / "abre.py").write_text("# 1. O primeiro.\n")
        (sheet / "ola.py").write_text("# 2. O segundo.\n")
        (sheet / "dados.txt").write_text("1 2\n")
        self.page.show_ficha("semana03/a")
        self.root.update()
        return self.course / "semana03" / "a"

    def click_file(self, name):
        text = self.page.text
        at = text.search(name, "3.0", "end")
        tags = [t for t in text.tag_names(at) if t in self.page._actions]
        self.assertIn("file", text.tag_names(at))
        self.page._actions[tags[0]](None)
        self.root.update()

    def test_file_names_stand_out_and_open(self):
        work = self.file_sheet()
        text = self.page.text
        marked = [text.get(a, b) for a, b in zip(*[iter(text.tag_ranges("file"))] * 2)]
        self.assertEqual(marked, ["ola.py", "novo.py", "ola.py"])
        # A ficha ainda não foi começada: o clique começa-a e abre o ficheiro pedido.
        self.click_file("ola.py")
        self.assertTrue((work / "abre.py").is_file())
        self.assertEqual(self.app.current_tab().path, str(work / "ola.py"))
        # Depois, abre o do aluno, sem mexer nele.
        (work / "ola.py").write_text("# o meu\n")
        self.app.close_tab(self.app.current_tab(), ask=False)
        self.click_file("ola.py")
        self.assertIn("o meu", self.app.current_tab().content())

    def test_file_names_in_the_list_and_in_tables(self):
        work = self.file_sheet()
        text = self.page.text
        at = text.search("dados.txt", "1.0", "end")
        self.assertIn("file_link", text.tag_names(at))
        cell = next(w for grid, _n in self.page._tables for w in grid.winfo_children()
                    if isinstance(w, tpy.tk.Text) and w.tag_ranges("file"))
        cell.mark_set("current", "1.2")
        x, y, w, h = cell.bbox("1.2")
        cell.event_generate("<Motion>", x=x + 2, y=y + 4)
        cell.event_generate("<ButtonPress-1>", x=x + 2, y=y + 4)
        cell.event_generate("<ButtonRelease-1>", x=x + 2, y=y + 4)
        self.root.update()
        self.assertEqual(self.app.current_tab().path, str(work / "dados.txt"))

    def test_file_the_student_creates(self):
        work = self.file_sheet()
        self.click_file("ola.py")
        self.page.open_worksheet_file("novo.py", ask=lambda: False)
        self.assertFalse((work / "novo.py").exists())
        self.page.open_worksheet_file("novo.py", ask=lambda: True)
        self.assertEqual(self.app.current_tab().path, str(work / "novo.py"))

    def test_keep_selected_program_with_multiple_tabs(self):
        self.app.open_file(self.write("outro.py", "print(2)"))
        self.app.open_file(self.editor.path)
        self.app.show_fichas()
        self.page.view_button.invoke()
        self.root.update()
        self.assertIs(self.app.current_tab(), self.editor)
        self.app.show_help()
        self.root.update()
        self.assertTrue(self.page.winfo_ismapped())
        self.page.close_button.invoke()
        self.assertEqual(self.app.notebook.select(), str(self.app.help_tab))

    def test_move_live_form_and_keep_editing(self):
        page = self.page
        box = page._answers_boxes[0]
        box.insert("1.0", "um valor")
        page.text.yview("30.0")
        self.root.update()
        line = page.text.index("@0,0")
        original_width = page.images[0][2].width()
        self.assertFalse(self.pane.split)
        with patch.object(page, "leave_answers", side_effect=AssertionError):
            page.view_button.invoke()
            self.root.update()
            self.assertTrue(self.pane.split)
            self.assertNotIn(str(page), self.app.notebook.tabs())
            self.assertTrue(page.winfo_ismapped() and self.editor.winfo_ismapped())
            self.assertGreater(page.winfo_rootx(), self.editor.winfo_rootx())
            self.assertEqual(page.text.index("@0,0"), line)
            self.wait(lambda: page.images[0][2].width() <= page._table_width())
            self.editor.text.focus_force()
            self.editor.text.event_generate("<F4>")
            self.root.update()
            self.assertEqual(self.app.notebook.select(), str(page))
            self.assertIs(page._answers_boxes[0], box)
            self.assertEqual(box.get("1.0", "end-1c"), "um valor")
            self.wait(lambda: page.images[0][2].width() == original_width)

    def test_start_run_and_step_beside_instructions(self):
        self.pane.toggle()
        self.page.start()
        self.wait(lambda: self.app.state == "idle")
        editor = self.app.current_tab()
        self.assertEqual(Path(editor.path).name, "main.py")
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("42\n", self.console_text())
        self.app.step_current()
        self.wait(lambda: editor.step_line == 1)
        self.assertTrue(self.page.winfo_ismapped() and editor.winfo_ismapped())
        self.app.step_key("continue")
        self.wait(lambda: self.app.state == "idle")

    def test_save_close_and_test_scope_follow_focus(self):
        self.pane.toggle()
        self.root.update()
        self.editor.text.insert("1.0", "# rascunho\n")
        self.editor.refresh_now()
        box = self.page._answers_boxes[0]
        box.insert("1.0", "Olá")
        box.focus_force()
        self.root.update()
        self.app.save_current()
        self.assertFalse(self.page.answers.dirty)
        self.assertTrue(self.editor.dirty)
        self.assertEqual(self.app.test_target(), (str(self.course / "semana02" / "t"), None))
        self.editor.text.focus_force()
        self.root.update()
        self.assertEqual(self.app.test_target(), (self.folder, None))
        self.app.save_current()
        self.assertFalse(self.editor.dirty)
        box.focus_force()
        self.root.update()
        with patch.object(self.page, "leave_answers", return_value=False):
            self.app.close_current()
            self.assertTrue(self.pane.split)
        self.app.close_current()
        self.assertFalse(self.pane.split)
        self.assertIs(self.app.current_tab(), self.editor)
        self.app.show_fichas()
        self.assertTrue(self.pane.split)
        self.app.fichas_tab.show_ficha("semana02/t")
        self.assertEqual(self.app.fichas_tab._answers_boxes[0].get("1.0", "end-1c"), "Olá")

    def test_width_and_temporary_tab(self):
        self.pane.toggle()
        self.root.update()
        chosen = max(365, int(self.app.ui_scale * 300))
        self.pane.sashpos(0, self.pane.winfo_width() - chosen)
        self.pane.event_generate("<ButtonRelease-1>", x=5, y=5)
        self.root.update()
        self.app.save_settings()
        self.assertTrue(tpy.load_config()["worksheet_side"])
        self.assertEqual(tpy.load_config()["worksheet_width"], chosen)
        self.root.geometry("690x650")
        self.root.update()
        self.assertFalse(self.pane.split)
        self.assertIn(str(self.page), self.app.notebook.tabs())
        self.root.geometry("1220x720")
        self.root.update()
        self.assertTrue(self.pane.split)
        self.assertAlmostEqual(self.page.winfo_width(), chosen, delta=10)
        self.page.close_button.invoke()
        self.assertIsNone(self.app.fichas_tab)
        self.assertFalse(self.pane.split)
