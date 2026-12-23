"""Situações típicas dos alunos: recursão funda, ciclos longos, ficheiros de
outras origens, saídas enormes, duas janelas do tpy..."""

import importlib.util
import os
import time
import unittest

from support import BackendDriver, GuiTestCase, HelperTestCase, tpy, write

HAS_DISPLAY = os.name == "nt" or bool(os.environ.get("DISPLAY"))
HAS_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


class StepScenarioTests(HelperTestCase):
    """Passo a passo (processo auxiliar) com programas menos simples."""

    def start_step(self, path, breakpoints=None):
        self.driver = BackendDriver(self.folder, run_path=path, step=True,
                                    breakpoints=breakpoints)
        return self.driver.events_until("paused")[-1]

    def all_pauses(self, mode="into", limit=100):
        """Dá passos até ao fim; devolve as paragens e todos os eventos."""
        pauses = []
        everything = []
        for _ in range(limit):
            self.driver.backend.send(cmd="step", mode=mode, breakpoints={})
            events = self.driver.events_until(("paused", "ready"))
            everything += events
            if events[-1]["ev"] == "ready":
                return pauses, everything
            pauses.append(events[-1])
        self.fail("o programa não terminou")

    def test_deep_recursion_keeps_the_main_program(self):
        path = write(self.folder, "rec.py", """\
            def soma(n):
                if n == 0:
                    return 0
                return n + soma(n - 1)

            print(soma(50))
            """)
        pause = self.start_step(path, {path: [3]})
        frames = pause["frames"]
        # 52 chamadas (o programa e soma(50)...soma(0)): o programa e as 29 últimas.
        self.assertEqual(len(frames), tpy._Stepper.MAX_FRAMES)
        self.assertEqual(pause["hidden"], 52 - tpy._Stepper.MAX_FRAMES)
        self.assertEqual(frames[0]["name"], "")
        self.assertEqual(frames[0]["line"], 6)
        self.assertEqual(frames[-1]["rows"], [["n", "int", "0"]])
        self.assertEqual(frames[1]["rows"], [["n", "int", "28"]])
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={path: [3]})
        events = self.driver.events_until("ready")
        self.assertEqual(BackendDriver.text(events), "1275\n")

    def test_long_loop_with_continue_is_fast(self):
        path = write(self.folder, "ciclo.py", """\
            total = 0
            for i in range(300000):
                total += i
            print(total)
            """)
        self.start_step(path)
        start = time.monotonic()
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        events = self.driver.events_until("ready", timeout=30)
        self.assertEqual(BackendDriver.text(events), "44999850000\n")
        self.assertLess(time.monotonic() - start, 10)

    def test_generators_classes_and_returned_values(self):
        path = write(self.folder, "prog.py", """\
            def pares():
                yield 0
                yield 2

            def sem_return(x):
                x = x + 1

            class Ponto:
                def __init__(self, x):
                    self.x = x

            for v in pares():
                print(v)
            p = Ponto(3)
            r = sem_return(1)
            print(p.x)
            """)
        self.start_step(path)
        pauses, events = self.all_pauses()
        self.assertEqual(BackendDriver.text(events), "0\n2\n3\n")
        where = [(p["line"], p["frames"][-1]["name"]) for p in pauses]
        # O gerador continua onde parou.
        self.assertIn((2, "pares"), where)
        self.assertIn((3, "pares"), where)
        self.assertIn((10, "__init__"), where)
        returned = [p["returned"][0] for p in pauses if "returned" in p]
        # Uma função sem return devolve None (útil para ver o erro), mas o
        # corpo de uma classe, o __init__ e os geradores não "devolvem" nada.
        self.assertEqual(returned, ["sem_return"])
        self.assertEqual([p["returned"] for p in pauses if "returned" in p],
                         [["sem_return", "None"]])

    def test_error_inside_a_function(self):
        path = write(self.folder, "erro.py", """\
            def inverso(x):
                y = 1 / x
                return y

            print(inverso(0))
            """)
        self.start_step(path)
        pauses, events = self.all_pauses()
        self.assertEqual([(p["line"], p["frames"][-1]["name"]) for p in pauses],
                         [(5, ""), (2, "inverso")])
        self.assertIn("ZeroDivisionError", BackendDriver.text(events, "err"))
        self.assertIn('erro.py", line 2', BackendDriver.text(events, "err"))
        finished = [e for e in events if e["ev"] == "finished"]
        self.assertEqual(finished[0]["status"], "error")

    def test_infinite_recursion_while_continuing(self):
        path = write(self.folder, "rec.py", "def f(n):\n    return f(n + 1)\n\nf(0)\n")
        self.start_step(path)
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        events = self.driver.events_until("ready", timeout=30)
        self.assertIn("RecursionError", BackendDriver.text(events, "err"))

    def test_own_module_and_breakpoint_in_it(self):
        write(self.folder, "contas.py", "def dobro(x):\n    r = 2 * x\n    return r\n")
        path = write(self.folder, "main.py", "import contas\nprint(contas.dobro(4))\n")
        contas = os.path.join(self.folder, "contas.py")
        pause = self.start_step(path, {contas: [3]})
        self.assertEqual((pause["file"], pause["line"]), (contas, 3))
        self.assertEqual([f["name"] for f in pause["frames"]], ["", "dobro"])
        self.assertIn(["r", "int", "8"], pause["frames"][-1]["rows"])

    @unittest.skipUnless(HAS_DISPLAY, "sem ecrã para as janelas Tk")
    def test_tk_windows_respond_while_paused(self):
        path = write(self.folder, "janela.py", """\
            import tkinter as tk
            janela = tk.Tk()
            janela.after(200, lambda: print("tique", flush=True))
            x = 1
            x = 2
            janela.destroy()
            """)
        self.start_step(path, {path: [4]})
        # Parado na linha 4: o after() da janela corre na mesma.
        events = []
        while not BackendDriver.text(events).endswith("\n"):     # pode chegar em dois bocados
            events += self.driver.events_until("out", timeout=10)
        self.assertEqual(BackendDriver.text(events), "tique\n")
        self.assertFalse([e for e in events if e["ev"] == "paused"])
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        self.driver.events_until("ready")

    @unittest.skipUnless(HAS_DISPLAY and HAS_MATPLOTLIB, "sem ecrã ou sem matplotlib")
    def test_stop_in_plt_show_while_stepping(self):
        path = write(self.folder, "grafico.py", """\
            import matplotlib.pyplot as plt
            plt.plot([1, 2, 3])
            plt.show()
            """)
        self.start_step(path, {path: [3]})
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        time.sleep(1)
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until("ready", timeout=15)
        finished = [e for e in events if e["ev"] == "finished"]
        self.assertEqual(finished[0]["status"], "stopped")


