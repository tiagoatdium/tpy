import importlib.util
import os
import tempfile
import time
import unittest
from unittest.mock import patch

from support import BackendDriver, HelperTestCase, tpy, write


class ShellTests(HelperTestCase):
    def test_startup_reports_version_and_cwd(self):
        events = self.start()
        hello = events[0]
        self.assertEqual(hello["ev"], "hello")
        self.assertEqual(os.path.realpath(hello["cwd"]), self.folder)

    def test_expression_shows_repr(self):
        self.start()
        self.assertEqual(self.driver.text(self.driver.exec('"ola"')), "'ola'\n")
        self.assertEqual(self.driver.text(self.driver.exec('print("ola")')), "ola\n")

    def test_assignment_shows_nothing_and_state_persists(self):
        self.start()
        self.assertEqual(self.driver.text(self.driver.exec("x = 20")), "")
        self.assertEqual(self.driver.text(self.driver.exec("x + 1")), "21\n")

    def test_block_and_pasted_statements(self):
        self.start()
        events = self.driver.exec("for i in range(3):\n    print(i)\n")
        self.assertEqual(self.driver.text(events), "0\n1\n2\n")
        events = self.driver.exec("a = 1\nb = 2\nprint(a + b)")
        self.assertEqual(self.driver.text(events), "3\n")

    def test_accents_round_trip(self):
        self.start()
        events = self.driver.exec('print("Navegação — órbita ✓")')
        self.assertEqual(self.driver.text(events), "Navegação — órbita ✓\n")

    def test_syntax_error_hides_editor_frames(self):
        self.start()
        events = self.driver.exec("if x = 3: pass")
        err = self.driver.text(events, "err")
        self.assertIn("SyntaxError", err)
        self.assertNotIn("tpy.pyw", err)
        self.assertNotIn("Traceback", err)

    def test_runtime_error_shows_console_line(self):
        self.start()
        err = self.driver.text(self.driver.exec("1/0"), "err")
        self.assertIn('File "<consola-', err)
        self.assertIn("1/0", err)
        self.assertIn("ZeroDivisionError", err)
        self.assertNotIn("tpy.pyw", err)

    def test_input_and_eof(self):
        self.start()
        self.driver.backend.send(cmd="exec", src='n = input("Nome? ")')
        events = self.driver.events_until("need_input")
        self.assertEqual(self.driver.text(events), "Nome? ")
        self.driver.backend.send(cmd="input", text="Ana")
        self.driver.events_until("ready")
        self.assertEqual(self.driver.text(self.driver.exec("n")), "'Ana'\n")
        self.driver.backend.send(cmd="exec", src="input()")
        self.driver.events_until("need_input")
        self.driver.backend.send(cmd="eof")
        self.assertIn("EOFError", self.driver.text(self.driver.events_until(), "err"))

    def test_interrupt_busy_loop_keeps_variables(self):
        self.start()
        self.driver.exec("guardado = 7")
        self.driver.backend.send(cmd="exec", src="print(1)\nwhile True:\n    pass\n")
        self.driver.events_until("out")                    # já está a correr
        self.driver.backend.send(cmd="interrupt")
        err = self.driver.text(self.driver.events_until(timeout=3), "err")
        self.assertIn("KeyboardInterrupt", err)
        self.assertEqual(self.driver.text(self.driver.exec("guardado")), "7\n")

    def test_interrupt_sleep(self):
        self.start()
        self.driver.backend.send(cmd="exec", src="import time; print(1); time.sleep(60)")
        self.driver.events_until("out")                    # já está a correr
        start = time.monotonic()
        self.driver.backend.send(cmd="interrupt")
        err = self.driver.text(self.driver.events_until(timeout=3), "err")
        self.assertIn("KeyboardInterrupt", err)
        self.assertLess(time.monotonic() - start, 2)

    def test_interrupt_while_waiting_for_input(self):
        self.start()
        self.driver.backend.send(cmd="exec", src="input()")
        self.driver.events_until("need_input")
        self.driver.backend.send(cmd="interrupt")
        err = self.driver.text(self.driver.events_until(timeout=3), "err")
        self.assertIn("KeyboardInterrupt", err)

    def test_interrupt_output_flood(self):
        self.start()
        self.driver.backend.send(cmd="exec", src="i = 0\nwhile True:\n    i += 1\n    print(i)\n")
        self.driver.events_until("out")                    # já está a correr
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until(timeout=10)
        self.assertIn("KeyboardInterrupt", self.driver.text(events, "err"))
        self.assertEqual(self.driver.text(self.driver.exec("print('ok')")), "ok\n")

    def test_exit_ends_process(self):
        self.start()
        self.driver.backend.send(cmd="exec", src="exit()")
        events = self.driver.events_until("died")
        self.assertEqual(events[-1]["code"], 0)

    def test_os_system_does_not_break_protocol(self):
        self.start()
        events = self.driver.exec("import os; r = os.system('echo direto')")
        self.assertIn("direto", self.driver.text(events, "raw"))
        self.assertEqual(self.driver.text(self.driver.exec("r")), "0\n")

    def test_stop_hides_library_frames(self):
        # Parar dentro de código da biblioteca (aqui, sched.run): o traceback
        # termina na linha do estudante, como ao parar o mainloop do tkinter.
        self.start()
        self.driver.backend.send(cmd="exec", src=(
            "import sched\ns = sched.scheduler()\ns.enter(60, 1, print)\nprint(1)\ns.run()\n"))
        self.driver.events_until("out")                    # já está a correr
        self.driver.backend.send(cmd="interrupt")
        err = self.driver.text(self.driver.events_until(timeout=5), "err")
        self.assertIn("KeyboardInterrupt", err)
        self.assertIn("s.run()", err)
        self.assertNotIn("sched.py", err)

    def test_completions_use_real_objects(self):
        self.start()
        self.driver.exec('texto = "abc"\ndef dobro(x):\n    return 2 * x\n')
        self.driver.backend.send(cmd="complete", base="texto", id=7)
        reply = self.driver.events_until("completions")[-1]
        self.assertEqual(reply["id"], 7)
        self.assertIn("upper", reply["items"])
        self.driver.backend.send(cmd="complete", base="", id=8)
        items = self.driver.events_until("completions")[-1]["items"]
        self.assertIn("dobro", items)
        self.assertIn("print", items)
        self.assertIn("while", items)
        # Nunca chama funções nem avalia expressões.
        self.driver.backend.send(cmd="complete", base="dobro(2)", id=9)
        self.assertEqual(self.driver.events_until("completions")[-1]["items"], [])

    def test_exception_info_and_finished_events(self):
        path = write(self.folder, "erro.py", "total = 3\nprint(totl)\n")
        events = self.start(run_path=path)
        info = next(m for m in events if m["ev"] == "exception")
        self.assertEqual((info["type"], info["name"], info["suggestion"]),
                         ("NameError", "totl", "total"))
        finished = next(m for m in events if m["ev"] == "finished")
        self.assertEqual(finished["status"], "error")
        self.assertGreaterEqual(finished["seconds"], 0)
        # Um erro verdadeiro: se o Python mudar a mensagem, a dica deixa de aparecer.
        self.driver.close()
        path = write(self.folder, "local.py",
                     "visitas = 0\ndef registar():\n  visitas = visitas + 1\nregistar()\n")
        events = self.start(run_path=path)
        info = next(m for m in events if m["ev"] == "exception")
        self.assertIn(tpy.quote("visitas"), tpy.explain_exception(info) or "")
        events = self.driver.exec('"abc".uper()')
        info = next(m for m in events if m["ev"] == "exception")
        self.assertEqual((info["type"], info["object_type"], info["suggestion"]),
                         ("AttributeError", "str", "upper"))
        self.assertFalse([m for m in events if m["ev"] == "finished"])  # só para programas

    def test_closing_during_a_read_is_silent(self):
        class Closed:
            def __iter__(self):
                raise ValueError("info->buf must not be NULL")

            def read1(self, size):
                raise ValueError("info->buf must not be NULL")

        class Process:
            stdout = stderr = Closed()

        backend = tpy.Backend()
        closed = backend.gen - 1
        for read in (backend._read_stdout, backend._read_stderr):
            read(Process(), closed)
            self.assertRaises(ValueError, read, Process(), backend.gen)
        self.assertTrue(backend.events.empty())

    def test_finished_status_for_ok_and_stopped(self):
        ok = write(self.folder, "ok.py", "x = 1\n")
        events = self.start(run_path=ok)
        self.assertEqual(next(m for m in events if m["ev"] == "finished")["status"], "ok")
        self.driver.close()
        loop = write(self.folder, "ciclo.py", "print(1)\nwhile True:\n    pass\n")
        self.driver = BackendDriver(self.folder, run_path=loop)
        self.driver.events_until("out")                    # já está a correr
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until(timeout=5)
        self.assertEqual(next(m for m in events if m["ev"] == "finished")["status"], "stopped")
        self.assertFalse([m for m in events if m["ev"] == "exception"])  # sem dica

    def test_variables_event(self):
        path = write(self.folder, "vars.py", """\
            import math
            notas = [12, 15, 18]
            _escondida = 1
            def media(valores, casas=1):
                return round(sum(valores) / len(valores), casas)
            """)
        events = self.start(run_path=path)
        rows = {r[0]: r[1:] for r in next(m for m in events if m["ev"] == "variables")["rows"]}
        self.assertEqual(rows["notas"], ["list", "[12, 15, 18]"])
        self.assertEqual(rows["media"], ["function", "media(valores, casas=1)"])
        self.assertNotIn("math", rows)
        self.assertNotIn("_escondida", rows)
        events = self.driver.exec("x = 'abc' * 100")
        rows = {r[0]: r[1:] for r in next(m for m in events if m["ev"] == "variables")["rows"]}
        self.assertLess(len(rows["x"][1]), 80)                  # valor resumido

    def test_shell_can_import_module_from_folder(self):
        write(self.folder, "util.py", "VALOR = 99\n")
        self.start()
        events = self.driver.exec("import util; util.VALOR")
        self.assertEqual(self.driver.text(events), "99\n")


