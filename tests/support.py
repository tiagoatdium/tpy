"""Carrega tpy.pyw como módulo (a extensão .pyw não é importável) e as bases dos testes."""

import faulthandler
import importlib.machinery
import importlib.util
import os
import queue
import signal
import sys
import textwrap
import time
import traceback
from unittest.mock import patch
import unittest

# Diagnóstico: o processo auxiliar escreve as pilhas das threads com SIGUSR1.
os.environ.setdefault("TPY_FAULTHANDLER", "1")

# O ambiente do tpy dos testes fica numa pasta temporária, nunca no real.
import atexit
import shutil
import tempfile

_VENV_HOME = tempfile.mkdtemp(prefix="tpy-test-venv-")
os.environ["TPY_VENV"] = os.path.join(_VENV_HOME, "venv")
os.environ["TPY_HISTORY"] = os.path.join(_VENV_HOME, "history")
os.environ["TPY_RECOVERY"] = os.path.join(_VENV_HOME, "recovery")
atexit.register(shutil.rmtree, _VENV_HOME, True)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "tpy.pyw")


def load_tpy():
    loader = importlib.machinery.SourceFileLoader("tpy", SOURCE)
    spec = importlib.util.spec_from_loader("tpy", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


# Os testes verificam os textos em português (a língua do curso).
os.environ["TPY_LANG"] = "pt"
tpy = load_tpy()
tpy.set_language("pt")


TEST_LIMIT_S = 300


def limit_time(test):
    """Um teste preso termina a execução e mostra a linha onde parou."""
    faulthandler.dump_traceback_later(TEST_LIMIT_S, exit=True, file=sys.__stderr__)
    test.addCleanup(faulthandler.cancel_dump_traceback_later)


class BackendDriver:
    """Envia comandos ao processo auxiliar e recolhe os eventos."""

    def __init__(self, cwd, run_path=None, step=False, breakpoints=None, **options):
        self.backend = tpy.Backend()
        self.backend.start(cwd, run_path=run_path, step=step, breakpoints=breakpoints,
                           **options)

    def events_until(self, ev="ready", timeout=10):
        """Os eventos até ao primeiro ``ev`` (um nome ou um tuplo de nomes)."""
        wanted = ev if isinstance(ev, tuple) else (ev,)
        events = []
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                gen, message = self.backend.events.get(timeout=0.05)
            except queue.Empty:
                continue
            if gen != self.backend.gen:
                continue
            events.append(message)
            if message["ev"] in wanted:
                return events
        raise AssertionError(f"evento {ev!r} não chegou; recebido: "
                             f"{self._summary(events)}\n{self._stacks()}")

    @staticmethod
    def _summary(events):
        text = repr(events)
        return text if len(text) < 2000 else text[:800] + " [...] " + text[-800:]

    def _stacks(self):
        """Pilhas das threads do processo auxiliar (se estiver bloqueado)."""
        import faulthandler
        import sys
        print("\n--- pilhas do processo de teste ---", file=sys.stderr, flush=True)
        faulthandler.dump_traceback(all_threads=True)
        proc = self.backend.proc
        if proc is None or proc.poll() is not None or not hasattr(signal, "SIGUSR1"):
            return ""
        os.kill(proc.pid, signal.SIGUSR1)
        raw = []
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            try:
                gen, message = self.backend.events.get(timeout=0.05)
            except queue.Empty:
                continue
            if message.get("ev") == "raw":
                raw.append(message["s"])
        return "Pilhas do processo auxiliar:\n" + "".join(raw)

    @staticmethod
    def text(events, *streams):
        streams = streams or ("out",)
        return "".join(m["s"] for m in events if m["ev"] in streams)

    def line(self, timeout=5):
        """A próxima linha de saída. O print escreve o texto e o \\n em separado, e podem
        chegar em dois eventos."""
        text = ""
        while not text.endswith("\n"):
            text += self.text(self.events_until("out", timeout))
        return text

    def exec(self, src, timeout=10):
        self.backend.send(cmd="exec", src=src)
        return self.events_until("ready", timeout)

    def step(self, mode="into", breakpoints=None, until="paused"):
        """Passo a passo: o próximo passo; devolve o último evento de ``until``."""
        self.backend.send(cmd="step", mode=mode, breakpoints=breakpoints or {})
        return self.events_until(until)[-1]

    def close(self):
        self.backend.kill()


# -- processo auxiliar ------------------------------------------------------

def write(folder, name, content):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(textwrap.dedent(content))
    return path


class HelperTestCase(unittest.TestCase):
    def setUp(self):
        limit_time(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = os.path.realpath(self.tmp.name)
        self.driver = None

    def tearDown(self):
        if self.driver:
            self.driver.close()
        self.tmp.cleanup()

    def start(self, run_path=None, **options):
        self.driver = BackendDriver(self.folder, run_path=run_path, **options)
        return self.driver.events_until("ready")


# -- interface ---------------------------------------------------------------

try:
    import tkinter as tk
    from tkinter import ttk as ttk
    _root = tk.Tk()
    _root.destroy()
    HAVE_DISPLAY = True
except Exception:
    HAVE_DISPLAY = False


@unittest.skipUnless(HAVE_DISPLAY, "sem ecrã para o Tkinter")
class GuiTestCase(unittest.TestCase):
    """Base dos testes da interface: uma pasta temporária com prog.py e o tpy aberto."""

    def setUp(self):
        limit_time(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = os.path.realpath(self.tmp.name)
        os.environ["TPY_CONFIG"] = os.path.join(self.folder, "config.json")
        os.mkdir(os.path.join(self.folder, "__pycache__"))
        self.write("prog.py", 'def dobro(x):\n    return 2 * x\n\nprint("início")\n')
        # O Tk escreve os erros dos callbacks em stderr e prossegue. Uma
        # exceção num botão ou durante o desenho deve reprovar o teste.
        errors = []

        def record_error(root, kind, value, tb):
            errors.extend(traceback.format_exception(kind, value, tb))

        reporter = patch.object(tk.Tk, "report_callback_exception", record_error)
        reporter.start()
        self.addCleanup(reporter.stop)
        self.addCleanup(lambda: self.assertFalse(errors, "".join(errors)))
        # Em Windows, um menu aberto bloqueia o teste até alguém o fechar.
        popup = patch.object(tk.Menu, "tk_popup", lambda menu, *a: None)
        popup.start()
        self.addCleanup(popup.stop)
        self.root = tk.Tk()
        self.app = tpy.App(self.root, folder=self.folder)
        self.root.maxsize(3000, 2000)
        self.root.geometry("1150x810")
        self.wait(lambda: self.app.state == "idle")

    def tearDown(self):
        self.app.shutdown()
        os.environ.pop("TPY_CONFIG", None)
        self.tmp.cleanup()

    # -- auxiliares --------------------------------------------------------

    def write(self, name, content):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def wait(self, condition, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.root.update()
            if condition():
                return
            time.sleep(0.01)
        self.fail(f"condição não verificada; consola:\n{self.console_text()}")

    def console_text(self):
        return self.app.console.text.get("1.0", "end-1c")

    def type_in_console(self, text):
        console = self.app.console
        console._move_to_input()
        console.text.insert("end-1c", text)
        console._on_return(None)
        self.root.update()

    def run_file(self, name):
        tab = self.app.open_file(os.path.join(self.folder, name))
        self.app.run_current()
        self.wait(lambda: self.app.state == "idle")
        return tab
