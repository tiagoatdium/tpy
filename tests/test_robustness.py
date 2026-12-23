"""O que quem está a aprender faz sem querer."""

import json
import ntpath
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from support import BackendDriver, GuiTestCase, HelperTestCase, SOURCE, tpy, write


class ProgramTests(HelperTestCase):
    def run_program(self, source, **options):
        path = write(self.folder, "prog.py", source)
        return self.start(run_path=path, **options)

    def test_files_without_close_are_written(self):
        events = self.run_program('f = open("a.txt", "w")\nf.write("olá")\n')
        saved = Path(self.folder) / "a.txt"
        self.assertIn("finished", [e["ev"] for e in events])
        self.assertEqual(saved.read_text(encoding="utf-8"), "olá")
        # O ficheiro continua aberto na consola, que também grava.
        self.driver.exec('_ = f.write(" mundo")')
        self.assertEqual(saved.read_text(encoding="utf-8"), "olá mundo")

    def test_files_are_written_after_an_error(self):
        self.run_program('f = open("a.txt", "w")\nf.write("olá")\n1 / 0\n')
        self.assertEqual((Path(self.folder) / "a.txt").read_text(encoding="utf-8"), "olá")

    def test_exception_with_broken_str(self):
        events = self.run_program('''
            class Erro(Exception):
                def __str__(self):
                    return "valor: " + 3
            x = 5
            raise Erro()
            ''')
        self.assertEqual(events[-1]["ev"], "ready")           # o interpretador sobrevive
        shown = self.driver.text(events, "err")
        self.assertIn("raise Erro()", shown)
        self.assertNotIn("_exception_info", shown)
        self.assertIn("5", self.driver.text(self.driver.exec("print(x)")))

    def test_module_named_like_the_standard_library(self):
        write(self.folder, "queue.py", "class Fila:\n    nome = 'minha'\n")
        write(self.folder, "json.py", "nome = 'meu json'\n")
        events = self.run_program("from queue import Fila\nimport json\nprint(Fila.nome, json.nome)\n")
        self.assertIn("minha meu json", self.driver.text(events))
        # O auxiliar continua a usar os módulos verdadeiros.
        self.assertIn("minha", self.driver.text(self.driver.exec("print(Fila.nome)")))
        self.assertIn("variables", [e["ev"] for e in self.driver.exec("y = 2")])

    def test_console_finds_the_same_module(self):
        write(self.folder, "queue.py", "nome = 'minha'\n")
        self.start()
        self.assertIn("minha", self.driver.text(self.driver.exec("import queue; print(queue.nome)")))

    def test_class_body_shows_only_student_names(self):
        path = write(self.folder, "prog.py", "class Conta:\n    taxa = 1\n    _x = 2\n    y = 3\n")
        self.driver = driver = BackendDriver(self.folder, run_path=path, step=True)
        paused = driver.events_until("paused")[-1]
        while not any(row[0] == "_x" for row in paused["frames"][-1]["rows"]):
            paused = driver.step()
        self.assertEqual([row[0] for row in paused["frames"][-1]["rows"]], ["taxa", "_x"])