class RunFileTests(HelperTestCase):
    def test_script_runs_like_python_main(self):
        os.mkdir(os.path.join(self.folder, "semana04"))
        sub = os.path.join(self.folder, "semana04")
        write(sub, "dados.csv", "missão;órbita\n")
        write(sub, "apoio.py", "def soma(a, b):\n    return a + b\n")
        path = write(sub, "main.py", """\
            import os, sys
            import apoio
            print(__name__)
            print(os.path.basename(os.getcwd()))
            print(os.path.basename(sys.argv[0]))
            with open("dados.csv") as f:
                print(f.read().strip())
            print(apoio.soma(2, 3))
            """)
        events = self.start(run_path=path)
        self.assertEqual(self.driver.text(events).splitlines(),
                         ["__main__", "semana04", "main.py", "missão;órbita", "5"])

    def test_namespace_after_run(self):
        path = write(self.folder, "prog.py", """\
            contador = 0
            def incrementa():
                global contador
                contador += 1
                return contador
            """)
        self.start(run_path=path)
        self.assertEqual(self.driver.text(self.driver.exec("incrementa()")), "1\n")
        self.driver.exec("contador = 10")
        self.assertEqual(self.driver.text(self.driver.exec("incrementa()")), "11\n")

    def test_error_in_file_points_to_file_and_line(self):
        path = write(self.folder, "erro.py", "x = 1\ny = x / 0\n")
        events = self.start(run_path=path)
        err = BackendDriver.text(events, "err")
        self.assertIn(f'File "{path}", line 2', err)
        self.assertNotIn("tpy.pyw", err)

    def test_syntax_error_in_file(self):
        path = write(self.folder, "sintaxe.py", "print('a'\n")
        err = BackendDriver.text(self.start(run_path=path), "err")
        self.assertIn(f'File "{path}", line 1', err)
        self.assertIn("SyntaxError", err)
        self.assertNotIn("Traceback", err)

    def test_sys_exit_codes(self):
        quiet = write(self.folder, "quiet.py", "import sys\nprint('a')\nsys.exit()\n")
        events = self.start(run_path=quiet)
        self.assertEqual(BackendDriver.text(events, "err"), "")
        self.driver.close()
        coded = write(self.folder, "coded.py", "import sys\nsys.exit(3)\n")
        events = self.start(run_path=coded)
        self.assertEqual(BackendDriver.text(events, "err"), "")
        self.driver.close()
        message = write(self.folder, "message.py", "import sys\nsys.exit('Sem dados.')\n")
        events = self.start(run_path=message)
        self.assertEqual(BackendDriver.text(events, "err"), "Sem dados.\n")

    def test_input_in_program(self):
        path = write(self.folder, "pergunta.py", """\
            a = int(input("a? "))
            b = int(input("b? "))
            print(a * b)
            """)
        self.driver = BackendDriver(self.folder, run_path=path)
        self.driver.events_until("need_input")
        self.driver.backend.send(cmd="input", text="6")
        self.driver.events_until("need_input")
        self.driver.backend.send(cmd="input", text="7")
        events = self.driver.events_until()
        self.assertEqual(BackendDriver.text(events), "42\n")


