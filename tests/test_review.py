"""Regressões observadas nas fichas."""

from pathlib import Path
from unittest.mock import patch
import os
import unittest

from support import GuiTestCase, tpy


class ClassroomTests(GuiTestCase):
    def test_return_leaves_the_block(self):
        for spaces in (2, 4):
            tab = self.app.open_file(self.write(f"f{spaces}.py", "def f():\n" + " " * spaces + "return 1"))
            tab.text.mark_set("insert", "end-1c")
            tab._on_return(None)
            self.assertEqual(tab.text.index("insert"), "3.0")
        self.assertEqual(tpy.INDENT_WIDTH, 2)

    def test_save_failure_keeps_original_and_draft(self):
        path = self.write("run.py", "1\n")
        tab = self.app.open_file(path)
        tab.text.insert("1.0", "2")
        tab.refresh_now()
        with patch.object(tpy.os, "replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                tab.save()
        self.assertEqual(Path(path).read_text(), "1\n")
        self.assertEqual(tab.content(), "21\n")
        self.assertTrue(tab.dirty)
        os.chmod(path, 0o750)
        tab.save()
        if os.name != "nt":
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o750)

    def test_tabs_in_strings_are_data(self):
        src = 'if True:\n\ts = """a\n\tb"""\n'
        self.assertEqual(tpy.expand_leading_tabs(src), src.replace("\ts", "  s"))
        self.assertEqual(tpy.expand_leading_tabs("\tb", prefix='s = """a\n', suffix='"""'), "\tb")
        self.assertEqual(tpy.expand_leading_tabs(src[:-4]), src[:-4])

    def worksheet(self, course=True):
        self.src = Path(self.folder) / "fichas" / "s" / "t"
        self.src.mkdir(parents=True)
        (self.src / "ficha.md").write_text("# Test\n\n___\n")
        self.target = Path(self.folder) / "Curso" / "s" / "t"
        self.target.mkdir(parents=True)
        if course:
            self.app.set_course_folder(str(self.target.parents[1]))
        self.app.config["fichas_source"] = str(self.src.parents[1])
        self.app.show_fichas()
        f = self.app.fichas_tab
        f.show_ficha("s/t")
        return f

    def test_answer_save_failure_blocks_navigation(self):
        f = self.worksheet()
        f.answers.set("answer:0:1", "texto")
        with patch.object(f.answers, "save", return_value=False), \
                patch.object(tpy.dialogs, "askyesnocancel", return_value=None):
            f.show_list()
            f.rerender()
            self.assertFalse(self.app.close_tab(f))
            self.app.quit()
            self.assertEqual(f.current, "s/t")
            self.assertTrue(f.answers.dirty)
        f.show_list()
        f.show_ficha("s/t")
        self.assertEqual(f.answers.get("answer:0:1"), "texto")

    def test_merge_independent_answers_and_detect_conflict(self):
        first = self.worksheet().answers
        second = tpy.FichaAnswers(first.path)
        first.set("a", "1")
        second.set("b", "2")
        self.assertTrue(first.save() and second.save())
        self.assertEqual(tpy.FichaAnswers(first.path).values, {"a": "1", "b": "2"})
        third = tpy.FichaAnswers(first.path)
        first.set("a", "")
        self.assertTrue(first.save())
        third.set("a", "3")
        self.assertFalse(third.save())
        self.assertTrue(third.dirty)
        self.assertEqual(tpy.FichaAnswers(first.path).values, {"b": "2"})
        third.accept_local_edits()
        self.assertTrue(third.save())

    def test_select_course_after_typing(self):
        with patch.object(tpy, "data_dir", return_value=self.folder):
            f = self.worksheet(course=False)
            f.answers.set("a", "previsão")
            def choose():
                self.app.set_course_folder(str(self.target.parents[1]))
                return self.app.course_folder()
            with patch.object(self.app, "choose_course_folder", side_effect=choose):
                f.start()
            dest = str(self.target / tpy.ANSWERS_FILE)
            self.assertEqual(f.answers.path, dest)
            self.assertEqual(tpy.FichaAnswers(dest).get("a"), "previsão")
            f.answers.set("b", "resultado")
            f.show_list()
            self.assertEqual(tpy.FichaAnswers(dest).get("b"), "resultado")

    def test_close_cannot_erase_another_windows_recovery(self):
        path = self.write("shared.py", "")
        tab = self.app.open_file(path)
        with patch.object(tpy.os, "getpid", return_value=os.getppid()):
            tpy.write_recovery(path, "other")
            other = Path(tpy._recovery_file(path))
        self.addCleanup(other.unlink, missing_ok=True)
        tab.text.insert("1.0", "local")
        tab._write_recovery()
        self.app.close_tab(tab, ask=False)
        self.assertTrue(other.is_file())
        self.assertFalse(Path(tpy._recovery_file(path)).exists())

    def test_test_activation_is_not_a_teacher_update(self):
        f = self.worksheet()
        name = "test_a.py"
        (self.src / name).write_text("# skip\n")
        f.start()
        mine = self.target / name
        mine.write_text("# active\n")
        f.start(ask=lambda *a: self.fail("student edit"))
        self.assertFalse(list(self.target.glob("*.novo")))
        (self.src / name).write_text("# new\n")
        f.start(ask=lambda *a: self.fail("both changed"))
        self.assertEqual(mine.read_text(), "# active\n")
        self.assertEqual(next(self.target.glob("*.novo")).read_text(), "# new\n")
        f.start()
        self.assertEqual(len(list(self.target.glob("*.novo"))), 1)

    def test_start_closes_other_files_and_opens_the_first_exercise(self):
        f = self.worksheet()
        for name, first in [("agua.py", "# 6. Rega"), ("vaso.py", "# 1. Vasos"),
                            ("extra.py", "# Reserva A. Mais"), ("test_vaso.py", "# 1. Testes")]:
            (self.src / name).write_text(first + "\n")
        os.mkdir(os.path.join(self.folder, "antes"))
        clean = self.app.open_file(self.write("antes/limpo.py", "x = 1\n"))
        dirty = self.app.open_file(self.write("antes/indice.py", "x = 1\n"))
        dirty.text.insert("1.0", "# meu\n")
        # Cancelar: nada se fecha nem se copia.
        with patch.object(tpy.dialogs, "askyesnocancel", return_value=None):
            f.start()
        self.assertEqual(set(self.app.tabs), {clean.path, dirty.path})
        self.assertFalse((self.target / "vaso.py").exists())
        with patch.object(tpy.dialogs, "askyesnocancel", return_value=True) as ask:
            f.start()
        self.assertEqual(ask.call_count, 1)                       # só o que tem alterações
        with open(dirty.path) as saved:
            self.assertEqual(saved.read(), "# meu\nx = 1\n")
        first = str(self.target / "vaso.py")
        self.assertEqual(list(self.app.tabs), [first])
        self.assertEqual(self.app.current_tab().path, first)
        tree = self.app.file_tree.tree
        self.assertTrue(tree.item(str(self.target), "open"))
        self.assertIn(str(self.target / "agua.py"), tree.get_children(str(self.target)))
        self.assertEqual(tree.selection(), (first,))
        # Repetir na mesma ficha: os ficheiros dela continuam abertos.
        other = self.app.open_file(str(self.target / "agua.py"))
        other.text.insert("1.0", "# em curso\n")
        with patch.object(tpy.dialogs, "askyesnocancel", side_effect=AssertionError):
            f.start()
        self.assertEqual(set(self.app.tabs), {first, other.path})

    def test_nested_readme_is_delivered(self):
        f = self.worksheet()
        (self.src / "README.md").write_text("teacher")
        (self.src / "aula").mkdir()
        (self.src / "aula/README.md").write_text("student")
        f.start()
        self.assertFalse((self.target / "README.md").exists())
        self.assertEqual((self.target / "aula/README.md").read_text(), "student")

    def test_unrelated_breakpoints_do_not_skip_the_first_step(self):
        old = self.write("old.py", "x = 0")
        self.app.open_file(old).toggle_breakpoint(1)
        folder = Path(self.folder) / "new"
        folder.mkdir()
        tab = self.app.open_file(self.write("new/demo.py", "x = 1\ny = 2"))
        self.app.config["breakpoints"][str(folder / "gone.py")] = [1]
        self.app.step_current()
        self.wait(lambda: tab.step_line == 1)
        self.app.step_key("continue")
        self.wait(lambda: self.app.state == "idle")
        tab.toggle_breakpoint(2)
        self.app.run_current(step=True, first_line=True)
        self.wait(lambda: tab.step_line == 1)

    def test_skipped_does_not_mean_passed(self):
        for result in ("3 skipped", "1 xfailed", "1 xpassed"):
            style, text = tpy.summarize_pytest("=== " + result + " in 0.1s ===", 0)
            self.assertEqual(style, "info")
        self.assertEqual(tpy.summarize_pytest("1 passed, 2 skipped in 1s", 0)[0], "ok")

    def test_collection_error_links_to_imported_source(self):
        import importlib.util
        import sys
        if importlib.util.find_spec("pytest") is None:
            self.skipTest("pytest")
        self.app.env = tpy.PythonEnv("managed", sys.executable)
        from unittest.mock import patch
        env = patch.object(tpy, "select_environment", return_value=self.app.env)
        env.start()
        self.addCleanup(env.stop)
        bad = self.write("algebra.py", "def incompleta(\n")
        self.app.open_file(self.write("test_algebra.py", "import algebra\n"))
        self.app.run_tests()
        self.wait(lambda: self.app.job is None)
        self.assertIn("Erro ao recolher", self.console_text())
        self.assertIn((bad, 1), self.app.console._links.values())
        self.assertNotIn("Testes interrompidos", self.console_text())

    def test_create_program_next_to_module(self):
        f = self.worksheet()
        work = self.src / "aula"
        work.mkdir()
        (work / "algebra.py").write_text("x = 42\n")
        (work / "test_algebra.py").write_text("import algebra\n")
        f.start()
        self.wait(lambda: self.app.state == "idle")
        dest = self.target / "aula"
        self.assertEqual(self.app.backend.cwd, str(dest))
        with patch.object(tpy, "ask_string", return_value="experiencias.py"):
            self.app.new_file()
        tab = self.app.current_tab()
        self.assertEqual(tab.path, str(dest / "experiencias.py"))
        tab.text.insert("1.0", "from algebra import x\nprint(x)")
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("42\n", self.console_text())

    def test_worksheet_test_roots_never_mix(self):
        f = self.worksheet()
        for d in ("g1/codigo", "g2"):
            (self.src / d).mkdir(parents=True)
            (self.src / d / "test_a.py").write_text("")
        f.start()
        self.app.show_fichas()
        with patch.object(tpy, "show_dialog", side_effect=["g2", "g1/codigo", None]):
            for d in ("g2", "g1/codigo"):
                self.assertEqual(self.app.test_target(), (str(self.target / d), None))
            self.assertIsNone(self.app.test_target())

    def test_project_interpreter_follows_the_program(self):
        import subprocess
        import sys
        for name in ("first", "second"):
            folder = Path(self.folder) / name
            subprocess.check_call([sys.executable, "-m", "venv", "--without-pip", str(folder / ".venv")])
            self.app.set_folder(str(folder))
            self.wait(lambda: self.app.state == "idle")
            self.app.open_file(self.write(name + "/main.py", "import sys\nprint(sys.prefix)"))
        first = Path(self.folder) / "first"
        self.app.open_file(str(first / "main.py"))
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle")
        self.assertIn(str(first / ".venv"), self.console_text())
        with patch.object(self.app, "_start_job") as job:
            self.app.install_package("numpy")
            self.assertEqual(job.call_args.args[0][0], tpy.venv_python(first / ".venv"))
            self.assertEqual(job.call_args.args[1], str(first))

    def test_preinstalled_pytest_and_diagnostics(self):
        self.app.open_file(self.write("test_ready.py", "def test_ok(): pass"))
        with patch.object(tpy, "launcher_has", return_value=True), \
                patch.object(self.app, "_start_job") as job, \
                patch.object(tpy, "show_dialog", side_effect=["check", "copy"]):
            self.app.python_tools()
            self.assertEqual(job.call_args.args[0], tpy.package_check_command(tpy.python_executable()))
            self.app.python_tools()
            self.assertIn("-m pytest -q", self.root.clipboard_get())
            with patch.object(tpy.tempfile, "mkdtemp", return_value=self.folder):
                self.app.run_tests()
            self.assertEqual(job.call_args.args[3], "tests")

    def test_optional_sheet_comes_last(self):
        self.worksheet()
        extra = self.src.parent / "experimenta"
        extra.mkdir()
        (extra / "ficha.md").write_text("# Extra")
        self.assertEqual([r for r, title in tpy.list_fichas(str(self.src.parents[1]))],
                         ["s/t", "s/experimenta"])

    def test_progress_counts_answers_but_not_unchanged_starters(self):
        f = self.worksheet()
        (self.src / "main.py").write_text("print(1)")
        f.start()
        self.assertFalse(f._started(self.app.course_folder(), "s/t"))
        f.answers.set("a", "previsão")
        f.save_answers()
        self.assertTrue(f._started(self.app.course_folder(), "s/t"))

    def test_find_open_file_by_week(self):
        for week in ("semana01", "semana02"):
            (Path(self.folder) / week).mkdir()
            self.app.open_file(self.write(week + "/main.py", ""))
        def choose(root, dialog, field):
            field.insert(0, "semana01")
            dialog.deiconify()
            field.focus_force()
            dialog.update()
            field.event_generate("<Return>")
        with patch.object(tpy, "_run_dialog", side_effect=choose):
            self.app.find_open_file()
        self.assertIn("semana01", self.app.current_tab().path)

    def test_follow_active_call(self):
        self.app.classroom_layout()
        self.root.update()
        boxes = self.app.console.variables.boxes
        boxes.draw({"frames": [[[str(i), {"v": "1"}] for i in range(25)],
                                [["c", {"v": "273.15"}]]], "objects": []},
                   titles=["main", "converter"])
        self.root.update()
        c = boxes.canvas
        self.assertGreater(c.canvasy(0), 0)
        self.assertLessEqual(boxes.active_band[-1], c.canvasy(c.winfo_height()) + 1)

    def test_migrate_draft_only_once(self):
        old = str(Path(self.folder) / "backup.json")
        draft = tpy.FichaAnswers(old)
        draft.set("a", "previsão")
        draft.save()
        dest = str(Path(self.folder) / "one.json")
        migrated = tpy.FichaAnswers(dest, old)
        with patch.object(tpy, "atomic_write", side_effect=OSError()):
            self.assertFalse(migrated.save())
        self.assertTrue(Path(old).exists())
        self.assertTrue(migrated.save())
        self.assertFalse(Path(old).exists())
        other = tpy.FichaAnswers(str(Path(self.folder) / "two.json"), old)
        self.assertFalse(other.values)