class StudentScenarioTests(GuiTestCase):
    """O editor com o que os alunos fazem de facto."""

    def start_stepping(self, path, breakpoints=()):
        app = self.app
        tab = app.open_file(path)
        for line in breakpoints:
            tab.toggle_breakpoint(line)
        app.step_current()
        self.wait(lambda: len(app.steps) == 1 and not app.step_waiting)
        return tab

    def next_step(self):
        app = self.app
        count = len(app.steps)
        app.step_key("right")
        self.wait(lambda: app.state == "idle" or
                  (len(app.steps) == count + 1 and not app.step_waiting))

    # -- passo a passo ------------------------------------------------------

    def test_editing_while_paused_warns_once(self):
        path = self.write("conta.py", "a = 1\nb = 2\nc = a + b\n")
        tab = self.start_stepping(path)
        self.assertNotIn("código mudou", self.app.status_left.cget("text"))
        tab.text.insert("1.0", "# comentário\n")
        tab.refresh_now()
        self.assertIn("O código mudou", self.app.status_left.cget("text"))
        self.next_step()
        self.assertIn("O código mudou", self.app.status_left.cget("text"))
        self.app.step_key("continue")
        self.wait(lambda: self.app.state == "idle")
        # Na execução seguinte já não há aviso.
        tab.save()
        self.start_stepping(path)
        self.assertNotIn("código mudou", self.app.status_left.cget("text"))
        self.app.step_key("continue")
        self.wait(lambda: self.app.state == "idle")

    def test_editing_another_file_does_not_warn(self):
        other = self.write("outro.py", "z = 0\n")
        other_tab = self.app.open_file(other)
        self.start_stepping(self.write("conta.py", "a = 1\nb = 2\n"))
        other_tab.text.insert("1.0", "# nada\n")
        other_tab.refresh_now()
        self.assertNotIn("código mudou", self.app.status_left.cget("text"))
        self.app.step_key("continue")
        self.wait(lambda: self.app.state == "idle")

    def test_deep_recursion_shows_the_hidden_calls(self):
        path = self.write("rec.py", "def f(n):\n    if n == 0:\n        return 0\n"
                                    "    return n + f(n - 1)\n\nprint(f(40))\n")
        self.start_stepping(path, breakpoints=[3])
        calls = self.app.console.variables.calls
        items = calls.get_children()
        self.assertEqual(items[1], "hidden")
        self.assertIn("mais 12 chamadas", calls.item("hidden", "text"))
        self.assertIn("programa principal", calls.item(items[0], "text"))
        # Um clique na linha das chamadas escondidas não muda nada.
        calls.selection_set("hidden")
        self.root.update()
        self.assertEqual(calls.selection(), (items[-1],))
        calls.selection_set(items[0])
        self.root.update()
        self.assertEqual(self.app.console.variables.shown_frame, 0)
        self.app.step_key("continue")
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("820", self.console_text())

    def test_error_while_stepping_ends_stepping(self):
        path = self.write("erro.py", "def inverso(x):\n    return 1 / x\n\nprint(inverso(0))\n")
        self.start_stepping(path)
        for _ in range(3):
            if self.app.state == "idle":
                break
            self.next_step()
        self.wait(lambda: self.app.state == "idle")
        self.assertIsNone(self.app.step_program)
        self.assertFalse(self.app.step_bar.winfo_manager())
        self.assertIn("ZeroDivisionError", self.console_text())
        self.assertIn("com erro", self.console_text())

    # -- ficheiros -----------------------------------------------------------

    def test_windows_1252_program_is_saved_before_running(self):
        path = os.path.join(self.folder, "acentos.py")
        with open(path, "wb") as f:
            f.write("s = 'ação'\r\nprint(s)\r\n".encode("cp1252"))
        tab = self.app.open_file(path)
        self.assertEqual(tab.content(), "s = 'ação'\nprint(s)\n")
        self.assertIn("não estava em UTF-8", self.app.status_left.cget("text"))
        self.assertTrue(tab.dirty)
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("ação\n", self.console_text())
        with open(path, "rb") as f:
            # Fica em UTF-8 e com os fins de linha do Windows.
            self.assertEqual(f.read(), "s = 'ação'\r\nprint(s)\r\n".encode("utf-8"))
        self.assertFalse(tab.dirty)

    def test_windows_1252_text_file_is_only_converted_when_edited(self):
        path = os.path.join(self.folder, "dados.csv")
        with open(path, "wb") as f:
            f.write("nome;idade\r\nJoão;20\r\n".encode("cp1252"))
        tab = self.app.open_file(path)
        self.assertFalse(tab.dirty)
        self.app.close_tab(tab)
        with open(path, "rb") as f:
            self.assertEqual(f.read(), "nome;idade\r\nJoão;20\r\n".encode("cp1252"))

    def test_big_file_opens_quickly(self):
        path = self.write("grande.py", "".join(f"x{i} = {i}  # linha {i}\n" for i in range(10000)))
        start = time.monotonic()
        tab = self.app.open_file(path)
        self.root.update()
        tab.text.insert("5000.0", "y = (1,\n")
        tab.refresh_now()
        self.root.update()
        self.assertLess(time.monotonic() - start, 5)
        self.assertEqual(tab.content().count("\n"), 10001)

    def test_outside_change_with_unsaved_edits_is_kept(self):
        tab = self.app.open_file(os.path.join(self.folder, "prog.py"))
        tab.text.insert("end-1c", "# do aluno\n")
        tab.refresh_now()
        path = self.write("prog.py", "# escrito por outro programa\n")
        os.utime(path, (time.time() + 5, time.time() + 5))
        tab.reload_if_changed()                    # há alterações: não recarrega
        self.assertIn("# do aluno", tab.content())
        self.app.save_current()
        self.assertIn("tinha mudado fora do tpy", self.app.status_left.cget("text"))
        texts = [tpy.read_version(p) for _, p in tpy.list_versions(path)]
        self.assertIn("# escrito por outro programa\n", texts)
        with open(path, encoding="utf-8") as f:
            self.assertIn("# do aluno", f.read())
        # A gravação seguinte já não avisa.
        tab.text.insert("end-1c", "x = 1\n")
        self.app.save_current()
        self.assertIn("Guardado", self.app.status_left.cget("text"))

    # -- consola -------------------------------------------------------------

    def test_huge_line_does_not_freeze_the_console(self):
        self.write("lista.py", 'print(list(range(200000)))\nprint("fim")\n')
        start = time.monotonic()
        self.run_file("lista.py")
        self.assertLess(time.monotonic() - start, 10)
        text = self.console_text()
        self.assertIn("linha demasiado longa", text)
        self.assertIn("\nfim\n", text)
        longest = max(len(line) for line in text.split("\n"))
        self.assertLess(longest, tpy.MAX_CONSOLE_LINE + 100)

    def test_long_lines_are_cut_across_chunks(self):
        cut = tpy.Console._cut_long_lines
        limit = tpy.MAX_CONSOLE_LINE
        self.assertEqual(cut("abc\n", 0), "abc\n")
        first = cut("x" * (limit - 10) + "\n" + "y" * 20, 5)
        line1, line2 = first.split("\n")
        self.assertEqual(len(line1), limit - 10)        # cabia: fica inteira
        self.assertEqual(line2, "y" * 20)
        piece = cut("z" * 30, limit - 10)                # chega aos bocados
        self.assertTrue(piece.startswith("z" * 10 + " …"))
        self.assertEqual(cut("z" * 30, limit + 50), "")  # o resto da linha cortada
        self.assertEqual(cut("z" * 30 + "\nok", limit + 50), "\nok")

    def test_emoji_and_symbols_in_the_console(self):
        self.write("emoji.py", 'print("olá 😀 ✔ ∑ 𝛼")\n')
        self.run_file("emoji.py")
        self.assertIn("olá 😀 ✔ ∑ 𝛼\n", self.console_text())

    def test_paste_a_definition_in_the_console(self):
        console = self.app.console
        console._move_to_input()
        self.root.clipboard_clear()
        self.root.clipboard_append("def mais_um(a):\n    return a + 1\n\nprint(mais_um(2))\n")
        console.text.event_generate("<<Paste>>")
        self.root.update()
        console._on_return(None)
        self.wait(lambda: "\n3\n>>> " in self.console_text())

    def test_ctrl_d_ends_input(self):
        self.write("ler.py", 'try:\n    x = input("? ")\nexcept EOFError:\n    print("fim dos dados")\n')
        self.app.open_file(os.path.join(self.folder, "ler.py"))
        self.app.run_current()
        self.wait(lambda: self.app.waiting_input)
        self.app.console.text.focus_force()
        self.app.console.text.event_generate("<Control-d>")
        self.wait(lambda: self.app.state == "idle")
        self.assertIn("fim dos dados", self.console_text())

    def test_program_that_ignores_stop_is_terminated(self):
        self.write("teimoso.py", """\
import time
while True:
    try:
        print("a correr", flush=True)
        time.sleep(0.05)
    except KeyboardInterrupt:
        print("não paro", flush=True)
""")
        self.app.open_file(os.path.join(self.folder, "teimoso.py"))
        self.app.run_current()
        self.wait(lambda: "a correr" in self.console_text())
        self.app.interrupt()
        self.wait(lambda: "não paro" in self.console_text())
        self.wait(lambda: self.app.state == "idle", timeout=15)
        self.assertIn("não respondeu e foi terminado", self.console_text())

    # -- duas janelas do tpy -------------------------------------------------

    def test_two_windows_keep_each_others_settings(self):
        app = self.app
        app.save_settings()
        # A outra janela grava o tamanho do texto e uma pasta recente.
        other = tpy.load_config()
        other.update(font_size=20, recent_folders=["/outra/pasta"])
        tpy.save_config(other)
        # Esta janela muda os pontos de paragem e grava.
        tab = app.open_file(os.path.join(self.folder, "prog.py"))
        tab.toggle_breakpoint(2)
        app.save_settings()
        saved = tpy.load_config()
        self.assertEqual(saved["font_size"], 20)
        self.assertEqual(saved["recent_folders"], ["/outra/pasta"])
        self.assertEqual(saved["breakpoints"], {tab.path: [2]})
        # O que as duas mudaram fica com o desta janela (a última a gravar).
        other = tpy.load_config()
        other["breakpoints"] = {}
        tpy.save_config(other)
        tab.toggle_breakpoint(3)
        app.save_settings()
        self.assertEqual(tpy.load_config()["breakpoints"], {tab.path: [2, 3]})


if __name__ == "__main__":
    unittest.main()