class StepTests(HelperTestCase):
    """Executar passo a passo (_Stepper)."""

    def start_step(self, path):
        self.driver = BackendDriver(self.folder, run_path=path, step=True)
        return self.driver.events_until("paused")[-1]

    @staticmethod
    def where(pause):
        return pause["line"], [frame["name"] for frame in pause["frames"]]

    def test_into_over_out_and_returned_value(self):
        path = write(self.folder, "prog.py", """\
            def dobro(x):
                y = x * 2
                return y

            total = 0
            for i in range(2):
                total = total + dobro(i)
            print(total)
            """)
        pause = self.start_step(path)
        self.assertEqual(self.where(pause), (1, [""]))
        self.assertEqual(pause["file"], path)
        self.assertEqual(self.where(self.driver.step("over")), (5, [""]))
        self.assertEqual(self.where(self.driver.step("over")), (6, [""]))
        pause = self.driver.step("over")
        self.assertEqual(self.where(pause), (7, [""]))
        self.assertIn(["total", "int", "0"], pause["frames"][0]["rows"])
        pause = self.driver.step("into")
        self.assertEqual(self.where(pause), (2, ["", "dobro"]))
        self.assertEqual(pause["frames"][1]["rows"], [["x", "int", "0"]])
        self.assertEqual(pause["frames"][0]["line"], 7)
        pause = self.driver.step("out")
        self.assertEqual(self.where(pause), (6, [""]))
        self.assertEqual(pause["returned"], ["dobro", "0"])
        self.assertEqual(self.where(self.driver.step("over")), (7, [""]))
        # A chamada corre sem parar e o valor devolvido vem na paragem seguinte.
        pause = self.driver.step("over")
        self.assertEqual(self.where(pause), (6, [""]))
        self.assertEqual(pause["returned"], ["dobro", "2"])
        self.assertIn(["total", "int", "2"], pause["frames"][0]["rows"])
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        events = self.driver.events_until("ready")
        self.assertEqual(BackendDriver.text(events), "2\n")
        self.assertFalse([e for e in events if e["ev"] == "paused"])

    def test_continue_stops_at_breakpoints_in_other_files(self):
        write(self.folder, "apoio.py", """\
            import textwrap

            def limpa(texto):
                texto = textwrap.dedent(texto)
                return texto.strip()
            """)
        path = write(self.folder, "main.py", """\
            import apoio
            r = apoio.limpa("  a  ")
            print(r)
            print("fim")
            """)
        apoio = os.path.join(self.folder, "apoio.py")
        self.start_step(path)
        pause = self.driver.step("continue", {apoio: [5], path: [4]})
        self.assertEqual(pause["file"], apoio)
        self.assertEqual(self.where(pause), (5, ["", "limpa"]))
        self.assertEqual(pause["frames"][0]["file"], path)
        self.assertIn(["texto", "str", "'a  '"], pause["frames"][1]["rows"])
        self.driver.backend.send(cmd="step", mode="continue",
                                 breakpoints={apoio: [5], path: [4]})
        events = self.driver.events_until("paused")
        self.assertEqual(self.where(events[-1]), (4, [""]))
        self.assertEqual(BackendDriver.text(events), "a\n")
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        events = self.driver.events_until("ready")
        self.assertEqual(BackendDriver.text(events), "fim\n")
        finished = [e for e in events if e["ev"] == "finished"]
        self.assertEqual(finished[0]["status"], "ok")
        # Nunca parou dentro da biblioteca padrão (textwrap).
        self.assertFalse([e for e in events if e["ev"] == "paused"])

    def test_returned_value_after_caught_exception(self):
        path = write(self.folder, "prog.py", """\
            def converte(texto):
                try:
                    return int(texto)
                except ValueError:
                    pass
                return 0

            def falha():
                raise ValueError("x")

            a = converte("x")
            try:
                falha()
            except ValueError:
                pass
            b = 1
            """)
        self.start_step(path)
        breakpoints = {path: [12, 16]}
        pause = self.driver.step("continue", breakpoints)
        self.assertEqual(pause["line"], 12)
        self.assertEqual(pause["returned"], ["converte", "0"])
        # Uma função que termina com uma exceção não "devolve" nada.
        pause = self.driver.step("continue", breakpoints)
        self.assertEqual(pause["line"], 16)
        self.assertNotIn("returned", pause)

    def test_starts_at_the_first_breakpoint(self):
        path = write(self.folder, "prog.py", "a = 1\nprint(a)\nb = 2\nc = 3\n")
        self.driver = BackendDriver(self.folder, run_path=path, step=True,
                                    breakpoints={path: [3]})
        events = self.driver.events_until("paused")
        self.assertEqual(events[-1]["line"], 3)
        self.assertEqual(BackendDriver.text(events), "1\n")
        self.assertEqual(self.where(self.driver.step("into")), (4, [""]))

    def test_stop_while_paused(self):
        path = write(self.folder, "prog.py", "x = 1\nx = 2\n")
        self.start_step(path)
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until("ready")
        finished = [e for e in events if e["ev"] == "finished"]
        self.assertEqual(finished[0]["status"], "stopped")
        variables = [e for e in events if e["ev"] == "variables"]
        self.assertEqual(variables[-1]["rows"], [])

    def test_input_while_stepping(self):
        path = write(self.folder, "prog.py", """\
            nome = input("Nome? ")
            print("Olá", nome)
            """)
        self.start_step(path)
        self.driver.step("into", until="need_input")
        self.driver.backend.send(cmd="input", text="Ana")
        events = self.driver.events_until("paused")
        self.assertEqual(events[-1]["line"], 2)
        self.assertIn(["nome", "str", "'Ana'"], events[-1]["frames"][0]["rows"])
        self.driver.backend.send(cmd="step", mode="into", breakpoints={})
        events = self.driver.events_until("ready")
        self.assertEqual(BackendDriver.text(events), "Olá Ana\n")


HAS_DISPLAY = os.name == "nt" or bool(os.environ.get("DISPLAY"))
HAS_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