class StartTests(unittest.TestCase):
    def test_window_opens_without_ibus(self):
        """O IBus atrasa cada campo das fichas. Outros métodos de escrita ficam."""
        class Opened(Exception):
            pass

        for before, after in [("@im=ibus", "@im=none"), ("@im=fcitx", "@im=fcitx"), (None, None)]:
            seen = []

            def window(**_options):
                seen.append(os.environ.get("XMODIFIERS"))
                raise Opened

            with patch.dict(os.environ), patch.object(tpy.tk, "Tk", window):
                os.environ.pop("XMODIFIERS", None)
                if before:
                    os.environ["XMODIFIERS"] = before
                with self.assertRaises(Opened):
                    tpy.main([])
            self.assertEqual(seen, [after])

    def test_student_files_beside_the_editor(self):
        """Um random.py ao lado do tpy.pyw não pode correr nem impedir o arranque."""
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "tpy.pyw"
            script.write_bytes(Path(SOURCE).read_bytes())
            for name in ("random", "queue", "types"):
                (Path(folder) / f"{name}.py").write_text("raise SystemExit('ficheiro do aluno')\n")
            # Até criar a janela: Tk é substituído, para o teste não a abrir.
            code = ("import runpy, sys, tkinter\n"
                    "def opened(*a, **k): raise SystemExit('janela')\n"
                    "tkinter.Tk = opened\n"
                    f"sys.path[0] = {folder!r}\nsys.argv = ['tpy.pyw']\n"
                    f"runpy.run_path({str(script)!r}, run_name='__main__')\n")
            done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                                  timeout=30)
            self.assertEqual(done.stderr.strip().splitlines()[-1:], ["janela"])
            helper = subprocess.run([sys.executable, str(script), "--helper"], cwd=folder,
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                    timeout=30)
            self.assertEqual(helper.returncode, 0, helper.stderr)
            self.assertNotIn("ficheiro do aluno", helper.stdout + helper.stderr)

    def test_program_at_the_root_of_a_drive(self):
        root = os.path.abspath(os.sep)
        self.assertTrue(tpy._Tracer(root).is_user_file(os.path.join(root, "prog.py")))
        self.assertFalse(tpy._Tracer(root).is_user_file(os.__file__))
        with patch.object(os, "path", ntpath), patch.object(os, "sep", "\\"):
            for folder in ("E:\\", "E:\\Curso"):
                tracer = tpy._Tracer(folder)
                self.assertTrue(tracer.is_user_file(ntpath.join(folder, "prog.py")))
                self.assertFalse(tracer.is_user_file("F:\\Curso\\prog.py"))
                self.assertFalse(tracer.is_user_file(ntpath.join(folder, ".venv", "x.py")))
            self.assertFalse(tpy._Tracer("E:\\Curso").is_user_file("E:\\Curso2\\prog.py"))

    def test_new_environment_keeps_the_installed_packages(self):
        with tempfile.TemporaryDirectory() as folder:
            venv = os.path.join(folder, "venv")
            *command, target = tpy.venv_create_command(venv)
            subprocess.run([*command, "--without-pip", target], check=True, timeout=60)
            tpy.share_launcher_packages(venv)
            code = "import importlib.util as u, sys; print([bool(u.find_spec(n)) for n in sys.argv[1:]])"
            names = [n for n in tpy.COURSE_PACKAGES if tpy.launcher_has(n)]
            env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
            shown = subprocess.run([tpy.venv_python(venv), "-c", code, *names], env=env,
                                   capture_output=True, text=True, check=True, timeout=30).stdout
            self.assertEqual(shown.strip(), str([True] * len(names)))
            config = (Path(venv) / "pyvenv.cfg").read_text(encoding="utf-8")
            self.assertIn("include-system-site-packages = true", config)


BEFORE = """# Ficha
## Prever
Que valor tem x?

___

| Entrada | Saída |
| --- | --- |
| 1 | |
| 2 | |

## Explicar
O ciclo termina porque ____ chega a zero.

Que alteração fizeste?

___
"""


class AnswerTests(unittest.TestCase):
    """As respostas acompanham as perguntas quando o autor altera a ficha."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, "respostas.json")
        self.values = {"answer:1:1": "x é 3", "cell:1:1:1:1": "um", "cell:1:1:2:1": "dois",
                       "blank:2:1": "n", "answer:2:1": "troquei o sinal"}

    def answers(self, worksheet):
        return tpy.FichaAnswers(self.path, worksheet=worksheet)

    def saved(self, worksheet=BEFORE):
        answers = self.answers(worksheet)
        for key, value in self.values.items():
            answers.set(key, value)
        self.assertTrue(answers.save())
        return answers

    def test_new_questions_and_rows(self):
        self.saved()
        after = (BEFORE.replace("## Prever\n", "## Começar\nJá abriste a pasta?\n\n___\n\n## Prever\n"
                                "Que tipo tem x?\n\n___\n\n")
                 .replace("| 1 | |\n", "| 0 | |\n| 1 | |\n"))
        self.assertEqual(self.answers(after).values, {
            "answer:2:2": "x é 3", "cell:2:1:2:1": "um", "cell:2:1:3:1": "dois",
            "blank:3:1": "n", "answer:3:1": "troquei o sinal"})

    def test_corrections_and_translations(self):
        self.saved()
        self.assertEqual(self.answers(BEFORE.replace("Que valor tem", "Que valor final tem")).values,
                         self.values)
        english = """# Sheet
## Predict
What is x?

___

| Input | Output |
| --- | --- |
| 1 | |
| 2 | |

