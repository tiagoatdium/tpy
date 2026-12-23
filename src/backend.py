import codecs
import codeop
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time

from .helper import CALLS_FLAG, COUNT_FLAG, HELPER_FLAG, RUN_FLAG, STEP_FLAG, encode_message


# No pacote de desenvolvimento o auxiliar também pode arrancar sem Tk.
SCRIPT_PATH = os.path.abspath(__file__)
if __package__:
    SCRIPT_PATH = os.path.join(os.path.dirname(SCRIPT_PATH), "helper.py")
MAX_CONSOLE_LINES = 5000
# O Text do Tk fica muito lento com linhas enormes: print(list(range(200000)))
# (uma linha de 1,4 MB) congelava a janela durante minutos.
MAX_CONSOLE_LINE = 10000
BANNER_KINDS = ("run", "info", "ok", "fail")
RECOVERY_DELAY_MS = 5000
INTERRUPT_GRACE_MS = 1500
TRACEBACK_RE = re.compile(r'File "([^"]+)", line (\d+)')
# Tracebacks curtos do pytest: "test_publicos.py:23: in test_01" (relativos à pasta).
PYTEST_LINK_RE = re.compile(r"^((?:[A-Za-z]:[\\/])?[^:\n]+?\.py):(\d+):")


def python_executable():
    """Python a usar no processo auxiliar: o mesmo que corre o editor."""
    exe = sys.executable
    if os.name == "nt":
        folder, name = os.path.split(exe)
        if name.lower() == "pythonw.exe":
            candidate = os.path.join(folder, "python.exe")
            if os.path.exists(candidate):
                exe = candidate
    return exe


def needs_more(src):
    """True se o código escrito na consola ainda está incompleto (``...``)."""
    try:
        return codeop.compile_command(src, "<consola>", "single") is None
    except (SyntaxError, ValueError, OverflowError):
        return False


def decode_message(line):
    """Lê uma linha do protocolo; recupera de linhas coladas ou cortadas."""
    line = line.strip()
    if not line:
        return None
    try:
        return json.loads(line)
    except ValueError:
        start = line.rfind('{"ev": ')
        if start > 0:
            try:
                return json.loads(line[start:])
            except ValueError:
                pass
    return {"ev": "out", "s": line + "\n"}


class Backend:
    """Gere o processo auxiliar. Não depende do Tkinter (testável sem ecrã).

    Os eventos chegam a ``events`` como pares (geração, mensagem); mensagens
    de processos anteriores têm uma geração antiga e devem ser ignoradas.
    """

    def __init__(self):
        self.events = queue.Queue(maxsize=2000)
        self.proc = None
        self.gen = 0
        self.cwd = None
        self.started_at = 0.0
        self._stdin_lock = threading.Lock()

    def start(self, cwd, run_path=None, python=None, step=False, breakpoints=None,
              count=False, calls=False):
        self.kill()
        self.gen += 1
        gen = self.gen
        self.cwd = cwd
        env = subprocess_env()
        args = [python or python_executable(), "-X", "utf8", SCRIPT_PATH, HELPER_FLAG]
        if run_path:
            args += [RUN_FLAG, run_path]
            if step:
                args += [STEP_FLAG, json.dumps(breakpoints or {})]
            else:
                args += [COUNT_FLAG] * count + [CALLS_FLAG] * calls
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        self.proc = subprocess.Popen(
            args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, cwd=cwd, env=env, **kwargs)
        self.python = args[0]
        self.started_at = time.monotonic()
        proc = self.proc
        allow_foreground(proc.pid)
        threading.Thread(target=self._read_stdout, args=(proc, gen),
                         daemon=True).start()
        threading.Thread(target=self._read_stderr, args=(proc, gen),
                         daemon=True).start()

    def _read_stdout(self, proc, gen):
        try:
            for raw in proc.stdout:
                message = decode_message(raw.decode("utf-8", "replace"))
                if message is not None:
                    self.events.put((gen, message))
        except (OSError, ValueError):
            if gen == self.gen:
                raise
            return          # kill() fechou o canal durante a leitura
        code = proc.wait()
        self.events.put((gen, {"ev": "died", "code": code}))

    def _read_stderr(self, proc, gen):
        # Saída escrita diretamente nos descritores (subprocessos, erros
        # fatais do interpretador).
        try:
            while data := proc.stderr.read1(4096):
                self.events.put((gen, {"ev": "raw",
                                       "s": data.decode("utf-8", "replace")}))
        except (OSError, ValueError):
            if gen == self.gen:
                raise

    def send(self, **message):
        proc = self.proc
        if proc is None or proc.poll() is not None:
            return False
        if message.get("cmd") == "exec":
            allow_foreground(proc.pid)
        try:
            with self._stdin_lock:
                proc.stdin.write(encode_message(message))
                proc.stdin.flush()
            return True
        except (BrokenPipeError, OSError, ValueError):
            return False

    def kill(self):
        proc, self.proc = self.proc, None
        if proc is None:
            return
        self.gen += 1  # descartar o que ainda chegue deste processo
        try:
            proc.kill()
        except OSError:
            pass
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            try:
                stream.close()
            except (OSError, ValueError):
                pass
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass


def allow_foreground(pid):
    """Windows: deixar as janelas do programa (gráficos, turtle) aparecer à
    frente do editor, em vez de ficarem a piscar na barra de tarefas."""
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(pid)
        except Exception:
            pass


def subprocess_env():
    env = dict(os.environ)
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    env.pop("PYTHONSTARTUP", None)
    return env


def no_window_flags():
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}


class Job:
    """Processo à parte (pytest, pip), com a saída enviada para ``events``.

    Eventos: ("out", texto) e, no fim, ("done", código de saída).
    """

    def __init__(self, args, cwd, env=None):
        self.cwd = cwd
        self.killed = False
        self.events = queue.Queue()
        full_env = subprocess_env()
        full_env.update(env or {})
        self.proc = subprocess.Popen(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, cwd=cwd, env=full_env,
            **no_window_flags())
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        while True:
            data = self.proc.stdout.read1(65536)
            if not data:
                break
            text = decoder.decode(data)
            if text:
                self.events.put(("out", text))
        tail = decoder.decode(b"", final=True)
        if tail:
            self.events.put(("out", tail))
        self.proc.stdout.close()
        self.events.put(("done", self.proc.wait()))

    def kill(self):
        self.killed = True
        try:
            self.proc.kill()
        except OSError:
            pass