@unittest.skipUnless(HAS_DISPLAY, "sem ecrã para as janelas Tk")
class EarlyStopTests(HelperTestCase):
    def test_stop_before_the_program_starts(self):
        """Um «Parar» durante o arranque perdia-se, e o programa era terminado à força."""
        path = write(self.folder, "ciclo.py", "while True:\n    pass\n")
        self.driver = BackendDriver(self.folder, run_path=path)
        self.driver.backend.send(cmd="interrupt")          # logo, sem esperar pelo arranque
        events = self.driver.events_until("ready")
        self.assertEqual([m["status"] for m in events if m["ev"] == "finished"], ["stopped"])
        self.assertIn("KeyboardInterrupt", "".join(m["s"] for m in events if m["ev"] == "err"))
        # O pedido não fica à espera do próximo.
        self.driver.backend.send(cmd="interrupt")
        self.driver.backend.send(cmd="exec", src="1 + 1")
        events = self.driver.events_until("ready")
        self.assertIn("2", "".join(m["s"] for m in events if m["ev"] == "out"))
        self.driver.backend.send(cmd="exec", src="while True: pass")
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until("ready")
        self.assertIn("KeyboardInterrupt", "".join(m["s"] for m in events if m["ev"] == "err"))


class WindowTests(HelperTestCase):
    def test_stop_while_in_tk_mainloop(self):
        # O mainloop à espera de eventos não deixava tratar o Parar.
        path = write(self.folder, "janela.py", """\
            import tkinter
            print("antes")
            tkinter.Tk().mainloop()
            """)
        self.driver = BackendDriver(self.folder, run_path=path)
        self.driver.events_until("out")
        time.sleep(0.5)
        start = time.monotonic()
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until(timeout=5)
        self.assertLess(time.monotonic() - start, 3)
        finished = [e for e in events if e["ev"] == "finished"][0]
        self.assertEqual(finished["status"], "stopped")
        err = BackendDriver.text(events, "err")
        self.assertIn("tkinter.Tk().mainloop()", err)

    def test_windows_keep_working_after_the_program(self):
        # Com o >>> à espera, os eventos das janelas continuam a ser tratados.
        path = write(self.folder, "tick.py", """\
            import tkinter
            janela = tkinter.Tk()
            janela.after(300, lambda: print("tick"))
            """)
        self.start(run_path=path)
        events = self.driver.events_until("out", timeout=5)
        self.assertEqual(BackendDriver.text(events), "tick\n")
        self.driver.backend.send(cmd="exec", src="janela.after(200, lambda: print('tack'))")
        self.driver.events_until()
        self.assertEqual(BackendDriver.text(self.driver.events_until("out", timeout=5)), "tack\n")

    def test_windows_keep_working_while_waiting_for_input(self):
        path = write(self.folder, "espera.py", """\
            import tkinter
            janela = tkinter.Tk()
            janela.after(300, lambda: print("tick"))
            nome = input()
            """)
        self.driver = BackendDriver(self.folder, run_path=path)
        self.driver.events_until("need_input")
        text = ""
        while not text.endswith("\n"):        # pode chegar em dois bocados
            text += BackendDriver.text(self.driver.events_until("out", timeout=5))
        self.assertEqual(text, "tick\n")
        self.driver.backend.send(cmd="input", text="Ana")
        self.driver.events_until()

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib não instalado")
    def test_matplotlib_show_stop_and_hint(self):
        path = write(self.folder, "grafico.py", """\
            import matplotlib.pyplot as plt
            plt.plot([1, 2, 3])
            plt.show()
            """)
        self.driver = BackendDriver(self.folder, run_path=path)
        time.sleep(2)
        self.driver.backend.send(cmd="interrupt")
        events = self.driver.events_until(timeout=5)
        self.assertEqual([e for e in events if e["ev"] == "finished"][0]["status"], "stopped")
        self.driver.close()
        # Sem plt.show(): o editor recebe uma dica.
        path = write(self.folder, "sem_show.py", """\
            import matplotlib.pyplot as plt
            plt.plot([1, 2, 3])
            plt.figure()
            """)
        events = self.start(run_path=path)
        hints = [e for e in events if e["ev"] == "hint"]
        self.assertEqual(hints, [{"ev": "hint", "key": "figures", "n": 2}])

    @unittest.skipUnless(HAS_MATPLOTLIB, "matplotlib não instalado")
    def test_matplotlib_in_console_does_not_block(self):
        self.start()
        self.driver.exec("import matplotlib.pyplot as plt")
        self.driver.exec("linhas = plt.plot([1, 4, 9])")
        state = "plt.gcf().canvas.manager.window.wm_state()"
        self.assertEqual(self.driver.text(self.driver.exec(state)), "'normal'\n")
        # plt.show() na consola volta logo ao >>>.
        start = time.monotonic()
        self.driver.exec("plt.show()")
        self.assertLess(time.monotonic() - start, 3)