## Explain
The loop ends because ____ reaches zero.

What did you change?

___
"""
        self.assertEqual(self.answers(english).values, self.values)

    def test_moved_sections(self):
        self.saved()
        head, first, second = BEFORE.split("## ")
        moved = self.answers(f"{head}## {second}\n## {first}").values
        self.assertEqual((moved["answer:1:1"], moved["answer:2:1"], moved["cell:2:1:2:1"]),
                         ("troquei o sinal", "x é 3", "dois"))

    def test_removed_question_keeps_its_answer(self):
        self.saved()
        shorter = BEFORE.replace("Que alteração fizeste?\n\n___\n", "")
        answers = self.answers(shorter)
        self.assertNotIn("answer:2:1", answers.values)
        self.assertIn("troquei o sinal", answers.values.values())
        answers.set("blank:2:1", "o n")
        self.assertTrue(answers.save())
        # A pergunta volta à ficha, e a resposta também.
        self.assertEqual(self.answers(BEFORE).values, {**self.values, "blank:2:1": "o n"})

    def test_two_windows_with_different_versions(self):
        old = self.saved()
        new = self.answers(BEFORE.replace("Que valor tem x?", "Que tipo tem x?\n\n___\n\nQue valor tem x?"))
        new.set("answer:1:1", "int")
        self.assertTrue(new.save())
        old.set("blank:2:1", "o contador")
        self.assertTrue(old.save())
        self.assertEqual(self.answers(new.worksheet).values, {
            "answer:1:1": "int", "answer:1:2": "x é 3", "cell:1:1:1:1": "um",
            "cell:1:1:2:1": "dois", "blank:2:1": "o contador", "answer:2:1": "troquei o sinal"})

    def test_old_answer_files(self):
        """Os ficheiros gravados antes não têm o enunciado: ficam como estavam."""
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"answers": self.values}, f)
        self.assertEqual(self.answers(BEFORE).values, self.values)


class WindowTests(GuiTestCase):
    def open_ficha(self, source):
        folder = Path(self.folder) / "fichas" / "s" / "t"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "ficha.md").write_text(source, encoding="utf-8")
        course = Path(self.folder) / "Curso"
        course.mkdir(exist_ok=True)
        self.app.set_course_folder(str(course))
        self.app.config["fichas_source"] = str(folder.parents[1])
        self.app.show_fichas()
        self.app.fichas_tab.show_ficha("s/t")
        return self.app.fichas_tab

    def test_form_uses_the_computed_keys(self):
        """Se divergissem, as respostas iam parar a outras perguntas."""
        seen = []
        source = BEFORE + "\n- [ ] Guardei em ____\n\n> **Nota:** usa ____.\n\n| a | b |\n|---|---|\n|  |\n"
        key, entry = tpy.FichasTab._key, tpy.FichasTab._entry

        def spy_key(tab, kind):
            seen.append(key(tab, kind))
            return seen[-1]

        def spy_entry(tab, master, name, *args):
            if name.startswith("cell"):
                seen.append(name)
            return entry(tab, master, name, *args)

        with patch.object(tpy.FichasTab, "_key", spy_key), \
                patch.object(tpy.FichasTab, "_entry", spy_entry):
            self.open_ficha(source)
        self.assertEqual(seen, [name for name, _kind, _question in tpy.answer_fields(source)])

    def test_updated_sheet_on_screen(self):
        page = self.open_ficha("# F\n\nPergunta 1?\n\n___\n")
        page._answers_boxes[0].insert("1.0", "resposta 1")
        self.root.update()
        page = self.open_ficha("# F\n\nPergunta 0?\n\n___\n\nPergunta 1?\n\n___\n")
        self.assertEqual([b.get("1.0", "end-1c") for b in page._answers_boxes], ["", "resposta 1"])

    def test_sheet_in_another_encoding(self):
        page = self.open_ficha("# Primeira\n")
        other = Path(self.folder) / "fichas" / "s" / "pl"
        other.mkdir()
        (other / "ficha.md").write_bytes("# Funções\r\n\r\nLê.\r\n".encode("cp1252"))
        page.show_list()
        self.assertIn("Funções", page.text.get("1.0", "end"))
        page.show_ficha("s/pl")
        self.assertIn("Lê.", page.text.get("1.0", "end"))

    def test_pasted_lines_answer_several_inputs(self):
        self.app.open_file(self.write("soma.py", "a = int(input())\nb = int(input())\nprint(a + b)\n"))
        self.app.run_current()
        self.wait(lambda: self.app.waiting_input)
        self.type_in_console("3\n4\n")
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("\n7\n", self.console_text())

    def test_caps_lock(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.focus_force()
        tab.text.edit_separator()
        tab.text.insert("1.0", "novo")
        self.root.update()
        # <Control-Lock-z> gera a tecla Z com o Caps Lock ligado.
        tab.text.event_generate("<Control-Lock-z>")
        self.assertFalse(tab.content().startswith("novo"))
        tab.text.event_generate("<Control-Z>")                  # com Shift, refazer
        self.assertTrue(tab.content().startswith("novo"))
        tab.refresh_now()
        tab.text.event_generate("<Control-Lock-s>")
        self.assertFalse(tab.dirty)
        for widget, letters in ((self.root, "SNOWLPQG"), (tab.text, "AFHDYG"),
                                (self.app.console.text, "CD")):
            for letter in letters:
                self.assertTrue(widget.bind(f"<Control-Lock-{letter}>"), letter)

    def test_renamed_file_keeps_versions_and_type(self):
        path = self.write("ex.txt", "print(1)\n")
        tab = self.app.open_file(path)
        tab.text.insert("end", "print(2)\n")
        tab.save()
        tab.text.insert("end", "print(3)\n")
        tab.refresh_now()
        versions = len(tpy.list_versions(path))
        new = os.path.join(self.folder, "ex.py")
        os.rename(path, new)
        self.app.paths_renamed(path, new)
        tab = self.app.current_tab()
        self.assertEqual((tab.path, tab.is_python, tab.dirty), (new, True, True))
        self.assertEqual(tab.content(), "print(1)\nprint(2)\nprint(3)\n")
        self.assertEqual(len(self.app.notebook.tabs()), 1)
        self.assertGreaterEqual(len(tpy.list_versions(new)), versions)
        self.assertFalse(tpy.list_versions(path))
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("3\n", self.console_text())

    def test_renamed_folder_keeps_course_and_versions(self):
        page = self.open_ficha("# F\n\n___\n")
        old, new = (os.path.join(self.folder, name) for name in ("Curso", "Programação"))
        program = os.path.join(old, "a.py")
        Path(program).write_text("a = 1\n")
        self.app.open_file(program)
        self.app.set_folder(old)
        self.app.config["worksheet_tests"] = {os.path.join(old, "s", "t"): {"test_a.py": "x"}}
        page._answers_boxes[0].insert("1.0", "resposta")
        self.wait(lambda: self.app.state == "idle")
        with self.app.folder_released(old):
            os.rename(old, new)
            self.app.paths_renamed(old, new)
        self.assertEqual((self.app.course_folder(), self.app.folder), (new, new))
        self.assertEqual(list(self.app.config["worksheet_tests"]), [os.path.join(new, "s", "t")])
        self.assertEqual(tpy.load_config()["course_folder"], new)
        self.assertTrue(tpy.list_versions(os.path.join(new, "a.py")))
        self.assertEqual(page._answers_boxes[0].get("1.0", "end-1c"), "resposta")
        self.assertFalse(os.path.exists(old))

    def test_deleted_folder_leaves_a_working_console(self):
        for by_editor in (True, False):
            folder = os.path.join(self.folder, "semana01")
            os.mkdir(folder)
            self.app.set_folder(folder)
            self.wait(lambda: self.app.state == "idle")
            if by_editor:
                with self.app.folder_released(folder):
                    os.rmdir(folder)
                    self.app.paths_deleted(folder)
                self.assertEqual(self.app.folder, self.folder)
            else:
                if tpy.CWD_IS_LOCKED:
                    self.app.backend.kill()
                os.rmdir(folder)
                self.app.restart_shell()                 # apagada fora do tpy
            self.wait(lambda: self.app.state == "idle")
            self.app.console.clear()
            self.type_in_console("print(6 * 7)")
            self.wait(lambda: "\n42\n" in self.console_text())

    def test_explorer_frees_the_console_folder_in_windows(self):
        old, new = (os.path.join(self.folder, name) for name in ("semana01", "semana02"))
        os.mkdir(old)
        self.app.set_folder(old)
        self.wait(lambda: self.app.state == "idle")
        tree = self.app.file_tree
        rename, rmtree, live = os.rename, shutil.rmtree, []

        def checked(action):
            def run(path, *args, **kwargs):
                if path in (old, new):
                    live.append(self.app.backend.proc)
                return action(path, *args, **kwargs)
            return run

        with patch.object(tpy, "CWD_IS_LOCKED", True), \
                patch.object(os, "rename", checked(rename)), \
                patch.object(shutil, "rmtree", checked(rmtree)), \
                patch.object(tpy, "ask_string", lambda *a, **k: "semana02"), \
                patch.object(tpy.dialogs, "showerror", lambda *a, **k: self.fail(a)), \
                patch.object(tpy.dialogs, "askyesno", lambda *a, **k: True):
            for path, action, folder in ((old, tree.rename, new), (new, tree.delete, self.folder)):
                with patch.object(tree, "selected_path", lambda path=path: path):
                    action()
                self.assertFalse(os.path.exists(path))
                self.assertEqual(self.app.folder, folder)
                self.wait(lambda: self.app.state == "idle")
                self.app.console.clear()
                self.type_in_console("import os; print(os.path.basename(os.getcwd()))")
                self.wait(lambda: f"\n{os.path.basename(folder)}\n" in self.console_text())
        self.assertEqual(live, [None, None])

    def test_cancelled_quit_keeps_every_tab(self):
        for name in ("a.py", "b.py", "c.py"):
            tab = self.app.open_file(self.write(name, "1\n"))
            tab.text.insert("end", "2\n")
        answers = iter([False, None])                    # não guardar a.py; cancelar em b.py
        with patch.object(tpy.dialogs, "askyesnocancel", lambda *a, **k: next(answers)):
            self.app.quit()
        self.assertEqual([os.path.basename(p) for p in self.app.tabs], ["a.py", "b.py", "c.py"])
        self.assertTrue(all(tab.content() == "1\n2\n" for tab in self.app.tabs.values()))
        self.assertEqual(Path(self.folder, "a.py").read_text(), "1\n")

    def test_recovery_when_the_process_number_is_reused(self):
        path = self.write("perdido.py", "")
        for pid in (os.getppid(), os.getpid()):          # agora é de outro programa, ou deste
            with patch.object(tpy.os, "getpid", return_value=pid):
                tpy.write_recovery(path, "trabalho\n")
                record = tpy._recovery_file(path)
            self.addCleanup(tpy.remove_record, record)
            self.assertEqual(tpy.pending_recoveries(), [])
            old = time.time() - 10 * tpy.RECOVERY_BEAT_S
            os.utime(record, (old, old))
            self.assertEqual(tpy.pending_recoveries(), [(path, "trabalho\n")])
            os.remove(record)

    def test_open_window_renews_its_recovery(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.insert("end", "x = 1\n")
        tab._write_recovery()
        record = tpy._recovery_file(tab.path)
        os.utime(record, (0, 0))
        self.app._renew_recoveries()
        self.assertLess(time.time() - os.path.getmtime(record), 60)

    def test_saved_window_position(self):
        width, height = self.root.winfo_vrootwidth(), self.root.winfo_vrootheight()
        cases = {
            "800x500+30+40": "800x500+30+40",
            "800x500+-8+-8": "800x500+-8+-8",            # maximizada no Windows
            f"800x500+{width + 900}+40": "800x500",      # o segundo ecrã já não existe
            "800x500+-2000+40": "800x500",
            f"800x500+30+{height + 5}": "800x500",
            "9000x9000+0+0": f"{width}x{height}+0+0",
            "xx": None, "": None, None: None, 5: None, "10x10+0+0": None}
        for saved, wanted in cases.items():
            self.app.config["geometry"] = saved
            self.assertEqual(self.app._saved_geometry(), wanted, saved)

    def test_starts_with_wrong_settings(self):
        for size, wanted in (("doze", 12), (None, 12), (500, 32)):
            self.app.shutdown()
            with open(os.environ["TPY_CONFIG"], "w", encoding="utf-8") as f:
                json.dump({"font_size": size, "geometry": "xx", "folder": self.folder}, f)
            self.root = tpy.tk.Tk()
            self.app = tpy.App(self.root)
            self.assertEqual(self.app.font.cget("size"), wanted)
        self.wait(lambda: self.app.state == "idle")


if __name__ == "__main__":
    unittest.main()
