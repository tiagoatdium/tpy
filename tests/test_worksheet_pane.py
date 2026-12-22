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
        self.app.show_fichas()
        self.page = self.app.fichas_tab
        self.page.show_ficha("semana02/t")
        self.root.update()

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