class PureFunctionTests(unittest.TestCase):
    def test_needs_more(self):
        self.assertTrue(tpy.needs_more("for i in range(3):"))
        self.assertTrue(tpy.needs_more("for i in range(3):\n    print(i)"))
        self.assertFalse(tpy.needs_more("for i in range(3):\n    print(i)\n"))
        self.assertTrue(tpy.needs_more("x = (1,"))
        self.assertFalse(tpy.needs_more("x = 1"))
        self.assertFalse(tpy.needs_more("if x = 1:"))

    def test_decode_message_recovers_glued_line(self):
        self.assertEqual(tpy.decode_message('{"ev": "ready"}\n'), {"ev": "ready"})
        glued = '{"ev": "out", "s": "abc{"ev": "ready"}'
        self.assertEqual(tpy.decode_message(glued), {"ev": "ready"})
        self.assertEqual(tpy.decode_message("lixo")["ev"], "out")

    def test_highlight_spans(self):
        src = 'def f(x):  # nota\n    return len("if")\n'
        spans = {(tag, src[a:b]) for tag, a, b in tpy.highlight_spans(src)}
        self.assertIn(("hl_keyword", "def"), spans)
        self.assertIn(("hl_definition", "f"), spans)
        self.assertIn(("hl_comment", "# nota"), spans)
        self.assertIn(("hl_keyword", "return"), spans)
        self.assertIn(("hl_builtin", "len"), spans)
        self.assertIn(("hl_string", '"if"'), spans)
        self.assertNotIn(("hl_keyword", "if"), spans)

    def test_default_folder_prefers_documents(self):
        with tempfile.TemporaryDirectory() as home:
            with patch.dict(os.environ, HOME=home, USERPROFILE=home), \
                    patch.object(tpy, "windows_documents_folder", return_value=None):
                self.assertEqual(tpy.default_folder(), home)
                os.mkdir(os.path.join(home, "Documents"))
                self.assertEqual(tpy.default_folder(), os.path.join(home, "Documents"))

    def test_summarize_pytest(self):
        self.assertEqual(tpy.summarize_pytest("=== 6 passed in 0.02s ===", 0),
                         ("ok", "Testes: 6 passaram"))
        self.assertEqual(tpy.summarize_pytest("=== 1 passed in 0.02s ===", 0),
                         ("ok", "Testes: 1 passou"))
        self.assertEqual(
            tpy.summarize_pytest("== 2 failed, 18 passed, 1 skipped in 0.1s ==", 1),
            ("fail", "Testes: 2 falharam, 18 passaram, 1 ignorado"))
        self.assertEqual(tpy.summarize_pytest("== 1 error in 0.1s ==", 2)[0], "fail")
        self.assertEqual(tpy.summarize_pytest("no tests ran", 5)[0], "info")
        self.assertEqual(tpy.summarize_pytest("", 0, killed=True),
                         ("fail", "Testes interrompidos"))

    def test_pytest_and_pip_commands(self):
        self.assertTrue(tpy.is_test_file("/x/test_publicos.py"))
        self.assertTrue(tpy.is_test_file(r"C:\Users\ana\Curso\semana04\test_publicos.py"))
        self.assertFalse(tpy.is_test_file(r"C:\Users\test_ana\Curso\main.py"))
        self.assertTrue(tpy.is_test_file("missao_test.py"))
        self.assertFalse(tpy.is_test_file("engenharia.py"))
        args = tpy.pytest_command("/pasta/test_publicos.py")
        self.assertEqual(args[1:3], ["-m", "pytest"])
        self.assertEqual(args[-1], "test_publicos.py")
        self.assertNotIn("test_publicos.py", tpy.pytest_command(None))
        self.assertEqual(tpy.pip_command("numpy")[1:4], ["-m", "pip", "install"])
        for good in ("numpy", "matplotlib", "pytest==8.3", "requests[socks]"):
            self.assertTrue(tpy.PACKAGE_RE.match(good), good)
        for bad in ("", "numpy; rm -rf /", "-e .", "../x"):
            self.assertFalse(tpy.PACKAGE_RE.match(bad), bad)

    def make_fake_venv(self, venv_dir, works=True):
        """Ambiente com pyvenv.cfg e um python (ligação ao Python dos testes)."""
        import sys
        python = tpy.venv_python(venv_dir)
        os.makedirs(os.path.dirname(python))
        version = "%d.%d.%d" % sys.version_info[:3]
        with open(os.path.join(venv_dir, "pyvenv.cfg"), "w", encoding="utf-8") as f:
            f.write(f"home = {os.path.dirname(os.path.realpath(sys.executable))}\n"
                    f"version = {version}\n")
        if works and os.name == "nt":
            import venv
            venv.EnvBuilder(with_pip=False).create(venv_dir)
        elif works:
            os.symlink(os.path.realpath(sys.executable), python)
        else:
            with open(python, "w") as f:
                f.write("não é um programa")
        return python

    def test_find_project_venv_walks_up_but_not_into_home(self):
        with tempfile.TemporaryDirectory() as root:
            root = os.path.realpath(root)
            pa = os.path.join(root, "Documents", "Curso")
            week = os.path.join(pa, "semana01", "pl")
            os.makedirs(week)
            with patch.dict(os.environ, HOME=root, USERPROFILE=root):
                self.assertIsNone(tpy.find_project_venv(week))
                self.make_fake_venv(os.path.join(root, ".venv"))      # na pasta pessoal
                self.assertIsNone(tpy.find_project_venv(week))
                self.make_fake_venv(os.path.join(pa, ".venv"))
                self.assertEqual(tpy.find_project_venv(week), os.path.join(pa, ".venv"))
                self.assertTrue(tpy.venv_version(os.path.join(pa, ".venv")))

    def test_select_environment(self):
        with tempfile.TemporaryDirectory() as root:
            root = os.path.realpath(root)
            folder = os.path.join(root, "Curso")
            os.makedirs(folder)
            old = os.environ.get("TPY_VENV")
            os.environ["TPY_VENV"] = os.path.join(root, "tpy-venv")
            try:
                env = tpy.select_environment(folder)
                self.assertEqual((env.kind, env.problem), ("base", None))
                managed = self.make_fake_venv(os.path.join(root, "tpy-venv"))
                env = tpy.select_environment(folder)
                self.assertEqual((env.kind, env.python), ("managed", managed))
                self.make_fake_venv(os.path.join(folder, ".venv"), works=False)
                env = tpy.select_environment(folder)
                self.assertEqual(env.kind, "managed")            # .venv estragado
                self.assertIn("não funciona", env.problem)
            finally:
                os.environ["TPY_VENV"] = old

    def test_translations_keep_placeholders(self):
        import string
        fields = lambda text: sorted(f for _, f, _, _ in string.Formatter().parse(text) if f)
        for english, translations in tpy.TRANSLATIONS.items():
            self.assertEqual(set(translations), set(tpy.LANGUAGES) - {"en"}, english)
            for code, text in translations.items():
                try:
                    expected = fields(english)
                except ValueError:
                    # Não é um formato (por exemplo, "procure o ), ] ou }").
                    self.assertEqual(text.count("}"), english.count("}"), (code, english))
                    continue
                self.assertEqual(fields(text), expected, (code, english))
        for english, translations in tpy.PLURALS.items():
            others = set(fields(english)) - {"n"}
            for code, forms in translations.items():
                for form in forms:
                    if others:
                        self.assertEqual(set(fields(form)) - {"n"}, others, (code, english))
                    else:
                        self.assertEqual(fields(form), ["n"], (code, english))

    def test_help_has_same_structure_in_every_language(self):
        reference = [kind for kind, _ in tpy.HELP["en"]]
        for code in tpy.LANGUAGES:
            self.assertEqual([kind for kind, _ in tpy.HELP[code]], reference, code)
            # Os nomes das teclas podem mudar com a língua (Space, Espaço, ...).
            self.assertEqual(len(dict(tpy.HELP[code])["keys"]), len(dict(tpy.HELP["en"])["keys"]))

    def test_language_functions(self):
        try:
            tpy.set_language("en")
            self.assertEqual(tpy._("Delete"), "Delete")
            self.assertEqual(tpy._n("{n} match", "{n} matches", 2), "2 matches")
            tpy.set_language("fr")
            self.assertEqual(tpy._("Delete"), "Supprimer")
            self.assertEqual(tpy._n("{n} match", "{n} matches", 1), "1 occurrence")
            tpy.set_language("de")
            self.assertEqual(tpy.shortcut("Ctrl+S"), "Strg+S")
            self.assertIn("Strg+C", tpy._("Stop the program (Ctrl+C in the console)"))
            tpy.set_language("xx")
            self.assertEqual(tpy.current_language(), "en")
            for value, code in (("pt_PT.UTF-8", "pt"), ("de_DE.UTF-8", "de"),
                                ("C", "en"), ("es_ES", "es")):
                saved = {k: os.environ.pop(k, None) for k in ("LANGUAGE", "LC_ALL", "LC_MESSAGES")}
                old = os.environ.get("LANG")
                os.environ["LANG"] = value
                try:
                    if os.name != "nt":
                        self.assertEqual(tpy.detect_language(), code, value)
                finally:
                    os.environ["LANG"] = old or ""
                    for k, v in saved.items():
                        if v is not None:
                            os.environ[k] = v
        finally:
            tpy.set_language("pt")

    def test_completion_helpers(self):
        self.assertEqual(tpy.completion_token("x = math.sq"), ("math", "sq"))
        self.assertEqual(tpy.completion_token("    pri"), ("", "pri"))
        self.assertEqual(tpy.completion_token("texto."), ("texto", ""))
        source = ("import math, os\nimport numpy as np\nfrom collections import Counter\n"
                  "import this\ndef velocidade_media(d, t):\n    return d / t\n")
        modules = tpy.imported_modules(source)
        self.assertEqual(modules["np"], "numpy")
        self.assertEqual(modules["Counter"], "collections.Counter")
        sug = lambda base, prefix: tpy.filter_completions(tpy.editor_completions(source, base), prefix)
        self.assertEqual(sug("math", "sq"), ["sqrt"])
        self.assertIn("join", sug("os.path", "jo"))
        self.assertIn("most_common", sug("Counter", "most"))
        self.assertEqual(sug("", "vel"), ["velocidade_media"])
        self.assertIn("print", sug("", "pri"))
        self.assertEqual(tpy.editor_completions(source, "this"), [])   # nunca importado
        self.assertEqual(tpy.editor_completions(source, "np"), [])     # não é da biblioteca padrão
        self.assertEqual(tpy.editor_completions(source, "texto"), [])  # variável: desconhecida
        self.assertEqual(tpy.filter_completions(["_a", "ab", "__init__"], ""), ["ab"])
        self.assertEqual(tpy.filter_completions(["_a", "ab", "__init__"], "_"), ["__init__", "_a"])

    def test_explain_exception(self):
        tpy.set_language("pt")
        tip = tpy.explain_exception({"type": "NameError", "name": "totl", "suggestion": "total"})
        self.assertEqual(tip, "O nome «totl» não existe. Querias escrever «total»?")
        tip = tpy.explain_exception({"type": "TypeError",
                                     "message": 'can only concatenate str (not "int") to str'})
        self.assertIn("input()", tip)
        self.assertIn("NoneType", "'NoneType' object is not subscriptable")
        self.assertIn("None", tpy.explain_exception(
            {"type": "TypeError", "message": "'NoneType' object is not subscriptable"}))
        self.assertIn("int()", tpy.explain_exception(
            {"type": "ValueError", "message": "invalid literal for int() with base 10: 'a'"}))
        self.assertIn("«dados.csv»", tpy.explain_exception(
            {"type": "FileNotFoundError", "message": "", "filename": "dados.csv"}))
        self.assertIn("(:)", tpy.explain_exception({"type": "SyntaxError", "message": "expected ':'"}))
        self.assertIn("==", tpy.explain_exception(
            {"type": "SyntaxError", "message": "invalid syntax. Maybe you meant '==' or ':=' instead of '='?"}))
        self.assertIsNone(tpy.explain_exception({"type": "OSError", "message": "x"}))
        try:
            tpy.set_language("en")
            self.assertEqual(tpy.explain_exception({"type": "ZeroDivisionError"}),
                             "Division by zero. Check the value of the divisor before dividing.")
            self.assertIn('"totl"', tpy.explain_exception({"type": "NameError", "name": "totl"}))
        finally:
            tpy.set_language("pt")

    def test_syntax_and_brackets(self):
        self.assertIsNone(tpy.check_syntax("x = 1\n"))
        line, start, end, exc = tpy.check_syntax("total = (1 +\nprint(total)\n")
        self.assertEqual((line, start), (1, 8))
        self.assertIn("never closed", exc.msg)
        self.assertEqual(tpy.check_syntax("for i in range(3)\n    pass\n")[:2], (1, 17))
        masked = tpy.mask_strings_and_comments('f("(", x)  # )\n')
        self.assertEqual(len(masked), len('f("(", x)  # )\n'))
        self.assertEqual(tpy.matching_bracket(masked, 2), (1, 8))   # depois do (
        self.assertEqual(tpy.matching_bracket(masked, 9), (8, 1))   # depois do )
        self.assertEqual(tpy.matching_bracket("(()", 1), (0, None))  # sem par
        self.assertIsNone(tpy.matching_bracket("abc", 1))

    def test_expand_leading_tabs(self):
        source = "def f():\n\treturn 1\n  \t x = '\t'\n"
        self.assertEqual(tpy.expand_leading_tabs(source),
                         "def f():\n  return 1\n     x = '\t'\n")
        self.assertEqual(tpy.expand_leading_tabs("sem tabs\n"), "sem tabs\n")

    def test_version_history(self):
        with tempfile.TemporaryDirectory() as root:
            old_dir, old_limit = os.environ.get("TPY_HISTORY"), tpy.HISTORY_LIMIT
            os.environ["TPY_HISTORY"] = os.path.join(root, "history")
            tpy.HISTORY_LIMIT = 3
            try:
                path = os.path.join(root, "prog.py")
                self.assertEqual(tpy.list_versions(path), [])
                self.assertIsNotNone(tpy.save_version(path, "v1"))
                self.assertIsNone(tpy.save_version(path, "v1"))      # igual: não repete
                for text in ("v2", "v3", "v4"):
                    tpy.save_version(path, text)
                    time.sleep(0.002)
                versions = tpy.list_versions(path)
                self.assertEqual([tpy.read_version(p) for _, p in versions], ["v4", "v3", "v2"])
                other = os.path.join(root, "outro.py")
                tpy.save_version(other, "x")
                self.assertEqual(len(tpy.list_versions(other)), 1)    # pasta própria
            finally:
                os.environ["TPY_HISTORY"] = old_dir
                tpy.HISTORY_LIMIT = old_limit

    def test_recent_folders(self):
        recent = tpy.update_recent(None, "/a")
        recent = tpy.update_recent(recent, "/b")
        recent = tpy.update_recent(recent, "/a")
        self.assertEqual(recent, ["/a", "/b"])
        for i in range(20):
            recent = tpy.update_recent(recent, f"/p{i}")
        self.assertEqual(len(recent), tpy.RECENT_LIMIT)
        home = os.path.join(os.sep, "home", "ana")
        self.assertEqual(tpy.folder_label(os.path.join(home, "Documents", "Curso", "semana03"), home),
                         "semana03   (" + os.path.join("Documents", "Curso") + ")")
        self.assertEqual(tpy.folder_label(os.path.join(home, "Curso"), home), "Curso   (~)")

    def test_markdown_inline(self):
        self.assertEqual(tpy.parse_inline("a **b** `c_d` *e* [f](https://x) snake_case 2*3*4"),
                         [("a ", ""), ("b", "b"), (" ", ""), ("c_d", "code"), (" ", ""),
                          ("e", "i"), (" ", ""), ("f", ("link", "https://x")),
                          (" snake_case 2*3*4", "")])
        self.assertEqual(tpy.strip_markdown("**Atenção:** `x` \\*"), "Atenção: x *")

    def test_markdown_blocks(self):
        text = ("# Ficha 4\n\nUm parágrafo\nem duas linhas.\n\n- item\n  continua\n"
                "  - dentro\n1. primeiro\n\n> **Atenção:** nota\n> longa\n>\n> outra\n\n"
                "| a | b |\n|---|:-:|\n| 1 | `x \\| y` |\n\n```python\n>>> 1 + 1\n\nx = 2\n```\n"
                "![figura](imagens/f.png)\n\n---\n### Fim\n")
        self.assertEqual(tpy.parse_markdown(text), [
            ("h1", "Ficha 4"),
            ("p", "Um parágrafo em duas linhas."),
            ("li", "item continua", 0, ""),
            ("li", "dentro", 1, ""),
            ("li", "primeiro", 0, "1."),
            ("note", ["**Atenção:** nota longa", "outra"]),
            ("table", [["a", "b"], ["1", "`x | y`"]]),
            ("code", ">>> 1 + 1\n\nx = 2", "python"),
            ("image", "imagens/f.png", "figura"),
            ("hr",),
            ("h3", "Fim"),
        ])

    def test_markdown_student_fields(self):
        text = ("Potência: $P = U \\times I$ custa \\$5 e mede-se em ____.\n\n"
                "$$\nE = P \\times \\Delta t\n$$\n\n$$x^2$$\n\n"
                "- [ ] por fazer\n- [x] feito\n- ☐ antiga\n1. [ ] numerada\n\n___\n___\n\n***\n")
        blocks = tpy.parse_markdown(text)
        self.assertEqual(blocks[1:], [
            ("math", "E = P \\times \\Delta t"),
            ("math", "x^2"),
            ("task", "por fazer", 0, False),
            ("task", "feito", 0, True),
            ("task", "antiga", 0, False),
            ("li", "[ ] numerada", 0, "1."),
            ("answer", 2),
            ("hr",),
        ])
        spans = tpy.parse_inline(blocks[0][1])
        self.assertIn(("P = U \\times I", ("math", "P = U \\times I")), spans)
        self.assertIn(("____", ("blank", 4)), spans)
        self.assertIn(" custa $5 e mede-se em ", [piece for piece, _s in spans])
        self.assertEqual(tpy.strip_markdown("$x_1 + 1$"), "x1 + 1")
        # «$$…$$» no início de uma frase é texto (não engole o resto da ficha) e
        # uma fórmula sem o $$ final acaba na linha vazia.
        self.assertEqual(tpy.parse_markdown("$$P = UI$$ é a potência.\n\n## A\n\nFim."),
                         [("p", "$$P = UI$$ é a potência."), ("h2", "A"), ("p", "Fim.")])
        self.assertEqual(tpy.parse_markdown("$$\nx^2\n\nTexto."),
                         [("math", "x^2"), ("p", "Texto.")])

    def test_tex(self):
        plain = tpy.tex_plain
        self.assertEqual(plain(r"I_{sp} = \frac{F}{\dot{m} \times g_0}"), "Isp = F/(ṁ × g0)")
        self.assertEqual(plain(r"\text{altitude em km} = \frac{\text{altitude em m}}{1000}"),
                         "altitude em km = (altitude em m)/1000")
        self.assertEqual(plain(r"v = 1{,}6 - 0{,}3 \times x, \quad (1,-1)"),
                         "v = 1,6 − 0,3 × x,   (1, −1)")
        self.assertEqual(plain(r"\max(0, h) \leq \sqrt{b^2 - 4ac}"),
                         "max(0, h) ≤ √(b2 − 4ac)")
        self.assertEqual(plain(r"M = \left(\begin{smallmatrix}1&2\\3&4\end{smallmatrix}\right)"),
                         "M = (1, 2; 3, 4)")
        self.assertEqual(plain(r"a \end{x} b"), "ab")       # \end solto não corta o resto
        self.assertIn(("sp", "mi_sub"), tpy.tex_spans("I_{sp}"))
        self.assertIn(("2", "mr_sup"), tpy.tex_spans("x^2"))
        # LaTeX estragado ou desconhecido não rebenta.
        for broken in (r"\frac{a}", r"x^", r"\left( x", r"\begin{pmatrix} 1 & 2",
                       r"\foo{x}", "}{", r"\sqrt[3"):
            tpy.tex_spans(broken)

    def test_fichas_source(self):
        self.assertEqual(tpy.fichas_zip_url("github:exemplo/fichas"),
                         "https://codeload.github.com/exemplo/fichas/zip/refs/heads/main")
        self.assertEqual(tpy.fichas_zip_url("github:exemplo/fichas@2027"),
                         "https://codeload.github.com/exemplo/fichas/zip/refs/heads/2027")
        self.assertEqual(tpy.fichas_zip_url("https://x/y.zip"), "https://x/y.zip")
        self.assertIsNone(tpy.fichas_zip_url(os.path.join("C:", "fichas")))
        old = os.environ.pop("TPY_FICHAS", None)
        try:
            self.assertEqual(tpy.fichas_source({"fichas_source": " /f "}), "/f")
            os.environ["TPY_FICHAS"] = "/g"
            self.assertEqual(tpy.fichas_source({"fichas_source": "/f"}), "/g")
        finally:
            os.environ.pop("TPY_FICHAS", None)
            if old is not None:
                os.environ["TPY_FICHAS"] = old

    def _make_fichas(self, root):
        def write(rel, text):
            path = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        write("semana10/t/ficha.md", "# Ficha **10**\n")
        write("semana4/t/ficha.md", "Sem título\n")
        write("semana4/t/main.py", "# main\n")
        write("semana4/t/test_op.py", "import op\n")
        write("semana4/t/dados/valores.txt", "1\n")
        write("semana4/t/imagens/f.png", "")
        write("semana4/t/__pycache__/x.pyc", "")
        write("README.md", "# Fichas\n")
        write("ferramentas/converter.py", "")

    def test_list_and_plan_fichas(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "fichas")
            self._make_fichas(root)
            self.assertEqual(tpy.list_fichas(root), [("semana4/t", "semana4/t"),
                                                     ("semana10/t", "Ficha 10")])
            folder = os.path.join(root, "semana4", "t")
            self.assertEqual(tpy.ficha_files(folder),
                             ["main.py", "test_op.py", "dados/valores.txt"])
            target = os.path.join(tmp, "Curso", "semana4", "t")
            self.assertEqual(tpy.plan_ficha(folder, target),
                             (["main.py", "test_op.py", "dados/valores.txt"], [], []))
            tpy.copy_ficha_files(folder, target, ["main.py", "test_op.py"])
            with open(os.path.join(target, "main.py"), "w", newline="") as f:
                f.write("# main\r\n")                 # só o fim de linha mudou
            with open(os.path.join(target, "test_op.py"), "w") as f:
                f.write("import op  # meu\n")
            self.assertEqual(tpy.plan_ficha(folder, target),
                             (["dados/valores.txt"], ["main.py"], ["test_op.py"]))
            self.assertTrue(tpy.is_test_file("sub/test_op.py"))
            self.assertTrue(tpy.is_test_file("op_test.py"))
            self.assertFalse(tpy.is_test_file("testes.py"))

    def test_download_fichas(self):
        import pathlib
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "repo.zip")
            with zipfile.ZipFile(archive, "w") as z:     # como o GitHub: uma pasta de topo
                z.writestr("fichas-main/", "")
                z.writestr("fichas-main/semana1/t/ficha.md", "# Um\n")
                z.writestr("fichas-main/semana1/t/main.py", "print(1)\n")
                z.writestr("fichas-main/../fora.txt", "não")
            dest = os.path.join(tmp, "cache", "fichas")
            url = pathlib.Path(archive).as_uri()
            tpy.download_fichas(url, dest)
            self.assertEqual(tpy.list_fichas(dest), [("semana1/t", "Um")])
            self.assertFalse(os.path.exists(os.path.join(tmp, "cache", "fora.txt")))
            self.assertIsNotNone(tpy.fichas_cache_time(dest))
            # Se falhar (sem rede, ZIP estragado), a cópia anterior fica.
            with open(archive, "wb") as f:
                f.write(b"isto nao e um zip")
            with self.assertRaises(Exception):
                tpy.download_fichas(url, dest)
            self.assertEqual(tpy.list_fichas(dest), [("semana1/t", "Um")])
            self.assertEqual(sorted(os.listdir(os.path.join(tmp, "cache"))), ["fichas"])

    def test_download_refuses_huge_zip(self):
        import pathlib
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            archive = os.path.join(tmp, "repo.zip")
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("fichas-main/semana1/t/ficha.md", "# Um\n")
                z.writestr("fichas-main/semana1/t/zeros.bin", b"\0" * (4 * 1024 * 1024 + 1))
            old = tpy.FICHAS_MAX_BYTES
            tpy.FICHAS_MAX_BYTES = 1024 * 1024     # 4 MB descomprimidos, no máximo
            try:
                with self.assertRaises(OSError):
                    tpy.download_fichas(pathlib.Path(archive).as_uri(),
                                        os.path.join(tmp, "fichas"))
            finally:
                tpy.FICHAS_MAX_BYTES = old
            self.assertEqual(sorted(os.listdir(tmp)), ["repo.zip"])

    def test_save_config_replaces_the_file_whole(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tpy", "config.json")
            os.environ["TPY_CONFIG"] = path
            try:
                tpy.save_config({"theme": "dark", "folders": ["/x"]})
                self.assertEqual(tpy.load_config(), {"theme": "dark", "folders": ["/x"]})
                self.assertEqual(os.listdir(os.path.dirname(path)), ["config.json"])
            finally:
                os.environ.pop("TPY_CONFIG", None)

    def test_python_works_is_checked_once(self):
        import subprocess
        calls = []
        real = subprocess.run

        def run(*args, **kwargs):
            calls.append(args)
            return real(*args, **kwargs)

        tpy._PYTHON_WORKS.clear()
        tpy.subprocess.run = run
        try:
            self.assertTrue(tpy.python_works(tpy.python_executable()))
            self.assertTrue(tpy.python_works(tpy.python_executable()))
            self.assertFalse(tpy.python_works("/não/existe/python"))
        finally:
            tpy.subprocess.run = real
        self.assertEqual(len(calls), 1)

    def test_describe_failure(self):
        self.assertEqual(tpy.describe_failure(
            "assert 2.0 == 2.5\n +  where 2.0 = media([1, 2, 3, 4])"),
            ["Obtido: 2.0   (media([1, 2, 3, 4]))", "Esperado: 2.5"])
        # o valor esperado à esquerda
        self.assertEqual(tpy.describe_failure(
            "assert 2.5 == 2.0\n +  where 2.0 = media([1, 2, 3, 4])"),
            ["Obtido: 2.0   (media([1, 2, 3, 4]))", "Esperado: 2.5"])
        self.assertEqual(tpy.describe_failure(
            "AssertionError: assert 'ANA' == 'Ana'\n  \n  - Ana\n  + ANA"),
            ["Obtido: 'ANA'", "Esperado: 'Ana'"])
        self.assertEqual(tpy.describe_failure("assert 3 < 2"), ["assert 3 < 2"])
        lines = tpy.describe_failure("ZeroDivisionError: division by zero")
        self.assertEqual(lines[0], "ZeroDivisionError: division by zero")
        self.assertTrue(lines[1].startswith("Dica: "))
        lines = tpy.describe_failure("NameError: name 'totl' is not defined")
        self.assertIn("totl", lines[1])
        self.assertEqual(tpy.describe_failure(""), [])

    def test_format_duration(self):
        tpy.set_language("pt")
        self.assertEqual(tpy.format_duration(0.4213), "0,42 s")
        self.assertEqual(tpy.format_duration(75), "1 min 15 s")
        try:
            tpy.set_language("en")
            self.assertEqual(tpy.format_duration(0.4213), "0.42 s")
        finally:
            tpy.set_language("pt")

    def test_decode_source(self):
        self.assertEqual(tpy.decode_source("ção".encode("utf-8")), ("ção", "utf-8"))
        self.assertEqual(tpy.decode_source("ção".encode("cp1252")), ("ção", "cp1252"))
        self.assertEqual(tpy.decode_source(b"\xef\xbb\xbfx")[0], "x")


if __name__ == "__main__":
    unittest.main()
