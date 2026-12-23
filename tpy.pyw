#!/usr/bin/env python3
# Gerado por tools/build.py. Editar em src/.


# --- src/constants.py ---
"""tpy — um editor de Python simples para quem está a aprender.

Abrir com duplo clique (Windows) ou com ``python tpy.pyw``.

O mesmo ficheiro tem duas partes:

* o processo auxiliar (``python tpy.pyw --helper``), que executa o código dos
  estudantes e o interpretador ``>>>``, isolado do editor;
* a interface gráfica (Tkinter): explorador de ficheiros, editor e consola.

O editor e o processo auxiliar comunicam por um único canal stdin/stdout, com
uma mensagem JSON por linha. Usa apenas a biblioteca padrão.
"""

APP_NAME = "tpy"
VERSION = "0.1.1"
GITHUB_USER = "tiagoatdium"
PROJECT_URL = f"https://github.com/{GITHUB_USER}/tpy"


# --- src/helper.py ---
import os
import sys

# O Python procura primeiro os módulos na pasta deste ficheiro. Um random.py do
# aluno guardado ao lado do tpy.pyw substituía o da biblioteca padrão e o editor
# não abria. Retirar essa pasta antes dos outros imports (os e sys já estão
# carregados quando o Python arranca).
if __name__ == "__main__" and sys.path and os.path.realpath(sys.path[0]) == \
        os.path.dirname(os.path.realpath(__file__)):
    del sys.path[0]
# Os módulos que qualquer programa encontra já carregados (ver _forget_shadowed).
_STARTUP_MODULES = frozenset(sys.modules)

import ast
import builtins
import collections
import difflib
import dis
import gc
import inspect
import io
import itertools
import json
import keyword
import linecache
import queue
import re
import reprlib
import signal
import sysconfig
import threading
import time
import traceback
import types


HELPER_FLAG = "--helper"
RUN_FLAG = "--run"
STEP_FLAG = "--step"
COUNT_FLAG = "--count"
CALLS_FLAG = "--calls"

# Ficheiro deste programa tal como aparece nos tracebacks; serve para esconder
# as linhas do próprio editor nos erros mostrados aos estudantes.
_OWN_CODE_FILE = (lambda: None).__code__.co_filename


# ======================================================================
# Processo auxiliar: executa o código dos estudantes
# ======================================================================

class _InterruptGuard:
    """Decide onde o pedido de interrupção (Parar) levanta KeyboardInterrupt.

    O SIGINT só interrompe o código do estudante (``armed``). Enquanto a
    thread principal está dentro do código do próprio processo auxiliar
    (``with guard:``), a interrupção fica pendente e só é levantada à saída,
    depois de libertados os locks. Um KeyboardInterrupt a meio de um
    ``with lock:`` podia deixar o lock preso e bloquear toda a saída.
    """

    def __init__(self):
        self.main_ident = threading.get_ident()
        self.depth = 0
        self.pending = False
        self.armed = False
        self.starting = False         # um programa foi pedido e ainda não começou
        self.early = False            # «Parar» chegou nessa altura
        self.changing = threading.Lock()

    def arm(self, armed):
        with self.changing:
            early = armed and self.early
            self.pending = False
            self.armed = armed and not early
            if armed:
                self.early = self.starting = False
        if early:
            raise KeyboardInterrupt

    def take_early(self):
        """O «Parar» chegou antes de o programa começar?"""
        with self.changing:
            early, self.early, self.starting = self.early, False, False
        return early

    def can_interrupt(self):
        """Há um programa a correr. Se ainda está a começar, não corre."""
        with self.changing:
            if not self.armed and self.starting:
                self.early = True
            return self.armed

    def handler(self, signum, frame):
        if not self.armed:
            return
        if self.depth:
            self.pending = True
            return
        raise KeyboardInterrupt

    def __enter__(self):
        if threading.get_ident() == self.main_ident:
            self.depth += 1
        return self

    def __exit__(self, *exc_info):
        if threading.get_ident() == self.main_ident:
            self.depth -= 1
            if self.depth == 0 and self.pending:
                self.pending = False
                if self.armed:
                    raise KeyboardInterrupt
        return False


class _Channel:
    """Envia mensagens JSON (uma por linha, só ASCII) para o editor."""

    def __init__(self, raw_out, guard):
        self._out = raw_out
        self._lock = threading.Lock()
        self._guard = guard

    def send_bytes(self, payload):
        # Com a interrupção adiada, uma escrita interrompida (EINTR) é
        # retomada pelo Python e a linha JSON nunca fica cortada.
        with self._guard:
            with self._lock:
                # Escrita não bufferizada: pode ser parcial (pipe cheio).
                view = memoryview(payload)
                while view:
                    written = self._out.write(view)
                    view = view[written or 0:]

    def send(self, ev, **data):
        message = {"ev": ev}
        message.update(data)
        self.send_bytes(encode_message(message))


def encode_message(message):
    return (json.dumps(message) + "\n").encode("ascii")


class _Output:
    """Junta as escritas em stdout/stderr e envia-as em blocos, por ordem."""

    MAX_BUFFER = 8192
    MAX_DELAY = 0.05

    def __init__(self, channel, guard):
        self._channel = channel
        self._guard = guard
        self._lock = threading.Lock()
        self._parts = []
        self._size = 0
        self._last = time.monotonic()

    def write(self, stream, text):
        with self._guard, self._lock:
            if self._parts and self._parts[-1][0] == stream:
                self._parts[-1][1] += text
            else:
                self._parts.append([stream, text])
            self._size += len(text)
            if (self._size >= self.MAX_BUFFER
                    or time.monotonic() - self._last >= self.MAX_DELAY):
                self._flush_locked()

    def flush(self):
        with self._guard, self._lock:
            self._flush_locked()

    def _flush_locked(self):
        self._last = time.monotonic()
        if not self._parts:
            return
        payload = b"".join(encode_message({"ev": stream, "s": text})
                           for stream, text in self._parts)
        self._parts = []
        self._size = 0
        self._channel.send_bytes(payload)


class _OutStream(io.TextIOBase):
    """Substitui sys.stdout e sys.stderr no processo auxiliar."""

    encoding = "utf-8"
    errors = "strict"

    def __init__(self, output, stream, name):
        self._output = output
        self._stream = stream
        self.name = name

    def writable(self):
        return True

    def write(self, s):
        if not isinstance(s, str):
            raise TypeError(
                f"write() argument must be str, not {type(s).__name__}")
        if s:
            self._output.write(self._stream, s)
        return len(s)

    def flush(self):
        self._output.flush()

    def isatty(self):
        return False

    def fileno(self):
        raise io.UnsupportedOperation("fileno")


class _InStream(io.TextIOBase):
    """Substitui sys.stdin: cada linha é pedida ao editor (input())."""

    encoding = "utf-8"
    errors = "strict"
    name = "<stdin>"

    def __init__(self, helper):
        self._helper = helper

    def readable(self):
        return True

    def isatty(self):
        return False

    def fileno(self):
        raise io.UnsupportedOperation("fileno")

    def readline(self, size=-1):
        guard = self._helper.guard
        line = ""
        with guard:
            self._helper.output.flush()
            self._helper.channel.send("need_input")
            # Espera curta e repetida: Parar marca a interrupção como
            # pendente e o ``with`` levanta KeyboardInterrupt à saída.
            while not guard.pending:
                try:
                    # Janelas abertas (gráficos, turtle) continuam a responder.
                    timeout = 0.02 if self._helper.pump_windows() else 0.05
                    line = self._helper.inputs.get(timeout=timeout)
                    break
                except queue.Empty:
                    continue
        if line is None:
            return ""
        return line + "\n"

    def read(self, size=-1):
        lines = []
        while True:
            line = self.readline()
            if not line:
                return "".join(lines)
            lines.append(line)

    def __iter__(self):
        return self

    def __next__(self):
        line = self.readline()
        if not line:
            raise StopIteration
        return line


class _Helper:
    def __init__(self):
        self.main_ident = threading.get_ident()
        # Guardar canais próprios e afastar os descritores 0 e 1, para que
        # os.system("cls") ou um subprocesso não escrevam no protocolo.
        proto_out = os.fdopen(os.dup(sys.__stdout__.fileno()), "wb", buffering=0)
        self._proto_in = os.fdopen(os.dup(sys.__stdin__.fileno()), "rb")
        os.dup2(sys.__stderr__.fileno(), 1)
        devnull = os.open(os.devnull, os.O_RDONLY)
        os.dup2(devnull, 0)
        os.close(devnull)

        if os.environ.get("TPY_FAULTHANDLER") and hasattr(signal, "SIGUSR1"):
            # Diagnóstico: "kill -USR1 <pid>" escreve as pilhas de todas as threads.
            import faulthandler
            faulthandler.register(signal.SIGUSR1, file=sys.__stderr__, all_threads=True)
        self.guard = _InterruptGuard()
        self.channel = _Channel(proto_out, self.guard)
        self.output = _Output(self.channel, self.guard)
        self.commands = queue.Queue()
        self.inputs = queue.Queue()
        self.steps = queue.Queue()
        self._counter = 0
        self._own_module = sys.modules.get("__main__")
        self._pairs = {}           # código -> pares (índice, lista); ver _index_pairs
        self.ns_pairs = set()      # os do programa e da consola (variáveis globais)

        sys.stdout = sys.__stdout__ = _OutStream(self.output, "out", "<stdout>")
        sys.stderr = sys.__stderr__ = _OutStream(self.output, "err", "<stderr>")
        sys.stdin = sys.__stdin__ = _InStream(self)
        sys.argv = [""]
        sys.path.insert(0, os.getcwd())      # run_file troca-a pela pasta do programa
        self._forget_shadowed(os.getcwd())
        self.ns = self._new_main(None)

    # -- infraestrutura -------------------------------------------------

    def _new_main(self, path):
        module = types.ModuleType("__main__")
        module.__builtins__ = builtins
        if path is not None:
            module.__file__ = path
        sys.modules["__main__"] = module
        return module.__dict__

    @staticmethod
    def _forget_shadowed(folder):
        """Um queue.py do aluno tem o nome de um módulo que este processo já usa, e
        «import queue» daria o da biblioteca padrão. Esquecê-lo, para o import
        encontrar o do aluno, como num terminal. O auxiliar continua com o seu."""
        for name in list(sys.modules):
            if (name not in _STARTUP_MODULES and "." not in name and name != "__main__"
                    and (os.path.isfile(os.path.join(folder, name + ".py"))
                         or os.path.isfile(os.path.join(folder, name, "__init__.py")))):
                for loaded in list(sys.modules):
                    if loaded == name or loaded.startswith(name + "."):
                        del sys.modules[loaded]

    def _read_commands(self):
        for raw in self._proto_in:
            try:
                message = json.loads(raw)
            except ValueError:
                continue
            cmd = message.get("cmd")
            if cmd == "input":
                self.inputs.put(message.get("text", ""))
            elif cmd == "eof":
                self.inputs.put(None)
            elif cmd == "interrupt":
                self._interrupt()
            elif cmd == "complete":
                self._complete(message)
            elif cmd == "step":
                self.steps.put(message)
            else:
                self.guard.starting = True
                self.commands.put(message)
        # O editor fechou: terminar já, mesmo a meio de um programa.
        os._exit(0)

    def _complete(self, message):
        """Nomes para completar na consola (Ctrl+Espaço), com os objetos reais.

        Só segue nomes com pontos (texto.upper); nunca chama funções.
        """
        base = message.get("base", "")
        items = []
        try:
            if not base:
                items = list(self.ns) + dir(builtins) + keyword.kwlist
            elif re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)*", base):
                first, *rest = base.split(".")
                obj = self.ns[first] if first in self.ns else getattr(builtins, first)
                for name in rest:
                    obj = getattr(obj, name)
                items = dir(obj)
        except Exception:
            items = []
        self.channel.send("completions", id=message.get("id"),
                          items=sorted({i for i in items if isinstance(i, str)}))

    def _interrupt(self):
        if not self.guard.can_interrupt():
            return
        if hasattr(signal, "pthread_kill"):
            signal.pthread_kill(self.main_ident, signal.SIGINT)
        else:
            # Windows: o manipulador de SIGINT corre nesta thread, marca o
            # sinal para a thread principal e acorda time.sleep().
            signal.raise_signal(signal.SIGINT)
        self._wake_tk()

    def _wake_tk(self):
        """Acordar o mainloop do Tk (plt.show(), turtle.done()).

        À espera de eventos, o Tk não deixa o Python tratar o sinal até
        alguém mexer na janela. Uma chamada vinda desta thread chega ao Tk
        como um evento: o mainloop acorda e levanta KeyboardInterrupt.
        Fora do mainloop, a chamada falha ao fim de 1 s, sem efeito.
        """
        root = self._tk_root()
        if root is not None:
            try:
                root.tk.call("info", "patchlevel")
            except Exception:
                pass

    def _tk_root(self):
        """Uma janela Tk do programa do estudante, se houver."""
        tkinter = sys.modules.get("tkinter")
        if tkinter is None:
            return None
        root = getattr(tkinter, "_default_root", None)
        if root is not None:
            return root
        # Cada gráfico do matplotlib tem a sua janela Tk.
        helpers = sys.modules.get("matplotlib._pylab_helpers")
        if helpers is not None:
            try:
                for manager in helpers.Gcf.get_all_fig_managers():
                    window = getattr(manager, "window", None)
                    if isinstance(window, tkinter.Tk):
                        return window
            except Exception:
                pass
        return None

    def pump_windows(self):
        """Tratar os eventos das janelas Tk abertas; False se não houver."""
        root = self._tk_root()
        if root is None:
            return False
        try:
            # Os eventos são da thread: servem todas as janelas Tk abertas.
            root.update()
        except Exception:
            return False
        return True

    def _next_command(self):
        while True:
            try:
                if self.pump_windows():
                    return self.commands.get(timeout=0.02)
                return self.commands.get()
            except queue.Empty:
                continue

    def _flush_periodically(self):
        while True:
            time.sleep(_Output.MAX_DELAY)
            try:
                self.output.flush()
            except Exception:
                pass

    # -- execução -------------------------------------------------------

    def serve(self, run_path=None, step=False, breakpoints=None, count=False, calls=False):
        signal.signal(signal.SIGINT, self.guard.handler)
        self.guard.starting = run_path is not None
        threading.Thread(target=self._read_commands, daemon=True).start()
        threading.Thread(target=self._flush_periodically, daemon=True).start()
        self.channel.send("hello", version=sys.version.split()[0],
                          executable=sys.executable, cwd=os.getcwd())
        first = True
        while True:
            try:
                if first:
                    first = False
                    if run_path:
                        self.run_file(run_path, step=step, breakpoints=breakpoints,
                                      count=count, calls=calls)
                else:
                    self._handle(self._next_command())
            except KeyboardInterrupt:
                # Interrupção que chegou fora do código do estudante.
                pass
            self.guard.take_early()            # já não é para o próximo
            try:
                self.output.flush()
                self._send_variables()
                self.channel.send("ready")
            except KeyboardInterrupt:
                self.channel.send("ready")

    MAX_VARIABLES = 300

    @staticmethod
    def short_repr():
        short = reprlib.Repr()
        short.maxstring = short.maxother = 60
        short.maxlist = short.maxtuple = short.maxset = 8
        short.maxdict = 6
        short.maxlevel = 2
        return short

    def _send_variables(self):
        """Painel de variáveis do editor: nome, tipo e valor resumido, e o
        desenho da memória (modo Caixas)."""
        items = list(self.ns.items())
        self.channel.send("variables", rows=self.variable_rows(items),
                          memory=self.memory_graph([(items, True, self.ns_pairs)]))

    def index_pairs(self, code):
        """Os nomes que ``code`` (o programa, uma função, uma linha da
        consola) usa como índices de listas: ver _index_pairs."""
        key = (code.co_filename, code.co_firstlineno, code.co_name)
        if key not in self._pairs:
            self._pairs[key] = set()
            try:
                self._pairs[key] = self._find_pairs(*key)
            except Exception:        # o desenho fica sem as setas dos índices
                pass
        return self._pairs[key]

    def _find_pairs(self, filename, first_line, name):
        tree = ast.parse("".join(linecache.getlines(filename)))
        if name == "<module>":
            return _index_pairs(tree.body)
        for node in ast.walk(tree):
            if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == name
                    and first_line in [node.lineno] + [d.lineno for d in node.decorator_list]):
                return _index_pairs(node.body)
        return set()

    def visible_variables(self, items, hide_private=True):
        """As variáveis que o painel mostra: sem módulos, sem os nomes do próprio
        Python (__qualname__, no corpo de uma classe) e, no programa principal,
        sem nomes _privados; no máximo MAX_VARIABLES."""
        shown = []
        for name, value in list(items):
            # type() e não isinstance(): este consulta __class__, que uma
            # classe do estudante pode ter estragado (__getattribute__).
            if name.startswith("_" if hide_private else "__") and (
                    hide_private or name.endswith("__")) or \
                    issubclass(type(value), types.ModuleType):
                continue
            shown.append((name, value))
            if len(shown) >= self.MAX_VARIABLES:
                break
        return shown

    @staticmethod
    def value_text(name, value, short):
        try:
            if inspect.isfunction(value) or inspect.isbuiltin(value):
                return f"{name}{inspect.signature(value)}"
            if isinstance(value, type):
                return f"class {value.__name__}"
            return short.repr(value)
        except Exception:
            return "?"

    def variable_rows(self, items, hide_private=True):
        short = self.short_repr()
        return [[name, type(value).__name__, self.value_text(name, value, short)]
                for name, value in self.visible_variables(items, hide_private)]

    # Modo Caixas: limites do desenho (o resto fica resumido em «… mais N»).
    MAX_OBJECTS = 40
    MAX_ITEMS = 12

    @staticmethod
    def _boxed(value):
        """Listas, tuplos, dicionários, conjuntos e objetos das classes do
        estudante têm caixa própria (com setas); o resto (números, textos,
        None, funções…) fica escrito dentro da caixa de quem o refere."""
        try:
            if isinstance(value, (list, tuple, dict, set, frozenset)):
                return True
            if isinstance(value, type) or not hasattr(value, "__dict__"):
                return False
        except Exception:          # um __getattribute__ do estudante com erros
            return False
        module_name = getattr(type(value), "__module__", None)
        if module_name == "__main__":
            return True
        filename = getattr(sys.modules.get(module_name), "__file__", None)
        return bool(filename) and filename != _OWN_CODE_FILE and not _is_library_file(filename)

    def memory_graph(self, scopes):
        try:
            return self._memory_graph(scopes)
        except Exception:          # o desenho nunca impede o resto de funcionar
            return None

    def _memory_graph(self, scopes):
        """Desenho da memória: para cada âmbito (lista de (nome, valor) e se
        esconde os _privados), as variáveis visíveis, e os objetos a que se
        chega a partir delas, identificados pelo id.

        Cada valor é {"v": texto} (escrito no sítio) ou {"id": ...} (seta para
        um objeto). Os objetos vêm pela ordem em que se encontram (primeiro os
        das variáveis), o que dá a disposição em colunas do editor.
        """
        short = self.short_repr()
        objects = {}
        order = []
        pending = collections.deque()

        def ref(value, name=""):
            try:
                if inspect.isfunction(value) or inspect.isbuiltin(value):
                    return {"v": self.value_text(name, value, short), "k": "def"}
                if isinstance(value, type):
                    return {"v": self.value_text(name, value, short), "k": "class"}
            except Exception:
                return {"v": "?"}
            if self._boxed(value):
                key = str(id(value))
                if key in objects:
                    return {"id": key}
                if len(objects) < self.MAX_OBJECTS:
                    objects[key] = None          # reservado; preenchido abaixo
                    order.append(key)
                    pending.append((key, value))
                    return {"id": key}
            return {"v": self.value_text(name, value, short)}

        frames = []
        for items, hide_private, *rest in scopes:
            frames.append([[name, ref(value, name)]
                           for name, value in self.visible_variables(items, hide_private)])
        limit = self.MAX_ITEMS
        while pending:
            key, value = pending.popleft()
            entry = {"type": type(value).__name__}
            try:
                if isinstance(value, dict):
                    pairs = list(itertools.islice(value.items(), limit))
                    entry["kind"] = "dict"
                    entry["items"] = [[ref(k), ref(v)] for k, v in pairs]
                    total = len(value)
                elif isinstance(value, (list, tuple)):
                    entry["kind"] = "list"
                    entry["items"] = [ref(v) for v in value[:limit]]
                    total = len(value)
                elif isinstance(value, (set, frozenset)):
                    entry["kind"] = "set"
                    entry["items"] = [ref(v) for v in itertools.islice(value, limit)]
                    total = len(value)
                else:
                    attributes = [(n, v) for n, v in vars(value).items()
                                  if not (n.startswith("__") and n.endswith("__"))]
                    entry["kind"] = "object"
                    entry["items"] = [[n, ref(v, n)] for n, v in attributes[:limit]]
                    total = len(attributes)
            except Exception:        # um objeto estranho não estraga o desenho
                entry = {"type": type(value).__name__, "kind": "list", "items": []}
                total = 0
            if total > len(entry["items"]):
                entry["more"] = total - len(entry["items"])
            objects[key] = entry
        graph = {"frames": frames, "objects": [[key, objects[key]] for key in order]}
        # Os índices: [lista, nome, valor] de cada âmbito (v[i] com i = 2).
        indices = []
        for items, hide_private, *rest in scopes:
            found = []
            values = dict(items)
            for index, name in sorted(rest[0] if rest else ()):
                number, sequence = values.get(index), values.get(name)
                if (type(number) is int and isinstance(sequence, (list, tuple))
                        and 0 <= number <= len(sequence)
                        and objects.get(str(id(sequence))) is not None):
                    found.append([str(id(sequence)), index, number])
            indices.append(found)
        if any(indices):
            graph["indices"] = indices
        return graph

    def _handle(self, message):
        cmd = message.get("cmd")
        if cmd == "exec":
            self.exec_source(message.get("src", ""), calls=bool(message.get("calls")))
        elif cmd == "run":
            self.run_file(message["path"])

    def run_file(self, path, step=False, breakpoints=None, count=False, calls=False):
        path = os.path.abspath(path)
        folder = os.path.dirname(path)
        os.chdir(folder)
        sys.path[0] = folder
        self._forget_shadowed(folder)
        sys.argv = [path]
        self.ns = self._new_main(path)
        self.ns_pairs = set()
        tracer = None
        start = time.perf_counter()
        try:
            with open(path, "rb") as f:
                source = f.read()
            code = compile(source, path, "exec", dont_inherit=True)
        except (SyntaxError, ValueError, OSError) as exc:
            self.show_exception(exc)
            status = "error"
        else:
            if step:
                tracer = _Stepper(self, folder, breakpoints)
            elif count or calls:
                tracer = _RunTracer(folder, count=count,
                                    calls=_CallTree(self) if calls else None)
            self.ns_pairs = set(self.index_pairs(code))
            status = self._run_user(code, shell=False, tracer=tracer)
        if status == "ok":
            hidden = self._hidden_figures()
            if hidden:
                self.output.flush()
                self.channel.send("hint", key="figures", n=hidden)
        # Faixa de fim de programa no editor: estado e duração.
        self.output.flush()
        if getattr(tracer, "calls", None) is not None:
            self.channel.send("calltree", **tracer.calls.take())
        self.channel.send("finished", status=status,
                          seconds=round(time.perf_counter() - start, 3))
        if getattr(tracer, "count", False):
            self.channel.send("counts", files=tracer.report(path))

    def exec_source(self, src, calls=False):
        self._counter += 1
        filename = f"<consola-{self._counter}>"
        lines = src.splitlines(keepends=True)
        linecache.cache[filename] = (len(src), None, lines, filename)
        try:
            code = compile(src, filename, "single", dont_inherit=True)
        except SyntaxError:
            code = None
        except (ValueError, OverflowError) as exc:
            self.show_exception(exc)
            return
        if code is None:
            # Várias instruções coladas de uma vez: executar como um bloco.
            try:
                code = compile(src + "\n", filename, "exec", dont_inherit=True)
            except (SyntaxError, ValueError, OverflowError) as exc:
                self.show_exception(exc)
                return
        before = self._mark_figures()
        self.ns_pairs |= self.index_pairs(code)
        # Vista «Chamadas» aberta: a árvore das chamadas desta instrução.
        tracer = _RunTracer(os.getcwd(), calls=_CallTree(self), console=True) if calls else None
        self._run_user(code, shell=True, tracer=tracer)
        if tracer is not None:
            self.output.flush()
            self.channel.send("calltree", console=True, **tracer.calls.take())
        self._show_console_figures(before)

    # -- matplotlib -----------------------------------------------------
    #
    # Num programa (Executar), o matplotlib funciona como no terminal:
    # plt.show() abre as janelas e espera que sejam fechadas. Na consola,
    # funciona como no IPython: os gráficos aparecem logo e a consola
    # continua disponível, com as janelas a responder (pump_windows).

    @staticmethod
    def _figure_managers():
        if "matplotlib.pyplot" not in sys.modules:
            return {}
        try:
            helpers = sys.modules["matplotlib._pylab_helpers"]
            return dict(helpers.Gcf.figs)
        except Exception:
            return {}

    def _mark_figures(self):
        """Antes de um comando da consola: os gráficos que já existiam.

        Os que estão escondidos ficam marcados como atualizados, para se
        saber depois se o comando lhes mexeu (por exemplo, plt.plot)."""
        managers = self._figure_managers()
        for manager in managers.values():
            try:
                if manager.window.wm_state() == "withdrawn":
                    manager.canvas.figure.stale = False
            except Exception:
                pass
        return set(managers)

    def _show_console_figures(self, before):
        plt = sys.modules.get("matplotlib.pyplot")
        if plt is None:
            return
        try:
            if not plt.isinteractive():
                plt.ion()
            for number, manager in self._figure_managers().items():
                window = getattr(manager, "window", None)
                hidden = window is not None and window.wm_state() == "withdrawn"
                if number not in before or (hidden and manager.canvas.figure.stale):
                    manager.show()
        except Exception:
            pass

    def _hidden_figures(self):
        """Gráficos criados mas nunca mostrados (falta o plt.show())."""
        hidden = 0
        try:
            for manager in self._figure_managers().values():
                window = getattr(manager, "window", None)
                if window is not None and window.wm_state() == "withdrawn":
                    hidden += 1
        except Exception:
            return 0
        return hidden

    def _run_user(self, code, shell, tracer=None):
        """Executa código do estudante; devolve "ok", "error" ou "stopped"."""
        try:
            self.guard.arm(True)
            try:
                if tracer is not None:
                    sys.settrace(tracer.trace)
                exec(code, self.ns)
            finally:
                sys.settrace(None)
                self.guard.arm(False)
                self._flush_files()
        except SystemExit as exc:
            if shell:
                # exit() no interpretador: o editor reinicia-o.
                self.output.flush()
                os._exit(0)
            self._report_exit(exc.code)
            return "ok" if exc.code in (None, 0) else "error"
        except KeyboardInterrupt as exc:
            self.show_exception(exc)
            return "stopped"
        except BaseException as exc:
            self.show_exception(exc)
            return "error"
        return "ok"

    @staticmethod
    def _flush_files():
        """Grava o que o programa escreveu em ficheiros que ficaram sem close().

        Num terminal, o Python grava-os ao terminar. Aqui o processo continua
        aberto (a consola usa as variáveis do programa) e é terminado à força na
        execução seguinte: o texto perdia-se. Os ficheiros ficam abertos."""
        for obj in gc.get_objects():
            if issubclass(type(obj), (io.TextIOWrapper, io.BufferedWriter, io.BufferedRandom)):
                try:
                    if not obj.closed and obj.writable():
                        obj.flush()
                except Exception:        # disco cheio, pipe fechado, objeto incompleto
                    pass

    def _report_exit(self, code):
        # Como o Python: sys.exit("mensagem") mostra a mensagem;
        # códigos numéricos (unittest.main(), sys.exit(1)) não mostram nada.
        if code is not None and not isinstance(code, int):
            sys.stderr.write(f"{code}\n")

    def show_exception(self, exc):
        tb = exc.__traceback__
        while tb is not None and tb.tb_frame.f_code.co_filename == _OWN_CODE_FILE:
            tb = tb.tb_next
        if isinstance(exc, KeyboardInterrupt):
            _drop_library_tail(tb)
        exc.__traceback__ = tb
        text = "".join(traceback.format_exception(exc))
        sys.stderr.write(text)
        if not isinstance(exc, KeyboardInterrupt):
            # O editor junta uma dica, na língua do estudante (explain_exception).
            self.output.flush()
            self.channel.send("exception", **self._exception_info(exc, tb))

    def _exception_info(self, exc, tb):
        try:
            message = str(exc)
        except Exception:          # um __str__ do estudante com erros
            message = ""
        info = {"type": type(exc).__name__, "message": message}
        if isinstance(exc, SyntaxError):
            info["message"] = exc.msg or ""
        name = getattr(exc, "name", None)
        if isinstance(name, str):
            info["name"] = name
        filename = getattr(exc, "filename", None)
        if isinstance(filename, str):
            info["filename"] = filename
        candidates = []
        try:
            if isinstance(exc, NameError) and name:
                frame = tb.tb_frame if tb else None
                while tb is not None:
                    frame = tb.tb_frame
                    tb = tb.tb_next
                scope = dict(self.ns)
                if frame is not None:
                    scope.update(frame.f_globals)
                    scope.update(frame.f_locals)
                candidates = list(scope) + dir(builtins)
            elif isinstance(exc, AttributeError) and name and getattr(exc, "obj", None) is not None:
                info["object_type"] = type(exc.obj).__name__
                candidates = dir(exc.obj)
        except Exception:
            candidates = []
        if candidates and name:
            close = difflib.get_close_matches(name, [c for c in candidates if c != name],
                                              n=1, cutoff=0.7)
            if close:
                info["suggestion"] = close[0]
        return info


class _Tracer:
    """Base de _Stepper e _RunTracer: os ficheiros do estudante são os da
    pasta do programa (sem a biblioteca padrão, os pacotes e os ambientes)."""

    def __init__(self, folder, console=False):
        # Na raiz de um disco ("E:\\"), o caminho já acaba com o separador.
        self.folder = os.path.normcase(os.path.abspath(folder)).rstrip(os.sep) + os.sep
        self.console = console     # o código escrito na consola também conta
        self._user = {}

    def is_user_file(self, filename):
        known = self._user.get(filename)
        if known is None:
            known = self.console and filename.startswith("<consola-")
            if filename != _OWN_CODE_FILE and not filename.startswith("<"):
                name = os.path.normcase(os.path.abspath(filename))
                inside = name[len(self.folder):].split(os.sep)
                known = (name.startswith(self.folder)
                         and not _is_library_file(name)
                         and ".venv" not in inside and "venv" not in inside)
            self._user[filename] = known
        return known


class _CallTree:
    """A árvore das chamadas das funções do estudante (vista «Chamadas»): quem
    chamou quem, com que argumentos, e o que cada uma devolveu.

    Vai sendo enviada aos bocados (take): no passo a passo, com cada paragem;
    numa execução, no fim. Só as primeiras MAX_CALLS chamadas; as outras
    contam-se em ``more``."""

    MAX_CALLS = 500
    _GENERATOR_FLAGS = 0x20 | 0x80 | 0x200
    _OPTIMIZED = 0x1           # CO_OPTIMIZED: uma função (não um módulo ou uma classe)

    def __init__(self, helper):
        self.short = reprlib.Repr()
        self.short.maxstring = self.short.maxother = 16
        self.short.maxlist = self.short.maxtuple = self.short.maxset = 4
        self.short.maxdict = 3
        self.short.maxlevel = 1
        self.open = {}             # frame -> número do nó (-1: ficou de fora)
        self.total = 0
        self.more = 0
        self.new = []              # os nós ainda por enviar
        self.done = []             # [nó, valor devolvido ou None (erro)] por enviar

    @staticmethod
    def _clip(text, limit):
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def _repr(self, value, limit):
        try:
            return self._clip(self.short.repr(value), limit)
        except Exception:
            return "?"

    def call(self, frame, is_user_file):
        code = frame.f_code
        if (code.co_name.startswith("<") or not code.co_flags & self._OPTIMIZED
                or code.co_flags & self._GENERATOR_FLAGS):
            return
        parent = None
        back = frame.f_back
        while back is not None:
            if back in self.open:
                parent = self.open[back]
                break
            back = back.f_back
        if self.total >= self.MAX_CALLS or parent == -1:
            self.more += 1
            self.open[frame] = -1
            return
        number = self.total
        self.total += 1
        self.open[frame] = number
        # Clicar no nó mostra a linha que fez a chamada (ou o def).
        caller = frame.f_back
        if caller is not None and is_user_file(caller.f_code.co_filename):
            filename, line = caller.f_code.co_filename, caller.f_lineno
        else:
            filename, line = code.co_filename, code.co_firstlineno
        count = code.co_argcount + code.co_kwonlyargcount
        count += bool(code.co_flags & 0x4) + bool(code.co_flags & 0x8)
        names = code.co_varnames[:count]
        if names and names[0] in ("self", "cls"):
            names = names[1:]
        values = frame.f_locals
        args = ", ".join(self._repr(values[n], 40) if n in values else "?" for n in names)
        name = code.co_name
        if name == "__init__" and "self" in values:
            name = type(values["self"]).__name__      # Conta(10), como no código
        self.new.append({"id": number, "parent": parent, "name": name,
                         "args": self._clip(args, 40), "line": line,
                         "file": filename if filename.startswith("<")
                         else os.path.abspath(filename)})

    def ret(self, frame, value, raised):
        number = self.open.pop(frame, None)
        if number is None or number < 0:
            return
        if raised:
            self.done.append([number, None])
        elif frame.f_code.co_name == "__init__":
            self.done.append([number, ""])
        else:
            self.done.append([number, self._repr(value, 24)])

    def active(self, frame):
        """Os nós das chamadas em curso, da mais antiga à atual."""
        numbers = []
        while frame is not None:
            number = self.open.get(frame)
            if number is not None and number >= 0:
                numbers.append(number)
            frame = frame.f_back
        return numbers[::-1]

    def take(self):
        update = {"calls": self.new, "returns": self.done, "more": self.more}
        self.new, self.done = [], []
        return update


class _RunTracer(_Tracer):
    """Executar com Contar (quantas vezes correu cada linha) e/ou com a árvore
    das chamadas. Sem Contar, as linhas não são seguidas (é mais rápido),
    exceto depois de uma exceção, para saber se foi apanhada."""

    def __init__(self, folder, count=False, calls=None, console=False):
        super().__init__(folder, console)
        self.count = count
        self.calls = calls
        self.counts = {}           # ficheiro -> {linha: vezes}
        self._raising = None

    def trace(self, frame, event, arg):
        if event == "call" and self.is_user_file(frame.f_code.co_filename):
            if self.calls is not None:
                self.calls.call(frame, self.is_user_file)
            if self.count:
                self.counts.setdefault(frame.f_code.co_filename, {})
            else:
                frame.f_trace_lines = False
            return self.local
        return None

    def local(self, frame, event, arg):
        if event == "line":
            if self._raising is frame:      # a exceção foi apanhada (try/except)
                self._raising = None
                frame.f_trace_lines = self.count
            if self.count:
                lines = self.counts[frame.f_code.co_filename]
                lines[frame.f_lineno] = lines.get(frame.f_lineno, 0) + 1
        elif event == "exception":
            self._raising = frame
            frame.f_trace_lines = True
        elif event == "return":
            raised = self._raising is frame
            if raised:
                self._raising = None
            if self.calls is not None:
                self.calls.ret(frame, arg, raised)
        return self.local

    def report(self, main_path):
        """{ficheiro: {"counts": [[linha, vezes]], "lines": [linhas que podiam
        correr]}}: as que podiam e não correram ficam com 0 no editor."""
        files = {}
        for filename in set(self.counts) | {main_path}:
            counts = self.counts.get(filename, {})
            try:
                lines = sorted(self.code_lines(filename))
            except Exception:
                lines = []
            files[os.path.abspath(filename)] = {"counts": sorted(counts.items()),
                                                "lines": lines}
        return files

    @staticmethod
    def code_lines(filename):
        with open(filename, "rb") as f:
            pending = [compile(f.read(), filename, "exec", dont_inherit=True)]
        lines = set()
        while pending:
            code = pending.pop()
            lines.update(line for start, line in dis.findlinestarts(code) if line)
            pending.extend(c for c in code.co_consts if isinstance(c, types.CodeType))
        return lines


class _Stepper(_Tracer):
    """Executar passo a passo: pára antes de cada linha do código do estudante.

    É a função de rastreio (sys.settrace) do programa. Só segue os ficheiros da
    pasta do programa; a biblioteca padrão e os pacotes correm sem paragens. Em
    cada paragem envia "paused" (linha, funções em curso e as suas variáveis) e
    espera pelo "step" do editor, com o modo do passo seguinte:

    - "into": a próxima linha, mesmo dentro de uma função chamada;
    - "over": a próxima linha desta função (as chamadas correm sem parar;
      não tem botão no editor);
    - "out": a primeira linha depois de esta função terminar;
    - "continue": até ao próximo ponto de paragem ou ao fim.
    """

    MAX_FRAMES = 30
    _GENERATOR_FLAGS = 0x20 | 0x80 | 0x200   # CO_GENERATOR, CO_COROUTINE, CO_ASYNC_GENERATOR

    def __init__(self, helper, folder, breakpoints=None):
        super().__init__(folder)
        self.helper = helper
        self.depth = 0
        self.breakpoints = {}
        self._set_breakpoints(breakpoints)
        # Com pontos de paragem, o programa corre logo até ao primeiro.
        self.mode = "continue" if self.breakpoints else "into"
        self.returned = None
        self._raising = None
        self.calls = _CallTree(helper)

    def trace(self, frame, event, arg):
        if event == "call" and self.is_user_file(frame.f_code.co_filename):
            self.calls.call(frame, self.is_user_file)
            return self.local
        return None

    def local(self, frame, event, arg):
        if event == "line":
            if self._raising is frame:      # a exceção foi apanhada (try/except)
                self._raising = None
            if self._should_pause(frame):
                self._pause(frame)
        elif event == "exception":
            self._raising = frame
        elif event == "return":
            code = frame.f_code
            self.calls.ret(frame, arg, self._raising is frame)
            if self._raising is frame:
                self._raising = None
            elif not (code.co_name.startswith("<") or code.co_name == "__init__"
                      or code.co_flags & self._GENERATOR_FLAGS
                      or "__qualname__" in frame.f_locals):   # corpo de uma classe
                self.returned = (code.co_name, arg)
        return self.local

    @staticmethod
    def _depth(frame):
        depth = 0
        while frame is not None:
            depth += 1
            frame = frame.f_back
        return depth

    def _should_pause(self, frame):
        filename = os.path.normcase(os.path.abspath(frame.f_code.co_filename))
        if frame.f_lineno in self.breakpoints.get(filename, ()):
            return True
        if self.mode == "into":
            return True
        if self.mode == "over":
            return self._depth(frame) <= self.depth
        if self.mode == "out":
            return self._depth(frame) < self.depth
        return False

    def _frames(self, frame):
        """As funções em curso no código do estudante, da mais antiga à atual,
        e quantas ficaram de fora: numa recursão funda, só a primeira (o
        programa principal) e as MAX_FRAMES - 1 mais recentes."""
        chain = []
        while frame is not None:
            if self.is_user_file(frame.f_code.co_filename):
                chain.append(frame)
            frame = frame.f_back
        chain.reverse()
        hidden = max(0, len(chain) - self.MAX_FRAMES)
        if hidden:
            chain = chain[:1] + chain[hidden + 1:]
        frames = []
        scopes = []
        for frame in chain:
            code = frame.f_code
            module = code.co_name == "<module>"
            items = list((frame.f_globals if module else frame.f_locals).items())
            frames.append({"name": "" if module else code.co_name,
                           "file": os.path.abspath(code.co_filename),
                           "line": frame.f_lineno,
                           "rows": self.helper.variable_rows(items, hide_private=module)})
            scopes.append((items, module, self.helper.index_pairs(code)))
        return frames, hidden, self.helper.memory_graph(scopes)

    def _pause(self, frame):
        helper = self.helper
        frames, hidden, memory = self._frames(frame)
        message = {"file": os.path.abspath(frame.f_code.co_filename),
                   "line": frame.f_lineno, "frames": frames, "memory": memory,
                   "tree": dict(self.calls.take(), active=self.calls.active(frame))}
        if hidden:
            message["hidden"] = hidden
        if self.returned is not None:
            name, value = self.returned
            self.returned = None
            try:
                shown = helper.short_repr().repr(value)
            except Exception:
                shown = "?"
            message["returned"] = [name, shown]
        command = None
        with helper.guard:
            helper.output.flush()
            helper.channel.send("paused", **message)
            # Como no input(): Parar deixa a interrupção pendente e o ``with``
            # levanta KeyboardInterrupt à saída.
            while not helper.guard.pending:
                try:
                    timeout = 0.02 if helper.pump_windows() else 0.05
                    command = helper.steps.get(timeout=timeout)
                    break
                except queue.Empty:
                    continue
        if command is not None:
            self.mode = command.get("mode", "into")
            self.depth = self._depth(frame)
            self._set_breakpoints(command.get("breakpoints"))

    def _set_breakpoints(self, breakpoints):
        self.breakpoints = {os.path.normcase(os.path.abspath(path)): set(lines)
                            for path, lines in (breakpoints or {}).items()
                            if lines and self.is_user_file(path) and os.path.isfile(path)}


_LIBRARY_DIRS = tuple(
    os.path.normcase(os.path.abspath(path))
    for path in {sysconfig.get_paths().get("stdlib"), sysconfig.get_paths().get("platstdlib")}
    if path)


def _is_library_file(filename):
    name = os.path.normcase(os.path.abspath(filename))
    return name.startswith(_LIBRARY_DIRS) or "site-packages" in name


def _index_pairs(statements):
    """Pares (índice, lista) dos nomes que o código usa como índices de listas:
    ``v[i]``, ``v[i + 1]``, ``v[lo:hi]``, ``for i in range(len(v))``,
    ``for i, x in enumerate(v)``, ``hi = len(v) - 1`` e, a partir destes,
    ``mid = (lo + hi) // 2`` (lo e hi também), ``j = i + 1`` e ``while i < n``.

    Só olha para ``statements`` (sem entrar noutras funções). O desenho só usa
    um par quando, nesse momento, o índice é um número dentro da lista."""
    pairs = set()
    links = []          # (alvo ou None, nomes, listas de len()) a propagar

    def simple(expr):
        """Os nomes e as listas de len() de uma conta simples (nomes,
        números, + - * // %, len, min, max); None se não for simples."""
        if isinstance(expr, ast.Name):
            return {expr.id}, set()
        if isinstance(expr, ast.Constant) and type(expr.value) is int:
            return set(), set()
        if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, (ast.USub, ast.UAdd)):
            return simple(expr.operand)
        if isinstance(expr, ast.BinOp) and isinstance(
                expr.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod)):
            left, right = simple(expr.left), simple(expr.right)
            if left is None or right is None:
                return None
            return left[0] | right[0], left[1] | right[1]
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and not expr.keywords:
            if (expr.func.id == "len" and len(expr.args) == 1
                    and isinstance(expr.args[0], ast.Name)):
                return set(), {expr.args[0].id}
            if expr.func.id in ("min", "max") and expr.args:
                parts = [simple(a) for a in expr.args]
                if None in parts:
                    return None
                return (set().union(*(p[0] for p in parts)),
                        set().union(*(p[1] for p in parts)))
        return None

    def assigned(target, value):
        if isinstance(target, ast.Name):
            found = simple(value)
            if found is not None:
                links.append((target.id, found[0], found[1]))
        elif (isinstance(target, ast.Tuple) and isinstance(value, ast.Tuple)
              and len(target.elts) == len(value.elts)):
            for t, v in zip(target.elts, value.elts):
                assigned(t, v)

    stack = list(statements)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            index = node.slice
            parts = ((index.lower, index.upper, index.step) if isinstance(index, ast.Slice)
                     else (index,))
            for part in parts:
                found = simple(part) if part is not None else None
                if found is not None:
                    pairs.update((name, node.value.id) for name in found[0])
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                assigned(target, node.value)
        elif isinstance(node, ast.For) and isinstance(node.iter, ast.Call) \
                and isinstance(node.iter.func, ast.Name):
            call, target = node.iter, node.target
            if call.func.id == "range" and isinstance(target, ast.Name):
                parts = [simple(a) for a in call.args]
                if parts and None not in parts:
                    # for i in range(a, len(v)): i é um índice de v (como em
                    # i = a … len(v)); para propagar, como uma atribuição.
                    links.append((target.id, set().union(*(p[0] for p in parts)),
                                  set().union(*(p[1] for p in parts))))
            elif (call.func.id == "enumerate" and call.args
                  and isinstance(call.args[0], ast.Name)
                  and isinstance(target, ast.Tuple) and target.elts
                  and isinstance(target.elts[0], ast.Name)):
                pairs.add((target.elts[0].id, call.args[0].id))
        elif isinstance(node, ast.Compare) and len(node.comparators) == 1:
            parts = [simple(node.left), simple(node.comparators[0])]
            if None not in parts:
                links.append((None, parts[0][0] | parts[1][0], parts[0][1] | parts[1][1]))
        stack.extend(ast.iter_child_nodes(node))

    for target, names, lists in links:
        for name in lists:
            if target is not None:
                pairs.add((target, name))
            pairs.update((other, name) for other in names)
    changed = True
    while changed:
        changed = False
        for target, names, lists in links:
            known = {}
            for index, name in pairs:
                known.setdefault(index, set()).add(name)
            group = set(names) if target is None else set(names) | {target}
            if target is None:
                found = set().union(*(known.get(n, set()) for n in group))
            else:
                # Para trás (mid = (lo + hi) // 2: lo e hi também) e para a
                # frente só quando todos os nomes o são (j = i + 1).
                found = set(known.get(target, set()))
                if names:
                    found |= set.intersection(*(known.get(n, set()) for n in names))
            for name in found:
                for other in group:
                    if (other, name) not in pairs:
                        pairs.add((other, name))
                        changed = True
    return pairs


def _drop_library_tail(tb):
    """Ao parar um programa (Parar), cortar as linhas finais dentro das
    bibliotecas (por exemplo, o mainloop do tkinter): o traceback termina na
    última linha do código do estudante."""
    last_user = None
    node = tb
    while node is not None:
        filename = node.tb_frame.f_code.co_filename
        # As linhas do próprio editor (o manipulador do sinal) também se escondem.
        if filename != _OWN_CODE_FILE and not _is_library_file(filename):
            last_user = node
        node = node.tb_next
    if last_user is not None:
        last_user.tb_next = None


def _helper_main(args):
    run_path = None
    if len(args) >= 2 and args[0] == RUN_FLAG:
        run_path = args[1]
    step = STEP_FLAG in args[2:]
    count = COUNT_FLAG in args[2:]
    calls = CALLS_FLAG in args[2:]
    breakpoints = None
    if step and len(args) > args.index(STEP_FLAG) + 1:
        # Os pontos de paragem iniciais: {ficheiro: [linhas]} em JSON.
        try:
            breakpoints = json.loads(args[args.index(STEP_FLAG) + 1])
        except ValueError:
            breakpoints = None
    _Helper().serve(run_path, step=step, breakpoints=breakpoints, count=count,
                    calls=calls)


if __name__ == "__main__" and sys.argv[1:2] == [HELPER_FLAG]:
    _helper_main(sys.argv[2:])
    raise SystemExit


# --- src/translations.py ---
# -- traduções (chave: inglês) -----------------------------------------------

TRANSLATIONS = {
    "Start at the first line": {
        'pt': "Parar na primeira linha",
        'es': "Detenerse en la primera línea",
        'fr': "S’arrêter à la première ligne",
        'de': "In der ersten Zeile anhalten",
    },
    "In the console": {
        'pt': "Na consola",
        'es': "En la consola",
        'fr': "Dans la console",
        'de': "In der Konsole",
    },
    "Show code and boxes": {
        'pt': "Ver o código e as Caixas",
        'es': "Ver código y cajas",
        'fr': "Afficher le code et les boîtes",
        'de': "Code und Boxen zeigen",
    },
    "Space": {
        'pt': "Espaço",
        'es': "Espacio",
        'fr': "Espace",
        'de': "Leertaste",
    },
    "{main} or {other}": {
        'pt': "{main} ou {other}",
        'es': "{main} o {other}",
        'fr': "{main} ou {other}",
        'de': "{main} oder {other}",
    },
    'Open files': {
        'pt': 'Ficheiros abertos',
        'es': 'Archivos abiertos',
        'fr': 'Fichiers ouverts',
        'de': 'Geöffnete Dateien',
    },
    'Open worksheets folder…': {
        'pt': 'Abrir pasta de fichas…',
        'es': 'Abrir carpeta de fichas…',
        'fr': 'Ouvrir le dossier des fiches…',
        'de': 'Arbeitsblattordner öffnen…',
    },
    'Extract the ZIP. Choose the folder with the weeks, separate from your work.': {
        'pt': 'Extrai o ZIP. Escolhe a pasta que contém as semanas. Guarda o teu trabalho noutra pasta.',
        'es': 'Extrae el ZIP. Elige la carpeta de las semanas. Guarda tu trabajo en otra carpeta.',
        'fr': 'Décompresse le ZIP. Choisis le dossier des semaines. Garde ton travail dans un autre dossier.',
        'de': 'Entpacke die ZIP-Datei. Wähle den Ordner mit den Wochen. Speichere deine Arbeit in einem anderen Ordner.',
    },
    'Check packages again with F7.': {
        'pt': 'Volta a verificar os pacotes com F7.',
        'es': 'Vuelve a comprobar los paquetes con F7.',
        'fr': 'Vérifie à nouveau les paquets avec F7.',
        'de': 'Prüfe die Pakete erneut mit F7.',
    },
    'Copy test command': {
        'pt': 'Copiar comando de testes',
        'es': 'Copiar comando de pruebas',
        'fr': 'Copier la commande de test',
        'de': 'Testbefehl kopieren',
    },
    'Check packages': {
        'pt': 'Verificar pacotes',
        'es': 'Comprobar paquetes',
        'fr': 'Vérifier les paquets',
        'de': 'Pakete prüfen',
    },
    'Start the worksheet first.': {
        'pt': 'Seleciona primeiro «Começar» na ficha.',
        'es': 'Inicia primero la ficha.',
        'fr': 'Commence par ouvrir la fiche.',
        'de': 'Starte zuerst das Arbeitsblatt.',
    },
    'Which tests do you want to run?': {
        'pt': 'Que testes queres executar?',
        'es': '¿Qué pruebas quieres ejecutar?',
        'fr': 'Quels tests veux-tu lancer ?',
        'de': 'Welche Tests möchtest du ausführen?',
    },
    'Error collecting tests. Check the files above.': {
        'pt': 'Erro ao recolher os testes. Verifica os ficheiros indicados acima.',
        'es': 'Error al recoger las pruebas. Comprueba los archivos indicados.',
        'fr': 'Erreur de collecte des tests. Vérifie les fichiers indiqués.',
        'de': 'Fehler beim Sammeln der Tests. Prüfe die angegebenen Dateien.',
    },
    'No tests passed.': {
        'pt': 'Nenhum teste passou.',
        'es': 'No se aprobó ninguna prueba.',
        'fr': 'Aucun test réussi.',
        'de': 'Kein Test bestanden.',
    },
    'New tests saved separately in {path}. Your file was kept.': {
        'pt': 'Os novos testes ficaram em {path}. Mantivemos o teu ficheiro.',
        'es': 'Nuevas pruebas en {path}. Se conservó tu archivo.',
        'fr': 'Nouveaux tests dans {path}. Ton fichier est conservé.',
        'de': 'Neue Tests in {path}. Deine Datei bleibt erhalten.',
    },
    'Another window changed the same answers. Replace those changes?': {
        'pt': 'Outra janela alterou as mesmas respostas. Queres substituir essas alterações?',
        'es': 'Otra ventana cambió las mismas respuestas. ¿Reemplazar esos cambios?',
        'fr': 'Une autre fenêtre a modifié les mêmes réponses. Remplacer ces modifications ?',
        'de': 'Ein anderes Fenster hat dieselben Antworten geändert. Änderungen ersetzen?',
    },
    'Add a breakpoint on line {line}': {
        'pt': 'Pôr um ponto de paragem na linha {line}',
        'es': 'Poner un punto de parada en la línea {line}',
        'fr': 'Ajouter un point d’arrêt à la ligne {line}',
        'de': 'Haltepunkt in Zeile {line} setzen',
    },
    'Remove the breakpoint on line {line}': {
        'pt': 'Tirar o ponto de paragem da linha {line}',
        'es': 'Quitar el punto de parada de la línea {line}',
        'fr': 'Enlever le point d’arrêt de la ligne {line}',
        'de': 'Haltepunkt in Zeile {line} entfernen',
    },
    'Remove the breakpoints in this file': {
        'pt': 'Tirar os pontos de paragem deste ficheiro',
        'es': 'Quitar los puntos de parada de este archivo',
        'fr': 'Enlever les points d’arrêt de ce fichier',
        'de': 'Haltepunkte in dieser Datei entfernen',
    },
    'Remove all breakpoints (all files)': {
        'pt': 'Tirar todos os pontos de paragem (todos os ficheiros)',
        'es': 'Quitar todos los puntos de parada (todos los archivos)',
        'fr': 'Enlever tous les points d’arrêt (tous les fichiers)',
        'de': 'Alle Haltepunkte entfernen (alle Dateien)',
    },
    'Next step': {
        'pt': 'Passo seguinte',
        'es': 'Paso siguiente',
        'fr': 'Pas suivant',
        'de': 'Nächster Schritt',
    },
    'To the end of the function': {
        'pt': 'Até ao fim da função',
        'es': 'Hasta el final de la función',
        'fr': 'Jusqu’à la fin de la fonction',
        'de': 'Bis zum Ende der Funktion',
    },
    'Run the marked line. If it calls a function you wrote, the next step is inside that function.': {
        'pt': 'Executa a linha marcada. Se ela chamar uma função escrita por ti, o passo seguinte é dentro dessa função.',
        'es': 'Ejecuta la línea marcada. Si llama a una función escrita por usted, el paso siguiente está dentro de esa función.',
        'fr': 'Exécute la ligne marquée. Si elle appelle une fonction que vous avez écrite, le pas suivant est dans cette fonction.',
        'de': 'Führt die markierte Zeile aus. Ruft sie eine selbst geschriebene Funktion auf, ist der nächste Schritt in dieser Funktion.',
    },
    'Run the rest of this function in one go and stop at the line that called it': {
        'pt': 'Corre o resto desta função de uma vez e para na linha que a chamou',
        'es': 'Ejecuta el resto de esta función de una vez y se detiene en la línea que la llamó',
        'fr': 'Exécute le reste de cette fonction d’un coup et s’arrête à la ligne qui l’a appelée',
        'de': 'Führt den Rest dieser Funktion in einem Zug aus und hält in der Zeile an, die sie aufgerufen hat',
    },
    'Step by step': {
        'pt': 'Passo a passo',
        'es': 'Paso a paso',
        'fr': 'Pas à pas',
        'de': 'Schrittweise',
    },
    'Run the open file one line at a time, watching the variables': {
        'pt': 'Executar o ficheiro aberto uma linha de cada vez, a ver as variáveis',
        'es': 'Ejecutar el archivo abierto una línea cada vez, viendo las variables',
        'fr': 'Exécuter le fichier ouvert une ligne à la fois, en suivant les variables',
        'de': 'Die geöffnete Datei Zeile für Zeile ausführen und die Variablen beobachten',
    },
    'Continue': {
        'pt': 'Continuar',
        'es': 'Continuar',
        'fr': 'Continuer',
        'de': 'Fortsetzen',
    },
    'Back': {
        'pt': 'Recuar',
        'es': 'Atrás',
        'fr': 'Reculer',
        'de': 'Zurück',
    },
    'Forward': {
        'pt': 'Avançar',
        'es': 'Adelante',
        'fr': 'Avancer',
        'de': 'Vor',
    },
    'Run until the next breakpoint or the end. Click a line number to add a breakpoint.': {
        'pt': 'Executar até ao próximo ponto de paragem ou até ao fim. Clica no número de uma linha para pôr um ponto de paragem.',
        'es': 'Ejecutar hasta el próximo punto de parada o hasta el final. Haga clic en el número de una línea para poner un punto de parada.',
        'fr': 'Exécuter jusqu’au prochain point d’arrêt ou jusqu’à la fin. Cliquez sur le numéro d’une ligne pour ajouter un point d’arrêt.',
        'de': 'Bis zum nächsten Haltepunkt oder bis zum Ende ausführen. Klicken Sie auf eine Zeilennummer, um einen Haltepunkt zu setzen.',
    },
    'Show the previous step again (the program does not go back)': {
        'pt': 'Voltar a mostrar o passo anterior (o programa não volta atrás)',
        'es': 'Volver a mostrar el paso anterior (el programa no vuelve atrás)',
        'fr': 'Montrer à nouveau le pas précédent (le programme ne revient pas en arrière)',
        'de': 'Den vorherigen Schritt noch einmal zeigen (das Programm geht nicht zurück)',
    },
    'Show the next step you already saw': {
        'pt': 'Mostrar o passo seguinte, que já viste',
        'es': 'Mostrar el paso siguiente, que ya ha visto',
        'fr': 'Montrer le pas suivant, déjà vu',
        'de': 'Den nächsten, schon gesehenen Schritt zeigen',
    },
    'Step {n}': {
        'pt': 'Passo {n}',
        'es': 'Paso {n}',
        'fr': 'Pas {n}',
        'de': 'Schritt {n}',
    },
    'Step {n} of {total}': {
        'pt': 'Passo {n} de {total}',
        'es': 'Paso {n} de {total}',
        'fr': 'Pas {n} sur {total}',
        'de': 'Schritt {n} von {total}',
    },
    'Step {n}: the marked line runs next.': {
        'pt': 'Passo {n}: a linha marcada é a próxima a executar.',
        'es': 'Paso {n}: la línea marcada es la próxima que se ejecuta.',
        'fr': 'Pas {n} : la ligne marquée est la prochaine à exécuter.',
        'de': 'Schritt {n}: Die markierte Zeile wird als Nächstes ausgeführt.',
    },
    'Click a line number to add a breakpoint.': {
        'pt': 'Clica no número de uma linha para pôr um ponto de paragem.',
        'es': 'Haga clic en el número de una línea para poner un punto de parada.',
        'fr': 'Cliquez sur le numéro d’une ligne pour ajouter un point d’arrêt.',
        'de': 'Klicken Sie auf eine Zeilennummer, um einen Haltepunkt zu setzen.',
    },
    'Reviewing step {n} of {total}: the program is still paused at step {total}.': {
        'pt': 'A rever o passo {n} de {total}: o programa continua parado no passo {total}.',
        'es': 'Revisando el paso {n} de {total}: el programa sigue detenido en el paso {total}.',
        'fr': 'Revue du pas {n} sur {total} : le programme reste arrêté au pas {total}.',
        'de': 'Rückblick auf Schritt {n} von {total}: Das Programm hält weiter bei Schritt {total}.',
    },
    '{name}() returned {value}.': {
        'pt': '{name}() devolveu {value}.',
        'es': '{name}() devolvió {value}.',
        'fr': '{name}() a renvoyé {value}.',
        'de': '{name}() hat {value} zurückgegeben.',
    },
    'CALLS': {
        'pt': 'CHAMADAS',
        'es': 'LLAMADAS',
        'fr': 'APPELS',
        'de': 'AUFRUFE',
    },
    'main program': {
        'pt': 'programa principal',
        'es': 'programa principal',
        'fr': 'programme principal',
        'de': 'Hauptprogramm',
    },
    'line {line}': {
        'pt': 'linha {line}',
        'es': 'línea {line}',
        'fr': 'ligne {line}',
        'de': 'Zeile {line}',
    },
    "Worksheets": {
        'pt': "Fichas",
        'es': "Fichas",
        'fr': "Fiches",
        'de': "Arbeitsblätter",
    },
    "The course worksheets": {
        'pt': "Fichas do curso",
        'es': "Fichas del curso",
        'fr': "Fiches du cours",
        'de': "Arbeitsblätter des Kurses",
    },
    "Side by side": {
        'pt': "Lado a lado",
        'es': "En paralelo",
        'fr': "Côte à côte",
        'de': "Nebeneinander",
    },
    "Show in a tab": {
        'pt': "Em separador",
        'es': "En pestaña",
        'fr': "Dans un onglet",
        'de': "Als Tab",
    },
    "Widen the window to see worksheets beside the editor.": {
        'pt': "Alarga a janela para veres as fichas ao lado do editor.",
        'es': "Amplía la ventana para ver las fichas junto al editor.",
        'fr': "Agrandissez la fenêtre pour voir les fiches à côté de l’éditeur.",
        'de': "Verbreitere das Fenster, um die Arbeitsblätter neben dem Editor zu sehen.",
    },
    "All worksheets": {
        'pt': "Todas as fichas",
        'es': "Todas las fichas",
        'fr': "Toutes les fiches",
        'de': "Alle Arbeitsblätter",
    },
    "Start": {
        'pt': "Começar",
        'es': "Empezar",
        'fr': "Commencer",
        'de': "Beginnen",
    },
    "Create the folder of this worksheet in your course folder, with the initial files, and open it": {
        'pt': "Criar a pasta desta ficha na tua pasta do curso, com os ficheiros iniciais, e abri-la",
        'es': "Crear la carpeta de esta ficha en su carpeta de la asignatura, con los archivos iniciales, y abrirla",
        'fr': "Créer le dossier de cette fiche dans votre dossier du cours, avec les fichiers de départ, et l'ouvrir",
        'de': "Den Ordner dieses Arbeitsblatts mit den Startdateien im Kursordner anlegen und öffnen",
    },
    "Update": {
        'pt': "Atualizar",
        'es': "Actualizar",
        'fr': "Actualiser",
        'de': "Aktualisieren",
    },
    "Look for new worksheets": {
        'pt': "Procurar fichas novas",
        'es': "Buscar fichas nuevas",
        'fr': "Chercher de nouvelles fiches",
        'de': "Nach neuen Arbeitsblättern suchen",
    },
    "The worksheets folder was not found: {path}": {
        'pt': "A pasta das fichas não foi encontrada: {path}",
        'es': "No se encontró la carpeta de las fichas: {path}",
        'fr': "Le dossier des fiches est introuvable : {path}",
        'de': "Der Ordner mit den Arbeitsblättern wurde nicht gefunden: {path}",
    },
    "No connection: showing the worksheets saved on {date}.": {
        'pt': "Sem ligação: são mostradas as fichas guardadas em {date}.",
        'es': "Sin conexión: se muestran las fichas guardadas el {date}.",
        'fr': "Pas de connexion : affichage des fiches enregistrées le {date}.",
        'de': "Keine Verbindung: Es werden die am {date} gespeicherten Arbeitsblätter angezeigt.",
    },
    "The worksheets could not be downloaded: {error}": {
        'pt': "Não foi possível descarregar as fichas: {error}",
        'es': "No se pudieron descargar las fichas: {error}",
        'fr': "Impossible de télécharger les fiches : {error}",
        'de': "Die Arbeitsblätter konnten nicht heruntergeladen werden: {error}",
    },
    "Worksheets from:": {
        'pt': "Fichas de:",
        'es': "Fichas de:",
        'fr': "Fiches de :",
        'de': "Arbeitsblätter aus:",
    },
    "(set by the TPY_FICHAS variable)": {
        'pt': "(definida pela variável TPY_FICHAS)",
        'es': "(definida por la variable TPY_FICHAS)",
        'fr': "(définie par la variable TPY_FICHAS)",
        'de': "(von der Variablen TPY_FICHAS festgelegt)",
    },
    "Course folder:": {
        'pt': "Pasta do curso:",
        'es': "Carpeta de la asignatura:",
        'fr': "Dossier du cours :",
        'de': "Kursordner:",
    },
    "Change…": {
        'pt': "Mudar…",
        'es': "Cambiar…",
        'fr': "Changer…",
        'de': "Ändern…",
    },
    "Your work for this worksheet goes to {folder}": {
        'pt': "O teu trabalho desta ficha fica em {folder}",
        'es': "Su trabajo de esta ficha se guarda en {folder}",
        'fr': "Votre travail pour cette fiche va dans {folder}",
        'de': "Ihre Arbeit zu diesem Arbeitsblatt kommt in {folder}",
    },
    "The course folder ({folder}) is inside the worksheets folder: choose another one.": {
        'pt': "A pasta do curso ({folder}) está dentro da pasta das fichas: escolhe outra.",
        'es': "La carpeta de la asignatura ({folder}) está dentro de la carpeta de las fichas: "
              "elija otra.",
        'fr': "Le dossier du cours ({folder}) est dans le dossier des fiches : choisissez-en "
              "un autre.",
        'de': "Der Kursordner ({folder}) liegt im Ordner der Arbeitsblätter: Wählen Sie einen "
              "anderen.",
    },
    "The course folder cannot be inside the worksheets folder.": {
        'pt': "A pasta do curso não pode ficar dentro da pasta das fichas.",
        'es': "La carpeta de la asignatura no puede estar dentro de la carpeta de las fichas.",
        'fr': "Le dossier du cours ne peut pas être dans le dossier des fiches.",
        'de': "Der Kursordner darf nicht im Ordner der Arbeitsblätter liegen.",
    },
    '{path} is inside the folder the worksheets come from. Choose a folder of your own, for example {example}: "Start" copies each worksheet into it.': {
        'pt': "{path} fica dentro da pasta de onde vêm as fichas. Escolhe uma pasta tua, por "
              "exemplo {example}: o «Começar» copia cada ficha para lá.",
        'es': "{path} está dentro de la carpeta de donde vienen las fichas. Elija una carpeta "
              "propia, por ejemplo {example}: «Empezar» copia cada ficha en ella.",
        'fr': "{path} est dans le dossier d’où viennent les fiches. Choisissez un dossier à "
              "vous, par exemple {example} : « Commencer » y copie chaque fiche.",
        'de': "{path} liegt im Ordner, aus dem die Arbeitsblätter kommen. Wählen Sie einen "
              "eigenen Ordner, zum Beispiel {example}: „Beginnen“ kopiert jedes Arbeitsblatt "
              "dorthin.",
    },
    "You have not chosen the folder for your course work yet.": {
        'pt': "Ainda não escolheste a pasta para os trabalhos do curso.",
        'es': "Aún no ha elegido la carpeta para los trabajos de la asignatura.",
        'fr': "Vous n'avez pas encore choisi le dossier pour le travail du cours.",
        'de': "Sie haben noch keinen Ordner für die Kursarbeit gewählt.",
    },
    "Choose…": {
        'pt': "Escolher…",
        'es': "Elegir…",
        'fr': "Choisir…",
        'de': "Wählen…",
    },
    "Loading the worksheets…": {
        'pt': "A carregar as fichas…",
        'es': "Cargando las fichas…",
        'fr': "Chargement des fiches…",
        'de': "Arbeitsblätter werden geladen…",
    },
    "No worksheets have been published yet.": {
        'pt': "Ainda não há fichas publicadas.",
        'es': "Aún no hay fichas publicadas.",
        'fr': "Aucune fiche n'a encore été publiée.",
        'de': "Es wurden noch keine Arbeitsblätter veröffentlicht.",
    },
    "started": {
        'pt': "começada",
        'es': "empezada",
        'fr': "commencée",
        'de': "begonnen",
    },
    "Files: {files}": {
        'pt': "Ficheiros: {files}",
        'es': "Archivos: {files}",
        'fr': "Fichiers : {files}",
        'de': "Dateien: {files}",
    },
    "{name} does not exist yet. Create it?": {
        'pt': "{name} ainda não existe. Criar?",
        'es': "{name} todavía no existe. ¿Crearlo?",
        'fr': "{name} n'existe pas encore. Le créer ?",
        'de': "{name} gibt es noch nicht. Anlegen?",
    },
    "Create file": {
        'pt': "Criar ficheiro",
        'es': "Crear archivo",
        'fr': "Créer le fichier",
        'de': "Datei anlegen",
    },
    "Folder with the worksheets": {
        'pt': "Pasta com as fichas",
        'es': "Carpeta con las fichas",
        'fr': "Dossier des fiches",
        'de': "Ordner mit den Arbeitsblättern",
    },
    "Keep mine": {
        'pt': "Manter a minha",
        'es': "Mantener la mía",
        'fr': "Garder la mienne",
        'de': "Meine behalten",
    },
    "Updated tests": {
        'pt': "Testes atualizados",
        'es': "Pruebas actualizadas",
        'fr': "Tests mis à jour",
        'de': "Aktualisierte Tests",
    },
    "Your current version stays in \"Previous versions…\" (right-click the tab).": {
        'pt': "A tua versão atual fica em «Versões anteriores…» (botão direito no separador).",
        'es': "Su versión actual queda en «Versiones anteriores…» (clic derecho en la pestaña).",
        'fr': "Votre version actuelle reste dans « Versions précédentes… » (clic droit sur l'onglet).",
        'de': "Ihre aktuelle Version bleibt unter „Frühere Versionen…“ erhalten (Rechtsklick auf den Tab).",
    },
    "The files could not be copied:\n{error}": {
        'pt': "Não foi possível copiar os ficheiros:\n{error}",
        'es': "No se pudieron copiar los archivos:\n{error}",
        'fr': "Impossible de copier les fichiers :\n{error}",
        'de': "Die Dateien konnten nicht kopiert werden:\n{error}",
    },
    "Course folder": {
        'pt': "Pasta do curso",
        'es': "Carpeta de la asignatura",
        'fr': "Dossier du cours",
        'de': "Kursordner",
    },
    "Choose the folder where you keep your course work.": {
        'pt': "Escolhe a pasta onde guardas os trabalhos do curso.",
        'es': "Elija la carpeta donde guarda los trabajos de la asignatura.",
        'fr': "Choisissez le dossier où vous gardez le travail du cours.",
        'de': "Wählen Sie den Ordner, in dem Sie Ihre Kursarbeit speichern.",
    },
    "Each worksheet gets its own folder inside it, for example {example}.": {
        'pt': "Cada ficha fica numa pasta própria lá dentro, por exemplo {example}.",
        'es': "Cada ficha tendrá su propia carpeta dentro, por ejemplo {example}.",
        'fr': "Chaque fiche aura son propre dossier à l'intérieur, par exemple {example}.",
        'de': "Jedes Arbeitsblatt bekommt darin einen eigenen Ordner, zum Beispiel {example}.",
    },
    "Choose folder…": {
        'pt': "Escolher pasta…",
        'es': "Elegir carpeta…",
        'fr': "Choisir le dossier…",
        'de': "Ordner wählen…",
    },
    "Choose the course folder": {
        'pt': "Escolhe a pasta do curso",
        'es': "Elija la carpeta de la asignatura",
        'fr': "Choisissez le dossier du cours",
        'de': "Kursordner wählen",
    },
    "Choose another folder…": {
        'pt': "Escolher outra pasta…",
        'es': "Elegir otra carpeta…",
        'fr': "Choisir un autre dossier…",
        'de': "Anderen Ordner wählen…",
    },
    "Recover files": {
        'pt': "Recuperar ficheiros",
        'es': "Recuperar archivos",
        'fr': "Récupérer des fichiers",
        'de': "Dateien wiederherstellen",
    },
    "Recover": {
        'pt': "Recuperar",
        'es': "Recuperar",
        'fr': "Récupérer",
        'de': "Wiederherstellen",
    },
    "Discard": {
        'pt': "Descartar",
        'es': "Descartar",
        'fr': "Abandonner",
        'de': "Verwerfen",
    },
    "Recover opens the files with those changes, still unsaved. Discard deletes them for good.": {
        'pt': "«Recuperar» abre os ficheiros com essas alterações, ainda por guardar. «Descartar» apaga-as de vez.",
        'es': "«Recuperar» abre los archivos con esos cambios, todavía sin guardar. «Descartar» los elimina definitivamente.",
        'fr': "« Récupérer » ouvre les fichiers avec ces modifications, encore non enregistrées. « Abandonner » les supprime définitivement.",
        'de': "„Wiederherstellen“ öffnet die Dateien mit diesen Änderungen, noch nicht gespeichert. „Verwerfen“ löscht sie endgültig.",
    },
    "Test results": {
        'pt': "Resultados dos testes",
        'es': "Resultados de las pruebas",
        'fr': "Résultats des tests",
        'de': "Testergebnisse",
    },
    "Obtained:": {
        'pt': "Obtido:",
        'es': "Obtenido:",
        'fr': "Obtenu :",
        'de': "Erhalten:",
    },
    "Expected:": {
        'pt': "Esperado:",
        'es': "Esperado:",
        'fr': "Attendu :",
        'de': "Erwartet:",
    },
    "(skipped)": {
        'pt': "(ignorado)",
        'es': "(omitida)",
        'fr': "(ignoré)",
        'de': "(übersprungen)",
    },
    "(skipped: {reason})": {
        'pt': "(ignorado: {reason})",
        'es': "(omitida: {reason})",
        'fr': "(ignoré : {reason})",
        'de': "(übersprungen: {reason})",
    },
    "VARIABLES": {
        'pt': "VARIÁVEIS",
        'es': "VARIABLES",
        'fr': "VARIABLES",
        'de': "VARIABLEN",
    },
    "Variables": {
        'pt': "Variáveis",
        'es': "Variables",
        'fr': "Variables",
        'de': "Variablen",
    },
    "Name": {
        'pt': "Nome",
        'es': "Nombre",
        'fr': "Nom",
        'de': "Name",
    },
    "Type": {
        'pt': "Tipo",
        'es': "Tipo",
        'fr': "Type",
        'de': "Typ",
    },
    "Value": {
        'pt': "Valor",
        'es': "Valor",
        'fr': "Valeur",
        'de': "Wert",
    },
    "Show or hide the variables panel": {
        'pt': "Mostrar ou esconder o painel das variáveis",
        'es': "Mostrar u ocultar el panel de variables",
        'fr': "Afficher ou masquer le panneau des variables",
        'de': "Variablenbereich ein- oder ausblenden",
    },
    "Variables appear here after running a program or typing in the console.": {
        'pt': "As variáveis aparecem aqui depois de executar um programa ou de escrever na consola.",
        'es': "Las variables aparecen aquí después de ejecutar un programa o de escribir en la consola.",
        'fr': "Les variables apparaissent ici après l’exécution d’un programme ou une saisie dans la console.",
        'de': "Variablen erscheinen hier, nachdem ein Programm ausgeführt oder etwas in der Konsole eingegeben wurde.",
    },
    "Previous versions…": {
        'pt': "Versões anteriores…",
        'es': "Versiones anteriores…",
        'fr': "Versions précédentes…",
        'de': "Frühere Versionen…",
    },
    "Previous versions of {name}": {
        'pt': "Versões anteriores de {name}",
        'es': "Versiones anteriores de {name}",
        'fr': "Versions précédentes de {name}",
        'de': "Frühere Versionen von {name}",
    },
    "No previous versions of this file yet.": {
        'pt': "Ainda não há versões anteriores deste ficheiro.",
        'es': "Todavía no hay versiones anteriores de este archivo.",
        'fr': "Il n’y a pas encore de versions précédentes de ce fichier.",
        'de': "Von dieser Datei gibt es noch keine früheren Versionen.",
    },
    "Lines that differ from the current text are highlighted.": {
        'pt': "As linhas diferentes do texto atual estão realçadas.",
        'es': "Las líneas que difieren del texto actual están resaltadas.",
        'fr': "Les lignes qui diffèrent du texte actuel sont surlignées.",
        'de': "Zeilen, die vom aktuellen Text abweichen, sind hervorgehoben.",
    },
    "Restore this version": {
        'pt': "Restaurar esta versão",
        'es': "Restaurar esta versión",
        'fr': "Restaurer cette version",
        'de': "Diese Version wiederherstellen",
    },
    "Version from {date} restored (Ctrl+Z undoes it).": {
        'pt': "Versão de {date} restaurada (Ctrl+Z desfaz).",
        'es': "Versión del {date} restaurada (Ctrl+Z la deshace).",
        'fr': "Version du {date} restaurée (Ctrl+Z annule).",
        'de': "Version vom {date} wiederhergestellt (Ctrl+Z macht es rückgängig).",
    },
    "Replace with:": {
        'pt': "Substituir por:",
        'es': "Reemplazar por:",
        'fr': "Remplacer par :",
        'de': "Ersetzen durch:",
    },
    "Replace": {
        'pt': "Substituir",
        'es': "Reemplazar",
        'fr': "Remplacer",
        'de': "Ersetzen",
    },
    "Replace all": {
        'pt': "Substituir tudo",
        'es': "Reemplazar todo",
        'fr': "Tout remplacer",
        'de': "Alle ersetzen",
    },
    "Go to line": {
        'pt': "Ir para a linha",
        'es': "Ir a la línea",
        'fr': "Aller à la ligne",
        'de': "Gehe zu Zeile",
    },
    "Line number (1–{count}):": {
        'pt': "Número da linha (1–{count}):",
        'es': "Número de línea (1–{count}):",
        'fr': "Numéro de ligne (1–{count}) :",
        'de': "Zeilennummer (1–{count}):",
    },
    "Tabs were converted to spaces (2 per tab). Save the file to keep the change.": {
        'pt': "As tabulações foram convertidas em espaços (2 por tabulação). Guarda o ficheiro para manter a alteração.",
        'es': "Las tabulaciones se convirtieron en espacios (2 por tabulación). Guarde el archivo para conservar el cambio.",
        'fr': "Les tabulations ont été converties en espaces (2 par tabulation). Enregistrez le fichier pour conserver la modification.",
        'de': "Tabulatoren wurden in Leerzeichen umgewandelt (2 pro Tabulator). Speichern Sie die Datei, um die Änderung zu behalten.",
    },
    "Line {line}: {message}": {
        'pt': "Linha {line}: {message}",
        'es': "Línea {line}: {message}",
        'fr': "Ligne {line} : {message}",
        'de': "Zeile {line}: {message}",
    },
    "Tip:": {
        'pt': "Dica:",
        'es': "Consejo:",
        'fr': "Astuce :",
        'de': "Tipp:",
    },
    "Program finished in {time}": {
        'pt': "Programa terminado em {time}",
        'es': "Programa terminado en {time}",
        'fr': "Programme terminé en {time}",
        'de': "Programm beendet in {time}",
    },
    "Program finished with an error after {time}": {
        'pt': "Programa terminado com erro ao fim de {time}",
        'es': "Programa terminado con error tras {time}",
        'fr': "Programme terminé avec une erreur après {time}",
        'de': "Programm nach {time} mit Fehler beendet",
    },
    "Program stopped after {time}": {
        'pt': "Programa interrompido ao fim de {time}",
        'es': "Programa interrumpido tras {time}",
        'fr': "Programme interrompu après {time}",
        'de': "Programm nach {time} abgebrochen",
    },
    "The variable {name} is used in the function before it gets a value there. If the value comes from outside, receive it as a parameter and give back the new one with return.": {
        'pt': "A variável {name} é usada na função antes de receber um valor nela. Se o valor vem de fora, recebe-o como parâmetro e devolve o novo com return.",
        'es': "La variable {name} se usa en la función antes de recibir un valor en ella. Si el valor viene de fuera, recíbalo como parámetro y devuelva el nuevo con return.",
        'fr': "La variable {name} est utilisée dans la fonction avant d’y recevoir une valeur. Si la valeur vient de l’extérieur, recevez-la en paramètre et renvoyez la nouvelle avec return.",
        'de': "Die Variable {name} wird in der Funktion verwendet, bevor sie dort einen Wert erhält. Kommt der Wert von außen, übergeben Sie ihn als Parameter und geben Sie den neuen mit return zurück.",
    },
    "The name {name} does not exist. Did you mean {suggestion}?": {
        'pt': "O nome {name} não existe. Querias escrever {suggestion}?",
        'es': "El nombre {name} no existe. ¿Quería escribir {suggestion}?",
        'fr': "Le nom {name} n’existe pas. Vouliez-vous écrire {suggestion} ?",
        'de': "Der Name {name} existiert nicht. Meinten Sie {suggestion}?",
    },
    "The name {name} does not exist. Check the spelling or whether it is defined before this line.": {
        'pt': "O nome {name} não existe. Verifica se está bem escrito ou se foi definido antes desta linha.",
        'es': "El nombre {name} no existe. Compruebe si está bien escrito o si se definió antes de esta línea.",
        'fr': "Le nom {name} n’existe pas. Vérifiez l’orthographe ou s’il est défini avant cette ligne.",
        'de': "Der Name {name} existiert nicht. Prüfen Sie die Schreibweise oder ob er vor dieser Zeile definiert wird.",
    },
    "The module {name} is not installed or is misspelled. If it is a library such as numpy, use \"Install package\".": {
        'pt': "O módulo {name} não está instalado ou está mal escrito. Se for uma biblioteca como o numpy, usa «Instalar pacote».",
        'es': "El módulo {name} no está instalado o está mal escrito. Si es una biblioteca como numpy, use «Instalar paquete».",
        'fr': "Le module {name} n’est pas installé ou son nom est mal écrit. S’il s’agit d’une bibliothèque comme numpy, utilisez « Installer un paquet ».",
        'de': "Das Modul {name} ist nicht installiert oder falsch geschrieben. Ist es eine Bibliothek wie numpy, verwenden Sie „Paket installieren“.",
    },
    "A value is None. A function without return gives None: check that the function returns a value with return.": {
        'pt': "Um valor é None. Uma função sem return devolve None: verifica se a função devolve um valor com return.",
        'es': "Un valor es None. Una función sin return devuelve None: compruebe que la función devuelve un valor con return.",
        'fr': "Une valeur vaut None. Une fonction sans return renvoie None : vérifiez que la fonction renvoie une valeur avec return.",
        'de': "Ein Wert ist None. Eine Funktion ohne return liefert None: Prüfen Sie, ob die Funktion mit return einen Wert zurückgibt.",
    },
    "Values of type {type} do not have {name}. Did you mean {suggestion}?": {
        'pt': "Os valores do tipo {type} não têm {name}. Querias escrever {suggestion}?",
        'es': "Los valores de tipo {type} no tienen {name}. ¿Quería escribir {suggestion}?",
        'fr': "Les valeurs de type {type} n’ont pas {name}. Vouliez-vous écrire {suggestion} ?",
        'de': "Werte vom Typ {type} haben kein {name}. Meinten Sie {suggestion}?",
    },
    "Values of type {type} do not have {name}. Check the spelling; dir(x) lists what is available.": {
        'pt': "Os valores do tipo {type} não têm {name}. Verifica se está bem escrito; dir(x) mostra o que existe.",
        'es': "Los valores de tipo {type} no tienen {name}. Compruebe si está bien escrito; dir(x) muestra lo que existe.",
        'fr': "Les valeurs de type {type} n’ont pas {name}. Vérifiez l’orthographe ; dir(x) liste ce qui existe.",
        'de': "Werte vom Typ {type} haben kein {name}. Prüfen Sie die Schreibweise; dir(x) zeigt, was vorhanden ist.",
    },
    "Text (str) and a number are being combined. input() always returns text: convert it with int(...) or float(...), or use str(...) to join a number to text.": {
        'pt': "Estás a juntar texto (str) com um número. O input() devolve sempre texto: converte com int(...) ou float(...), ou usa str(...) para juntar um número a um texto.",
        'es': "Está combinando texto (str) con un número. input() siempre devuelve texto: conviértalo con int(...) o float(...), o use str(...) para unir un número a un texto.",
        'fr': "Du texte (str) et un nombre sont combinés. input() renvoie toujours du texte : convertissez-le avec int(...) ou float(...), ou utilisez str(...) pour joindre un nombre à un texte.",
        'de': "Hier werden Text (str) und eine Zahl kombiniert. input() liefert immer Text: mit int(...) oder float(...) umwandeln, oder str(...) verwenden, um eine Zahl an Text anzuhängen.",
    },
    "The function was called with fewer arguments than it needs. Compare the call with the def line.": {
        'pt': "A função foi chamada com menos argumentos do que precisa. Compara a chamada com a linha do def.",
        'es': "La función se llamó con menos argumentos de los que necesita. Compare la llamada con la línea del def.",
        'fr': "La fonction a été appelée avec moins d’arguments que nécessaire. Comparez l’appel avec la ligne du def.",
        'de': "Die Funktion wurde mit weniger Argumenten aufgerufen, als sie braucht. Vergleichen Sie den Aufruf mit der def-Zeile.",
    },
    "The function was called with more arguments than it accepts. Compare the call with the def line (in a class, methods start with self).": {
        'pt': "A função foi chamada com mais argumentos do que aceita. Compara a chamada com a linha do def (numa classe, os métodos começam por self).",
        'es': "La función se llamó con más argumentos de los que acepta. Compare la llamada con la línea del def (en una clase, los métodos empiezan por self).",
        'fr': "La fonction a été appelée avec plus d’arguments qu’elle n’en accepte. Comparez l’appel avec la ligne du def (dans une classe, les méthodes commencent par self).",
        'de': "Die Funktion wurde mit mehr Argumenten aufgerufen, als sie annimmt. Vergleichen Sie den Aufruf mit der def-Zeile (in einer Klasse beginnen Methoden mit self).",
    },
    "Something that is not a function is being called with ( ). Perhaps a variable has the same name as a function (for example, sum = 0 and then sum(...)).": {
        'pt': "Estás a chamar com ( ) algo que não é uma função. Talvez uma variável tenha o mesmo nome de uma função (por exemplo, sum = 0 e depois sum(...)).",
        'es': "Está llamando con ( ) a algo que no es una función. Quizá una variable tenga el mismo nombre que una función (por ejemplo, sum = 0 y después sum(...)).",
        'fr': "Quelque chose qui n’est pas une fonction est appelé avec ( ). Une variable porte peut-être le nom d’une fonction (par exemple, sum = 0 puis sum(...)).",
        'de': "Etwas, das keine Funktion ist, wird mit ( ) aufgerufen. Vielleicht hat eine Variable denselben Namen wie eine Funktion (zum Beispiel sum = 0 und danach sum(...)).",
    },
    "[ ] is being used on a value that is not a list, a string or a dictionary.": {
        'pt': "Estás a usar [ ] num valor que não é uma lista, um texto ou um dicionário.",
        'es': "Está usando [ ] en un valor que no es una lista, un texto ni un diccionario.",
        'fr': "[ ] est utilisé sur une valeur qui n’est ni une liste, ni un texte, ni un dictionnaire.",
        'de': "[ ] wird auf einen Wert angewendet, der keine Liste, kein Text und kein Wörterbuch ist.",
    },
    "Positions in a list must be integers: convert with int(...) or use // for integer division.": {
        'pt': "As posições de uma lista têm de ser números inteiros: converte com int(...) ou usa // para a divisão inteira.",
        'es': "Las posiciones de una lista deben ser números enteros: convierta con int(...) o use // para la división entera.",
        'fr': "Les positions d’une liste doivent être des entiers : convertissez avec int(...) ou utilisez // pour la division entière.",
        'de': "Positionen in einer Liste müssen ganze Zahlen sein: mit int(...) umwandeln oder // für die Ganzzahldivision verwenden.",
    },
    "An operation was used with an unsuitable type of value. Check the types of the values involved; type(x) shows the type of x.": {
        'pt': "Uma operação foi usada com um tipo de valor inadequado. Verifica os tipos dos valores envolvidos; type(x) mostra o tipo de x.",
        'es': "Se usó una operación con un tipo de valor inadecuado. Compruebe los tipos de los valores; type(x) muestra el tipo de x.",
        'fr': "Une opération a été utilisée avec un type de valeur inadapté. Vérifiez les types des valeurs ; type(x) affiche le type de x.",
        'de': "Eine Operation wurde mit einem ungeeigneten Werttyp verwendet. Prüfen Sie die Typen der beteiligten Werte; type(x) zeigt den Typ von x.",
    },
    "int() only converts text that contains a whole number, such as \"42\". For decimals use float(); also check for empty input or stray characters.": {
        'pt': "O int() só converte texto com um número inteiro, como \"42\". Para decimais usa float(); verifica também se o texto está vazio ou tem outros caracteres.",
        'es': "int() solo convierte texto con un número entero, como \"42\". Para decimales use float(); compruebe también si el texto está vacío o tiene otros caracteres.",
        'fr': "int() ne convertit que du texte contenant un nombre entier, comme \"42\". Pour les décimaux, utilisez float() ; vérifiez aussi que le texte n’est pas vide ou ne contient pas d’autres caractères.",
        'de': "int() wandelt nur Text mit einer ganzen Zahl um, etwa \"42\". Für Dezimalzahlen float() verwenden; prüfen Sie auch, ob der Text leer ist oder andere Zeichen enthält.",
    },
    "float() only converts text that contains a number, such as \"3.5\" (with a point, not a comma).": {
        'pt': "O float() só converte texto com um número, como \"3.5\" (com ponto e não vírgula).",
        'es': "float() solo convierte texto con un número, como \"3.5\" (con punto, no con coma).",
        'fr': "float() ne convertit que du texte contenant un nombre, comme \"3.5\" (avec un point, pas une virgule).",
        'de': "float() wandelt nur Text mit einer Zahl um, etwa \"3.5\" (mit Punkt, nicht mit Komma).",
    },
    "The number of variables on the left does not match the number of values on the right.": {
        'pt': "O número de variáveis à esquerda não corresponde ao número de valores à direita.",
        'es': "El número de variables a la izquierda no coincide con el número de valores a la derecha.",
        'fr': "Le nombre de variables à gauche ne correspond pas au nombre de valeurs à droite.",
        'de': "Die Anzahl der Variablen links passt nicht zur Anzahl der Werte rechts.",
    },
    "Mathematical domain error: for example, the square root of a negative number or the logarithm of 0.": {
        'pt': "Erro de domínio matemático: por exemplo, a raiz quadrada de um número negativo ou o logaritmo de 0.",
        'es': "Error de dominio matemático: por ejemplo, la raíz cuadrada de un número negativo o el logaritmo de 0.",
        'fr': "Erreur de domaine mathématique : par exemple la racine carrée d’un nombre négatif ou le logarithme de 0.",
        'de': "Mathematischer Definitionsbereich verletzt: zum Beispiel die Wurzel aus einer negativen Zahl oder der Logarithmus von 0.",
    },
    "Division by zero. Check the value of the divisor before dividing.": {
        'pt': "Divisão por zero. Verifica o valor do divisor antes de dividir.",
        'es': "División por cero. Compruebe el valor del divisor antes de dividir.",
        'fr': "Division par zéro. Vérifiez la valeur du diviseur avant de diviser.",
        'de': "Division durch null. Prüfen Sie den Divisor vor dem Teilen.",
    },
    "Position outside the list or text. With n elements, the positions go from 0 to n - 1 (len(x) - 1).": {
        'pt': "Posição fora da lista ou do texto. Com n elementos, as posições vão de 0 a n - 1 (len(x) - 1).",
        'es': "Posición fuera de la lista o del texto. Con n elementos, las posiciones van de 0 a n - 1 (len(x) - 1).",
        'fr': "Position hors de la liste ou du texte. Avec n éléments, les positions vont de 0 à n - 1 (len(x) - 1).",
        'de': "Position außerhalb der Liste oder des Textes. Bei n Elementen reichen die Positionen von 0 bis n - 1 (len(x) - 1).",
    },
    "The key {key} does not exist in the dictionary. Check the spelling, or use d.get(key) to get None instead of an error.": {
        'pt': "A chave {key} não existe no dicionário. Verifica se está bem escrita, ou usa d.get(chave) para obter None em vez de um erro.",
        'es': "La clave {key} no existe en el diccionario. Compruebe si está bien escrita, o use d.get(clave) para obtener None en lugar de un error.",
        'fr': "La clé {key} n’existe pas dans le dictionnaire. Vérifiez l’orthographe, ou utilisez d.get(cle) pour obtenir None au lieu d’une erreur.",
        'de': "Der Schlüssel {key} existiert nicht im Wörterbuch. Prüfen Sie die Schreibweise oder verwenden Sie d.get(schluessel), um None statt eines Fehlers zu erhalten.",
    },
    "After a line ending in \":\" there must be at least one indented line.": {
        'pt': "Depois de uma linha que termina em «:», tem de haver pelo menos uma linha indentada.",
        'es': "Después de una línea que termina en «:», debe haber al menos una línea indentada.",
        'fr': "Après une ligne qui se termine par « : », il faut au moins une ligne indentée.",
        'de': "Nach einer Zeile mit „:“ am Ende muss mindestens eine eingerückte Zeile folgen.",
    },
    "This line is indented but should not be: it must line up with the line above.": {
        'pt': "Esta linha está indentada mas não devia: tem de ficar alinhada com a linha de cima.",
        'es': "Esta línea está indentada pero no debería: tiene que quedar alineada con la línea de arriba.",
        'fr': "Cette ligne est indentée mais ne devrait pas l’être : elle doit être alignée avec la ligne du dessus.",
        'de': "Diese Zeile ist eingerückt, sollte es aber nicht sein: Sie muss mit der Zeile darüber bündig sein.",
    },
    "The indentation is inconsistent: after a line ending in \":\", the block is indented with 2 spaces, and lines of the same block must line up.": {
        'pt': "A indentação não é consistente: depois de uma linha que termina em «:», o bloco é indentado com 2 espaços, e as linhas do mesmo bloco têm de ficar alinhadas.",
        'es': "La indentación no es coherente: después de una línea que termina en «:», el bloque se indenta con 2 espacios, y las líneas del mismo bloque deben quedar alineadas.",
        'fr': "L’indentation n’est pas cohérente : après une ligne qui se termine par « : », le bloc est indenté de 2 espaces, et les lignes d’un même bloc doivent être alignées.",
        'de': "Die Einrückung ist uneinheitlich: Nach einer Zeile mit „:“ am Ende wird der Block um 2 Leerzeichen eingerückt, und die Zeilen eines Blocks müssen bündig sein.",
    },
    "A bracket was opened and never closed: look for the missing ), ] or }.": {
        'pt': "Um parêntese foi aberto e nunca foi fechado: procura o ), ] ou } em falta.",
        'es': "Se abrió un paréntesis que nunca se cerró: busque el ), ] o } que falta.",
        'fr': "Une parenthèse a été ouverte et jamais fermée : cherchez le ), ] ou } manquant.",
        'de': "Eine Klammer wurde geöffnet und nie geschlossen: Suchen Sie die fehlende ), ] oder }.",
    },
    "There is a closing bracket without the matching opening one.": {
        'pt': "Há um parêntese a fechar sem o correspondente a abrir.",
        'es': "Hay un paréntesis de cierre sin el de apertura correspondiente.",
        'fr': "Il y a une parenthèse fermante sans la parenthèse ouvrante correspondante.",
        'de': "Es gibt eine schließende Klammer ohne passende öffnende.",
    },
    "A colon (:) is missing at the end of the if, for, while, def or class line.": {
        'pt': "Faltam os dois pontos (:) no fim da linha do if, for, while, def ou class.",
        'es': "Faltan los dos puntos (:) al final de la línea del if, for, while, def o class.",
        'fr': "Il manque les deux-points (:) à la fin de la ligne du if, for, while, def ou class.",
        'de': "Am Ende der Zeile mit if, for, while, def oder class fehlt der Doppelpunkt (:).",
    },
    "To compare values use ==; a single = is for giving a value to a variable.": {
        'pt': "Para comparar valores usa ==; um só = serve para dar um valor a uma variável.",
        'es': "Para comparar valores use ==; un solo = sirve para dar un valor a una variable.",
        'fr': "Pour comparer des valeurs, utilisez == ; un seul = sert à donner une valeur à une variable.",
        'de': "Zum Vergleichen == verwenden; ein einzelnes = weist einer Variablen einen Wert zu.",
    },
    "A text is missing its closing quote.": {
        'pt': "Falta a aspa a fechar um texto.",
        'es': "Falta la comilla de cierre de un texto.",
        'fr': "Il manque le guillemet fermant d’un texte.",
        'de': "Bei einem Text fehlt das schließende Anführungszeichen.",
    },
    "Python could not understand this line. Look at the marked spot and at the line before it (often a missing ), \" or :).": {
        'pt': "O Python não conseguiu perceber esta linha. Vê o sítio assinalado e a linha anterior (muitas vezes falta um ), uma \" ou um :).",
        'es': "Python no pudo entender esta línea. Mire el punto marcado y la línea anterior (a menudo falta un ), unas \" o un :).",
        'fr': "Python n’a pas compris cette ligne. Regardez l’endroit marqué et la ligne précédente (il manque souvent un ), un \" ou un :).",
        'de': "Python konnte diese Zeile nicht verstehen. Sehen Sie sich die markierte Stelle und die Zeile davor an (oft fehlt eine ), ein \" oder ein :).",
    },
    "The file {filename} was not found. The program runs in its own folder: check the name and that the file is in the same folder as the program.": {
        'pt': "O ficheiro {filename} não foi encontrado. O programa é executado na pasta onde está guardado: verifica o nome e se o ficheiro está na mesma pasta que o programa.",
        'es': "No se encontró el archivo {filename}. El programa se ejecuta en su carpeta: compruebe el nombre y que el archivo esté en la misma carpeta que el programa.",
        'fr': "Le fichier {filename} est introuvable. Le programme s’exécute dans son dossier : vérifiez le nom et que le fichier se trouve dans le même dossier que le programme.",
        'de': "Die Datei {filename} wurde nicht gefunden. Das Programm läuft in seinem Ordner: Prüfen Sie den Namen und ob die Datei im selben Ordner wie das Programm liegt.",
    },
    "The function keeps calling itself without stopping. Check the base case (the condition that ends the recursion).": {
        'pt': "A função chama-se a si própria sem parar. Verifica o caso base (a condição que termina a recursão).",
        'es': "La función se llama a sí misma sin parar. Compruebe el caso base (la condición que termina la recursión).",
        'fr': "La fonction s’appelle elle-même sans s’arrêter. Vérifiez le cas de base (la condition qui termine la récursion).",
        'de': "Die Funktion ruft sich ohne Ende selbst auf. Prüfen Sie den Basisfall (die Bedingung, die die Rekursion beendet).",
    },
    "An assert failed: its condition was False.": {
        'pt': "Um assert falhou: a condição era False.",
        'es': "Un assert falló: su condición era False.",
        'fr': "Un assert a échoué : sa condition était False.",
        'de': "Ein assert ist fehlgeschlagen: Die Bedingung war False.",
    },
    "No suggestions": {
        'pt': "Sem sugestões",
        'es': "Sin sugerencias",
        'fr': "Aucune suggestion",
        'de': "Keine Vorschläge",
    },
    "Quit": {
        'pt': "Sair",
        'es': "Salir",
        'fr': "Quitter",
        'de': "Beenden",
    },
    "Quit tpy?": {
        'pt': "Sair do tpy?",
        'es': "¿Salir de tpy?",
        'fr': "Quitter tpy ?",
        'de': "tpy beenden?",
    },
    "The variables in the console are lost.": {
        'pt': "As variáveis da consola perdem-se.",
        'es': "Se perderán las variables de la consola.",
        'fr': "Les variables de la console seront perdues.",
        'de': "Die Variablen der Konsole gehen verloren.",
    },
    "About": {
        'pt': "Sobre",
        'es': "Acerca de",
        'fr': "À propos",
        'de': "Über",
    },
    "Version, and the tpy page on GitHub": {
        'pt': "A versão e a página do tpy no GitHub",
        'es': "La versión y la página de tpy en GitHub",
        'fr': "La version et la page de tpy sur GitHub",
        'de': "Version und tpy-Seite auf GitHub",
    },
    "tpy on GitHub: the code, new versions and where to report problems": {
        'pt': "O tpy no GitHub: o código, as versões novas e onde reportar erros",
        'es': "tpy en GitHub: el código, las versiones nuevas y dónde informar de errores",
        'fr': "tpy sur GitHub : le code, les nouvelles versions et où signaler les erreurs",
        'de': "tpy auf GitHub: der Code, neue Versionen und wo man Fehler meldet",
    },
    "Version {version}": {
        'pt': "Versão {version}",
        'es': "Versión {version}",
        'fr': "Version {version}",
        'de': "Version {version}",
    },
    "Open in the browser": {
        'pt': "Abrir no navegador",
        'es': "Abrir en el navegador",
        'fr': "Ouvrir dans le navigateur",
        'de': "Im Browser öffnen",
    },
    "Light": {
        'pt': "Claro",
        'es': "Claro",
        'fr': "Clair",
        'de': "Hell",
    },
    "Dark": {
        'pt': "Escuro",
        'es': "Oscuro",
        'fr': "Sombre",
        'de': "Dunkel",
    },
    "Theme": {
        'pt': "Tema",
        'es': "Tema",
        'fr': "Thème",
        'de': "Design",
    },
    "Switch to the light theme?": {
        'pt': "Mudar para o tema claro?",
        'es': "¿Cambiar al tema claro?",
        'fr': "Passer au thème clair ?",
        'de': "Zum hellen Design wechseln?",
    },
    "Switch to the dark theme?": {
        'pt': "Mudar para o tema escuro?",
        'es': "¿Cambiar al tema oscuro?",
        'fr': "Passer au thème sombre ?",
        'de': "Zum dunklen Design wechseln?",
    },
    "OK": {
        'pt': "OK",
        'es': "Aceptar",
        'fr': "OK",
        'de': "OK",
    },
    "Yes": {
        'pt': "Sim",
        'es': "Sí",
        'fr': "Oui",
        'de': "Ja",
    },
    "No": {
        'pt': "Não",
        'es': "No",
        'fr': "Non",
        'de': "Nein",
    },
    "Save": {
        'pt': "Guardar",
        'es': "Guardar",
        'fr': "Enregistrer",
        'de': "Speichern",
    },
    "Cancel": {
        'pt': "Cancelar",
        'es': "Cancelar",
        'fr': "Annuler",
        'de': "Abbrechen",
    },
    "Don't save": {
        'pt': "Não guardar",
        'es': "No guardar",
        'fr': "Ne pas enregistrer",
        'de': "Nicht speichern",
    },
    "The code changed: the program keeps running the previous version; the changes count the next time it runs.": {
        'pt': "O código mudou: o programa continua com a versão anterior; as alterações contam na próxima execução.",
        'es': "El código ha cambiado: el programa sigue con la versión anterior; los cambios cuentan en la próxima ejecución.",
        'fr': "Le code a changé : le programme continue avec la version précédente ; les modifications compteront à la prochaine exécution.",
        'de': "Der Code wurde geändert: Das Programm läuft mit der vorherigen Version weiter; die Änderungen gelten bei der nächsten Ausführung.",
    },
    "… (line too long: the rest is not shown)": {
        'pt': "… (linha demasiado longa: o resto não é mostrado)",
        'es': "… (línea demasiado larga: el resto no se muestra)",
        'fr': "… (ligne trop longue : la suite n’est pas affichée)",
        'de': "… (Zeile zu lang: der Rest wird nicht angezeigt)",
    },
    "{name} had changed outside tpy; that version is in \"Previous versions…\".": {
        'pt': "{name} tinha mudado fora do tpy; essa versão está em «Versões anteriores…».",
        'es': "{name} había cambiado fuera de tpy; esa versión está en «Versiones anteriores…».",
        'fr': "{name} avait changé en dehors de tpy ; cette version est dans « Versions précédentes… ».",
        'de': "{name} wurde außerhalb von tpy geändert; diese Fassung ist unter „Frühere Versionen…“.",
    },
    "Smaller (Ctrl + mouse wheel)": {
        'pt': "Mais pequeno (Ctrl + roda do rato)",
        'es': "Más pequeño (Ctrl + rueda del ratón)",
        'fr': "Plus petit (Ctrl + molette de la souris)",
        'de': "Kleiner (Strg + Mausrad)",
    },
    "Larger (Ctrl + mouse wheel)": {
        'pt': "Maior (Ctrl + roda do rato)",
        'es': "Más grande (Ctrl + rueda del ratón)",
        'fr': "Plus grand (Ctrl + molette de la souris)",
        'de': "Größer (Strg + Mausrad)",
    },
    "Back to 100%": {
        'pt': "Voltar a 100%",
        'es': "Volver al 100%",
        'fr': "Revenir à 100 %",
        'de': "Zurück auf 100 %",
    },
    "Calls": {
        'pt': "Chamadas",
        'es': "Llamadas",
        'fr': "Appels",
        'de': "Aufrufe",
    },
    "Show the tree of the function calls: who called whom, and what each call returned": {
        'pt': "Mostrar a árvore das chamadas das funções: quem chamou quem, e o que cada chamada devolveu",
        'es': "Mostrar el árbol de las llamadas a funciones: quién llamó a quién y qué devolvió cada llamada",
        'fr': "Afficher l’arbre des appels de fonctions : qui a appelé qui, et ce que chaque appel a renvoyé",
        'de': "Den Baum der Funktionsaufrufe anzeigen: wer wen aufgerufen hat und was jeder Aufruf zurückgab",
    },
    "The tree of the function calls appears here: run a program (or Step by step) with this view open, or call a function in the console.": {
        'pt': "A árvore das chamadas das funções aparece aqui: executa um programa (ou o Passo a passo) com esta vista aberta, ou chama uma função na consola.",
        'es': "El árbol de las llamadas a funciones aparece aquí: ejecute un programa (o el Paso a paso) con esta vista abierta, o llame a una función en la consola.",
        'fr': "L’arbre des appels de fonctions apparaît ici : exécutez un programme (ou le Pas à pas) avec cette vue ouverte, ou appelez une fonction dans la console.",
        'de': "Der Baum der Funktionsaufrufe erscheint hier: Führen Sie ein Programm aus (auch Schrittweise), während diese Ansicht offen ist, oder rufen Sie eine Funktion in der Konsole auf.",
    },
    "error": {
        'pt': "erro",
        'es': "error",
        'fr': "erreur",
        'de': "Fehler",
    },
    "Boxes": {
        'pt': "Caixas",
        'es': "Cajas",
        'fr': "Boîtes",
        'de': "Kästen",
    },
    "Table": {
        'pt': "Tabela",
        'es': "Tabla",
        'fr': "Tableau",
        'de': "Tabelle",
    },
    "Show the variables as boxes and arrows: names with arrows to the same box share the same list": {
        'pt': "Mostrar as variáveis em caixas e setas: nomes com setas para a mesma caixa partilham a mesma lista",
        'es': "Mostrar las variables como cajas y flechas: los nombres con flechas a la misma caja comparten la misma lista",
        'fr': "Afficher les variables en boîtes et flèches : des noms avec des flèches vers la même boîte partagent la même liste",
        'de': "Variablen als Kästen und Pfeile anzeigen: Namen mit Pfeilen auf denselben Kasten teilen dieselbe Liste",
    },
    "Show the variables as a table": {
        'pt': "Mostrar as variáveis numa tabela",
        'es': "Mostrar las variables en una tabla",
        'fr': "Afficher les variables dans un tableau",
        'de': "Variablen als Tabelle anzeigen",
    },
    "no variables": {
        'pt': "sem variáveis",
        'es': "sin variables",
        'fr': "aucune variable",
        'de': "keine Variablen",
    },
    "Layout": {
        'pt': "Disposição",
        'es': "Disposición",
        'fr': "Disposition",
        'de': "Anordnung",
    },
    "Show the variables on the right, at full height": {
        'pt': "Mostrar as variáveis à direita, com a altura toda",
        'es': "Mostrar las variables a la derecha, a toda la altura",
        'fr': "Afficher les variables à droite, sur toute la hauteur",
        'de': "Variablen rechts anzeigen, über die ganze Höhe",
    },
    "Show the variables next to the console": {
        'pt': "Mostrar as variáveis ao lado da consola",
        'es': "Mostrar las variables junto a la consola",
        'fr': "Afficher les variables à côté de la console",
        'de': "Variablen neben der Konsole anzeigen",
    },
    "Move left": {
        'pt': "Mover para a esquerda",
        'es': "Mover a la izquierda",
        'fr': "Déplacer vers la gauche",
        'de': "Nach links verschieben",
    },
    "Move right": {
        'pt': "Mover para a direita",
        'es': "Mover a la derecha",
        'fr': "Déplacer vers la droite",
        'de': "Nach rechts verschieben",
    },
    "Close": {
        'pt': "Fechar",
        'es': "Cerrar",
        'fr': "Fermer",
        'de': "Schließen",
    },
    "Open": {
        'pt': "Abrir",
        'es': "Abrir",
        'fr': "Ouvrir",
        'de': "Öffnen",
    },
    "Delete": {
        'pt': "Eliminar",
        'es': "Eliminar",
        'fr': "Supprimer",
        'de': "Löschen",
    },
    "Run": {
        'pt': "Executar",
        'es': "Ejecutar",
        'fr': "Exécuter",
        'de': "Ausführen",
    },
    "Tests": {
        'pt': "Testes",
        'es': "Pruebas",
        'fr': "Tests",
        'de': "Tests",
    },
    "Count": {
        'pt': "Contar",
        'es': "Contar",
        'fr': "Compter",
        'de': "Zählen",
    },
    "Run the open file and show, next to each line, how many times it ran": {
        'pt': "Executar o ficheiro aberto e mostrar, ao lado de cada linha, quantas vezes correu",
        'es': "Ejecutar el archivo abierto y mostrar, junto a cada línea, cuántas veces se ejecutó",
        'fr': "Exécuter le fichier ouvert et afficher, à côté de chaque ligne, combien de fois elle a été exécutée",
        'de': "Die offene Datei ausführen und neben jeder Zeile anzeigen, wie oft sie lief",
    },
    "Stop": {
        'pt': "Parar",
        'es': "Detener",
        'fr': "Arrêter",
        'de': "Stopp",
    },
    "Restart": {
        'pt': "Reiniciar",
        'es': "Reiniciar",
        'fr': "Redémarrer",
        'de': "Neustart",
    },
    "Help": {
        'pt': "Ajuda",
        'es': "Ayuda",
        'fr': "Aide",
        'de': "Hilfe",
    },
    "Install": {
        'pt': "Instalar",
        'es': "Instalar",
        'fr': "Installer",
        'de': "Installieren",
    },
    "Open folder": {
        'pt': "Abrir pasta",
        'es': "Abrir carpeta",
        'fr': "Ouvrir un dossier",
        'de': "Ordner öffnen",
    },
    "New file": {
        'pt': "Novo ficheiro",
        'es': "Nuevo archivo",
        'fr': "Nouveau fichier",
        'de': "Neue Datei",
    },
    "New folder": {
        'pt': "Nova pasta",
        'es': "Nueva carpeta",
        'fr': "Nouveau dossier",
        'de': "Neuer Ordner",
    },
    "Rename": {
        'pt': "Mudar o nome",
        'es': "Cambiar nombre",
        'fr': "Renommer",
        'de': "Umbenennen",
    },
    "Refresh": {
        'pt': "Atualizar",
        'es': "Actualizar",
        'fr': "Actualiser",
        'de': "Aktualisieren",
    },
    "Open folder…": {
        'pt': "Abrir pasta…",
        'es': "Abrir carpeta…",
        'fr': "Ouvrir un dossier…",
        'de': "Ordner öffnen…",
    },
    "Close folder": {
        'pt': "Fechar pasta",
        'es': "Cerrar carpeta",
        'fr': "Fermer le dossier",
        'de': "Ordner schließen",
    },
    "Close folder \"{name}\"": {
        'pt': "Fechar a pasta «{name}»",
        'es': "Cerrar la carpeta «{name}»",
        'fr': "Fermer le dossier « {name} »",
        'de': "Ordner „{name}“ schließen",
    },
    "No folder open.": {
        'pt': "Nenhuma pasta aberta.",
        'es': "Ninguna carpeta abierta.",
        'fr': "Aucun dossier ouvert.",
        'de': "Kein Ordner geöffnet.",
    },
    "Copied": {
        'pt': "Copiado",
        'es': "Copiado",
        'fr': "Copié",
        'de': "Kopiert",
    },
    "Copy the code": {
        'pt': "Copiar o código",
        'es': "Copiar el código",
        'fr': "Copier le code",
        'de': "Code kopieren",
    },
    "Code copied: paste it in the editor with Ctrl+V.": {
        'pt': "Código copiado: cola-o no editor com Ctrl+V.",
        'es': "Código copiado: péguelo en el editor con Ctrl+V.",
        'fr': "Code copié : collez-le dans l’éditeur avec Ctrl+V.",
        'de': "Code kopiert: Mit Strg+V im Editor einfügen.",
    },
    "The answers could not be saved.": {
        'pt': "Não foi possível guardar as respostas.",
        'es': "No se pudieron guardar las respuestas.",
        'fr': "Les réponses n’ont pas pu être enregistrées.",
        'de': "Die Antworten konnten nicht gespeichert werden.",
    },
    "Copy": {
        'pt': "Copiar",
        'es': "Copiar",
        'fr': "Copier",
        'de': "Kopieren",
    },
    "Paste": {
        'pt': "Colar",
        'es': "Pegar",
        'fr': "Coller",
        'de': "Einfügen",
    },
    "Clear": {
        'pt': "Limpar",
        'es': "Limpiar",
        'fr': "Effacer",
        'de': "Leeren",
    },
    "Clear console": {
        'pt': "Limpar consola",
        'es': "Limpiar consola",
        'fr': "Effacer la console",
        'de': "Konsole leeren",
    },
    "Clear the console": {
        'pt': "Limpar a consola",
        'es': "Limpiar la consola",
        'fr': "Effacer la console",
        'de': "Konsole leeren",
    },
    "Install package": {
        'pt': "Instalar pacote",
        'es': "Instalar paquete",
        'fr': "Installer un paquet",
        'de': "Paket installieren",
    },
    "New file…": {
        'pt': "Novo ficheiro…",
        'es': "Nuevo archivo…",
        'fr': "Nouveau fichier…",
        'de': "Neue Datei…",
    },
    "New folder…": {
        'pt': "Nova pasta…",
        'es': "Nueva carpeta…",
        'fr': "Nouveau dossier…",
        'de': "Neuer Ordner…",
    },
    "Rename…": {
        'pt': "Mudar o nome…",
        'es': "Cambiar nombre…",
        'fr': "Renommer…",
        'de': "Umbenennen…",
    },
    "Delete…": {
        'pt': "Eliminar…",
        'es': "Eliminar…",
        'fr': "Supprimer…",
        'de': "Löschen…",
    },
    "EXPLORER": {
        'pt': "EXPLORADOR",
        'es': "EXPLORADOR",
        'fr': "EXPLORATEUR",
        'de': "EXPLORER",
    },
    "CONSOLE": {
        'pt': "CONSOLA",
        'es': "CONSOLA",
        'fr': "CONSOLE",
        'de': "KONSOLE",
    },
    "Type Python after >>> and press Enter": {
        'pt': "Escreve Python depois de >>> e carrega em Enter",
        'es': "Escriba Python después de >>> y pulse Intro",
        'fr': "Tapez du Python après >>> et appuyez sur Entrée",
        'de': "Python nach >>> eingeben und Enter drücken",
    },
    "Find:": {
        'pt': "Procurar:",
        'es': "Buscar:",
        'fr': "Rechercher :",
        'de': "Suchen:",
    },
    "Next": {
        'pt': "Seguinte",
        'es': "Siguiente",
        'fr': "Suivant",
        'de': "Weiter",
    },
    "Language": {
        'pt': "Língua",
        'es': "Idioma",
        'fr': "Langue",
        'de': "Sprache",
    },
    "Save and run the open file": {
        'pt': "Guardar e executar o ficheiro aberto",
        'es': "Guardar y ejecutar el archivo abierto",
        'fr': "Enregistrer et exécuter le fichier ouvert",
        'de': "Offene Datei speichern und ausführen",
    },
    "Run the tests with pytest: the open test file or the tests in its folder": {
        'pt': "Executar os testes com o pytest: o ficheiro de testes aberto ou os testes da pasta",
        'es': "Ejecutar las pruebas con pytest: el archivo de pruebas abierto o las pruebas de la carpeta",
        'fr': "Exécuter les tests avec pytest : le fichier de tests ouvert ou les tests du dossier",
        'de': "Tests mit pytest ausführen: die geöffnete Testdatei oder die Tests im Ordner",
    },
    "Stop the program": {
        'pt': "Parar o programa",
        'es': "Detener el programa",
        'fr': "Arrêter le programme",
        'de': "Programm stoppen",
    },
    "Restart the interpreter: clears all variables": {
        'pt': "Reiniciar o interpretador: apaga todas as variáveis",
        'es': "Reiniciar el intérprete: borra todas las variables",
        'fr': "Redémarrer l’interpréteur : efface toutes les variables",
        'de': "Interpreter neu starten: löscht alle Variablen",
    },
    "Install a package (for example, numpy) with pip": {
        'pt': "Instalar um pacote (por exemplo, numpy) com o pip",
        'es': "Instalar un paquete (por ejemplo, numpy) con pip",
        'fr': "Installer un paquet (par exemple numpy) avec pip",
        'de': "Ein Paket (zum Beispiel numpy) mit pip installieren",
    },
    "Switch to the light theme": {
        'pt': "Mudar para o tema claro",
        'es': "Cambiar al tema claro",
        'fr': "Passer au thème clair",
        'de': "Zum hellen Design wechseln",
    },
    "Switch to the dark theme": {
        'pt': "Mudar para o tema escuro",
        'es': "Cambiar al tema oscuro",
        'fr': "Passer au thème sombre",
        'de': "Zum dunklen Design wechseln",
    },
    "A Python editor for learners": {
        'pt': "Editor de Python para quem está a aprender",
        'es': "Editor de Python para quien está aprendiendo",
        'fr': "Un éditeur Python pour apprendre",
        'de': "Ein Python-Editor zum Lernen",
    },
    "Double-click a file in the explorer to open it, create a new one,\nor type Python directly in the console after >>>": {
        'pt': "Abre um ficheiro com duplo clique no explorador, cria um novo\nou escreve Python diretamente na consola, depois de >>>",
        'es': "Abra un archivo con doble clic en el explorador, cree uno nuevo\no escriba Python directamente en la consola, después de >>>",
        'fr': "Ouvrez un fichier par double-clic dans l’explorateur, créez-en un nouveau\nou tapez du Python directement dans la console, après >>>",
        'de': "Öffnen Sie eine Datei per Doppelklick im Explorer, legen Sie eine neue an\noder geben Sie Python direkt in der Konsole nach >>> ein",
    },
    "Name of the new folder:": {
        'pt': "Nome da nova pasta:",
        'es': "Nombre de la nueva carpeta:",
        'fr': "Nom du nouveau dossier :",
        'de': "Name des neuen Ordners:",
    },
    "Home folder": {
        'pt': "Pasta pessoal",
        'es': "Carpeta personal",
        'fr': "Dossier personnel",
        'de': "Persönlicher Ordner",
    },
    "Documents": {
        'pt': "Documentos",
        'es': "Documentos",
        'fr': "Documents",
        'de': "Dokumente",
    },
    "Up": {
        'pt': "Acima",
        'es': "Arriba",
        'fr': "Remonter",
        'de': "Nach oben",
    },
    "Choose": {
        'pt': "Escolher",
        'es': "Elegir",
        'fr': "Choisir",
        'de': "Auswählen",
    },
    "Chosen folder: {path}": {
        'pt': "Pasta escolhida: {path}",
        'es': "Carpeta elegida: {path}",
        'fr': "Dossier choisi : {path}",
        'de': "Gewählter Ordner: {path}",
    },
    "folder": {
        'pt': "pasta",
        'es': "carpeta",
        'fr': "dossier",
        'de': "Ordner",
    },
    "Name of the new file:": {
        'pt': "Nome do novo ficheiro:",
        'es': "Nombre del nuevo archivo:",
        'fr': "Nom du nouveau fichier :",
        'de': "Name der neuen Datei:",
    },
    "program.py": {
        'pt': "programa.py",
        'es': "programa.py",
        'fr': "programme.py",
        'de': "programm.py",
    },
    "New name:": {
        'pt': "Novo nome:",
        'es': "Nuevo nombre:",
        'fr': "Nouveau nom :",
        'de': "Neuer Name:",
    },
    "Invalid name": {
        'pt': "Nome inválido",
        'es': "Nombre no válido",
        'fr': "Nom invalide",
        'de': "Ungültiger Name",
    },
    '"{name}" is not a valid name.': {
        'pt': "«{name}» não é um nome válido.",
        'es': "«{name}» no es un nombre válido.",
        'fr': "« {name} » n’est pas un nom valide.",
        'de': "„{name}“ ist kein gültiger Name.",
    },
    '"{name}" already exists.': {
        'pt': "Já existe «{name}».",
        'es': "Ya existe «{name}».",
        'fr': "« {name} » existe déjà.",
        'de': "„{name}“ existiert bereits.",
    },
    '"{name}" already exists in this folder.': {
        'pt': "Já existe «{name}» nesta pasta.",
        'es': "Ya existe «{name}» en esta carpeta.",
        'fr': "« {name} » existe déjà dans ce dossier.",
        'de': "„{name}“ existiert in diesem Ordner bereits.",
    },
    'Delete the folder "{name}" and everything in it?': {
        'pt': "Eliminar a pasta «{name}» e todo o seu conteúdo?",
        'es': "¿Eliminar la carpeta «{name}» y todo su contenido?",
        'fr': "Supprimer le dossier « {name} » et tout son contenu ?",
        'de': "Den Ordner „{name}“ mit seinem gesamten Inhalt löschen?",
    },
    'Delete "{name}"?': {
        'pt': "Eliminar «{name}»?",
        'es': "¿Eliminar «{name}»?",
        'fr': "Supprimer « {name} » ?",
        'de': "„{name}“ löschen?",
    },
    "This cannot be undone.": {
        'pt': "Não é possível desfazer.",
        'es': "No se puede deshacer.",
        'fr': "Cette action est irréversible.",
        'de': "Dies kann nicht rückgängig gemacht werden.",
    },
    '"{name}" does not look like a text file and cannot be opened in the editor.': {
        'pt': "«{name}» não parece ser um ficheiro de texto e não pode ser aberto no editor.",
        'es': "«{name}» no parece un archivo de texto y no se puede abrir en el editor.",
        'fr': "« {name} » ne semble pas être un fichier texte et ne peut pas être ouvert dans l’éditeur.",
        'de': "„{name}“ scheint keine Textdatei zu sein und kann im Editor nicht geöffnet werden.",
    },
    "{name} was not in UTF-8; it will be saved as UTF-8.": {
        'pt': "{name} não estava em UTF-8; será guardado em UTF-8.",
        'es': "{name} no estaba en UTF-8; se guardará en UTF-8.",
        'fr': "{name} n’était pas en UTF-8 ; il sera enregistré en UTF-8.",
        'de': "{name} war nicht in UTF-8; die Datei wird in UTF-8 gespeichert.",
    },
    "Save changes": {
        'pt': "Guardar alterações",
        'es': "Guardar cambios",
        'fr': "Enregistrer les modifications",
        'de': "Änderungen speichern",
    },
    'Save the changes to "{name}"?': {
        'pt': "Guardar as alterações em «{name}»?",
        'es': "¿Guardar los cambios en «{name}»?",
        'fr': "Enregistrer les modifications de « {name} » ?",
        'de': "Änderungen an „{name}“ speichern?",
    },
    '"{name}" could not be saved:\n{error}': {
        'pt': "Não foi possível guardar «{name}»:\n{error}",
        'es': "No se pudo guardar «{name}»:\n{error}",
        'fr': "Impossible d’enregistrer « {name} » :\n{error}",
        'de': "„{name}“ konnte nicht gespeichert werden:\n{error}",
    },
    "Saved: {name}": {
        'pt': "Guardado: {name}",
        'es': "Guardado: {name}",
        'fr': "Enregistré : {name}",
        'de': "Gespeichert: {name}",
    },
    "Choose the folder to open": {
        'pt': "Escolher a pasta a abrir",
        'es': "Elegir la carpeta a abrir",
        'fr': "Choisir le dossier à ouvrir",
        'de': "Zu öffnenden Ordner wählen",
    },
    "Work folder": {
        'pt': "Pasta de trabalho",
        'es': "Carpeta de trabajo",
        'fr': "Dossier de travail",
        'de': "Arbeitsordner",
    },
    'Create the folder "{name}" in your Documents to keep your course programs?': {
        'pt': "Criar a pasta «{name}» nos teus Documentos para guardar os programas do curso?",
        'es': "¿Crear la carpeta «{name}» en sus Documentos para guardar los programas de la asignatura?",
        'fr': "Créer le dossier « {name} » dans vos Documents pour y ranger les programmes du cours ?",
        'de': "Den Ordner „{name}“ in Ihren Dokumenten anlegen, um die Programme des Kurses zu speichern?",
    },
    "The folder will be created at {path}": {
        'pt': "A pasta fica em {path}",
        'es': "La carpeta estará en {path}",
        'fr': "Le dossier sera créé dans {path}",
        'de': "Der Ordner wird hier angelegt: {path}",
    },
    'You can change it later in "Worksheets" → "Change…".': {
        'pt': "Podes mudá-la mais tarde em «Fichas» → «Mudar…».",
        'es': "Puede cambiarla más tarde en «Fichas» → «Cambiar…».",
        'fr': "Vous pourrez le changer plus tard dans « Fiches » → « Changer… ».",
        'de': "Sie können ihn später unter „Arbeitsblätter“ → „Ändern…“ ändern.",
    },
    "Not now": {
        'pt': "Agora não",
        'es': "Ahora no",
        'fr': "Pas maintenant",
        'de': "Nicht jetzt",
    },
    "Create folder": {
        'pt': "Criar pasta",
        'es': "Crear carpeta",
        'fr': "Créer le dossier",
        'de': "Ordner anlegen",
    },
    "The folder could not be created:\n{error}": {
        'pt': "Não foi possível criar a pasta:\n{error}",
        'es': "No se pudo crear la carpeta:\n{error}",
        'fr': "Impossible de créer le dossier :\n{error}",
        'de': "Der Ordner konnte nicht angelegt werden:\n{error}",
    },
    "First open the .py file you want to run.": {
        'pt': "Abre primeiro o ficheiro .py que queres executar.",
        'es': "Abra primero el archivo .py que quiere ejecutar.",
        'fr': "Ouvrez d’abord le fichier .py à exécuter.",
        'de': "Öffnen Sie zuerst die .py-Datei, die Sie ausführen möchten.",
    },
    '"{name}" is not a Python program (.py).': {
        'pt': "«{name}» não é um programa Python (.py).",
        'es': "«{name}» no es un programa Python (.py).",
        'fr': "« {name} » n’est pas un programme Python (.py).",
        'de': "„{name}“ ist kein Python-Programm (.py).",
    },
    "Line {line}, column {col}": {
        'pt': "Linha {line}, coluna {col}",
        'es': "Línea {line}, columna {col}",
        'fr': "Ligne {line}, colonne {col}",
        'de': "Zeile {line}, Spalte {col}",
    },
    'Running…  To interrupt: "Stop" or Ctrl+C in the console': {
        'pt': "A executar…  Para interromper: «Parar» ou Ctrl+C na consola",
        'es': "Ejecutando…  Para interrumpir: «Detener» o Ctrl+C en la consola",
        'fr': "Exécution…  Pour interrompre : « Arrêter » ou Ctrl+C dans la console",
        'de': "Läuft…  Zum Abbrechen: „Stopp“ oder Ctrl+C in der Konsole",
    },
    "Ready": {
        'pt': "Pronto",
        'es': "Listo",
        'fr': "Prêt",
        'de': "Bereit",
    },
    "Starting Python…": {
        'pt': "A iniciar o Python…",
        'es': "Iniciando Python…",
        'fr': "Démarrage de Python…",
        'de': "Python wird gestartet…",
    },
    "Python could not be started: {error}": {
        'pt': "Não foi possível iniciar o Python: {error}",
        'es': "No se pudo iniciar Python: {error}",
        'fr': "Impossible de démarrer Python : {error}",
        'de': "Python konnte nicht gestartet werden: {error}",
    },
    "Wait for the tests or the installation to finish.": {
        'pt': "Espera que os testes ou a instalação terminem.",
        'es': "Espere a que terminen las pruebas o la instalación.",
        'fr': "Attendez la fin des tests ou de l’installation.",
        'de': "Warten Sie, bis die Tests oder die Installation abgeschlossen sind.",
    },
    "The program did not respond and was terminated": {
        'pt': "O programa não respondeu e foi terminado",
        'es': "El programa no respondió y se ha terminado",
        'fr': "Le programme ne répondait pas et a été arrêté",
        'de': "Das Programm hat nicht reagiert und wurde beendet",
    },
    "Interpreter restarted": {
        'pt': "Interpretador reiniciado",
        'es': "Intérprete reiniciado",
        'fr': "Interpréteur redémarré",
        'de': "Interpreter neu gestartet",
    },
    "The program is waiting for input: type in the console and press Enter": {
        'pt': "O programa está à espera de input: escreve na consola e carrega em Enter",
        'es': "El programa espera una entrada: escriba en la consola y pulse Intro",
        'fr': "Le programme attend une saisie : tapez dans la console et appuyez sur Entrée",
        'de': "Das Programm wartet auf eine Eingabe: in der Konsole tippen und Enter drücken",
    },
    'Python stopped repeatedly while starting. Use "Restart" to try again.': {
        'pt': "O Python terminou repetidamente ao arrancar. Usa «Reiniciar» para tentar de novo.",
        'es': "Python se cerró repetidamente al iniciar. Use «Reiniciar» para intentarlo de nuevo.",
        'fr': "Python s’est arrêté à plusieurs reprises au démarrage. Utilisez « Redémarrer » pour réessayer.",
        'de': "Python wurde beim Start wiederholt beendet. Mit „Neustart“ erneut versuchen.",
    },
    "Python is not working": {
        'pt': "O Python não está a funcionar",
        'es': "Python no funciona",
        'fr': "Python ne fonctionne pas",
        'de': "Python funktioniert nicht",
    },
    "Python stopped unexpectedly (code {code}); interpreter restarted": {
        'pt': "O Python terminou inesperadamente (código {code}); interpretador reiniciado",
        'es': "Python se cerró inesperadamente (código {code}); intérprete reiniciado",
        'fr': "Python s’est arrêté de façon inattendue (code {code}) ; interpréteur redémarré",
        'de': "Python wurde unerwartet beendet (Code {code}); Interpreter neu gestartet",
    },
    "Wait for the program to finish before running the tests.": {
        'pt': "Espera que o programa termine antes de executar os testes.",
        'es': "Espere a que termine el programa antes de ejecutar las pruebas.",
        'fr': "Attendez la fin du programme avant d’exécuter les tests.",
        'de': "Warten Sie, bis das Programm beendet ist, bevor Sie die Tests ausführen.",
    },
    "Wait for the program to finish before installing packages.": {
        'pt': "Espera que o programa termine antes de instalar pacotes.",
        'es': "Espere a que termine el programa antes de instalar paquetes.",
        'fr': "Attendez la fin du programme avant d’installer des paquets.",
        'de': "Warten Sie, bis das Programm beendet ist, bevor Sie Pakete installieren.",
    },
    "Package name (for example, numpy or matplotlib):": {
        'pt': "Nome do pacote (por exemplo, numpy ou matplotlib):",
        'es': "Nombre del paquete (por ejemplo, numpy o matplotlib):",
        'fr': "Nom du paquet (par exemple numpy ou matplotlib) :",
        'de': "Paketname (zum Beispiel numpy oder matplotlib):",
    },
    '"{name}" is not a valid package name.': {
        'pt': "«{name}» não é um nome de pacote válido.",
        'es': "«{name}» no es un nombre de paquete válido.",
        'fr': "« {name} » n’est pas un nom de paquet valide.",
        'de': "„{name}“ ist kein gültiger Paketname.",
    },
    "Interpreter restarted to use the installed package": {
        'pt': "Interpretador reiniciado para usar o pacote instalado",
        'es': "Intérprete reiniciado para usar el paquete instalado",
        'fr': "Interpréteur redémarré pour utiliser le paquet installé",
        'de': "Interpreter neu gestartet, um das installierte Paket zu verwenden",
    },
    "{path} could not be created: {error}": {
        'pt': "Não foi possível criar {path}: {error}",
        'es': "No se pudo crear {path}: {error}",
        'fr': "Impossible de créer {path} : {error}",
        'de': "{path} konnte nicht angelegt werden: {error}",
    },
    "This Python cannot create virtual environments. On Linux, install support with: sudo apt install python3-venv": {
        'pt': "Este Python não consegue criar ambientes virtuais. No Linux, instala o suporte com: sudo apt install python3-venv",
        'es': "Este Python no puede crear entornos virtuales. En Linux, instale el soporte con: sudo apt install python3-venv",
        'fr': "Ce Python ne peut pas créer d’environnements virtuels. Sous Linux, installez la prise en charge avec : sudo apt install python3-venv",
        'de': "Dieses Python kann keine virtuellen Umgebungen anlegen. Unter Linux installieren Sie die Unterstützung mit: sudo apt install python3-venv",
    },
    "Interpreter restarted with the tpy environment": {
        'pt': "Interpretador reiniciado com o ambiente do tpy",
        'es': "Intérprete reiniciado con el entorno de tpy",
        'fr': "Interpréteur redémarré avec l’environnement de tpy",
        'de': "Interpreter mit der tpy-Umgebung neu gestartet",
    },
    "Setting up the Python environment  (first time only)": {
        'pt': "Preparar o ambiente Python  (só na primeira vez)",
        'es': "Preparando el entorno de Python  (solo la primera vez)",
        'fr': "Préparation de l’environnement Python  (première fois seulement)",
        'de': "Python-Umgebung wird eingerichtet  (nur beim ersten Mal)",
    },
    "Could not start: {error}": {
        'pt': "Não foi possível iniciar: {error}",
        'es': "No se pudo iniciar: {error}",
        'fr': "Impossible de démarrer : {error}",
        'de': "Konnte nicht gestartet werden: {error}",
    },
    'Running the tests…  To interrupt: "Stop"': {
        'pt': "A executar os testes…  Para interromper: «Parar»",
        'es': "Ejecutando las pruebas…  Para interrumpir: «Detener»",
        'fr': "Exécution des tests…  Pour interrompre : « Arrêter »",
        'de': "Tests laufen…  Zum Abbrechen: „Stopp“",
    },
    'Installing…  To interrupt: "Stop"': {
        'pt': "A instalar…  Para interromper: «Parar»",
        'es': "Instalando…  Para interrumpir: «Detener»",
        'fr': "Installation…  Pour interrompre : « Arrêter »",
        'de': "Installation läuft…  Zum Abbrechen: „Stopp“",
    },
    'Setting up the environment…  To interrupt: "Stop"': {
        'pt': "A preparar o ambiente…  Para interromper: «Parar»",
        'es': "Preparando el entorno…  Para interrumpir: «Detener»",
        'fr': "Préparation de l’environnement…  Pour interrompre : « Arrêter »",
        'de': "Umgebung wird eingerichtet…  Zum Abbrechen: „Stopp“",
    },
    "pytest is not installed": {
        'pt': "O pytest não está instalado",
        'es': "pytest no está instalado",
        'fr': "pytest n’est pas installé",
        'de': "pytest ist nicht installiert",
    },
    "pytest is not installed. Install it now?": {
        'pt': "O pytest não está instalado. Instalar agora?",
        'es': "pytest no está instalado. ¿Instalarlo ahora?",
        'fr': "pytest n’est pas installé. L’installer maintenant ?",
        'de': "pytest ist nicht installiert. Jetzt installieren?",
    },
    "pytest is the testing tool used in the course. It is installed with pip, in the editor’s Python, and then the tests run.": {
        'pt': "O pytest é a ferramenta de testes usada no curso. É instalado com o pip, no mesmo Python do editor, e depois os testes são executados.",
        'es': "pytest es la herramienta de pruebas de la asignatura. Se instala con pip, en el mismo Python del editor, y después se ejecutan las pruebas.",
        'fr': "pytest est l’outil de tests utilisé dans le cours. Il est installé avec pip, dans le Python de l’éditeur, puis les tests sont exécutés.",
        'de': "pytest ist das Testwerkzeug des Kurses. Es wird mit pip im Python des Editors installiert, danach laufen die Tests.",
    },
    "Install pytest": {
        'pt': "Instalar pytest",
        'es': "Instalar pytest",
        'fr': "Installer pytest",
        'de': "pytest installieren",
    },
    "Environment setup interrupted": {
        'pt': "Preparação do ambiente interrompida",
        'es': "Preparación del entorno interrumpida",
        'fr': "Préparation de l’environnement interrompue",
        'de': "Einrichtung der Umgebung abgebrochen",
    },
    "Python environment ready at {path}": {
        'pt': "Ambiente Python pronto em {path}",
        'es': "Entorno de Python listo en {path}",
        'fr': "Environnement Python prêt dans {path}",
        'de': "Python-Umgebung bereit: {path}",
    },
    "The environment could not be set up: see the message above": {
        'pt': "Não foi possível preparar o ambiente: vê a mensagem acima",
        'es': "No se pudo preparar el entorno: vea el mensaje de arriba",
        'fr': "Impossible de préparer l’environnement : voir le message ci-dessus",
        'de': "Die Umgebung konnte nicht eingerichtet werden: siehe Meldung oben",
    },
    "Installation interrupted": {
        'pt': "Instalação interrompida",
        'es': "Instalación interrumpida",
        'fr': "Installation interrompue",
        'de': "Installation abgebrochen",
    },
    "Installation complete": {
        'pt': "Instalação concluída",
        'es': "Instalación completada",
        'fr': "Installation terminée",
        'de': "Installation abgeschlossen",
    },
    "The installation failed: see the message above": {
        'pt': "A instalação falhou: vê a mensagem acima",
        'es': "La instalación falló: vea el mensaje de arriba",
        'fr': "L’installation a échoué : voir le message ci-dessus",
        'de': "Die Installation ist fehlgeschlagen: siehe Meldung oben",
    },
    "Tests interrupted": {
        'pt': "Testes interrompidos",
        'es': "Pruebas interrumpidas",
        'fr': "Tests interrompus",
        'de': "Tests abgebrochen",
    },
    "No tests found: pytest looks for test_*.py files with test_... functions": {
        'pt': "Não foram encontrados testes: o pytest procura ficheiros test_*.py com funções test_...",
        'es': "No se encontraron pruebas: pytest busca archivos test_*.py con funciones test_...",
        'fr': "Aucun test trouvé : pytest cherche des fichiers test_*.py contenant des fonctions test_...",
        'de': "Keine Tests gefunden: pytest sucht nach Dateien test_*.py mit Funktionen test_...",
    },
    "pytest could not run: see the message above": {
        'pt': "O pytest não conseguiu correr: vê a mensagem acima",
        'es': "pytest no pudo ejecutarse: vea el mensaje de arriba",
        'fr': "pytest n’a pas pu s’exécuter : voir le message ci-dessus",
        'de': "pytest konnte nicht ausgeführt werden: siehe Meldung oben",
    },
    "Tests: {summary}": {
        'pt': "Testes: {summary}",
        'es': "Pruebas: {summary}",
        'fr': "Tests : {summary}",
        'de': "Tests: {summary}",
    },
    "The tests failed: see the message above": {
        'pt': "Os testes falharam: vê a mensagem acima",
        'es': "Las pruebas fallaron: vea el mensaje de arriba",
        'fr': "Les tests ont échoué : voir le message ci-dessus",
        'de': "Die Tests sind fehlgeschlagen: siehe Meldung oben",
    },
    "folder .venv": {
        'pt': ".venv da pasta",
        'es': ".venv de la carpeta",
        'fr': ".venv du dossier",
        'de': ".venv des Ordners",
    },
    "tpy environment": {
        'pt': "ambiente do tpy",
        'es': "entorno de tpy",
        'fr': "environnement tpy",
        'de': "tpy-Umgebung",
    },
    "no environment": {
        'pt': "sem ambiente",
        'es': "sin entorno",
        'fr': "sans environnement",
        'de': "keine Umgebung",
    },
    "The environment {path} does not work (perhaps Python was updated or removed). The tpy environment will be used.": {
        'pt': "O ambiente {path} não funciona (talvez o Python tenha sido atualizado ou removido). Vai ser usado o ambiente do tpy.",
        'es': "El entorno {path} no funciona (quizá Python se actualizó o se eliminó). Se usará el entorno de tpy.",
        'fr': "L’environnement {path} ne fonctionne pas (Python a peut-être été mis à jour ou supprimé). L’environnement tpy sera utilisé.",
        'de': "Die Umgebung {path} funktioniert nicht (vielleicht wurde Python aktualisiert oder entfernt). Es wird die tpy-Umgebung verwendet.",
    },
    'This Python installation does not include Tkinter.\nReinstall Python from python.org and keep the "tcl/tk and IDLE" option selected.': {
        'pt': "Esta instalação do Python não inclui o Tkinter.\nReinstala o Python a partir de python.org e mantém selecionada a opção «tcl/tk and IDLE».",
        'es': "Esta instalación de Python no incluye Tkinter.\nReinstale Python desde python.org y mantenga seleccionada la opción «tcl/tk and IDLE».",
        'fr': "Cette installation de Python n’inclut pas Tkinter.\nRéinstallez Python depuis python.org en laissant cochée l’option « tcl/tk and IDLE ».",
        'de': "Diese Python-Installation enthält kein Tkinter.\nInstallieren Sie Python erneut von python.org und lassen Sie die Option „tcl/tk and IDLE“ ausgewählt.",
    },
    "try it in the console": {
        'pt': "experimentar na consola",
        'es': "probar en la consola",
        'fr': "essayer dans la console",
        'de': "in der Konsole ausprobieren",
    },
    "Copy information": {
        'pt': "Copiar informação",
        'es': "Copiar información",
        'fr': "Copier les informations",
        'de': "Informationen kopieren",
    },
    "Wait for the program to finish before trying this.": {
        'pt': "Espera que o programa termine para experimentar.",
        'es': "Espere a que termine el programa para probarlo.",
        'fr': "Attendez la fin du programme pour essayer.",
        'de': "Warten Sie, bis das Programm beendet ist.",
    },
    "Example copied to the console: press Enter.": {
        'pt': "Exemplo copiado para a consola: carrega em Enter.",
        'es': "Ejemplo copiado en la consola: pulse Intro.",
        'fr': "Exemple copié dans la console : appuyez sur Entrée.",
        'de': "Beispiel in die Konsole kopiert: Enter drücken.",
    },
    "Information copied. Paste it into your message when you ask for help.": {
        'pt': "Informação copiada. Cola-a na mensagem em que pedes ajuda.",
        'es': "Información copiada. Péguela en el mensaje en el que pide ayuda.",
        'fr': "Informations copiées. Collez-les dans votre demande d’aide.",
        'de': "Informationen kopiert. Fügen Sie sie in Ihre Bitte um Hilfe ein.",
    },
    "Executable: {path}": {
        'pt': "Executável: {path}",
        'es': "Ejecutable: {path}",
        'fr': "Exécutable : {path}",
        'de': "Programm: {path}",
    },
    "Environment: {env}": {
        'pt': "Ambiente: {env}",
        'es': "Entorno: {env}",
        'fr': "Environnement : {env}",
        'de': "Umgebung: {env}",
    },
    "System: {system}": {
        'pt': "Sistema: {system}",
        'es': "Sistema: {system}",
        'fr': "Système : {system}",
        'de': "System: {system}",
    },
    "Folder: {folder}": {
        'pt': "Pasta: {folder}",
        'es': "Carpeta: {folder}",
        'fr': "Dossier : {folder}",
        'de': "Ordner: {folder}",
    },
    "Switch the interface to {language}?": {
        'pt': "Mudar a interface para {language}?",
        'es': "¿Cambiar la interfaz a {language}?",
        'fr': "Passer l’interface en {language} ?",
        'de': "Oberfläche auf {language} umstellen?",
    },
    "The window will reload. Open files stay open, but the variables in the console are lost.": {
        'pt': "A janela vai ser recarregada. Os ficheiros abertos continuam abertos, mas as variáveis da consola perdem-se.",
        'es': "La ventana se recargará. Los archivos abiertos seguirán abiertos, pero se perderán las variables de la consola.",
        'fr': "La fenêtre va être rechargée. Les fichiers ouverts restent ouverts, mais les variables de la console sont perdues.",
        'de': "Das Fenster wird neu geladen. Geöffnete Dateien bleiben geöffnet, aber die Variablen der Konsole gehen verloren.",
    },
    "Switch": {
        'pt': "Mudar",
        'es': "Cambiar",
        'fr': "Changer",
        'de': "Umstellen",
    },
}

PLURALS = {
    "Next to each line: how many times it ran. Line {line} ran the most: {n} time.": {
        'pt': ("Ao lado de cada linha: quantas vezes correu. A linha {line} foi a que mais correu: {n} vez.", "Ao lado de cada linha: quantas vezes correu. A linha {line} foi a que mais correu: {n} vezes."),
        'es': ("Junto a cada línea: cuántas veces se ejecutó. La línea {line} es la que más se ejecutó: {n} vez.", "Junto a cada línea: cuántas veces se ejecutó. La línea {line} es la que más se ejecutó: {n} veces."),
        'fr': ("À côté de chaque ligne : combien de fois elle a été exécutée. La ligne {line} est la plus exécutée : {n} fois.", "À côté de chaque ligne : combien de fois elle a été exécutée. La ligne {line} est la plus exécutée : {n} fois."),
        'de': ("Neben jeder Zeile: wie oft sie lief. Zeile {line} lief am häufigsten: {n}-mal.", "Neben jeder Zeile: wie oft sie lief. Zeile {line} lief am häufigsten: {n}-mal."),
    },
    "{n} more call": {
        'pt': ("mais {n} chamada", "mais {n} chamadas"),
        'es': ("{n} llamada más", "{n} llamadas más"),
        'fr': ("{n} appel de plus", "{n} appels de plus"),
        'de': ("{n} weiterer Aufruf", "{n} weitere Aufrufe"),
    },
    "There is a new version of the test file {names}. Replace yours?": {
        'pt': ('Há uma versão nova do ficheiro de testes {names}. Substituir o teu?', 'Há versões novas dos ficheiros de testes {names}. Substituir os teus?'),
        'es': ('Hay una versión nueva del archivo de pruebas {names}. ¿Reemplazar el suyo?', 'Hay versiones nuevas de los archivos de pruebas {names}. ¿Reemplazar los suyos?'),
        'fr': ('Il existe une nouvelle version du fichier de tests {names}. Remplacer le vôtre ?', 'Il existe de nouvelles versions des fichiers de tests {names}. Remplacer les vôtres ?'),
        'de': ('Es gibt eine neue Version der Testdatei {names}. Ihre ersetzen?', 'Es gibt neue Versionen der Testdateien {names}. Ihre ersetzen?'),
    },
    "Worksheet ready in {folder}: {n} new file.": {
        'pt': ("Ficha preparada em {folder}: {n} ficheiro novo.", "Ficha preparada em {folder}: {n} ficheiros novos."),
        'es': ("Ficha lista en {folder}: {n} archivo nuevo.", "Ficha lista en {folder}: {n} archivos nuevos."),
        'fr': ("Fiche prête dans {folder} : {n} nouveau fichier.", "Fiche prête dans {folder} : {n} nouveaux fichiers."),
        'de': ("Arbeitsblatt bereit in {folder}: {n} neue Datei.", "Arbeitsblatt bereit in {folder}: {n} neue Dateien."),
    },
    "tpy was not closed properly. There are unsaved changes in {n} file:": {
        'pt': ("O tpy não foi fechado corretamente. Há alterações por guardar em {n} ficheiro:", "O tpy não foi fechado corretamente. Há alterações por guardar em {n} ficheiros:"),
        'es': ("tpy no se cerró correctamente. Hay cambios sin guardar en {n} archivo:", "tpy no se cerró correctamente. Hay cambios sin guardar en {n} archivos:"),
        'fr': ("tpy n’a pas été fermé correctement. Il y a des modifications non enregistrées dans {n} fichier :", "tpy n’a pas été fermé correctement. Il y a des modifications non enregistrées dans {n} fichiers :"),
        'de': ("tpy wurde nicht richtig beendet. Es gibt ungespeicherte Änderungen in {n} Datei:", "tpy wurde nicht richtig beendet. Es gibt ungespeicherte Änderungen in {n} Dateien:"),
    },
    "The program created {n} plot but never showed it: add plt.show() at the end to see it.": {
        'pt': ("O programa criou {n} gráfico mas não o mostrou: acrescenta plt.show() no fim para o ver.", "O programa criou {n} gráficos mas não os mostrou: acrescenta plt.show() no fim para os ver."),
        'es': ("El programa creó {n} gráfico pero no lo mostró: añada plt.show() al final para verlo.", "El programa creó {n} gráficos pero no los mostró: añada plt.show() al final para verlos."),
        'fr': ("Le programme a créé {n} graphique sans l’afficher : ajoutez plt.show() à la fin pour le voir.", "Le programme a créé {n} graphiques sans les afficher : ajoutez plt.show() à la fin pour les voir."),
        'de': ("Das Programm hat {n} Diagramm erstellt, aber nicht angezeigt: Fügen Sie am Ende plt.show() hinzu, um es zu sehen.", "Das Programm hat {n} Diagramme erstellt, aber nicht angezeigt: Fügen Sie am Ende plt.show() hinzu, um sie zu sehen."),
    },
    "{n} line": {
        'pt': ("{n} linha", "{n} linhas"),
        'es': ("{n} línea", "{n} líneas"),
        'fr': ("{n} ligne", "{n} lignes"),
        'de': ("{n} Zeile", "{n} Zeilen"),
    },
    "{n} replacement": {
        'pt': ("{n} substituição", "{n} substituições"),
        'es': ("{n} reemplazo", "{n} reemplazos"),
        'fr': ("{n} remplacement", "{n} remplacements"),
        'de': ("{n} Ersetzung", "{n} Ersetzungen"),
    },
    "{n} match": {
        'pt': ("{n} ocorrência", "{n} ocorrências"),
        'es': ("{n} coincidencia", "{n} coincidencias"),
        'fr': ("{n} occurrence", "{n} occurrences"),
        'de': ("{n} Treffer", "{n} Treffer"),
    },
    "{n} passed": {
        'pt': ("{n} passou", "{n} passaram"),
        'es': ("{n} superada", "{n} superadas"),
        'fr': ("{n} réussi", "{n} réussis"),
        'de': ("{n} bestanden", "{n} bestanden"),
    },
    "{n} failed": {
        'pt': ("{n} falhou", "{n} falharam"),
        'es': ("{n} fallida", "{n} fallidas"),
        'fr': ("{n} échoué", "{n} échoués"),
        'de': ("{n} fehlgeschlagen", "{n} fehlgeschlagen"),
    },
    "{n} error": {
        'pt': ("{n} com erro", "{n} com erro"),
        'es': ("{n} con error", "{n} con errores"),
        'fr': ("{n} en erreur", "{n} en erreur"),
        'de': ("{n} mit Fehler", "{n} mit Fehlern"),
    },
    "{n} skipped": {
        'pt': ("{n} ignorado", "{n} ignorados"),
        'es': ("{n} omitida", "{n} omitidas"),
        'fr': ("{n} ignoré", "{n} ignorés"),
        'de': ("{n} übersprungen", "{n} übersprungen"),
    },
    "{n} expected failure": {
        'pt': ("{n} falha esperada", "{n} falhas esperadas"),
        'es': ("{n} fallo esperado", "{n} fallos esperados"),
        'fr': ("{n} échec attendu", "{n} échecs attendus"),
        'de': ("{n} erwarteter Fehlschlag", "{n} erwartete Fehlschläge"),
    },
    "{n} unexpectedly passed": {
        'pt': ("{n} passou inesperadamente", "{n} passaram inesperadamente"),
        'es': ("{n} superada inesperadamente", "{n} superadas inesperadamente"),
        'fr': ("{n} réussi de façon inattendue", "{n} réussis de façon inattendue"),
        'de': ("{n} unerwartet bestanden", "{n} unerwartet bestanden"),
    },
}


# --- src/i18n.py ---
import os



# -- línguas -----------------------------------------------------------------
#
# Os textos da interface estão em inglês no código e passam por _(). As
# traduções estão em TRANSLATIONS (translations.py), com todas as línguas lado a
# lado. Para acrescentar uma língua: um código em LANGUAGES e uma coluna em
# cada entrada de TRANSLATIONS, PLURALS e HELP.

LANGUAGES = {"en": "English (US)", "pt": "Português", "es": "Español",
             "fr": "Français", "de": "Deutsch"}
_LANG = {"code": "en"}


def detect_language():
    """Língua do sistema, se for uma das disponíveis; senão, inglês."""
    if os.name == "nt":
        try:
            import ctypes
            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            code = {0x09: "en", 0x16: "pt", 0x0A: "es", 0x0C: "fr", 0x07: "de"}.get(primary)
            if code:
                return code
        except Exception:
            pass
    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(variable, "")
        for item in value.split(":"):
            code = item[:2].lower()
            if code in LANGUAGES:
                return code
        if value:
            break
    return "en"


def set_language(code):
    _LANG["code"] = code if code in LANGUAGES else "en"


def current_language():
    return _LANG["code"]


def _localize_keys(text):
    # Nos teclados alemães, Ctrl chama-se Strg.
    return text.replace("Ctrl+", "Strg+") if _LANG["code"] == "de" else text


def _(text):
    """Texto na língua atual (a chave é o texto em inglês)."""
    code = _LANG["code"]
    if code != "en":
        text = TRANSLATIONS.get(text, {}).get(code, text)
    return _localize_keys(text)


def _n(singular, plural, n, **fields):
    """Singular ou plural na língua atual; {n} é substituído pelo número
    (e os outros campos, se os houver)."""
    forms = PLURALS.get(singular, {}).get(_LANG["code"], (singular, plural))
    return _localize_keys(forms[0 if n == 1 else 1].format(n=n, **fields))


def shortcut(keys):
    """Atalho como se escreve na língua atual (por exemplo, Strg+S em alemão)."""
    return _localize_keys(keys)


# --- src/shortcuts.py ---
import re



# -- atalhos do teclado ------------------------------------------------------
#
# A única lista de atalhos. Daqui saem as teclas ligadas, as dicas dos botões, a
# página inicial, os menus e a tabela da ajuda (HELP, em help_text.py, usa os
# nomes das ações). A primeira tecla é a principal, que se mostra nos botões e se
# usa nas fichas. As outras são alternativas para quem vem de outros editores ou
# tem um portátil em que as teclas F pedem Fn.

SHORTCUTS = {
    "run": ("Ctrl+R", "F5"),
    "tests": ("Ctrl+T", "F6"),
    "stop": ("Shift+F5",),               # em toda a janela
    "interrupt": ("Ctrl+C",),            # na consola
    "step": ("Alt+R",),                  # nunca Ctrl+Alt, que é o AltGr
    "step_first": ("Alt+Shift+R",),
    "next": ("Alt+→",),
    "back": ("Alt+←",),
    "out": ("Alt+↑",),
    "side": ("F4",),
    "classroom": ("F8",),
    "packages": ("F7",),
    "help": ("F1",),
    "save": ("Ctrl+S",),
    "new": ("Ctrl+N",),
    "open": ("Ctrl+O",),
    "find_open": ("Ctrl+P",),
    "close": ("Ctrl+W",),
    "tab_left": ("Ctrl+Shift+PgUp",),
    "tab_right": ("Ctrl+Shift+PgDn",),
    "quit": ("Ctrl+Q",),
    "find": ("Ctrl+F",),
    "replace": ("Ctrl+H",),
    "goto": ("Ctrl+G",),
    "select_all": ("Ctrl+A",),
    "duplicate": ("Ctrl+D",),            # no editor
    "undo": ("Ctrl+Z",),
    "redo": ("Ctrl+Y", "Ctrl+Shift+Z"),
    "complete": ("Ctrl+Space", "Ctrl+J"),
    "indent": ("Tab",),
    "unindent": ("Shift+Tab",),
    "comment": ("Ctrl+/",),
    "zoom_in": ("Ctrl+=",),
    "zoom_out": ("Ctrl+-",),
    "zoom_reset": ("Ctrl+0",),
    "clear": ("Ctrl+L",),
    "eof": ("Ctrl+D",),                  # na consola
}

_KEYSYMS = {"→": "Right", "←": "Left", "↑": "Up", "PgUp": "Prior", "PgDn": "Next",
            "Space": "space", "/": "slash", "=": "equal", "-": "minus"}


def key_sequence(keys):
    """O evento do Tk de uma tecla: «Ctrl+Shift+Z» é <Control-Shift-Z>."""
    *modifiers, key = keys.split("+")
    key = _KEYSYMS.get(key, key)
    if len(key) == 1:
        key = key.upper() if "Shift" in modifiers else key.lower()
    names = [{"Ctrl": "Control"}.get(name, name) for name in modifiers]
    return "<" + "-".join(names + [key]) + ">"


def bind_shortcut(widget, action, command):
    """Liga todas as teclas da ação. ``command`` recebe o evento."""
    for keys in SHORTCUTS[action]:
        widget.bind(key_sequence(keys), command)


def _key_name(keys):
    return shortcut(re.sub(r"\bSpace$", lambda m: _("Space"), keys))


def main_key(action):
    """A tecla principal, para os botões, os menus e a página inicial."""
    return _key_name(SHORTCUTS[action][0])


def with_keys(text, action):
    """Uma dica com as teclas no fim: «Guardar (Ctrl+S)»."""
    names = [_key_name(keys) for keys in SHORTCUTS[action]]
    keys = names[0] if len(names) == 1 else _("{main} or {other}").format(
        main=names[0], other=names[1])
    return f"{text} ({keys})"


def table_keys(actions):
    """As teclas de uma linha da ajuda. Pode juntar várias ações («next back»)."""
    return "  /  ".join(_key_name(keys) for action in actions.split()
                        for keys in SHORTCUTS[action])


# --- src/backend.py ---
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


# --- src/storage.py ---
import json
import os
import shutil
import sys
import tempfile
import time



def data_dir():
    """Pasta de dados do tpy, fora dos Documentos (longe do OneDrive)."""
    home = os.path.expanduser("~")
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or home
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    return os.path.join(base, APP_NAME)


# -- histórico local de versões ------------------------------------------------

HISTORY_LIMIT = 50


def history_dir():
    return os.environ.get("TPY_HISTORY") or os.path.join(data_dir(), "history")


# -- recuperação ---------------------------------------------------------------
#
# Cópia das alterações por guardar, poucos segundos depois de cada mudança,
# para as recuperar se o computador desligar ou o editor terminar sem fechar
# a janela. Cada ficheiro aberto com alterações tem um JSON na pasta de
# recuperação; é apagado quando o ficheiro é guardado ou fechado.

def recovery_dir():
    return os.environ.get("TPY_RECOVERY") or os.path.join(data_dir(), "recovery")


def _recovery_file(path):
    import hashlib
    key = hashlib.sha1(os.path.normcase(os.path.abspath(path)).encode("utf-8")).hexdigest()
    return os.path.join(recovery_dir(), f"{key[:16]}-{os.getpid()}.json")


def write_recovery(path, text):
    target = _recovery_file(path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    temporary = target + ".tmp"
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump({"path": os.path.abspath(path), "text": text, "pid": os.getpid(),
                   "time": time.time()}, f)
    os.replace(temporary, target)


def drop_recovery(path):
    record = _recovery_file(path)
    try:
        with open(record, encoding="utf-8") as f:
            if json.load(f).get("pid") != os.getpid():
                return
    except (OSError, ValueError, AttributeError):
        return
    remove_record(record)


def remove_record(record):
    try:
        os.remove(record)
    except OSError:
        pass


def process_alive(pid):
    """O processo ``pid`` ainda está a correr (outra janela do tpy)?"""
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
            if not handle:
                return False
            code = ctypes.c_ulong()
            kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            kernel32.CloseHandle(handle)
            return code.value == 259  # STILL_ACTIVE
        except Exception:
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


RECOVERY_BEAT_S = 30         # de quanto em quanto tempo uma janela aberta renova os seus registos


def touch_recovery(path):
    """O registo continua a ser desta janela, que ainda está aberta."""
    try:
        os.utime(_recovery_file(path))
    except OSError:
        pass


def recovery_in_use(record, pid):
    """O registo é de uma janela aberta? O número de um processo que terminou pode
    já ser de outro programa: uma janela aberta também renova o registo."""
    try:
        recent = abs(time.time() - os.path.getmtime(record)) < 4 * RECOVERY_BEAT_S
    except OSError:
        return False
    return recent and isinstance(pid, int) and (pid == os.getpid() or process_alive(pid))


def pending_recoveries(with_records=False):
    """Alterações por guardar deixadas por um tpy que não fechou bem:
    [(caminho, texto)]. As que já não diferem do disco são apagadas; as de
    outra janela do tpy aberta ficam para ela."""
    folder = recovery_dir()
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    found = []
    for name in names:
        if not name.endswith(".json"):
            continue
        record = os.path.join(folder, name)
        try:
            with open(record, encoding="utf-8") as f:
                data = json.load(f)
            path, text, pid = data["path"], data["text"], data.get("pid")
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if recovery_in_use(record, pid):
            continue
        try:
            with open(path, "rb") as f:
                disk = decode_source(f.read())[0].replace("\r\n", "\n").replace("\r", "\n")
        except OSError:
            disk = None
        if disk == text:
            remove_record(record)
        else:
            found.append((path, text, record) if with_records else (path, text))
    return found


def _history_folder(path):
    import hashlib
    key = hashlib.sha1(os.path.normcase(os.path.abspath(path)).encode("utf-8")).hexdigest()
    return os.path.join(history_dir(), key[:16])


def list_versions(path):
    """Versões guardadas de um ficheiro: [(datetime, caminho)], a mais recente primeiro."""
    import datetime
    folder = _history_folder(path)
    try:
        names = sorted((n for n in os.listdir(folder) if n.endswith(".txt") and n != "path.txt"),
                       reverse=True)
    except OSError:
        return []
    versions = []
    for name in names:
        try:
            moment = datetime.datetime.strptime(name[:-4], "%Y%m%d-%H%M%S-%f")
        except ValueError:
            continue
        versions.append((moment, os.path.join(folder, name)))
    return versions


def read_version(version_path):
    with open(version_path, encoding="utf-8") as f:
        return f.read()


def save_version(path, text):
    """Guarda uma cópia de ``text`` no histórico de ``path``, se for diferente da
    última. Mantém as HISTORY_LIMIT mais recentes. Devolve o caminho ou None."""
    import datetime
    versions = list_versions(path)
    if versions:
        try:
            if read_version(versions[0][1]) == text:
                return None
        except OSError:
            pass
    folder = _history_folder(path)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "path.txt"), "w", encoding="utf-8") as f:
        f.write(os.path.abspath(path))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = os.path.join(folder, stamp + ".txt")
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    for _, old in list_versions(path)[HISTORY_LIMIT:]:
        try:
            os.remove(old)
        except OSError:
            pass
    return target


def moved_path(path, old, new):
    """``path`` depois de ``old`` (um ficheiro ou uma pasta) passar a chamar-se ``new``."""
    if not is_inside(path, old):
        return path
    return os.path.normpath(os.path.join(new, os.path.relpath(path, old)))


def move_history(old, new):
    """As versões anteriores acompanham um ficheiro (ou os de uma pasta) que mudou de nome."""
    try:
        names = os.listdir(history_dir())
    except OSError:
        return
    for name in names:
        source = os.path.join(history_dir(), name)
        try:
            with open(os.path.join(source, "path.txt"), encoding="utf-8") as f:
                path = f.read()
            if not is_inside(path, old):
                continue
            target = _history_folder(moved_path(path, old, new))
            os.makedirs(target, exist_ok=True)
            with open(os.path.join(target, "path.txt"), "w", encoding="utf-8") as f:
                f.write(moved_path(path, old, new))
            if target != source:
                for version in os.listdir(source):
                    if version != "path.txt":
                        os.replace(os.path.join(source, version), os.path.join(target, version))
                shutil.rmtree(source)
        except (OSError, ValueError):
            continue


def nearest_folder(path):
    """``path`` ou, se já não existir (apagada, pen retirada), a pasta acima mais próxima."""
    while not os.path.isdir(path):
        parent = os.path.dirname(path)
        if parent == path:
            return default_folder()
        path = parent
    return path


def format_moment(moment):
    """Data e hora como se escreve na língua atual."""
    pattern = "%Y-%m-%d %H:%M:%S" if _LANG["code"] == "en" else "%d/%m/%Y %H:%M:%S"
    return moment.strftime(pattern)


def config_path():
    override = os.environ.get("TPY_CONFIG")
    if override:
        return override
    home = os.path.expanduser("~")
    if os.name == "nt":
        base = os.environ.get("APPDATA") or home
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return os.path.join(base, APP_NAME, "config.json")


def load_config():
    try:
        with open(config_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def atomic_write(path, data):
    """Substitui o ficheiro só após gravar todos os bytes, no mesmo volume."""
    path = os.path.realpath(path)
    with tempfile.NamedTemporaryFile(dir=os.path.dirname(path), delete=False) as f:
        temp = f.name
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            if os.path.exists(path):
                shutil.copymode(path, temp)
            os.replace(temp, path)
        finally:
            f.close()
            try:
                os.unlink(temp)
            except FileNotFoundError:
                pass


def save_config(data):
    """Grava num ficheiro temporário e só depois o troca: uma falha a meio (falta
    de energia, disco cheio) nunca deixa a configuração cortada."""
    path = config_path()
    temporary = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(temporary, path)
    except OSError:
        try:
            os.remove(temporary)
        except OSError:
            pass


def same_file(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def copy_json(data):
    """Cópia independente de dados JSON (dicionários e listas por dentro)."""
    return json.loads(json.dumps(data))


RECENT_LIMIT = 8


def update_recent(recent, path, limit=RECENT_LIMIT):
    """Pastas recentes, a mais recente primeiro e sem repetições."""
    key = os.path.normcase(os.path.abspath(path))
    if not isinstance(recent, list):
        recent = []
    others = [p for p in recent
              if isinstance(p, str) and os.path.normcase(os.path.abspath(p)) != key]
    return ([path] + others)[:limit]


CWD_IS_LOCKED = os.name == "nt"


def is_inside(path, folder):
    """``path`` é ``folder`` ou fica dentro dela."""
    path = os.path.normcase(os.path.abspath(path))
    folder = os.path.normcase(os.path.abspath(folder))
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def folder_label(path, home=None):
    """«semana03   (Documents\\Python)»: o nome e onde fica, a partir da pasta pessoal."""
    home = home or os.path.expanduser("~")
    path = os.path.normpath(path)
    name = os.path.basename(path) or path
    parent = os.path.dirname(path)
    try:
        inside = os.path.relpath(parent, home)
    except ValueError:
        inside = parent
    if inside == ".":
        inside = "~"
    elif inside.startswith(".."):
        inside = parent
    if len(inside) > 48:
        inside = "\u2026" + inside[-47:]
    return f"{name}   ({inside})" if parent and parent != path else name


def windows_documents_folder():
    """Pasta Documentos indicada pelo Windows (pode estar no OneDrive)."""
    try:
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                        ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

        # FOLDERID_Documents = {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
        folder_id = GUID(0xFDD39AD0, 0x238F, 0x46AF,
                         (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
        path = ctypes.c_wchar_p()
        result = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(folder_id), 0, None, ctypes.byref(path))
        if result != 0:
            return None
        try:
            return path.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path)
    except Exception:
        return None


def default_folder():
    """Primeira utilização: a pasta Documentos do utilizador."""
    if os.name == "nt":
        documents = windows_documents_folder()
        if documents and os.path.isdir(documents):
            return documents
    home = os.path.expanduser("~")
    for name in ("Documents", "Documentos"):
        documents = os.path.join(home, name)
        if os.path.isdir(documents):
            return documents
    return home


def decode_source(data):
    """Texto de um ficheiro: UTF-8 (com ou sem BOM); senão Windows-1252."""
    try:
        return data.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace"), "cp1252"


# --- src/environments.py ---
import os
import re
import subprocess
import sys



def pip_command(packages, python=None):
    if isinstance(packages, str):
        packages = [packages]
    return [python or python_executable(), "-m", "pip", "install",
            "--disable-pip-version-check", *packages]


# -- ambientes virtuais ------------------------------------------------------
#
# Ordem de escolha: um .venv na pasta aberta (ou numa pasta acima, sem chegar à
# pasta pessoal); senão, o ambiente do tpy, fora dos Documentos (longe do
# OneDrive) e válido para qualquer pasta; senão, o Python que corre o editor.

def managed_venv_dir():
    return os.environ.get("TPY_VENV") or os.path.join(data_dir(), "venv")


def venv_python(venv_dir):
    if os.name == "nt":
        return os.path.join(venv_dir, "Scripts", "python.exe")
    return os.path.join(venv_dir, "bin", "python")


def find_project_venv(folder):
    """Um .venv na pasta ou numa pasta acima (sem incluir a pasta pessoal)."""
    home = os.path.normcase(os.path.abspath(os.path.expanduser("~")))
    current = os.path.abspath(folder)
    while os.path.normcase(current) != home:
        candidate = os.path.join(current, ".venv")
        if (os.path.isfile(os.path.join(candidate, "pyvenv.cfg"))
                and os.path.isfile(venv_python(candidate))):
            return candidate
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def venv_version(venv_dir):
    """Versão do Python registada em pyvenv.cfg (por exemplo, "3.13.5")."""
    try:
        with open(os.path.join(venv_dir, "pyvenv.cfg"), encoding="utf-8") as f:
            for line in f:
                key, _, value = line.partition("=")
                if key.strip() in ("version", "version_info"):
                    return value.strip()
    except OSError:
        pass
    return ""


_PYTHON_WORKS = {}


def python_works(python):
    """O Python arranca? Cada verificação arranca um processo (no Windows, com
    o antivírus, pode demorar um segundo) e é feita na thread da interface:
    o resultado fica guardado enquanto o executável não mudar."""
    try:
        key = (python, os.path.getmtime(python))
    except OSError:
        return False
    if key not in _PYTHON_WORKS:
        try:
            _PYTHON_WORKS[key] = subprocess.run(
                [python, "-c", "import sys"], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                **no_window_flags()).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False
    return _PYTHON_WORKS[key]


class PythonEnv:
    def __init__(self, kind, python, path=None, problem=None):
        self.kind = kind          # "project" (.venv), "managed" (tpy) ou "base"
        self.python = python
        self.path = path
        self.problem = problem

    def label(self):
        return {"project": _("folder .venv"), "managed": _("tpy environment"),
                "base": _("no environment")}[self.kind]


def managed_venv_usable():
    venv = managed_venv_dir()
    python = venv_python(venv)
    wanted = f"{sys.version_info.major}.{sys.version_info.minor}."
    return (os.path.isfile(python) and venv_version(venv).startswith(wanted)
            and python_works(python))


def select_environment(folder):
    problem = None
    project = find_project_venv(folder)
    if project:
        if python_works(venv_python(project)):
            return PythonEnv("project", venv_python(project), project)
        problem = _("The environment {path} does not work (perhaps Python was updated "
                    "or removed). The tpy environment will be used.").format(path=project)
    if managed_venv_usable():
        venv = managed_venv_dir()
        return PythonEnv("managed", venv_python(venv), venv, problem)
    return PythonEnv("base", python_executable(), None, problem)


COURSE_PACKAGES = ("pytest", "numpy", "matplotlib")


def launcher_has(package):
    import importlib.util
    return importlib.util.find_spec(package) is not None


def package_check_command(python):
    script = """import importlib, sys
print(sys.executable)
failed = False
for name in sys.argv[1:]:
    try:
        module = importlib.import_module(name)
        print(name, module.__version__)
    except Exception as exc:
        failed = True
        print(name, type(exc).__name__, exc)
sys.exit(int(failed))
"""
    return [python, "-c", script, *COURSE_PACKAGES]


def venv_create_command(venv_dir):
    # --clear: recria um ambiente antigo (por exemplo, de outra versão do Python).
    # --system-site-packages: os pacotes que o aluno já tinha no Python continuam
    # disponíveis. Sem isto, instalar um pacote escondia todos os outros.
    return [python_executable(), "-m", "venv", "--clear", "--system-site-packages", venv_dir]


def share_launcher_packages(venv_dir):
    """Se o próprio editor corre num ambiente virtual, --system-site-packages só
    mostra os pacotes do Python de base: juntar também os desse ambiente."""
    if sys.prefix == sys.base_prefix:
        return
    import site
    import sysconfig
    target = sysconfig.get_path("purelib", "nt" if os.name == "nt" else "posix_prefix",
                                {"base": venv_dir})
    try:
        with open(os.path.join(target, "tpy-launcher.pth"), "w", encoding="utf-8") as f:
            f.writelines(path + "\n" for path in site.getsitepackages())
    except OSError:
        pass


PACKAGE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9._,-]+\])?"
                        r"((==|>=|<=|~=|!=|>|<)[A-Za-z0-9.*+!_-]+)?$")
PYTEST_MISSING = "No module named pytest"


# --- src/language.py ---
import builtins
import io
import keyword
import re
import sys



# -- realce de sintaxe ---------------------------------------------------

def _highlight_regex():
    import keyword
    keywords = [k for k in keyword.kwlist if k not in ("def", "class")]
    names = [n for n in dir(builtins)
             if not n.startswith("_") and n not in keyword.kwlist]
    prefix = r"(?:[rRbBfFuU]|[rR][bBfF]|[bBfF][rR])?"
    sq3 = prefix + r"'''[^'\\]*(?:(?:\\.|'(?!''))[^'\\]*)*(?:''')?"
    dq3 = prefix + r'"""[^"\\]*(?:(?:\\.|"(?!""))[^"\\]*)*(?:""")?'
    sq = prefix + r"'[^'\\\n]*(?:\\.[^'\\\n]*)*'?"
    dq = prefix + r'"[^"\\\n]*(?:\\.[^"\\\n]*)*"?'
    return re.compile(
        r"(?P<comment>#[^\n]*)"
        rf"|(?P<string>{sq3}|{dq3}|{sq}|{dq})"
        r"|(?<![\w.])(?P<defkw>def|class)\s+(?P<definition>\w+)"
        rf"|(?<![\w.])(?P<keyword>{'|'.join(keywords)})(?!\w)"
        rf"|(?<![\w.])(?P<builtin>{'|'.join(names)})(?!\w)")


HIGHLIGHT_RE = _highlight_regex()
HIGHLIGHT_GROUPS = (("comment", "hl_comment"), ("string", "hl_string"),
                    ("defkw", "hl_keyword"), ("definition", "hl_definition"),
                    ("keyword", "hl_keyword"), ("builtin", "hl_builtin"))
HIGHLIGHT_MAX_CHARS = 300_000


def highlight_spans(src):
    """Lista de (etiqueta, início, fim) em posições de caracteres."""
    spans = []
    for match in HIGHLIGHT_RE.finditer(src):
        for group, tag in HIGHLIGHT_GROUPS:
            start, end = match.span(group)
            if start >= 0:
                spans.append((tag, start, end))
    return spans


# -- verificação de sintaxe e parênteses ---------------------------------------

def check_syntax(source, filename="<editor>"):
    """None se o código for válido; senão (linha, coluna inicial, coluna final,
    exceção). Só compila (nunca executa)."""
    import warnings
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            compile(source, filename, "exec", dont_inherit=True)
    except SyntaxError as exc:
        line = exc.lineno or 1
        start = max(0, (exc.offset or 1) - 1)
        end = start + 1
        if exc.end_offset and (exc.end_lineno in (None, line)) and exc.end_offset - 1 > start:
            end = exc.end_offset - 1
        return line, start, end, exc
    except (ValueError, OverflowError):
        return None
    return None


def mask_strings_and_comments(text):
    """O texto com textos e comentários trocados por espaços (mesmo tamanho),
    para os parênteses dentro deles não contarem."""
    if len(text) > HIGHLIGHT_MAX_CHARS:
        return text
    parts, last = [], 0
    for tag, start, end in highlight_spans(text):
        if tag in ("hl_string", "hl_comment") and start >= last:
            parts.append(text[last:start])
            parts.append(re.sub(r"[^\n]", " ", text[start:end]))
            last = end
    parts.append(text[last:])
    return "".join(parts)


INDENT_WIDTH = 2        # espaços de cada nível de indentação (a tecla Tab insere-os)


def expand_leading_tabs(text, size=INDENT_WIDTH, prefix="", suffix=""):
    """Converte só a indentação, mesmo ao colar dentro de um texto multilinha."""
    if "\t" not in text:
        return text
    import tokenize
    protected = set()
    try:
        tokens = tokenize.generate_tokens(io.StringIO(prefix + text + suffix).readline)
        for token in tokens:
            if token.type in (tokenize.STRING, getattr(tokenize, "FSTRING_MIDDLE", -1)):
                protected.update(range(token.start[0] + 1, token.end[0] + 1))
    except (SyntaxError, tokenize.TokenError):
        return text
    start = prefix.count("\n") + 1
    lines = text.split("\n")
    for pos, line in enumerate(lines):
        if pos + start in protected or (not pos and prefix.rsplit("\n", 1)[-1].strip()):
            continue
        lines[pos] = re.sub(r"^[ \t]+", lambda m: m[0].expandtabs(size), line)
    return "\n".join(lines)


BRACKET_PAIRS = {"(": ")", "[": "]", "{": "}"}
_CLOSING = {v: k for k, v in BRACKET_PAIRS.items()}


def matching_bracket(masked, offset):
    """Para o parêntese antes (ou depois) do cursor: (posição dele, posição do
    par ou None). None se não houver parêntese junto ao cursor."""
    for pos in (offset - 1, offset):
        if 0 <= pos < len(masked) and masked[pos] in "()[]{}":
            char = masked[pos]
            break
    else:
        return None
    if char in BRACKET_PAIRS:
        step, mine, other = 1, char, BRACKET_PAIRS[char]
    else:
        step, mine, other = -1, char, _CLOSING[char]
    depth = 0
    i = pos
    while 0 <= i < len(masked):
        c = masked[i]
        if c == mine:
            depth += 1
        elif c == other:
            depth -= 1
            if depth == 0:
                return pos, i
        i += step
    return pos, None


# -- dicas para os erros e duração ---------------------------------------------

def quote(text):
    """Texto entre aspas, como se escreve na língua atual."""
    left, right = {"pt": ("«", "»"), "es": ("«", "»"), "fr": ("« ", " »"),
                   "de": ("„", "“")}.get(_LANG["code"], ('"', '"'))
    return f"{left}{text}{right}"


def format_duration(seconds):
    """0.4213 -> "0,42 s" (vírgula fora do inglês); 75 -> "1 min 15 s"."""
    if seconds < 60:
        text = f"{seconds:.2f} s"
    else:
        minutes, rest = divmod(int(round(seconds)), 60)
        text = f"{minutes} min {rest:02d} s"
    return text if _LANG["code"] == "en" else text.replace(".", ",")


def format_count(n):
    """Contar: 950 -> "950"; 12345 -> "12k"; 2500000 -> "2,5M" (vírgula fora
    do inglês)."""
    if n < 10000:
        return str(n)
    if n < 1000000:
        return f"{n // 1000}k"
    text = f"{n / 1000000:.1f}M"
    return text if _LANG["code"] == "en" else text.replace(".", ",")


def explain_exception(info):
    """Dica curta para um erro, na língua atual (None se não houver regra).

    ``info`` vem do processo auxiliar: tipo, mensagem e, quando existem, o
    nome em causa, uma sugestão parecida, o tipo do objeto e o ficheiro.
    Regras fixas e previsíveis: explicam o erro, não dão a solução.
    """
    kind = info.get("type", "")
    msg = info.get("message", "")
    name = info.get("name")
    suggestion = info.get("suggestion")
    q = quote
    if kind == "UnboundLocalError":
        # O Python não preenche exc.name neste erro: o nome só vem na mensagem.
        found = re.search(r"local variable '(\w+)'", msg)
        if found:
            return _("The variable {name} is used in the function before it gets a value there. "
                     "If the value comes from outside, receive it as a parameter and give back "
                     "the new one with return.").format(name=q(found[1]))
    if kind == "NameError" and name:
        if suggestion:
            return _("The name {name} does not exist. Did you mean {suggestion}?").format(
                name=q(name), suggestion=q(suggestion))
        return _("The name {name} does not exist. Check the spelling or whether it is defined "
                 "before this line.").format(name=q(name))
    if kind == "ModuleNotFoundError" and name:
        return _("The module {name} is not installed or is misspelled. If it is a library such "
                 "as numpy, use \"Install package\".").format(name=q(name))
    if "NoneType" in msg and kind in ("TypeError", "AttributeError"):
        return _("A value is None. A function without return gives None: check that the "
                 "function returns a value with return.")
    if kind == "AttributeError" and name and info.get("object_type"):
        values = {"type": info["object_type"], "name": q(name)}
        if suggestion:
            return _("Values of type {type} do not have {name}. Did you mean {suggestion}?").format(
                suggestion=q(suggestion), **values)
        return _("Values of type {type} do not have {name}. Check the spelling; dir(x) lists "
                 "what is available.").format(**values)
    if kind == "TypeError":
        if "concatenate str" in msg or ("unsupported operand" in msg and "'str'" in msg):
            return _("Text (str) and a number are being combined. input() always returns text: "
                     "convert it with int(...) or float(...), or use str(...) to join a number "
                     "to text.")
        if "missing" in msg and "required positional argument" in msg:
            return _("The function was called with fewer arguments than it needs. Compare the "
                     "call with the def line.")
        if re.search(r"takes \d+ positional arguments? but \d+ (were|was) given", msg):
            return _("The function was called with more arguments than it accepts. Compare the "
                     "call with the def line (in a class, methods start with self).")
        if "object is not callable" in msg:
            return _("Something that is not a function is being called with ( ). Perhaps a "
                     "variable has the same name as a function (for example, sum = 0 and then "
                     "sum(...)).")
        if "object is not subscriptable" in msg:
            return _("[ ] is being used on a value that is not a list, a string or a dictionary.")
        if "indices must be integers" in msg:
            return _("Positions in a list must be integers: convert with int(...) or use // for "
                     "integer division.")
        return _("An operation was used with an unsuitable type of value. Check the types of "
                 "the values involved; type(x) shows the type of x.")
    if kind == "ValueError":
        if "invalid literal for int()" in msg:
            return _("int() only converts text that contains a whole number, such as \"42\". For "
                     "decimals use float(); also check for empty input or stray characters.")
        if "could not convert string to float" in msg:
            return _("float() only converts text that contains a number, such as \"3.5\" (with a "
                     "point, not a comma).")
        if "values to unpack" in msg:
            return _("The number of variables on the left does not match the number of values "
                     "on the right.")
        if "math domain error" in msg:
            return _("Mathematical domain error: for example, the square root of a negative "
                     "number or the logarithm of 0.")
        return None
    if kind == "ZeroDivisionError":
        return _("Division by zero. Check the value of the divisor before dividing.")
    if kind == "IndexError":
        return _("Position outside the list or text. With n elements, the positions go from 0 "
                 "to n - 1 (len(x) - 1).")
    if kind == "KeyError":
        return _("The key {key} does not exist in the dictionary. Check the spelling, or use "
                 "d.get(key) to get None instead of an error.").format(key=msg)
    if kind in ("IndentationError", "TabError"):
        if "expected an indented block" in msg:
            return _("After a line ending in \":\" there must be at least one indented line.")
        if "unexpected indent" in msg:
            return _("This line is indented but should not be: it must line up with the line "
                     "above.")
        return _("The indentation is inconsistent: after a line ending in \":\", the block is "
                 "indented with 2 spaces, and lines of the same block must line up.")
    if kind == "SyntaxError":
        if "was never closed" in msg:
            return _("A bracket was opened and never closed: look for the missing ), ] or }.")
        if "unmatched" in msg or "does not match" in msg:
            return _("There is a closing bracket without the matching opening one.")
        if "expected ':'" in msg:
            return _("A colon (:) is missing at the end of the if, for, while, def or class line.")
        if "'=='" in msg:
            return _("To compare values use ==; a single = is for giving a value to a variable.")
        if "unterminated string" in msg or "unterminated triple-quoted" in msg:
            return _("A text is missing its closing quote.")
        return _("Python could not understand this line. Look at the marked spot and at the "
                 "line before it (often a missing ), \" or :).")
    if kind == "FileNotFoundError":
        return _("The file {filename} was not found. The program runs in its own folder: check "
                 "the name and that the file is in the same folder as the program.").format(
                     filename=q(info.get("filename") or "?"))
    if kind == "RecursionError":
        return _("The function keeps calling itself without stopping. Check the base case (the "
                 "condition that ends the recursion).")
    if kind == "AssertionError":
        return _("An assert failed: its condition was False.")
    return None


# -- completar nomes (Ctrl+Espaço) -------------------------------------------

COMPLETION_TOKEN_RE = re.compile(r"[A-Za-z_][\w.]*$|\.$|$")
# Módulos da biblioteca padrão que fazem alguma coisa ao serem importados.
UNSAFE_MODULES = {"this", "antigravity", "__hello__", "__phello__", "idlelib",
                  "turtledemo", "tkinter.__main__"}


def completion_token(before):
    """Parte do texto antes do cursor a completar: "math.sq" -> ("math", "sq")."""
    token = COMPLETION_TOKEN_RE.search(before).group()
    if token[:1].isdigit() or ".." in token:
        return None
    base, _, prefix = token.rpartition(".")
    return base, prefix


def imported_modules(source):
    """Nome local -> módulo, a partir dos import do ficheiro."""
    found = {}
    for line in source.splitlines():
        m = re.match(r"\s*import\s+(.+)", line)
        if m:
            for part in m.group(1).split("#")[0].split(","):
                words = part.split()
                if not words:
                    continue
                if len(words) == 3 and words[1] == "as":
                    found[words[2]] = words[0]
                else:
                    found[words[0].split(".")[0]] = words[0].split(".")[0]
            continue
        m = re.match(r"\s*from\s+([\w.]+)\s+import\s+(.+)", line)
        if m:
            for part in m.group(2).split("#")[0].strip("() ").split(","):
                words = part.split()
                if words:
                    local = words[2] if len(words) == 3 and words[1] == "as" else words[0]
                    found[local] = f"{m.group(1)}.{words[0]}"
    return found


def _stdlib_object(dotted):
    """Objeto de um módulo da biblioteca padrão (importado aqui, no editor)."""
    import importlib
    top = dotted.split(".")[0]
    if top not in getattr(sys, "stdlib_module_names", ()) or top in UNSAFE_MODULES:
        return None
    parts = dotted.split(".")
    for cut in range(len(parts), 0, -1):
        name = ".".join(parts[:cut])
        if name in UNSAFE_MODULES:
            return None
        try:
            obj = importlib.import_module(name)
        except Exception:
            continue
        try:
            for attr in parts[cut:]:
                obj = getattr(obj, attr)
        except AttributeError:
            return None
        return obj
    return None


def editor_completions(source, base):
    """Nomes possíveis no editor: sem base, os nomes do ficheiro, palavras-chave
    e funções do Python; com base, o conteúdo de um módulo da biblioteca padrão
    importado no ficheiro (math.sqrt, os.path.join)."""
    if not base:
        names = set(re.findall(r"\b[A-Za-z_]\w*\b", source))
        return sorted(names | set(dir(builtins)) | set(keyword.kwlist))
    first, *rest = base.split(".")
    module = imported_modules(source).get(first)
    if module is None:
        return []
    obj = _stdlib_object(".".join([module] + rest))
    return sorted(dir(obj)) if obj is not None else []


def filter_completions(items, prefix):
    """Sugestões que começam por ``prefix``; as "privadas" (_nome) só se o
    utilizador já tiver escrito o _."""
    shown = [i for i in items if i.startswith(prefix)
             and (prefix.startswith("_") or not i.startswith("_"))]
    return sorted(set(shown), key=lambda i: (i.lower(), i))


# --- src/testing.py ---
import json
import os
import re



def is_test_file(path):
    """Ficheiro de testes do pytest (test_*.py ou *_test.py). Aceita caminhos do
    sistema e caminhos relativos com "/" (os ficheiros de uma ficha)."""
    name = re.split(r"[\\/]", path)[-1]
    return name.endswith(".py") and (name.startswith("test_") or name.endswith("_test.py"))


def pytest_command(test_file=None, python=None, report=False):
    """pytest com o Python do ambiente; -v e tracebacks curtos, para a saída caber no ecrã.

    Com ``report``, carrega o módulo de PYTEST_PLUGIN (ver pytest_report_env)."""
    args = [python or python_executable(), "-m", "pytest", "-v", "--tb=short",
            "-p", "no:cacheprovider"]
    if report:
        args += ["-p", PYTEST_PLUGIN_NAME]
    if test_file:
        args.append(os.path.basename(test_file))
    return args


# Módulo carregado no pytest (-p) para o editor saber o resultado de cada
# teste: escreve um JSON com o nome, o estado, a linha do teste que falhou,
# a linha onde o erro aconteceu (que pode ser no código do estudante) e a
# mensagem. Só usa o que o pytest já calcula para mostrar os erros.
PYTEST_PLUGIN_NAME = "tpy_pytest_report"
PYTEST_PLUGIN = '''\
import json
import os
import re

_results = []
_root = [os.getcwd()]


def pytest_configure(config):
    _root[0] = str(config.rootpath)


def _full(path):
    return os.path.normpath(os.path.join(_root[0], str(path)))


def _place(report):
    longrepr = report.longrepr
    test_file = _full(report.location[0]) if report.location else None
    place = crash = None
    entries = getattr(getattr(longrepr, "reprtraceback", None), "reprentries", [])
    for entry in entries:
        loc = getattr(entry, "reprfileloc", None)
        if loc is not None and _full(loc.path) == test_file:
            place = [test_file, loc.lineno]
    found = getattr(longrepr, "reprcrash", None)
    if found is not None:
        crash = [_full(found.path), found.lineno]
        if place is None:
            place = crash
        if crash[0] == place[0]:
            crash = None
    if place is None and report.location and report.location[1] is not None:
        place = [test_file, report.location[1] + 1]
    return place, crash


def _message(report):
    longrepr = report.longrepr
    if isinstance(longrepr, tuple):
        return str(longrepr[2])
    found = getattr(longrepr, "reprcrash", None)
    if found is not None:
        return found.message
    lines = [line[1:].strip() for line in str(longrepr).splitlines()
             if line.startswith("E ")]
    return lines[-1] if lines else ""


def _add(report, outcome):
    place, crash = _place(report)
    _results.append({"id": report.nodeid, "outcome": outcome, "place": place,
                     "crash": crash,
                     "message": "" if outcome == "passed" else _message(report)})


def pytest_runtest_logreport(report):
    if report.when == "call":
        _add(report, report.outcome)
    elif report.failed:
        _add(report, "error")
    elif report.skipped:
        _add(report, "skipped")


def pytest_collectreport(report):
    if report.failed:
        locations = re.findall(r'File "([^"]+)", line ([0-9]+)', str(report.longrepr))
        crash = None
        if locations:
            path, line = locations[-1]
            crash = [_full(path), int(line)]
        _results.append({"id": report.nodeid, "outcome": "error", "collection": True,
                         "place": [_full(report.nodeid), None] if report.nodeid else None,
                         "crash": crash, "message": _message(report)})


def pytest_sessionfinish(session, exitstatus):
    with open(os.environ["TPY_PYTEST_REPORT"], "w", encoding="utf-8") as f:
        json.dump(_results, f)
'''


def pytest_report_env(folder):
    """Variáveis de ambiente para o pytest carregar PYTEST_PLUGIN e o caminho
    do relatório. ``folder`` é uma pasta temporária, apagada no fim."""
    with open(os.path.join(folder, PYTEST_PLUGIN_NAME + ".py"), "w", encoding="utf-8") as f:
        f.write(PYTEST_PLUGIN)
    paths = [folder] + [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    return {"PYTHONPATH": os.pathsep.join(paths),
            "TPY_PYTEST_REPORT": os.path.join(folder, "report.json")}


def read_pytest_report(path):
    """Resultados escritos por PYTEST_PLUGIN; [] se não existirem."""
    try:
        with open(path, encoding="utf-8") as f:
            results = json.load(f)
    except (OSError, ValueError):
        return []
    return [r for r in results if isinstance(r, dict) and "id" in r]


def describe_failure(message):
    """Linhas curtas a explicar um teste que falhou.

    ``assert media([1, 2]) == 2`` passa a «Obtido: 1.5 (media([1, 2]))» e
    «Esperado: 2». Os outros erros mostram a mensagem e, se houver, a dica
    de explain_exception.
    """
    lines = message.strip().splitlines()
    if not lines:
        return []
    first = re.sub(r"^AssertionError:\s*", "", lines[0])
    m = re.match(r"assert (.+?) == (.+)$", first)
    if m:
        left, right = m.group(1), m.group(2)
        obtained, expected, expr = left, right, None
        for line in lines[1:]:
            w = re.match(r"\s*\+\s+where (.+?) = (.+)$", line)
            if w:
                if w.group(1) == left:
                    expr = w.group(2)
                elif w.group(1) == right:
                    obtained, expected, expr = right, left, w.group(2)
                break
        got = _("Obtained:") + " " + obtained
        if expr:
            got += f"   ({expr})"
        return [got, _("Expected:") + " " + expected]
    if first.startswith("assert "):
        return [first]
    out = [first]
    e = re.match(r"(\w+(?:Error|Exception|Interrupt)): ?(.*)$", first)
    if e:
        info = {"type": e.group(1), "message": e.group(2)}
        n = re.search(r"name '(\w+)' is not defined", e.group(2))
        if n:
            info["name"] = n.group(1)
        tip = explain_exception(info)
        if tip:
            out.append(_("Tip:") + " " + tip)
    return out


_PYTEST_WORDS = {
    "passed": ("{n} passed", "{n} passed"),
    "failed": ("{n} failed", "{n} failed"),
    "error": ("{n} error", "{n} errors"),
    "errors": ("{n} error", "{n} errors"),
    "skipped": ("{n} skipped", "{n} skipped"),
    "xfailed": ("{n} expected failure", "{n} expected failures"),
    "xpassed": ("{n} unexpectedly passed", "{n} unexpectedly passed"),
}


def summarize_pytest(output, code, killed=False, collection=False):
    """Faixa final dos testes: (tipo, texto), com tipo ok, fail ou info."""
    if killed or (code == 2 and "KeyboardInterrupt" in output and not collection):
        return "fail", _("Tests interrupted")
    if collection or (code == 2 and "during collection" in output):
        return "fail", _("Error collecting tests. Check the files above.")
    if code == 2:
        return "fail", _("pytest could not run: see the message above")
    if code == 5:
        return "info", _("No tests found: pytest looks for test_*.py files with "
                         "test_... functions")
    if code in (3, 4):
        return "fail", _("pytest could not run: see the message above")
    parts = []
    passed = 0
    for line in reversed(output.splitlines()):
        found = re.findall(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed)\b", line)
        if found and " in " in line:
            for number, word in found:
                n = int(number)
                if word == "passed":
                    passed += n
                singular, plural = _PYTEST_WORDS[word]
                parts.append(_n(singular, plural, n))
            break
    summary = ", ".join(parts)
    if code == 0:
        if not passed:
            return "info", (_("No tests passed.") + " " + summary).strip()
        return "ok", _("Tests: {summary}").format(summary=summary)
    return "fail", (_("Tests: {summary}").format(summary=summary) if summary
                    else _("The tests failed: see the message above"))


# --- src/formulas.py ---
import re
import unicodedata


# -- fórmulas (LaTeX simples, para as fichas) ---------------------------------
#
# Um subconjunto do LaTeX matemático, suficiente para os enunciados: frações,
# raízes, índices, letras gregas, símbolos, \text, acentos (\dot{m}), \left( \right)
# e matrizes. No meio do texto, a fórmula é escrita numa linha (com índices);
# em bloco ($$ … $$) é desenhada num Canvas, com as frações empilhadas.

_TEX_ORD = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ",
    "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
    "pi": "π", "varpi": "ϖ", "rho": "ρ", "varrho": "ϱ", "sigma": "σ", "varsigma": "ς",
    "tau": "τ", "upsilon": "υ", "phi": "ϕ", "varphi": "φ", "chi": "χ", "psi": "ψ",
    "omega": "ω", "ell": "ℓ", "hbar": "ℏ",
}
_TEX_UPRIGHT = {
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "infty": "∞", "partial": "∂", "nabla": "∇", "forall": "∀", "exists": "∃",
    "emptyset": "∅", "varnothing": "∅", "ldots": "…", "dots": "…", "cdots": "⋯",
    "vdots": "⋮", "ddots": "⋱", "degree": "°", "prime": "′", "angle": "∠",
    "triangle": "△", "%": "%", "{": "{", "}": "}", "#": "#", "&": "&", "_": "_",
    "$": "$", "lbrace": "{", "rbrace": "}", "langle": "⟨", "rangle": "⟩", "vert": "|",
    "|": "‖", "Vert": "‖", "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉",
    "checkmark": "✓", "neg": "¬", "lnot": "¬", "aleph": "ℵ", "Re": "ℜ", "Im": "ℑ",
}
_TEX_BIN = {
    "times": "×", "cdot": "·", "pm": "±", "mp": "∓", "div": "÷", "ast": "∗",
    "star": "⋆", "circ": "∘", "bullet": "•", "cap": "∩", "cup": "∪", "wedge": "∧",
    "land": "∧", "vee": "∨", "lor": "∨", "setminus": "∖", "oplus": "⊕", "otimes": "⊗",
}
_TEX_REL = {
    "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠", "ne": "≠",
    "approx": "≈", "equiv": "≡", "sim": "∼", "simeq": "≃", "cong": "≅", "propto": "∝",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "gets": "←",
    "leftrightarrow": "↔", "Rightarrow": "⇒", "Leftarrow": "⇐",
    "Leftrightarrow": "⇔", "iff": "⟺", "implies": "⟹", "mapsto": "↦",
    "longrightarrow": "⟶", "in": "∈", "notin": "∉", "ni": "∋", "subset": "⊂",
    "subseteq": "⊆", "supset": "⊃", "supseteq": "⊇", "ll": "≪", "gg": "≫",
    "perp": "⊥", "parallel": "∥", "mid": "∣", "coloneqq": "≔",
}
_TEX_LARGE = {"sum": "∑", "prod": "∏", "int": "∫", "oint": "∮", "iint": "∬",
              "bigcup": "⋃", "bigcap": "⋂"}
_TEX_FUNCS = {"sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan",
              "sinh", "cosh", "tanh", "log", "ln", "lg", "exp", "lim", "max", "min",
              "sup", "inf", "det", "deg", "gcd", "mod", "arg", "dim", "ker", "Pr"}
_TEX_LIMITS = {"lim", "max", "min", "sup", "inf", "sum", "prod", "bigcup", "bigcap"}
_TEX_SPACES = {",": 3 / 18, ":": 4 / 18, ">": 4 / 18, ";": 5 / 18, "!": -3 / 18,
               " ": 1 / 3, "quad": 1.0, "qquad": 2.0, "enspace": 0.5, "thinspace": 3 / 18}
_TEX_TEXT = {"text": "rm", "textrm": "rm", "mathrm": "rm", "mbox": "rm",
             "textnormal": "rm", "operatorname": "rm", "mathsf": "rm", "textsf": "rm",
             "textit": "it", "mathit": "it", "emph": "it", "mathbf": "bf",
             "textbf": "bf", "boldsymbol": "bf", "texttt": "tt", "mathtt": "tt",
             "mathcal": "rm", "mathbb": "bb"}
_TEX_ACCENTS = {"dot": "˙", "ddot": "¨", "hat": "ˆ", "widehat": "ˆ", "tilde": "˜",
                "widetilde": "˜", "bar": "bar", "overline": "bar", "vec": "vec",
                "overrightarrow": "vec", "underline": "under", "acute": "´",
                "grave": "`", "breve": "˘", "check": "ˇ"}
_TEX_COMBINING = {"˙": "\u0307", "¨": "\u0308", "ˆ": "\u0302", "˜": "\u0303",
                  "bar": "\u0305", "vec": "\u20d7", "under": "\u0332", "´": "\u0301",
                  "`": "\u0300", "˘": "\u0306", "ˇ": "\u030c"}
_TEX_IGNORED = {"displaystyle", "textstyle", "scriptstyle", "limits", "nolimits",
                "left.", "right.", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl",
                "Bigr", "biggl", "biggr", "middle", "nonumber", "notag", "label", "tag"}
_TEX_BB = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ"}
_TEX_MATRICES = {"matrix": ("", ""), "pmatrix": ("(", ")"), "bmatrix": ("[", "]"),
                 "Bmatrix": ("{", "}"), "vmatrix": ("|", "|"), "Vmatrix": ("‖", "‖"),
                 "smallmatrix": ("", ""), "cases": ("{", ""), "array": ("", ""),
                 "aligned": ("", ""), "align": ("", ""), "align*": ("", ""),
                 "gathered": ("", ""), "split": ("", "")}


class TexParser:
    """Converte o LaTeX numa lista de nós:

    ("sym", texto, classe) com classe "it" (variável), "rm", "bin", "rel", "punct",
    "open" ou "close"; ("text", texto, estilo); ("frac", num, den, barra);
    ("sqrt", corpo, índice); ("scripts", base, sub, sup); ("accent", corpo, acento);
    ("space", em); ("delim", esquerda, corpo, direita); ("large", símbolo, limites);
    ("matrix", linhas, esquerda, direita, pequena) e ("group", nós).
    """

    def __init__(self, source):
        self.s = source
        self.i = 0

    def parse(self):
        return self._list(stop=())

    def _peek(self):
        return self.s[self.i] if self.i < len(self.s) else ""

    def _skip_space(self):
        while self.i < len(self.s) and self.s[self.i].isspace():
            self.i += 1

    def _command(self):
        """Lê o nome de um comando (depois da barra)."""
        start = self.i
        if self.i < len(self.s) and self.s[self.i].isalpha():
            while self.i < len(self.s) and self.s[self.i].isalpha():
                self.i += 1
            if self.i < len(self.s) and self.s[self.i] == "*":
                self.i += 1
        elif self.i < len(self.s):
            self.i += 1
        return self.s[start:self.i]

    def _raw_group(self):
        """O texto de {…} sem o interpretar (para \\text e \\begin)."""
        self._skip_space()
        if self._peek() != "{":
            if self._peek() == "\\":
                self.i += 1
                return self._command()
            self.i += 1
            return self.s[self.i - 1:self.i]
        depth, start = 0, self.i
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == "\\":
                self.i += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    self.i += 1
                    return self.s[start + 1:self.i - 1]
            self.i += 1
        return self.s[start + 1:]

    def _optional(self):
        self._skip_space()
        if self._peek() != "[":
            return None
        depth, start = 0, self.i
        while self.i < len(self.s):
            c = self.s[self.i]
            if c == "[":
                depth += 1
            elif c == "]":
                depth -= 1
                if depth == 0:
                    self.i += 1
                    return TexParser(self.s[start + 1:self.i - 1]).parse()
            self.i += 1
        return TexParser(self.s[start + 1:]).parse()

    def _argument(self):
        """Um argumento: {grupo}, um comando ou um carácter."""
        self._skip_space()
        c = self._peek()
        if c == "{":
            self.i += 1
            return ("group", self._list(stop=("}",)))
        atom = self._atom()
        return atom if atom is not None else ("group", [])

    def _list(self, stop):
        nodes = []
        while self.i < len(self.s):
            c = self.s[self.i]
            if c in stop:
                self.i += 1
                break
            if c in "^_":
                self.i += 1
                arg = self._argument()
                base = nodes.pop() if nodes else ("group", [])
                if base[0] != "scripts" or (base[2] if c == "_" else base[3]) is not None:
                    base = ("scripts", base, None, None)
                _kind, b, sub, sup = base
                nodes.append(("scripts", b, arg if c == "_" else sub,
                              arg if c == "^" else sup))
                continue
            if c == "'":
                self.i += 1
                base = nodes.pop() if nodes else ("group", [])
                nodes.append(("scripts", base, None, ("sym", "′", "rm")))
                continue
            atom = self._atom()
            if atom is not None:
                if atom[0] == "end":
                    if stop:
                        break
                    continue          # \end{…} solto: ignorar
                nodes.append(atom)
        return nodes

    def _atom(self):
        c = self._peek()
        if not c:
            return None
        if c.isspace():
            self._skip_space()
            return None
        self.i += 1
        if c == "{":
            nodes = self._list(stop=("}",))
            if len(nodes) == 1 and nodes[0][0] == "sym" and nodes[0][2] == "punct":
                return ("sym", nodes[0][1], "rm")      # {,}: vírgula decimal
            return ("group", nodes)
        if c == "}":
            return None
        if c == "~":
            return ("space", 1 / 3)
        if c == "&":
            return ("sep", "&")
        if c != "\\":
            if c.isalpha():
                return ("sym", c, "it")
            if c.isdigit() or c == ".":
                return ("sym", c, "rm")
            if c in "+-*/":
                return ("sym", {"-": "−", "*": "∗"}.get(c, c), "bin" if c != "/" else "rm")
            if c in "=<>":
                return ("sym", c, "rel")
            if c in ",;":
                return ("sym", c, "punct")
            if c in "([":
                return ("sym", c, "open")
            if c in ")]":
                return ("sym", c, "close")
            if c == "|":
                return ("sym", "|", "rm")
            return ("sym", c, "rm")
        name = self._command()
        if name == "\\":
            self._optional()
            return ("sep", "\\\\")
        if name in _TEX_SPACES:
            return ("space", _TEX_SPACES[name])
        if name in ("hspace", "hspace*", "phantom", "hphantom", "vphantom"):
            self._raw_group()
            return ("space", 0.5) if name.startswith("hspace") else None
        if name in _TEX_IGNORED:
            return None
        if name in ("label", "tag"):
            self._raw_group()
            return None
        if name in _TEX_ORD:
            return ("sym", _TEX_ORD[name], "it")
        if name in _TEX_UPRIGHT:
            return ("sym", _TEX_UPRIGHT[name], "rm")
        if name in _TEX_BIN:
            return ("sym", _TEX_BIN[name], "bin")
        if name in _TEX_REL:
            return ("sym", _TEX_REL[name], "rel")
        if name in _TEX_LARGE:
            return ("large", _TEX_LARGE[name], name in _TEX_LIMITS)
        if name in _TEX_FUNCS:
            return ("func", name, name in _TEX_LIMITS)
        if name in ("frac", "dfrac", "tfrac", "cfrac"):
            return ("frac", self._argument(), self._argument(), True)
        if name == "binom":
            return ("delim", "(", ("frac", self._argument(), self._argument(), False), ")")
        if name == "sqrt":
            index = self._optional()
            return ("sqrt", self._argument(), ("group", index) if index else None)
        if name in _TEX_TEXT:
            style = _TEX_TEXT[name]
            raw = self._raw_group()
            if style == "bb":
                return ("text", "".join(_TEX_BB.get(ch, ch) for ch in raw), "rm")
            if name in ("mathrm", "mathbf", "mathit", "mathsf", "mathtt", "boldsymbol",
                        "operatorname", "mathcal"):
                # Dentro de \mathrm{…} pode haver comandos: interpretar e só mudar o estilo.
                inner = TexParser(raw).parse()
                return ("styled", inner, style)
            return ("text", _tex_text_unescape(raw), style)
        if name in _TEX_ACCENTS:
            return ("accent", self._argument(), _TEX_ACCENTS[name])
        if name in ("left", "right"):
            self._skip_space()
            delim = self._delimiter()
            if name == "left":
                body = self._until_right()
                return ("delim", delim, ("group", body[0]), body[1])
            return ("right", delim)
        if name in ("bigl", "bigr", "Bigl", "Bigr", "big", "Big"):
            return None
        if name == "begin":
            env = self._raw_group()
            return self._environment(env)
        if name == "end":
            self._raw_group()
            return ("end",)
        if name in ("not",):
            nxt = self._atom()
            if nxt and nxt[0] == "sym":
                return ("sym", nxt[1] + "\u0338", nxt[2])
            return nxt
        if name in ("mathbin",):
            arg = self._argument()
            return ("styled", [arg], "bin")
        # Comando desconhecido: mostra o nome, para não perder informação.
        return ("text", name, "rm")

    def _delimiter(self):
        c = self._peek()
        if not c:
            return ""
        self.i += 1
        if c == "\\":
            name = self._command()
            return {"{": "{", "}": "}", "|": "‖", "langle": "⟨", "rangle": "⟩",
                    "lbrace": "{", "rbrace": "}", "vert": "|", "Vert": "‖",
                    "lfloor": "⌊", "rfloor": "⌋", "lceil": "⌈", "rceil": "⌉"}.get(name, "")
        return "" if c == "." else c

    def _until_right(self):
        nodes = []
        while self.i < len(self.s):
            before = self.i
            part = self._list_until_right()
            nodes.extend(part[0])
            if part[1] is not None:
                return nodes, part[1]
            if self.i == before:
                break
        return nodes, ""

    def _list_until_right(self):
        nodes = []
        while self.i < len(self.s):
            if self.s.startswith("\\right", self.i) and \
                    not self.s[self.i + 6:self.i + 7].isalpha():
                self.i += 6
                self._skip_space()
                return nodes, self._delimiter()
            nodes.extend(self._list_one())
        return nodes, None

    def _list_one(self):
        """Um só elemento (com os seus índices), para _list_until_right."""
        start = self.i
        nodes = []
        atom = self._atom()
        if atom is not None and atom[0] != "end":
            nodes.append(atom)
        while True:
            self._skip_space()
            c = self._peek()
            if c and c in "^_" and nodes:
                self.i += 1
                arg = self._argument()
                base = nodes.pop()
                if base[0] != "scripts":
                    base = ("scripts", base, None, None)
                _k, b, sub, sup = base
                nodes.append(("scripts", b, arg if c == "_" else sub, arg if c == "^" else sup))
            else:
                break
        if self.i == start:
            self.i += 1
        return nodes

    def _environment(self, env):
        if env == "array":
            self._raw_group()
        left, right = _TEX_MATRICES.get(env, ("", ""))
        rows, row, cell = [], [], []
        while self.i < len(self.s):
            atom_start = self.i
            if self.s.startswith("\\end", self.i):
                self.i += 4
                self._raw_group()
                break
            c = self._peek()
            if c in "^_":
                self.i += 1
                arg = self._argument()
                base = cell.pop() if cell else ("group", [])
                if base[0] != "scripts":
                    base = ("scripts", base, None, None)
                _k, b, sub, sup = base
                cell.append(("scripts", b, arg if c == "_" else sub, arg if c == "^" else sup))
                continue
            atom = self._atom()
            if atom is None:
                if self.i == atom_start:
                    self.i += 1
                continue
            if atom[0] == "sep":
                row.append(("group", cell))
                cell = []
                if atom[1] == "\\\\":
                    rows.append(row)
                    row = []
            elif atom[0] != "end":
                cell.append(atom)
        if cell or row:
            row.append(("group", cell))
            rows.append(row)
        aligned = "cases" if env == "cases" else \
            env in ("aligned", "align", "align*", "split", "gathered")
        return ("matrix", rows, left, right, env == "smallmatrix", aligned)


def _tex_text_unescape(raw):
    return re.sub(r"\\([%&#_${}])", r"\1", raw).replace("~", " ").replace("{,}", ",") \
        .replace("{", "").replace("}", "").replace("``", "“").replace("''", "”") \
        .replace("--", "–")


def parse_tex(source):
    try:
        return TexParser(source).parse()
    except (IndexError, RecursionError):
        return [("text", source, "rm")]


# - forma linear (no meio do texto) -

def tex_spans(source):
    """[(texto, estilo)] de uma fórmula numa linha. Estilo: "mi" (variável, itálico)
    ou "mr", com o sufixo "_sub" ou "_sup" nos índices."""
    spans = []

    def add(text, style, pos):
        if not text:
            return
        style = style + pos
        if spans and spans[-1][1] == style:
            spans[-1] = (spans[-1][0] + text, style)
        else:
            spans.append((text, style))

    def simple(node):
        """Um só elemento visível (não precisa de parênteses numa fração)."""
        while node[0] == "group" and len(node[1]) == 1:
            node = node[1][0]
        if node[0] == "group":
            # Um número (1000, 3,6) também não precisa.
            return all(n[0] == "sym" and n[2] == "rm" and (n[1].isdigit() or n[1] in ".,")
                       for n in node[1])
        if node[0] == "text":
            return " " not in node[1].strip()
        return node[0] in ("sym", "func", "scripts", "accent", "sqrt", "delim",
                           "styled") and not (node[0] == "sym" and node[2] in ("bin", "rel"))

    def walk(nodes, pos, style_override=None):
        previous = None
        for node in nodes:
            if previous is not None and previous[0] == "func" and not (
                    node[0] == "sym" and node[2] == "open" or node[0] in ("delim", "scripts")):
                add("\u2009", "mr", pos)
            emit(node, pos, style_override, previous)
            previous = node

    def emit(node, pos, override=None, previous=None):
        kind = node[0]
        if kind == "group":
            walk(node[1], pos, override)
        elif kind == "styled":
            walk(node[1], pos, {"it": "mi"}.get(node[2], "mr"))
        elif kind == "sym":
            text, cls = node[1], node[2]
            style = override or ("mi" if cls == "it" else "mr")
            unary = cls == "bin" and (previous is None or previous[0] == "sym" and
                                      previous[2] in ("bin", "rel", "open", "punct"))
            if unary:
                add(text, "mr", pos)
            elif cls in ("bin", "rel") and not pos and previous is not None:
                add(" " + text + " ", "mr", pos)
            elif cls in ("bin", "rel") and not pos:
                add(text + " " if cls == "rel" else text, "mr", pos)
            elif cls == "punct" and not pos:
                add(text + " ", "mr", pos)
            else:
                add(text, style, pos)
        elif kind == "text":
            add(node[1], override or ("mi" if node[2] == "it" else "mr"), pos)
        elif kind == "func":
            add(node[1], "mr", pos)
        elif kind == "large":
            add(node[1], "mr", pos)
        elif kind == "space":
            if node[1] >= 0.9:
                add("  " if node[1] < 1.5 else "    ", "mr", pos)
            elif node[1] > 0.2:
                add(" ", "mr", pos)
            elif node[1] > 0:
                add("\u2009", "mr", pos)
        elif kind == "frac":
            num, den = node[1], node[2]
            if not node[3]:
                add("(", "mr", pos)
                emit(num, pos)
                add(" ", "mr", pos)
                emit(den, pos)
                add(")", "mr", pos)
                return
            for part, last in ((num, False), (den, True)):
                wrap = not simple(part)
                if wrap:
                    add("(", "mr", pos)
                emit(part, pos)
                if wrap:
                    add(")", "mr", pos)
                if not last:
                    add("/", "mr", pos)
        elif kind == "sqrt":
            if node[2] is not None:
                emit(node[2], "_sup")
            add("√", "mr", pos)
            wrap = not simple(node[1])
            if wrap:
                add("(", "mr", pos)
            emit(node[1], pos)
            if wrap:
                add(")", "mr", pos)
        elif kind == "scripts":
            emit(node[1], pos)
            if node[2] is not None:
                emit(node[2], "_sub" if not pos else pos)
            if node[3] is not None:
                emit(node[3], "_sup" if not pos else pos)
        elif kind == "accent":
            before = len(spans)
            emit(node[1], pos)
            mark = _TEX_COMBINING.get(node[2], "")
            if mark and len(spans) > before:
                text, style = spans[-1]
                # NFC: «ṁ» num só carácter, quando existe (fica mais bem desenhado).
                spans[-1] = (unicodedata.normalize("NFC", text + mark), style)
        elif kind == "delim":
            inner = node[2]
            while inner[0] == "group" and len(inner[1]) == 1:
                inner = inner[1][0]
            if inner[0] == "matrix" and not inner[2] and not inner[3]:
                # \left( \begin{matrix} … \right): só um par de parênteses.
                emit(inner[:2] + (node[1], node[3]) + inner[4:], pos)
                return
            add(node[1], "mr", pos)
            emit(node[2], pos)
            add(node[3], "mr", pos)
        elif kind == "matrix":
            rows = node[1]
            add(node[2] or "(", "mr", pos)
            for r, row in enumerate(rows):
                if r:
                    add("; ", "mr", pos)
                for c, cell in enumerate(row):
                    if c:
                        add(" " if node[5] is True else ", ", "mr", pos)
                    emit(cell, pos)
            add(node[3] or (")" if not node[2] else ""), "mr", pos)
        elif kind == "right":
            add(node[1], "mr", pos)

    walk(parse_tex(source), "")
    return spans


def tex_plain(source):
    return "".join(text for text, _style in tex_spans(source))


# --- src/markdown.py ---
import re



# -- Markdown simples (fichas) ---------------------------------------------------

_INLINE = re.compile(
    r"(?P<code>`+)(?P<code_text>.+?)(?P=code)"
    r"|\$\$(?P<dmath>.+?)\$\$"
    r"|(?<![\\$\w])\$(?P<math>[^\s$](?:[^$]*?[^\s\\$])?)\$(?![\w$])"
    r"|(?<![\w\\])(?P<blank>_{3,})(?!\w)"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|__(?P<bold2>.+?)__"
    r"|(?<![\w*])\*(?P<italic>[^*\s](?:[^*]*[^*\s])?)\*(?!\w)"
    r"|(?<!\w)_(?P<italic2>[^_\s](?:[^_]*[^_\s])?)_(?!\w)"
    r"|\[(?P<link>[^\]]+)\]\((?P<url>[^)\s]+)\)"
    r"|\\(?P<escaped>[\\`*_\[\]()#+\-.!|>$])")


def parse_inline(text):
    """[(texto, estilo)]: estilo é "", "b", "i", "code", ("link", url), ("math", latex)
    ou ("blank", n) (um espaço em branco «___» para o aluno preencher)."""
    spans = []

    def add(piece, style):
        if not piece:
            return
        if spans and spans[-1][1] == style:
            spans[-1] = (spans[-1][0] + piece, style)
        else:
            spans.append((piece, style))

    pos = 0
    for match in _INLINE.finditer(text):
        add(text[pos:match.start()], "")
        groups = match.groupdict()
        if groups["code"]:
            body = groups["code_text"]
            add(body[1:-1] if body.startswith(" ") and body.endswith(" ") and body.strip()
                else body, "code")
        elif groups["dmath"] or groups["math"]:
            source = groups["dmath"] or groups["math"]
            spans.append((source, ("math", source)))
        elif groups["blank"]:
            spans.append((groups["blank"], ("blank", len(groups["blank"]))))
        elif groups["bold"] or groups["bold2"]:
            for piece, style in parse_inline(groups["bold"] or groups["bold2"]):
                add(piece, "b" if style in ("", "i") else style)
        elif groups["italic"] or groups["italic2"]:
            for piece, style in parse_inline(groups["italic"] or groups["italic2"]):
                add(piece, "i" if style == "" else style)
        elif groups["link"]:
            add(groups["link"], ("link", groups["url"]))
        else:
            add(groups["escaped"], "")
        pos = match.end()
    add(text[pos:], "")
    return spans


def strip_markdown(text):
    return "".join(tex_plain(piece) if isinstance(style, tuple) and style[0] == "math"
                   else piece for piece, style in parse_inline(text))


def _table_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", line)]


def parse_markdown(text):
    """Blocos de um enunciado em Markdown simples:

    ("h1"|"h2"|"h3", texto), ("p", texto), ("li", texto, nível, marcador),
    ("task", texto, nível, marcada), ("code", texto, língua), ("note", [parágrafos]),
    ("table", [linhas]), ("image", caminho, alt), ("math", latex), ("answer", linhas)
    ("details", título, blocos) e ("hr",).

    Para o aluno: «- [ ]» é uma caixa para marcar, uma linha só com «___» é uma
    caixa de resposta e, nas tabelas, as células vazias são para preencher.
    """
    lines = text.replace("\r\n", "\n").replace("\t", "    ").split("\n")
    blocks = []
    paragraph = []
    details = []

    def flush():
        if paragraph:
            blocks.append(("p", " ".join(s.strip() for s in paragraph)))
            paragraph.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        fence = re.match(r"\s*(```+|~~~+)\s*([\w+-]*)", line)
        if fence:
            flush()
            mark, lang = fence.groups()
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(mark):
                body.append(lines[i])
                i += 1
            blocks.append(("code", "\n".join(body), lang.lower()))
            i += 1
            continue
        rest = stripped[2:].rstrip()
        if stripped.startswith("$$") and ("$$" not in rest or rest.endswith("$$")):
            # Fórmula em bloco: até à linha que acaba em $$ (pode ser a mesma).
            # «$$P = UI$$ é a potência.» é texto com uma fórmula no meio.
            flush()
            body = [stripped[2:]]
            while not (body[-1].rstrip().endswith("$$") and (len(body) > 1 or
                                                          len(stripped) > 3)):
                # Uma linha vazia acaba a fórmula (como no LaTeX), mesmo sem $$.
                if i + 1 >= len(lines) or not lines[i + 1].strip():
                    break
                i += 1
                body.append(lines[i].strip())
            source = "\n".join(body).rstrip()
            if source.endswith("$$"):
                source = source[:-2]
            if source.strip():
                blocks.append(("math", source.strip()))
            i += 1
            continue
        summary = re.fullmatch(r"<details>\s*<summary>([^<>]+)</summary>", stripped)
        heading = re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", stripped)
        if summary:
            flush()
            details.append((len(blocks), summary[1].strip()))
            blocks.append(("p", stripped))
        elif stripped == "</details>" and details:
            flush()
            start, label = details.pop()
            body = blocks[start + 1:]
            # Só recolher texto e exemplos. Nunca esconder perguntas nem
            # alterar a numeração das secções ou das tabelas de respostas.
            if label and body and all(b[0] in ("p", "code", "details") for b in body):
                blocks[start:] = [("details", label, body)]
            else:
                blocks.append(("p", stripped))
        elif heading:
            flush()
            level = min(len(heading.group(1)), 3)
            blocks.append((f"h{level}", heading.group(2)))
        elif not stripped:
            flush()
        elif re.fullmatch(r"_{3,}", stripped.replace(" ", "")):
            flush()
            rows = 1
            while i + 1 < len(lines) and re.fullmatch(r"_{3,}", lines[i + 1].replace(" ", "")):
                rows += 1
                i += 1
            blocks.append(("answer", rows))
        elif re.fullmatch(r"(-\s*){3,}|(\*\s*){3,}", stripped):
            flush()
            blocks.append(("hr",))
        elif stripped.startswith(">"):
            flush()
            quoted = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quoted.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            parts, current = [], []
            for q in quoted:
                if q.strip():
                    current.append(q.strip())
                elif current:
                    parts.append(" ".join(current))
                    current = []
            if current:
                parts.append(" ".join(current))
            blocks.append(("note", parts))
            continue
        elif stripped.startswith("|") and i + 1 < len(lines) and \
                re.fullmatch(r"\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?", lines[i + 1].strip()):
            flush()
            rows = [_table_row(stripped)]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_table_row(lines[i]))
                i += 1
            blocks.append(("table", rows))
            continue
        else:
            image = re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", stripped)
            item = re.match(r"(\s*)([-*+]|\d+[.)])\s+(.*)", line)
            if image:
                flush()
                blocks.append(("image", image.group(2), image.group(1)))
            elif item:
                flush()
                indent, marker, body = item.groups()
                level = len(indent) // 2
                body = [body]
                # Continuação do item: linhas seguintes indentadas, sem novo marcador.
                while i + 1 < len(lines) and lines[i + 1].strip() and \
                        lines[i + 1].startswith(" ") and \
                        not re.match(r"\s*([-*+]|\d+[.)])\s+", lines[i + 1]):
                    i += 1
                    body.append(lines[i].strip())
                text = " ".join(body)
                task = re.match(r"(?:\[([ xX])\]|([☐☑✓✔]))\s+(.*)", text)
                if task and not marker[0].isdigit():
                    checked = (task.group(1) or "").lower() == "x" or task.group(2) in ("☑", "✓",
                                                                                        "✔")
                    blocks.append(("task", task.group(3), level, checked))
                else:
                    blocks.append(("li", text, level, marker if marker[0].isdigit() else ""))
            else:
                paragraph.append(line)
        i += 1
    flush()
    return blocks


# --- src/worksheets.py ---
import collections
import difflib
import io
import json
import os
import re
import shutil
import tempfile
import time



# -- fichas: os exercícios do curso ---------------------------------
#
# Um repositório (público, no GitHub) ou uma pasta local com uma subpasta por
# ficha, por exemplo:
#
#     semana04/t/ficha.md          enunciado (Markdown simples)
#     semana04/t/imagens/...       imagens usadas no enunciado
#     semana04/t/main.py           ficheiros iniciais, copiados para a pasta
#     semana04/t/test_operacao.py  do aluno: <pasta do curso>/semana04/t
#
# Por omissão, usa o curso que vem com o tpy. De um repositório, descarrega o ZIP
# (sem git e sem conta) e guarda uma cópia, para as fichas continuarem sem rede.

FICHAS_URL = ""      # sem o curso ao lado do tpy, por exemplo "github:dono/fichas"
COURSE_DIR = "tutorials"                 # o curso que vem com o tpy, numa pasta por língua
FICHA_FILE = "ficha.md"
FICHA_IGNORED = {FICHA_FILE, "imagens", "images", "README.md", "__pycache__"}
FICHA_TRANSLATION = re.compile(r"ficha\.[a-z]{2}\.md$")    # ficha.en.md, ficha.es.md…
ANSWERS_FILE = ".tpy-respostas.json"     # respostas do aluno, na pasta da ficha
FICHAS_MAX_BYTES = 50 * 1024 * 1024


def bundled_course():
    """O curso ao lado do tpy.pyw (ou da pasta src), na língua da interface ou em
    português. Vazio se só se descarregou o ficheiro."""
    base = os.path.dirname(SCRIPT_PATH)
    if not os.path.isdir(os.path.join(base, COURSE_DIR)):
        base = os.path.dirname(base)
    for code in (_LANG["code"], "pt"):
        folder = os.path.join(base, COURSE_DIR, code)
        if os.path.isdir(folder):
            return folder
    return ""


def fichas_source(config):
    """De onde vêm as fichas: TPY_FICHAS, a configuração, o curso que vem com o
    tpy ou FICHAS_URL."""
    source = (os.environ.get("TPY_FICHAS") or config.get("fichas_source")
              or bundled_course() or FICHAS_URL)
    return source.strip() if isinstance(source, str) else ""


def fichas_zip_url(source):
    """URL do ZIP para «github:dono/repo[@ramo]» ou um URL; None para uma pasta local."""
    match = re.fullmatch(r"github:([\w.-]+)/([\w.-]+?)(?:@([\w./-]+))?", source)
    if match:
        owner, repo, branch = match.groups()
        return (f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/"
                f"{branch or 'main'}")
    if re.match(r"(https?|file)://", source):
        return source
    return None


def fichas_cache_dir():
    return os.path.join(data_dir(), "fichas")


def _unzip_fichas(data, dest):
    """Extrai o ZIP para ``dest``, sem a pasta de topo que o GitHub acrescenta."""
    import zipfile
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n and not n.endswith("/")]
        tops = {n.split("/", 1)[0] for n in archive.namelist()}
        strip = len(tops) == 1 and all("/" in n for n in names)
        if sum(info.file_size for info in archive.infolist()) > 4 * FICHAS_MAX_BYTES:
            raise OSError("ZIP demasiado grande")
        for info in archive.infolist():
            name = info.filename.replace("\\", "/")
            if strip:
                name = name.split("/", 1)[1] if "/" in name else ""
            parts = [p for p in name.split("/") if p]
            if not parts or info.is_dir() or any(p in (".", "..") for p in parts) \
                    or ":" in parts[0]:
                continue
            target = os.path.join(dest, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with archive.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)


def download_fichas(url, dest=None, timeout=20):
    """Descarrega o ZIP e substitui a cópia em ``dest`` (só no fim, se correu bem)."""
    import urllib.request
    dest = dest or fichas_cache_dir()
    request = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(FICHAS_MAX_BYTES + 1)
    if len(data) > FICHAS_MAX_BYTES:
        raise OSError("ZIP demasiado grande")
    parent = os.path.dirname(os.path.abspath(dest))
    os.makedirs(parent, exist_ok=True)
    fresh = tempfile.mkdtemp(prefix=".fichas-", dir=parent)
    try:
        _unzip_fichas(data, fresh)
        with open(os.path.join(fresh, ".tpy-fichas"), "w", encoding="utf-8") as f:
            json.dump({"url": url, "time": time.time()}, f)
        old = None
        if os.path.exists(dest):
            old = dest + f".old-{os.getpid()}"
            os.replace(dest, old)
        os.replace(fresh, dest)
        if old:
            shutil.rmtree(old, ignore_errors=True)
    except BaseException:
        shutil.rmtree(fresh, ignore_errors=True)
        raise
    return dest


def fichas_cache_time(root):
    """Quando foi descarregada a cópia guardada (None se não houver)."""
    try:
        with open(os.path.join(root, ".tpy-fichas"), encoding="utf-8") as f:
            return float(json.load(f)["time"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _natural_key(text):
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", text)]


def read_worksheet(path):
    """O texto de um enunciado, também se não estiver em UTF-8: um só ficheiro
    gravado noutra codificação impedia de abrir a lista das fichas."""
    with open(path, "rb") as f:
        text, _encoding = decode_source(f.read())
    return text.replace("\r\n", "\n").replace("\r", "\n")


def ficha_title(path):
    """O primeiro título (# ...) do enunciado."""
    try:
        for line in read_worksheet(path).split("\n"):
            if line.startswith("# "):
                return strip_markdown(line[2:].strip())
    except OSError:
        pass
    return None


def ficha_markdown(folder, language=None):
    """O enunciado na língua da interface (ficha.en.md…), se existir; senão ficha.md."""
    language = language or _LANG["code"]
    translated = os.path.join(folder, f"ficha.{language}.md")
    return translated if os.path.isfile(translated) else os.path.join(folder, FICHA_FILE)


def list_fichas(root):
    """[(caminho relativo «semana04/t», título)], pela ordem natural das pastas."""
    found = []
    if not root or not os.path.isdir(root):
        return found
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in FICHA_IGNORED]
        if FICHA_FILE in files:
            rel = os.path.relpath(folder, root).replace(os.sep, "/")
            if rel == ".":
                continue
            found.append((rel, ficha_title(ficha_markdown(folder)) or rel))
    def order(item):
        week, _, session = item[0].partition("/")
        return _natural_key(week), session == "experimenta", _natural_key(session)
    found.sort(key=order)
    return found


def ficha_files(folder):
    """Ficheiros iniciais de uma ficha (caminhos relativos, com «/»)."""
    files = []
    for current, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in FICHA_IGNORED)
        for name in sorted(names):
            # O README da ficha é editorial. Os de subpastas acompanham o código.
            nested_readme = name == "README.md" and current != folder
            if (name.startswith(".") or (name in FICHA_IGNORED and not nested_readme)
                    or name.endswith(".pyc") or FICHA_TRANSLATION.match(name)):
                continue
            rel = os.path.relpath(os.path.join(current, name), folder)
            files.append(rel.replace(os.sep, "/"))
    return files


def _same_content(a, b):
    try:
        with open(a, "rb") as fa, open(b, "rb") as fb:
            return fa.read().replace(b"\r\n", b"\n") == fb.read().replace(b"\r\n", b"\n")
    except OSError:
        return False


def worksheet_folders(files):
    """Pastas com testes próprios, pela ordem da ficha. Sem testes usa a raiz."""
    folders = {os.path.dirname(name) for name in files if is_test_file(name)}
    return sorted(folders, key=_natural_key) or [""]


def exercise_number(path):
    """Número do exercício no comentário inicial («# 3. …»). Sem número, o
    ``main.py`` vem primeiro e os outros ficam no fim."""
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            found = re.match(r"#\s*(\d+)\.", f.readline(200))
    except OSError:
        found = None
    if found:
        return int(found[1])
    return 0 if os.path.basename(path) == "main.py" else float("inf")


def file_stamp(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def plan_ficha(folder, target):
    """Compara os ficheiros iniciais com a pasta do aluno: (novos, iguais, diferentes)."""
    new, same, changed = [], [], []
    for rel in ficha_files(folder):
        mine = os.path.join(target, *rel.split("/"))
        if not os.path.exists(mine):
            new.append(rel)
        elif _same_content(os.path.join(folder, *rel.split("/")), mine):
            same.append(rel)
        else:
            changed.append(rel)
    return new, same, changed


def lock_answers(lock):
    """O sistema operativo liberta o bloqueio quando o ficheiro fecha."""
    if os.name == "nt":
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


# -- respostas quando o enunciado muda -------------------------------------------
#
# A chave de um campo é a posição dele («answer:2:1»). Se o autor da ficha acrescentar
# uma pergunta, as posições seguintes mudam. Por isso, o ficheiro das respostas
# guarda também o enunciado a que elas dizem respeito: ao abrir uma versão nova,
# cada resposta acompanha a sua pergunta.

REMOVED = "removed:"      # chave das respostas a perguntas que saíram do enunciado


def answer_fields(source):
    """[(chave, tipo, pergunta)] dos campos de um enunciado, pela ordem e com as
    chaves de FichasTab.render. A pergunta são os textos que identificam o campo:
    o que vem antes e, numa tabela, também a linha e a coluna."""
    fields = []
    counts = {}
    section = tables = 0
    before = ""                # o último texto antes do campo

    def add(kind, *question):
        counts[kind] = counts.get(kind, 0) + 1
        fields.append((f"{kind}:{section}:{counts[kind]}", kind, question))

    for block in parse_markdown(source):
        kind = block[0]
        if kind == "answer":
            add("answer", before)
        elif kind == "table":
            tables += 1
            head, *rows = block[1]
            columns = max(len(row) for row in block[1])
            for r, row in enumerate(rows, 1):
                row = row + [""] * (columns - len(row))
                empty = [not cell.strip() or bool(re.fullmatch(r"_{3,}", cell.strip()))
                         for cell in row]
                label = " ".join(cell for cell, blank in zip(row, empty) if not blank)
                for c in range(columns):
                    if empty[c]:
                        title = head[c] if c < len(head) else ""
                        fields.append((f"cell:{section}:{tables}:{r}:{c}", "cell",
                                       (label, title, before)))
        elif kind in ("code", "math"):
            before = block[1]
        elif kind in ("h1", "h2", "h3", "p", "li", "task", "note"):
            if kind == "h2":
                section += 1
                counts.clear()
            if kind == "task":
                add("task", block[1])
            for text in block[1] if kind == "note" else [block[1]]:
                shown = ""
                for piece, style in parse_inline(text):
                    if isinstance(style, tuple) and style[0] == "blank":
                        add("blank", shown, text)
                    shown += piece
                before = text
    return fields


def _similar_questions(a, b):
    """0 a 1, palavra a palavra. A primeira parte (numa tabela, a linha) vale o dobro."""
    ratios = [difflib.SequenceMatcher(None, x.split(), y.split(), autojunk=False).ratio()
              for x, y in zip(a, b)]
    return (ratios[0] + sum(ratios)) / (len(ratios) + 1)


def match_fields(old, new):
    """{chave antiga: chave nova} das perguntas de ``old`` que estão em ``new``.

    Uma pergunta igual fica com a sua resposta, mesmo que mude de sítio. Uma
    corrigida fica com a dela se for parecida, ou se estiver no mesmo sítio entre
    as mesmas perguntas (é também o caso de uma ficha traduzida)."""
    pairs = {}
    for kind in {kind for _key, kind, _question in new}:
        a = [(key, question) for key, k, question in old if k == kind]
        b = [(key, question) for key, k, question in new if k == kind]
        many_a = collections.Counter(question for _key, question in a)
        many_b = collections.Counter(question for _key, question in b)
        # best[i][j]: a melhor soma a partir de a[i] e b[j], sem trocar a ordem.
        best = [[0.0] * (len(b) + 1) for _row in range(len(a) + 1)]
        score = {}
        for i in reversed(range(len(a))):
            for j in reversed(range(len(b))):
                x, y = a[i][1], b[j][1]
                if x == y:
                    value = 2.0
                elif many_a[x] <= many_b[x] or many_b[y] <= many_a[y]:
                    value = 0.0            # uma delas tem par igual noutro sítio
                else:
                    value = _similar_questions(x, y)
                score[i, j] = value if value > 0.5 else 0.0
                best[i][j] = max(best[i + 1][j], best[i][j + 1],
                                 score[i, j] + best[i + 1][j + 1])
        i = j = 0
        fixed = []                         # os pares, pela ordem
        while i < len(a) and j < len(b):
            if score[i, j] and best[i][j] == score[i, j] + best[i + 1][j + 1]:
                fixed.append((i, j))
                i, j = i + 1, j + 1
            elif best[i][j] == best[i + 1][j]:
                i += 1
            else:
                j += 1
        pairs.update((a[i][0], b[j][0]) for i, j in fixed)
        # As iguais que trocaram de ordem.
        taken = set(pairs.values())
        free = collections.defaultdict(list)
        for key, question in b:
            if key not in taken:
                free[question].append(key)
        for key, question in a:
            if key not in pairs and free[question]:
                pairs[key] = free[question].pop(0)
        # As que ficaram no mesmo sítio, entre os mesmos pares.
        taken = set(pairs.values())
        i = j = 0
        for next_i, next_j in fixed + [(len(a), len(b))]:
            left = [key for key, _question in a[i:next_i] if key not in pairs]
            right = [key for key, _question in b[j:next_j] if key not in taken]
            if len(left) == len(right):
                pairs.update(zip(left, right))
            i, j = next_i + 1, next_j + 1
    return pairs


def realign_answers(values, before, after):
    """As respostas ao enunciado ``before``, com as chaves do enunciado ``after``.

    As respostas a perguntas que desapareceram não se perdem: ficam guardadas
    com a pergunta e voltam ao campo se ela voltar ao enunciado."""
    if before is None or after is None or before == after:
        return values.copy()
    old, new = answer_fields(before), answer_fields(after)
    pairs = match_fields(old, new)
    questions = {key: (kind, " | ".join(question)) for key, kind, question in old}
    taken = set(pairs.values())
    free = collections.defaultdict(list)
    for key, kind, question in new:
        if key not in taken:
            free[kind, " | ".join(question)].append(key)
    result, removed = {}, []
    for key, value in values.items():
        if key.startswith(REMOVED):
            kind, _number, question = key[len(REMOVED):].split(":", 2)
            if free[kind, question]:
                result[free[kind, question].pop(0)] = value
            else:
                removed.append((kind, question, value))
        elif key in pairs:
            result[pairs[key]] = value
        elif key in questions:
            removed.append((*questions[key], value))
        else:
            result[key] = value
    for kind, question, value in removed:
        number = 1
        while f"{REMOVED}{kind}:{number}:{question}" in result:
            number += 1
        result[f"{REMOVED}{kind}:{number}:{question}"] = value
    return result


class FichaAnswers:
    """Respostas do aluno a uma ficha (caixas marcadas, campos, tabelas), em JSON.

    ``worksheet`` é o enunciado aberto (ver realign_answers)."""

    def __init__(self, path, fallback=None, worksheet=None):
        self.path = path
        self.worksheet = worksheet
        self.values = {}
        self.dirty = False
        self.conflicts = {}
        self.fallback = None
        self.original = {}
        for candidate in (path, fallback):
            if not candidate or not os.path.isfile(candidate):
                continue
            try:
                with open(candidate, encoding="utf-8") as f:
                    data = json.load(f)
                values, answered = data.get("answers", {}), data.get("worksheet")
            except (OSError, ValueError, AttributeError):
                continue
            if isinstance(values, dict):
                if self.worksheet is None:
                    self.worksheet = answered
                self.values = realign_answers(values, answered, self.worksheet)
                if candidate == path:
                    self.original = self.values.copy()
                else:
                    self.fallback = candidate, values
                break
        self.dirty = self.values != self.original

    def get(self, key, default=None):
        return self.values.get(key, default)

    def set(self, key, value):
        if value in ("", None):
            if key in self.values:
                del self.values[key]
                self.dirty = True
        elif self.values.get(key) != value:
            self.values[key] = value
            self.dirty = True

    def save(self):
        """Combina apenas os campos editados. O SO liberta o bloqueio ao fechar."""
        self.conflicts = {}
        if not self.dirty:
            return True
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".lock", "a+b") as lock:
                lock_answers(lock)
                try:
                    with open(self.path, encoding="utf-8") as f:
                        saved = json.load(f)
                    merged, answered = saved["answers"], saved.get("worksheet")
                except FileNotFoundError:
                    merged, answered = {}, None
                if not isinstance(merged, dict):
                    return False
                # Outra janela pode ter gravado com outra versão do enunciado.
                merged = realign_answers(merged, answered, self.worksheet)
                for key in self.original.keys() | self.values.keys():
                    before, mine = self.original.get(key), self.values.get(key)
                    if before == mine:
                        continue
                    if merged.get(key) not in (before, mine):
                        self.conflicts[key] = merged.get(key)
                    elif key in self.values:
                        merged[key] = mine
                    else:
                        merged.pop(key, None)
                if self.conflicts:
                    return False
                data = {"answers": merged}
                if self.worksheet is not None:
                    data["worksheet"] = self.worksheet
                data = json.dumps(data, ensure_ascii=False, indent=1)
                atomic_write(self.path, data.encode("utf-8"))
        except (OSError, ValueError, TypeError, KeyError):
            return False
        if self.fallback:
            # Só consumir o rascunho depois da gravação na pasta do curso.
            # Outra janela pode tê-lo alterado entretanto.
            source, snapshot = self.fallback
            try:
                with open(source + ".lock", "a+b") as lock:
                    lock_answers(lock)
                    if FichaAnswers(source).values == snapshot:
                        os.remove(source)
            except OSError:
                pass
            self.fallback = None
        self.original = self.values.copy()
        self.dirty = False
        return True

    def accept_local_edits(self):
        for key, value in self.conflicts.items():
            if value is None:
                self.original.pop(key, None)
            else:
                self.original[key] = value


def copy_ficha_files(folder, target, files):
    for rel in files:
        mine = os.path.join(target, *rel.split("/"))
        os.makedirs(os.path.dirname(mine), exist_ok=True)
        with open(os.path.join(folder, *rel.split("/")), "rb") as source, open(mine, "xb") as dest:
            shutil.copyfileobj(source, dest)


# --- src/icons.py ---
# --- ícones: gerado por tools/make_icons.py; não editar à mão ---
ICON_DATA = {
    'run': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABc0lEQVR42qWTP0uCURTGn3Pv'
            'fUudytCXhj5Be7SEQ1CYrtbiFjTV0CYRvPkV/ACBhRoKTYYNLS7NQntTSyZCJUq9997TYJSI'
            'WtYZD/d37vOcP8BweJ5AOSXx7/A8AQZNzbnFzeVoKbn+XSimJr0Xwwk28lIE1U2kkDifP91Y'
            'QrauwSCwJ35VAAzmnmYxK9NOcKbhFrcOQAAoa+HF1LAtMVoXEXd9H5bDFHBy0Ytk3S0kVpCt'
            'axB4UM14fwQJw2w7vqGgWmNrbt1SIuc3zUmbsi9gEAgsJnaUQCAo7vkGhiUceagWnTs3H0+C'
            'AJRTUvxyOARmC2aAsGAJ4Z8tfDYUgKGAUgDAmvP6VR+3964f+hYqRk2ADSQ5IqSUfTMNq3HU'
            'SldrQF86qGLGTcGA2VLIcUB4Nl2daT7q1Va6WkM5JcEgbPfhMRZ4jkKOsJ33CnrIPO1e3X/9'
            'OgCO2P2+mshZfN8tJXeGVpn+dkwexPRgOSWnOecPxHyT3KB4/CkAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAB4klEQVR42r2UPWiTURSGn3Pv'
            'TdrSaqjYr4Ob4OQuDkqXDrYJ6GAyWFQERxdFUASJmQXBxU4OVutPAorFKsUpi5OIkzgLCjYW'
            'hFbSJN+9x6FpisHYryX4jhfuw/l5zwv/ReW8RRHKedt/eLFoKGJ2+10Axuamzo0/P/l2/8Pp'
            'whZ4wiUBmK5qZONVLsmAnbQD9ln0JFeJ7mcPUqrGKIIWTXLgppSfWm95XY+bJm1PM8SH6NH0'
            'ZQSQUqA44dCNbpIBwYJYwIa1pkfJmOHUnehprjo+nz1CqRoj6N+Wtv2wjVi8alhtxWLNcRXe'
            'RY+zt/fdPbGXQsV3Q03CVQmC03rL49WaIXfVRe59NJ87RaHidw7sgMUChNVWLHBIUvJibG7q'
            '5Wh5MtOeqezOX6qiQcEZRDgQ19W1l4nbISggYPakbWjEy6Ee36qdfTMLwHkE0GRARQEvg86h'
            'EBr+gf9lb6xcXPiGIm0DKSSpMKjHGmuGnQsN/1G9Xq/NLC51rkeqcRJjK2gAvIykLJa1UPc3'
            'l7/HR2szi0ud8Cj9CetdoWhKnDUMkqYZFvy6XFu58OpzJ4m6rNIbePjT5jS+qNevPvZXfpx5'
            'Xe60V6r6f8F6p005P5K5d2x0K76Kpn9B2xcp0itNttNvCyrAmbxk2nwAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACdElEQVR42sVVTUuUURR+zrl3'
            'HLOMKH2l8h8ILVoVLVy0mGzsY+NAtTCJ8Ae0cFO889IigvIHSIQWTua0ChUhI2ZVBNEqcdUm'
            '6AOVinEcfd9772mhM5OaH5MTndWFeznPeZ57znOAfxxqy1vxGcgRcpDaQ/vg8nm0S9U2uYAA'
            'wBtKnDw4cKZ1BdBn+D7XILkQAGp+fPae9/TckpdJfm7OJLsrzNo1sFLATmJjRek0ARAITpHm'
            'OJwc5rge9DLJiZbBRBuCnAEgO5Vtc8okC3AicDBSCC3FVYfE9VtvpPNm6/0Te5DKWox2qZKc'
            '1QOAGAQChECkpBBZWGnguLodHW160zycTCCVtSDIqmzVAqzHIwUHcfnIgOkYa570nnQOHnpw'
            '/giCnIGPPzZBdV1BIBC0LBknoXEcV91qr33vZZLXEcAhCNya9q4aoMKGAWKXDy0EHtfrgZaR'
            '5FTTw8RxBHC//8vu+ppJwYi4hdCC+bTaX/fae9RxEVTpMq7NZJLAOJDiOnGidy9RKZxYMBE3'
            'xrQQTdsfUcfs1cln8MFIZS0A6L8cdweB0L6YktAuuKK9q/Lo/9I7sQgBgeBKL3XVLiWwVKc0'
            'NAOhe26XqG++Z2ymbIq0Unn1EolYAMSNMQ3BR1e0Xd8ujV2Y7xmbKftTam3yrRlQaQeQQMRS'
            'Q0xJZCNXNP1RfvnO996pnxCfkQYQBGazNHqLD1RwYqBIU30MWDYvnaBv7sr4u4ocgd2O+EaA'
            'tmlaHaZFPlCv7dziJ7dsbs1eHh8q23U6Z9drvXOAD1kBAMd8wxbCF1y0w1+vTc6WfSYIDIJa'
            'r8+ar8zSTn7Vrrfz+/8evwAw/gV16nclIAAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADJUlEQVR42u1XPWxbVRT+zrn3'
            '2c6fBGrz0iIhUCckBmDo0ArwRgpxYEC2hAsqG0JiYajIEOnltWVgQYBQOxT1RyixVA+VUJqC'
            'RAbTRqGCignExIgUkxYRm8R+7957GNw4IYkS24mbpXd8T7rne993zvedBzw6rR4B7U/hIOBm'
            '8WtZtW8EHJ7MHFxjI+C9upe2fRcEdPDInec4qdKk+LSL7Md/nZw532AmrTFRsiBIdwAEASMM'
            'nf/1q3P8WOq4W4rAvRqubm/B4qPyyen5piy5ou0UgN6593hZasbBinOVGNSjX4Kzc0OFkc9W'
            'qvG5pVzxPoIHkoShaxdAC1oKg4gBIRC0rMRWrIBS3oepPu+uP/XaWwhDhzB0CNJ6B1k7AbBR'
            'NFIAyFUiQ0RPU1JP+YWRbw5czjyDsGQASDvTwrvoHi3GOvk3tpRQoyolP/lTmXF8fiKJXNHi'
            'Wla14h27HCdiECmpxhYW/dyjzvpD+sfByZFh5IqNCWnI0i0Aq7eQghNxldgQ0/Os+Vu/kLly'
            '4KvXn0BYMhBQs1G7AqAhSaNJa8ZJZBwn1SnVZ38ZnBx5HwRpNOnmerznlknEALGrRBYCX/Xo'
            '834hUzp06cRRhHAb+4K75t1MCkbEVWNDil52vfq2f3X4GAiC7NqUdA/Aep81DpRQCbDXCwDI'
            'PgwGRCwIxAOeFsbvqESj5XemZxGA11u37kJlB4FQn6cksstSM5/Kveon5Q9KVQgIBNdWFrS5'
            'tBhKKA2PIXV7kyJzeuHd735thhZtDi29d3ST4gFPS83+IXUzXs7PFP4f21snpt7lFwsgjno9'
            'JZG1UjNfREv18O/3vv9nXUIahLuI423p9lhTUimpmVkbu7F7p27+vLYjhC3tCLoDuh1AxAOe'
            'dnXzp9TMRDl/42IrdHdmxbK6cpHAiaUezZRgcivxBYqiF8r5Gxcbi2vACEum3RVN7+ysSD6Y'
            'ac39CUjdzFsrY4tvz/zQ/OoddO4MwLO/UYMA3FEDyRdtvLIotfjMQn7my+bSkS06UMl01Uif'
            'upxOHbr+xpuPX3rlyebzffs/2KfChCCtt8ryR2cvzn8WbGPaH6s44wAAAABJRU5ErkJggg=='
        ),
    },
    'run_white': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAyUlEQVR42qXTLU5DQRQF4Pve'
            'a4JDgC0Gi+8GqprguwnQ3QVrIMGxDDaAIqGyorIJGmg/RO9LJxUwfRw1dzLnzD33J+IIaNHF'
            'f5FCzRDiDaZFPDpVYGmPJ1zlXYO2VuAduxTZ4L63gtGftlIAPh3wgklZnxqBbWbylfE3HnDe'
            '26oRUJB7rHCbdenayto2EbHL82VEXAyxAI8Y11ooi/iKWfGm+y2Dt8L/BxY464k1bVwn+RnX'
            'Vb+WvcUd5uUoD92Jtnp8j4jdKev8A8WHQ9bqxtsxAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAABAUlEQVR42r3UO0oEURCF4aqZ'
            'ARNRTDUzcgHiFkyNDF2Ambk7cBOCoZGpj0BDE3NjI0EQjGTG+Uzu6KXx0d0+Dlzqdjf9d13q'
            '9In4D2GIxPAv4AMM+r6cpe7gDNvVs1Gvbkq99q5jrM4+2KnbCniKCZ4L9BF71QlGs31b4EUB'
            'Tcqa6Qob9fD6AGGKcXXvAAvfQr8A+uD6Flt9O2xqXO1PsFgGloOe9qwHshIRb5bqCpyWNYyI'
            '+4jYzcz1zHyIiMhMfYYCh1iuvJl9bXODzdZ/TwU8x0tl7CfsY64Ojy7GvmxMca21mZuxVeoR'
            '7prh0KqrT9JmHks/jq/POv4NUHY+XtErux/Yp+69nwAAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAABN0lEQVR42s2VsUrEQBiEZxIR'
            'rKxsxAc4sNPK2kLsLOyt7H0AH0BBfAYfwOYKbYxYXm1jZ2Mh2KuIXvLZbGAvHJxJ9tSB5Q8s'
            'zOz/Z3ZW+ksAGZDNjTz6zlOTO9QtYC1pN4DDOgM+gGfgINpfqA/QazTAiElcA+u9xxYJ3AAV'
            '8AWMg8gbcAws1SKtu4kEbgPpuFEB7oGdeGwpBIg6qnEBrLYywQyBGmVYAC/A4TR79xFgyl4B'
            'bMQ2l6S+vs4lIamUtC1pBOzZpnZZqhgg1EVJEz+8r0ApyYH0QdKu7Usgs12qqdYCVTh1LulV'
            '0qmkc9vvgG1XqWw6BAatbvcPL9ojsN8pnyKBIpDFUfEJnADLnRM2ErhrjKMANlOEXR7qVSB+'
            'mldcD4AjYOU3ns/OT6ZndJJJKm2j/4pvBTI0nRpdwiUAAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAABnUlEQVR42u2Xr0sEQRTHv+/2'
            'ULEIIgbBbhU0XLlqMplMJoOCYLH5Dwhy0ezfYDGowZ/1kmARk8moWO52P5YZfB6HrLizV+4L'
            'ww47w36/897M+85KY5QEYKMibkRyIBtlBOa8qFpCHla/DOwDr8CuG28mTUtcJXDPT9wALTcv'
            'Sy3gAsiBXmgABdABZt0+aaQScBVI++5ZhP4LsJkkLb8IiOi5/hmwVGlaSgggpCa+fwcOgcko'
            '4l/RKCmAIWNdYM2npQ4BcWP6tJwCC/5ID+OpcueapKakIrQtSV1gx8wws2KYiBQVrRFaLmle'
            '0glwDawGEZZaQEQmCUl9SW1Jd0DLzPCnJH1N/8aEpOk6UhCRu33xJGndzK6AhpnlcVIzAXER'
            'Qp9J+pTUkXRkZh+AmVnhJ1ctoO++eS7pwMweY2HyK09ZiJ4r8YeSAooBk+oAM5U45B/N6BJY'
            'qcuMcmfHr8B2aju+dCv2UTgB5uu4kNwOED8A7X+7XQkBWXgeB+I3YM9f0VNfSiPRFLABLDpr'
            'Hc3/QQpiKxmJTFIxWEbHqAJf4YsUtydA1AsAAAAASUVORK5CYII='
        ),
    },
    'stop': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABKUlEQVR42q1TO07DQBB9b8d2'
            '+EihAA4ASogIhzA5RKocgztQcAkauhwi2QOkpEGQKgIpDZIbiL3roUksOyEEKZ7y7cybmfd2'
            'gD2D64D2+4L5nL8ljwH0rPUAFHVF0UkBEtCXVmtwLNL+Us1L73pgDFPvPy6azUdMJo7LKYLV'
            '2BwO/VunMzgXeVrkORrGVDrlqjiNIrwmyVkbuB/FcdCz1gUAsNqZqtepqv/0PuOSvBQOZAjy'
            'pgxWknIgBSAElGSVQBUEBMCiDJtdruxyzuzrwjrBf/zVrRoQCAk4BRx1g8tBFSTDDYJxoZPO'
            'jowJMpFAWJXDqwYnIkjSdLb1Iz13u+Fhlt1FIlff3itYsGgDYA68e+ceLqfTZFmsqPuYOIpj'
            '+avg1lrPOo/pBySsbqBp3bYJAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAABMElEQVR42tWUP0oDURDGfzNv'
            'WTUqCN5AFi/gAVZJlQNsk3tYWNvkCh7AKoeIKURIl3bFUgIpBCFgyPreWJgFw27+CBLMwDRv'
            'vhm+mW/mwX83qXu0LHMP47GsS77q9z+3y9BABCxPkvahanMKEqpd2D7IDAZneX4HmIBVClqW'
            'Oel2/UuStE/j+H4WAiL1XQczjpzjtShuzvO800vTqGw/KkHlzIJzrcIsvHs/kx/xBYoi3iBS'
            'aAGdy34/lLFqglkBqECESLRiVM6+sQummyq/6ZboX6u8mwXtF/kVbJ2KMeABb8sF8oAhEq9l'
            'qPDYUHUN1b1jVVfnDZH4xLkIsyeAhzTVpadHlunzcHh9INKchiA1q2GxqvgQBm+Tye3FaPQx'
            'L2Tb+9N6aRoZ6CqfY4Sdsy8jLW+ap5EJEwAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAABSklEQVR42u1UQUoDQRCsnp41'
            'RogXQcjBm/MMWQ/eBWHfkB948eTdB/iH/YAHJeYTAUlA8LIPkICEbJeHJBA2u5uwBlRIQ8Mw'
            'PVPVNd3TwN6aGpNECbhtvB/HHoD8SqJrrAREAL6F0Dty7mZqpladHQ+d45R8+eh2Hy4Hg3wB'
            'yuUBX3wWSdN8HELvNIoeJ2bwqrXaDUDX+ytmWUeAOyaJIk3zUgUEnAA2DqHfUb34NJuxkEQZ'
            'R1vEfZm9n49GYQWXawpWWHMCyvlaa5thDuYIzMrirkK27KKelQS7tD3B3yVgk/FVtln+D0Qi'
            'ADkA4+aWNQJc3KlX8BrHDgBIPh2rakskaou4Oj8Q8SfeK4Hn5bhZVVPMTjgn0rMsu2+JXE9J'
            'Z6SrUGotEebAoK16ezocTorDrtn33CK2EZcbZlChulpVK/mhiKYd94/sGxIeczD4rHHCAAAA'
            'AElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAB4ElEQVR42u2WP28TQRDFfzPr'
            'XBRx+CJSGDdGESiRQpnP4jIl6SgjJITkuONrUBKLii9AuhSUqTAuAoqiSBHorCDH8d0OhS8E'
            'JP85/0GA8EjTze6+eW933sIi/veQPEWWs27A5jYzQgM349qR4AvjOhdI329vLz26vg7jOIYo'
            'Gn1qHBNFEV/b7Y6cnFxNLUENtA7+w8bGsxWRJz2zVW8m4+QQMBWxAnzrwetP5fLzd4eHfh9s'
            'kCQDGbBq1UmjkX7c3NwrOffyS5oiIhRE8lKPh7X7zu3Z2dlKHZ4+7suR5mFAALOtraCVJK1l'
            'kfKVmTHhXRDw2geSSBA8eHh8fJ5JaiMZsAzBZwjNLExEHH36Jn0J6vtrnHa794Dzm+Z+KRpK'
            'o3MGeJnDWzdVPxTlPObELKF/ehIuACwALADob/fzaQFImoqfE0PiveYG8GP0FYsdga72Hcz/'
            'ZBW5UyDFLHHQBtjPyYBZteoqR0cdVF+tOeckc8LMkEbmTY2BlgoFB7ypNJunB+Dqt42M+RE1'
            'Gr4GGofhC9du3wlUd3pmob89YGh4MAVbgs5FkryNVHezT4yf2mxa6+ulYhCsXgDLY2q7wF3A'
            'e39ZaTZPZ74/B7N9StXm4aiWaTpJ1v6CGbOIfyO+A2GvtwZatp2EAAAAAElFTkSuQmCC'
        ),
    },
    'restart': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACK0lEQVR42qVTTUhUURT+zn0/'
            'DjPNaD9mhCIl0+K1nFzU5k0rp00E9XDhImghGIjRPi5336YfHJAQJFrUcyUtbIroUUgU087X'
            'nz9Iiww1HMemdO67t0VN2KRp9K0Oh8M55zvf+QxsDeKcs2w2S0EQ/MphJ/A8z9gkZ286Zasm'
            'nHP2Klxq/woWMUiboK+nsHjGdxwJITQADQCsrhkBQFd338CL14vvlGXM2CbmoNUzuyF2akXv'
            'uQQhlOfdY39swDlnYRjSsto7squxqadSLq1ojXFAR0TsnGXblqxWtdL6SMEfnOackxBCMQBw'
            'XW4KIVRJ77uYTO3uqayWRpXU6cJovtskdpmIPstI3ieim0B0EoAOw5B+W9vl3IhNfpphphUv'
            'Vb4cmhgbLruua9r7020E2yj4g1NdXt+k1rppbaGlPQhEBACMc04AdOzNfKtpN7TJavXRxNhw'
            'OZPptYIgkA/9W7MFf3DK8zxDA28t2z4YOzDfCkBzzontQFXK5fobfN+PoNRavXB/pZDp7bUA'
            'oDg0VD1x+kKyMZ6YVbJa+Xa05XAgflAwakcMRoTscDplIpE6S1qm087xJ09v58sfi0WV8/qb'
            'bYsNxeOpY+vra1ce568+d11uzs0FahsZ9TgAEFEunmxMrZaW7zSxpfOO42ghhKr/xFqsu7r7'
            'Bphm/cw0OgBAyWhakbrx4G7+2sa6bV/55fuFNgDoTDd/qE38HzMZ/2Smn3YmABAbzFOP73CF'
            'AjOxkAPLAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAC60lEQVR42qVUTWhUVxT+zr3v'
            'byaBgiNBCkLAWOyUElusSG0c0aKzcCHYqxut25CglC6yKfQ5giCIq+pEFwrSonauBlGROFXq'
            'EBDdiYUHLYLEhQs10midmbz37j1dTAYmNkn9Oct77vnOx3e+c4C3jTAUCEOxUJoWr2ZSaqd4'
            '8iRPANDTE7HW2uBdQikl53vfsmNwW3HH4GcAKJyHqbMQM63JbN4+nHMz4ktYmyeQNGl6H4IO'
            'WuY6gK9u3YIEYDsrX+8w25V4667h7z2f7ruOezmT7T4cZLsPeUFwhcCrXc9fv1UN7qnVSqlS'
            'FbmghkopqbU2W74Z/DnIdO221iKJm38x7F2yxCTEBgh8SBCeBRspecW1s8cfAQcIKNk5DJWq'
            'tMG+CzJdu2dmGjNpEu9vZuv9VX3y2+sXT+xl8N9+0OVZNk8d6fyWJPw1QKxURK8zJAC8eftw'
            'znHNn66fycVxc3+1MvpTezgvxbJewPzIJMYdK/5IOBkh5o1MyeqqPvW8jSEAoFAIJQBIzw54'
            'QTaXzNQffMDPyi0J8qy1NuOrljwc/7W89/r5Y+f+yUw/AKHoZ7uXg7wNnRhzhkKG847jMUAT'
            'WmvT8l9LG5RKVikli8V9fu3MmSaYL0vpMBnOLzblRUNrbRqNJWZWo3lr5/iQJUVpGhPAAy3t'
            'Ip5t2vaa6OmJWCklX4AH0jQmlhT9h2GtVjIAYGIxETfrU66f7ZumpUOtNWMuFApOoVBwAGat'
            'tZmmpUOun+2Lm/UpE4uJTgzZaZurYyOvVuTXxK7rF41JN638ZO1036bxezcrlWRyctIW9z33'
            '+3q/GAJwxHU8J02SH26Mjf6uVEVGkbZvbGyA78yObZ3rBR8JIdBsvPqleuHEnnZNG2PO2kRR'
            'hDAMxenRo2O9H3/+EtZ+6vpBrx9k+10v6CchciZJHqcmPVDVoyNhGIpyucxvcL6YAOLO49BS'
            'XERJw96+een4VPvPe5+v/8u9w4Gt2Ldi9r7xLxz2Zp/Ty+z7AAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADOklEQVR42t2Vz4scVRDHv1Xv'
            'vZneGF01OuQgG6Pm4Cqs6B+QoJFsVgRROt4UkfgLPCTguemDgkRXUFgTBSVBL9tZUQKbCSMy'
            'uQQWxYPE8WAgZiEqI0YnkzA/+nWVh+1Jdiaz6yYLHqzrq/fp/tb7VhWwrlDCfxB0w4e9nDAM'
            'uV4fpx07IABQrYJLpZo2sfH2cvLpHzf8a2EYmtXOJ/e89t3O8KUxABRFEQ/LsavBkyTJtm9/'
            'Pgg23zxFKo+qYhsBrNDTqmgWiiOPSOvyAQDPVqswwJLCfy1RD/74068+aQrmbSa+n9mAqJeu'
            'EBH4tOOtC2w3bYWV5NDR3r1VP3AF/szL+wrFYFpFQETwPm2r6iIBUKLNBIyoAsYYqEoTzkyU'
            'P3//fI7VHo+Hw1/ZXSgG0977TFS6ksmbzDzRuak1cQv9OQ7grUJxxFnnHDM7tk60k04CpGGY'
            '8EoKCFCE4f6goe3T1tqtIuIBfao8OzO/3FEN3PGtc4W7sjStEtFxr5kY0BNZccMLlc/evZxz'
            'tU9BGM4yQNqg9i7r3D1ERJJl75RnZ+YnJ18v5o7Sv3DbRqUsunSxNV5OZvZkmv7mjPukEGwI'
            'uXVp51XWgIvq9R9zNbqLmTXtdjrK/uPcfmkcfyAA8HXyUQPAsV5Jm2J+zeBTNsYq024AX11l'
            'LVPQayII3UfMpMC5W9FYjONY4jjWIf3BSZJk5bkPf1DgF2I2ULq3jzX4yGuN3Iq6lma8UqJq'
            'FQxAwHpGRR4jYMvfGB2LougcAAyqiKKIANCp2vkxBraoiIL1TB9ruYJS6YEcQCdEhKx1AYnd'
            'G8exLCxccPlbUG8sLCxccHEcC4nda60LRIQAOtHPun6bDs6iKYC+ZGbrvT87SsGDSTLdzrF6'
            'TSf3N1px3nufESEjpQMgPVIfTc8CQKnhtkLpOSV9QxXGWmu6nc5UZe7g8cFxcV2jAqqLS7do'
            'zFoXqCqIGd1Oe39l7tB7w2bRNQ6o1WoahqE5dvTIqbu3Pfw9GXqIiO60tmCtK2wy1m1iY62q'
            'QqA/+Y5/sfLFwcPD4KsunJXG9ZIA/KzE37R/b86fPHm4vRJ83QtnLTnrWplJkkjPLf/f+Afa'
            'prwajwg5lQAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAE0klEQVR42u1X3YtVVRT/rb33'
            'uefOiJYlY4MIoSFyKcR6KBhiknSuhSlqx54KlLh+kEUPPR/OP5AgPUyHMMin5iSDINV1qJyH'
            'voQQCQeRnAKFcUYRNPTec/bea/Vw5+Ikd5zGGh+q9XTgrL1+a6+P31ob+NdJHCv8F4TiOFZR'
            'FOkoinQcxwoQAoCB6MATbZ0FiG4LdNb/iNVAtP/85l37XwGAe+linl5SHMeUJAkDwJYttW7X'
            'FT7O5JYDQIDgardMXPidl6015fCsLfLxJmhdD642sixjAHL/DsSxwjTw5l37ngOZGiAvCvNK'
            'bQwBAHsPERkXwCqi1SYITd5sfDBybPBgf39sRkcTd18OxHGskiThjVHtoYCC96Foj9YGzhZg'
            'YU9C3LIipJQxIICdEyhipbRiX/TVs/T7KIp0lmV+ng7ECki4ur3WS6XgiyAI1+X5bU8C0UHJ'
            'KKXA3MJXSrWcYmYiUgJ4o43y3p27ttQ//VPa64FEOqVCzZ5zYOvWPYsRmLoxwbpm81autdGk'
            'tWHn6rZovmMLW+XCVouicVBELiulIQILEfLe0aLFDz/56HV1GEg4iobUX45AO2TVnfuOlLq6'
            'dzebt/IgKIXi+SKTe7P+6Yen7j4zEO2/HJjSChBBhOG9v6KJjhXOnl2qrh+ZrRjNbOAD0f5n'
            'lDa7i7xRGBOUmP2vYt3z9eF0IooiPTVVoa6u63rx4ivuJpa9Ve5etKJ5+9Z5ReobpXG8mZsf'
            'yyU7EIbl927YR84CON2pFkyH+wPIQJC3tdZg5wgC8da/PjKcTtRqtSBNU9vSFQ8A1Z0HLjln'
            'NyzBte+yoawAgOqr+74OSuUNWhvYojgA4HTb9r1SQAAkit7tuiHNi0rRY0oH5Gx+8uRng9W5'
            'WqoVwbgEADcwdUpr8yx7BxFMPkTl1Vl2qNHG6FiEcRwTANzkfBUp6hVhr5SCAh1vU+0cDElT'
            'U+AsSwpi/4nWRgHCpKj3JuerZmJ0TMHY2FiLWBQvD3QA7xjMDqJwASDp6Yk6MlqbIQGgp2es'
            'paP1L8xu+lPDil0O4FwbY642fGDyJwcqlYoAgGI16b2fJhkDYqwBhKamKnNSd0tHiBhrlGoF'
            '2HsPxWpyJkZHB5IkEQBYosJxYZkgUpqZwZBtAMk8prUwZBszg0hpYZlYosLxmRizpUCiaEhn'
            '2aEGkYyYoETeFlZrs3HTjr19o6OJq9VqwWywtVotGB1N3KYde/u0Nhu9LawJSkQkI1l2qBFF'
            'Q/puMurAA60+FdBh7/0bIAgIpAN9tLq91pemd4ioXXDt7zRNbXV7rZcCfRQEAkG89xDQ4Zm2'
            'F4SKAaD62t4XlJiPSKvV1hZ5ubwoLBq3P64fG9wz20Skey0gZ85cWpSXy98GQempPG/kxgSh'
            'iAAsdQF/zkznW4UqawnqZSiqEhGcs3kYdoXWFj+HzWbf+vUrb03nXhZsHDMzvC2cECgMu7W1'
            '+Vkp7Ev14XSibWvONryLXjiOY1UfTicc235X5Ee0NjoIy4a9Q1E0vbfWemttUTQ9e4cgLBut'
            'jXZFfsSx7a8PpxOthbUz+D+2knnnhJS6BNBXEJd+OTT4w91nF3QpVWImTSP/7cSJ9PaMVU7u'
            'tYwuyFp+540wD8r6Gw8Tag+WSqUiC3Lj/+VByB/tXMJNwWiYjwAAAABJRU5ErkJggg=='
        ),
    },
    'restart@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACFklEQVR42o1TTU8TYRB+Zrds'
            'LSChJI0HW7tVOZTlZConD3rTm5figYN3kwbjH0BvHv36AyYaDWs8GeKtHogYWpqgWxYbZFta'
            'CRzApK2lLbvveCjbrNoCc3oz73w888wzhD7GzASAAICIuONiOnofb8ws/+szDEPpFUvHFJFW'
            'v+9EbVs4BEcR4GcB1G7rmmY/BNhFInkhH8FGzizPrm7sFPwB/+aZIaXkgBdHg8FbdR68/4hI'
            'ePMkLxpd16Xlb9ar85HwE8e2Q7Vadb7RaLyRJBoTQsCv+B9/NrYuE5GYm2OpWyCdTvuISMQm'
            'pu5FY+pMpfLzndxqjU9NqneYxQNZlvebzeYHEL2QIW4AYE3TyeWAmBmfAHk4X9r0BwKD1fZ+'
            '7Fo8Xkun075AMBYZHgrIk+PnNjL5Up5ZjP7W1Oh1wCGiDlkAsGRa6lppj798td4CQDabHfCS'
            'Oj/P8rJRep8v7vGSaaku0dIpVkoLCwX/9DQ5QjgtIvpvjX1HcFEkEonDRdM8O6KMWa2Dg0Zd'
            'i17sjuCSCAAZo5jarTOvrFf0XGE75HbJFbZDK+sVfbfOnDGKKW8OeYWj6zqp8asvozF1prJV'
            'qTrC+QgAsiTfDF8Ij5Ss4uuimbmbTCaZOnr4q0BX9zmzPCv5fCllQLkEAO3D9g9h28+vxCNP'
            'vXEnSnnN+hUBgIlYsOx2PJX1OqZevpMQkOef+53xH3h8Hck0940tAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACwUlEQVR42qVUTU8TYRCe2S00'
            'oidKERWNhIOBmBjlYGKEVOPBg+ceDMZfQEJIuBCTVf+CiRc/EsLBZK/+gO3J0C3FQLtLWaDb'
            'IhvKZ2GBBWz3fTxQTCsfpjrHmWeed2beeYaoTlMURVIURTorzuclA2AikmKxI1wkQmBmn/7F'
            'AMin+eOp3DPdsO8CYAAnKg2cVRkz+3FzKdQUDD4ol352g0kWfmkagt8KwGPmh5qmyUQkziuL'
            'lcqryczS0NRcwVko7GHZBZZ3gNmlbejpnJhZLGI8lX1xWic1M1RVVY5Go348ZY+FWy/3l8tl'
            '2t4qWgQRBzEkSe6TJOmqLEuNvi98+Nx5r/vK4msifsMsaloGIDOzr5v5wZaW1v6tzc1DgIZ3'
            'm8SHRx0dB0REE+bi95Zw+ObqSmGt6eKlpOu6T5j5k6qqv2cp1c7MDLHAq3KpRH65NNzTde3d'
            'WiJRAiBPpPKdzNJ0cX3zeaCx4fHezs6aLLGSTi82R6NRv7IRR4SxWEwmIkL5Qm9zSzhU3NyY'
            't039PQDZMAwws//19g27p6v95Z1bbV+KPzLzxPQ03Np2fVf4fdUcRESkaQgQEY2n7JFlFyJh'
            '5D8f+bVA7YwhW5YVJCLS0/bHZRdiPGWPVHNI9exmNMq+4zg+ERGzdGpuxRmr/AyZnuexEKJX'
            'VVU5EomgWmaKokiRSASqqspCiF7P85hAZg1HlcQobpqhRDq3bjkuEuncwHFM07SApmmBY1wi'
            'nRuoYNbjphmq5jghNd3MD2ZX9zGZcQ6SM86ABQSPMRYQTM44A5MZ5yC7ug/dzA+eJ1NSVVU+'
            '0qs9ll3xYDkuEkZ+Vjdyo7qRG00Y+VnLcZFd8RBP2WPVOfVLzwUWCnuYmis4yczSEBGRAkj0'
            'R6t8znFA9XEgIgo0NJre4eG3+93tG8eY/z5ff4vVfWCJSNRV2f/aL5tH3S+H+LDhAAAAAElF'
            'TkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADbUlEQVR42sVVTW9bVRA9c+c9'
            'fz3btCmVShU7hKQpNGnTqo0FrFyEVBqExKZmh9RFfwBIiKXFAiRUVH4AEpXY8coCFMlRhYS9'
            'A9IUJEgEJKWhTikUI6HESez3ce+wsI2MlbQOn2f1pHvfmTszZ84AfwMiQvi3cb8gVp8EqlIB'
            '5fMwAFCpQNVqV+TA6OgAEdX+8utc1+V7nX/x7e35+YXvsyJCRRG1qwxc1+VCoaAvl8uxEwcP'
            'TxvgKTH6EABljF4QUH3PwL6Tv979+SIRvVAul/k1tDLsBu1QFiYiPff1reei8eibzPxYxI5A'
            'MXfOEfg+NjfqYSr9gFVfXzs3NfHwB64IF4j0PQN0Ln22sPJSOpm+FOoQzIzG5lZTxFRBBAAH'
            'iChujEE0GkUYhnWLMXns0OCPAEBE0uFT25HPLa6eTafSlzyvqbXWfuB7r1sxNfmgI5Mri58f'
            'Aak39uwdsB0naVu2bccTjgk8/QwRyZUeTuqV26erqzF7XS9E44lhHYZhGJrnp8YzpW5FzS9W'
            'rzmp1GCjsVVRime17xsoetby7fPHjz+0KSLUyaI7miIiidRxJu6kHmG2yPe9t6bGM6XS0lLU'
            'dV0mIrl+/WZSJCzerf1y5OSjgwXfb/4UTcTfHdi3/1xg+0/3VuYPFVUqFQIAI+aMbdtSX1vz'
            'RKt3pCW/gMbGDACcOjWyBmCmpTRhY27e8RrNIBKJWgI5C+CjDtefIuXzedOqGY0yMwnkVnVp'
            'rkpEprtpnV4Vi0VVKJB+8tjIV1rMD8zMJDTSzdXXJG+HthQJAN53XVa0s1uorhIpABDIDa21'
            'EGgoO5bLiojazm9EhEREZcdyWQINaa1FIDe6uXpL1Oo6qatBEFDccWLE5gIRmdnlZVtEFEQI'
            'beLZ5WWbiAyxuRB3nFgQBKRIXe3m2rVMe3FtcXXastSHbFmW19haCdI88UQm0+weNtpp0JLJ'
            'RMlrNjWINEEugu33wt/2rwCAtbc2DB28KKBXIMLRWIw3Nramc+OZ2V672KVVSLX9umzcScS0'
            '1rDYwvrG+suPTwy/3ZcX9WN2Rmv4gQ+t9Tdew3s1d3RopvNPX3ZNRNp1Xc4dHZq5XC5/fOLg'
            '4WnfDzp2DVK8rIBPvrzzXen86dPN9pTrf3zh9HvnvitTRLhcFqs9E6r9zf/J0v/f8TtWDPcM'
            'Ji4aswAAAABJRU5ErkJggg=='
        ),
        32: (
            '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'
            'qu0AAAAASUVORK5CYII='
        ),
    },
    'open': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABpklEQVR42qWTvW4TURCFv5l7'
            'd9d24ihChEhI8AC0NIEmyRvQJOIFED0NJfZjEFoqSkRBh12AEIqoQaKKSBNB4tjLrmPvvUOB'
            'sUCW7SBGmmbmzJmj+YH/NAGwJ+hMpgWtFrTbxKUEi8zebPtOp8vOzvY01ul02W1TTQk+H9x8'
            '0Gzo/X4Ro5ipiMR6TRiU9vjWw6OPSxV8Orjx9vqV5G4vjziFYMZqTTnphfcqvDbECRYikDmR'
            'YWWnZ3l8dufR16EHIMpgUMRQXIQAOIAfZaSWylYj0y0DBMEAM1hvClQcivDOT3SoCE7EofqL'
            'AGAciOfFzBBjiKLNtfrV45e3G34SQ9SzcW0Tpw4z+w3Wic/MNk3c8wuzex7AzEiTjCRJsRgR'
            '0flbwayeqJTjOBiV+mGKzGr1v2Bz3SwkmSJYZ3O/myuAiCNL639KX7g5A0R4BYgHyLIsepdU'
            'NqrCpNX8apEYRpWd9c6PAfMAKyvNVdZTv6Z4dMlxioKV9PunHmCioPF0+G3wpShDxNBFl50m'
            'TvIi/56Py8PLvMIlv/HFnmPj5N/YdrtBwH4CyCSwoCbCv+kAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACFklEQVR42q1UPWsUURQ99773'
            'MrObjyWRQAQ1FlZaCIKdhSAI/oDYKOn9D0LiD7AUwV8gSWUTSBCMRaxEsEkINhI0hSAxZN2d'
            'zcy7xyKzmY3RMCteePDgzRzOOffcC/znkv6FrO6nPhJwKNSzwOq8D5bvM3j39ELj6oymO/tA'
            'C8A+gEstYO29ZSJfulyAX/8LyO1FxL4KAYDt55evJ6m9KiLGYoRQIELQKRgCDtrdePfao6+f'
            'ajOk2s3WqJv99iPC+0pdNCINeq7bw+OtFxffOFKjiAGACugAeC+FjGBl9sHOHgnx5b+9LKcB'
            'iHmkH+zYXtvYSGQ+CTpPAjLgZjSg1VTsfi9ecmnu4frispQeUgRQAAZa1fkSt5PBOhnsVLOA'
            'SFNXWDEj95fjseTBSpLmn6zR8vwOqD6IjgITByu37rBwH30VDUMII5iePg+yduyUBCeD3Mhy'
            'W7WAKyWgA2jH7EgbzPzZGQbNB6845OvJe28/lzIiRBVp2ijZyRBTAapXAbDa9wYxGoIPCCEM'
            'IxcAKCKu0y5YkGsVoEUkaROqvuptLXJgM1HJIzenPmxskRAFAKcOSZIaQSNQ+wCMzqnlh9mu'
            'PIEBC0c5HB+foB9rajiwEeddbYaFUZEoup322InRa7Wm2pZzu5dbFMDVMw90Ipb/7DE/zJ4B'
            'AJY3j7rJpTknMvwyHWatDQe8UE3R4NzKP678E7H4BX/p/J0uaPldAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACjElEQVR42tVUv09TURT+zrm3'
            '7/UVKvVH5Gc0asIg7MbJuBkHNxYWNzf/hpbZ0ejA4OImK7qYiI4OxgWUgA5qAQEJbYGW9/re'
            '/RxaaIWIpBITT3Jz37u595zvfOecD/jfTfY+8nloYaT1f9AKc+DEBNxfBzqhe60HJEQEXJgc'
            'HMqmzXCpJhThviNSmAsoW7vJwvC9peJMHnZ9BBw7ZqZCQD4+HDhjPDN7qsv0RTEhbThJwLOC'
            'SjVZkSH/0vDtT+GfUO+BBgArAGet7U0b9JV2nFMB2UaFAKyGFM9qf7JUH5+fvPDFKiR2DQcH'
            'My2VOS/ybXkviAWAwJi4niRUgQKgHOBaBajHZNqTJ6oCEPDkEGpAFTZIVhYfXbkG+VzM56EK'
            'AFFMEWl3KoeWiEhYp6uFdLWoubet3YiuvOPi7sD0SzoexcwNUwDUHuaPIH/bjXok9wDCiCxv'
            '19bk5puYhNiDV6z1kMl0gWRH7Z6yIj25gfuV6auL5efucSuACJg4ZLJdyOXOwrmOZkoc4bKn'
            '7d3KRljsudz/wLajF1X4foA4ToAOh5akQ2wcgKcyOhXZdu6t9ZBKeU02pVNV0CRy6px72Sqa'
            '1wjg+2mI6t9om/NTqtu1eLWq4dtWgAgQCNJ+ALBz7ySdnzZQyKvBO++q5JhpzAEiGGOR8vyj'
            'WvS42gYHmQYAvF4TBYAw3ELK92HUdtqezUYUqYcxq5XNIgBg/TybRfbg+4HjfqaUzgRfHRja'
            'jcqPoHE4BQsAvdlzW0E6o92BIk7kFzU9dnUdkfKMfl/dXKlVdz+QkEIBDaR8ccvfTmrX4ZzG'
            'HdJjmbA768vX1dL8xfH3y+2SfeJGtoaoNWjPxsxJOC/MTVEEDv/KfgJs9kCTDPylKQAAAABJ'
            'RU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADDklEQVR42u2WTWhcVRTHf+fc'
            '+76YSdOpGipSBRcRXCnZidB2K25c2H2hiitduBQZunHvRqR00Y0bg7uCCkoURAQJdRNQg0ih'
            'FKFpk+kwH8m77x4Xk69J0mYsbxA/Djze43LfPf/z/59z7oH/7b9usv97qY2b5Kdzo1eUy8R/'
            'BwMGsvLp80my3n03y9z8cDOajrMzChlwDks9g7DlPnz2jd9XWUR5fTImRLCDa96W8HKe8Mt6'
            '9+JTjycfdPqRvKEPPKQymC2UW3fLF0V4Cagmjdba6EHZ/PKvCwLLiNiZ/jCG+70QVNU/5Jy4'
            'VUYV4/TNj55udQAdRJkp1I7a3AFmZ6E/6AW5dLd7iIHdU6OWBl5ExtaPsjIAKmcGym8pwIwy'
            'eMDezLBhD2ukzfDzx8XV59669T5tZIcJv6ePycRUjpLHeyetifabESLMNPx7q1ef+Wz+0s0b'
            'O3Loo2avAWUwm+QJFVYGC1W0GCp5wgzhHHos1WDHZfVfYU3NULNquF0N4aEARAQRra3eDVAV'
            '0jRv2fWXW51+kJMXfrjnj3JsZpw6NUea5phZXRhUBE4g12gmUaJ8Arx9CEA0I/GeNM1RVerz'
            'v8vFSVRQse8PSyACFknTHOccMdbb6s0wr9Dd2Orh+RrgSJHzvJhS47dYFE4Mfjzxynd3zNqq'
            'ByGqjuiP0eoHYJg4QVS/BFi+ct3tAdBRw0jTDOf8sSX4KO4Fcf1+ZVLFzwEW3ny12seAYhh5'
            'XrDdjmsOHisylbK01ebmkytmCHLZ9gDEiIqSZUWdpbdf3ugzxSlfyYXFim/OOoE9ADFGkiTF'
            'uWQ6AASJwShD/AKAO3M2VgWVmaVZgaqbTgEgEspAZ2Nt+0peHL+OFUmyNLdBZWZWfwaKipVh'
            'GLvD9WRsHliYbxpA0Wjc9nku0rPEe6lZfsM7dYPekLgV1wBYGQXpd7SYe+z0HzHKerSqsiCu'
            'Zv5j4iP37m9eeeGdtZ/MUJHRQLIbqi2dbeKrpNOpX/9ZYKN01nrt242/dQS39uHWL/sahWDT'
            'BSBT9/BPtD8BFnRvuB9oSQAAAAAASUVORK5CYII='
        ),
    },
    'new': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACgklEQVR42pWSXUjTURjGn3PO'
            'f5vzo5z/tlkmokVJGZl6UzeLEoSy7GaGkZhUEkhGFF26dqPQRSURRHRhFoiuiwivrFBBSCGi'
            'KMo+KKmJmx+bjebc9j/n7cIKpiL23Lxw3pffed7nHOA/5PF4+NIzBgBut1v4fD5Z5T5XbzJb'
            '65PJmAQxsTjAFMARmA62vx70DblcHm1oyGukUFwujwYA5Qfq2p70v6DJqRBNBGYoMBUm/+QM'
            'XWy9QQ3NrfO7Xcf3L3WSYimeNGI52Rky126Lb3Lq0mnPlnm5ujTiceP82Tpracn2vlJXbaXX'
            '66W/kBQAZ4wnEkkBQBiGIaRSQhGJLUX5Wmf3Y6nrtgyHXb8DgLxeLwFg2rJQGPtTOQRf5F9o'
            'OgHDkCwWT9DpFk9ysQ8iAuNrSV8qBU0TYIIzxYih1y1WzGAlEeifk0yTBeaEkKj1yTUBCAQG'
            'hmgyhpvvetiRZ1dotOLzxrzumnoiALQKgEAAATMLc6juv4xLI7fYl8gPZimw2FQm73J2HerE'
            '1VUyUKTAGEP7mwcY9I9CKQO+yjY0FdbQ5LdPSb7O0uDcevjUslcgIgCAxgQWjAT6xodxMH8f'
            'dtqKYDNnodxRzJrLGvnz2VcqqOZPaqm3kjKbTRKA5IIzDRoiRhR77SW8ZVctSxdpKNO3oTi7'
            'gL0c+Ai/CmSlrGAxadbQXFQEpsOWieCsmJ2KiD36DtEx1ss2PzxKoUQEj8YH4Oiskv5kiGeI'
            'tGENAByO9wQAG/T1H+7e7316+15MKkCYEhzhwnluqTC7RLqmdbztoe+/gsjKsZlkNP5VMnmN'
            'reUjObqqj/E0fj0c/Vlg4hqts2aOxKOxM7ON/WO/AbhzC92ejjOUAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADUklEQVR42p2UXWicRRSG33Nm'
            'vt3sJvvTjVnaWg21pa1GoiTqRUVTxbZK0FbsaqNEBcEURSgqXoiQBpWCNHrRu6JGUFtxS5GC'
            '2ICkrBZppUGaJrkpTX9ttwu7m03Y7Lffzxwvwkpo+pP0vZmBc3jmzDtnDnAH6u3t5ZvFaE4a'
            'A31m8/Z3X7Ar7kOFYtEQgWEAMCBGJBGPUUNDeOLXA3t/TKVSKp1O+9cDdW3T0QHOZGCqFbv7'
            'sfa2bSuWNQIgEBFEBESEiQuXMTJ2Bhu2vLU0nf6mv739bWt4eJ97Q2BNxcnp0vpHHvS2Pvek'
            'd338wKHfJJ/Pk7YCeyqbu+XE4L4vazer5czzgpmVXa1qANpxXe37RjvO7JrN5a019zWr93e8'
            '5t3VmOh/ZtuOD1KpcZrr6Q3NJZq1VjFDKYbWCkox2lrvx5/H/6HdX33NTCKa1Z4Smlb29fWZ'
            'GlQv5FWZZ8/tWN+O1SvvQdVxyHFc+vizvSabLehbengriQjuXpYEADiuC2Zm1/XkjoFEBM/3'
            'IRCUKxUICbwg1Nz2WxTQiIFWCgCwJBSF5WjEMqEpADLeMs6LAhoxYGLk7SkcPDeE0/mzcqY1'
            'S7lHJzdiJwbSL6d9CEgvDCZgYgxdOYmeY1/gwnSWXK+CuhX1Jh6Kf5v8qXO7rlqvXsEvBV5I'
            'ZUTAePE8uoZ6UbBLWBpuxMBTu7Bz1StcKZW9YCS8yaPqfuwC3RYosx8Q/af3o1idhu27uFS+'
            'hq5VG/HE8laUylldyhU9Dgc2JVc/u0XfDqaJYfsOTuTG0BSK472WFAJswTEumiPLsfvxj3B2'
            '6jKlr/4hIVLP65v1GwD4xoCIMONUUXYrCKkA3nngJUStMASCtbF70fJwNw5OHMUPl35HPddH'
            '5wGNMX5dMOgB8IKWBQBIhCJYl2zGsYsj1HboDeWJj+EXB3A8N4rXj36KqA4jWtdAbtkdnQdc'
            'Eo/E/jo5qi/+e1UDBCGB9hUapB46EcDkzLTxYFhE4BoPBbvkB6KWgm1mOGC++x+YycAAQDBU'
            '9/3fw6dGjtQGLAAIcSQWMuGteoOfUE/rsofOIx/C9qvSFG1U0GzgeT3XugbP0+JmPzi5tvNz'
            'EPXYjh1jZgSDwTGZcT7JvTl4GD+n1H8S02tBIL7ltQAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAEA0lEQVR42qWVfWjVVRjHv89z'
            'zu+3u3t39z5zlqXZRExSCIIMvZWVxgwp2uqfKOyNhN4m/dFf8+Y/Eb2A0LTUgUaFXsiXKBlR'
            'aRho4KJyc1tqMge5Nd3u+3bvOefpj82xxdXcduD8cQ5fzud5nu85zwFmN2hGgkc2vDI/UOIH'
            'mZU4Z6domJUAQHYkQ22xHd2TzpBCZ/HkRXNzMwMA+7QnZ13XleHhM/FkqmvyHIrHu+OJxBml'
            '/a5Hn9r0EQCJRJrVtYLVhTYT6bQ8FFmJJ+rvh7UOisficOLAxDj7Vy+3tO53XlHgjQcff9n9'
            'cCC6ORKJ6GPHjtn/ZlIQkMvlMaeqQpbfudgViszzNHmepo1PrzdfHvyu6YENL+LHQzs3j2tp'
            'MqQggJiQN4YAUD5vSKnxDJwDMyOTHUEqnaU1q+/R1dUV5oOWL5rWNW5CWGreXroUJhqNSkEP'
            'pkCIxk3liamUAhGhoiyM8rIwGja+hW2ffq5T6aTRnt80hIF7o9Goa2hoUNfN4HpQEcGihfPx'
            'fvRN9JzrhedpJBIp3hv7xsFZfUMm/x8EAJbULcSSuoUAgKHhBPbGvmVillkDrg7nBM45EBGS'
            'qfQ1dTxTADOBmCAkEAKEBM4jhky9dTMGOBl7H5oVKrwwvJxCea+fBEE6lkLNukRMjJ74RbT1'
            'ncDv/edw4e5ByQZGHq56bmVn5wuxJKSZQVE3LYBAIDLm45b23djeeQDDuSSMWC65LSihouBW'
            'la98vqp13WuXKfo19jeoaZVIRMDEaDqxDVvbW8FEuDlUg1U3LUedfwu5VN4SaIEOe4dr9qxd'
            'i8aYvWGAHe9DbX0n0dL5FW4tmYu8M5gXrMZPj23HtvuaMCpGKQMDAcBqR+Vn60r1dBv/ru7D'
            '8Fgja0aRyGeQNiMTpifzGQDQvtVWh/wFks49qW+09kyMjBlBT/wijLN4fVkjVtWuQED5AIC7'
            'qu7A0fqPoZjx6s8f4oIZkIDSEX29el9tcCACgZA1oxg1ORixWFa5CKvnrpjQl/slWF07tg55'
            'AbicJZAqKQgQJ/C0FgDieXri+VcFyqi2tFr60gPUfGontrTvxu3hedi3Ziva/+nGS8ffRVAH'
            '0Ju8hKKiItiMPVsQ4PseBi4P0W8dPWytI8UMCwstGovMPDrJHfJ3ahBDJkUMgiYFzRqnr5xH'
            '2AuKpzQ4x8Ka9hcElIZC9Muvp3H0+MmJ5gYA7AhUSqhaW06m2KI0E7Q5l1f7zn+PP+MXUeaH'
            'pIh9g0rfM4PZ3f3PHjk1rU/fhSzxJSV/rLmwODXH7FK+nmMyOSRzaWhSKAmEgGIFyeSPkM03'
            '9D+zMkszbRXVrfV1XEzvkGC9EgoKQJall6x80n8o+B5iMQsB/QvLtrtnhUDeEgAAAABJRU5E'
            'rkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAFI0lEQVR42sWXa2xURRTH/2dm'
            '7r277W5bwC6FBKL4gICYGIFgxLQaEE0bozHlQw0KGoiAgo+oRDHLkgBfUBG+mCYGRJTYxpgQ'
            'CsojiEpEoB8wUURqAKG0UPqi+7q7M3P80IJFaUsf4Enmw83czP8355w5c4bQixUXR1V8fAOh'
            'H1ZbWakBMP5no8H8SAC4vPy1YDtSy6SQASFEnwsZY5iJiG16w+7qT1qi0aiIxWJ2wACPlb84'
            'nOA1K9dDIpHsEyAQcBHwAvDTyQO6pb10z56tiRuB6BGgYtHyYY0NzSeKIrcNm1/xJIPoum61'
            'zBBE+PLr3Tj552kbzA25gvi7Cx1+ae2OymRfEKo3OmutCodz1czi6dxXXPcd+BmnziiMjgzX'
            'p881lowMezUPlC0sjcVivUL0GVxrLbQ2MMZed2SvzFkDYy1WLV+kHpo6WSdTfsnIsFdTVrYw'
            'p0ucBgQAAEpJSCl6HcwMrTW0MXh98Vw16Z7btbFcYkJuzaynX4pEo1G6HoQYqnOXm5MDy4zF'
            'b67B80vew9nzF5SfSmZcN1BCilbHYjFbXByV/cqBGzHRlZtvL50PP5PB2foLcFSnTl44V7S0'
            'xS0ROQNKwv5YMOBh7YqlAAC2FiQEfvntJN6IrheOoh4r45CFgPkfjf7U4SED6KFM3DqAAefQ'
            'zViUmWHYwrAFEwBiuiUAtktYSglJAgUqBJURkBmpAaD+vhZ50wAMWwgiSBKoTzRhX/1RVDft'
            'R+sdCbSOSuQDQN3GjT6iUdG9IKmhEpckcLL9LNYe24K99UfR6l8GBKmcBz2GoaciM8qOwNoP'
            'LlbEtoFBoM5LTwyV+PYzP+LhHYvwed1upI0PVzqAZSTiKWJtFQmaIoLOF5HPSjdhZZRQVS7A'
            'IDUU4vvP1+LZ/VF40kUkUICk9jEubzTGhoqQtRq1Tb8jm84a8oUV+d68yLjDuDhn13xUlcsB'
            'e4DR2Qe0ZeJY+tOHkCThCQcWjI5sEhV3zcZXM9dg26OrEHZyYJglgRzb7mdFnjuvcMsTz2BO'
            'tRGD2T2BsK1uN463nUbICSLL+up8xmRh2SKRTcN2r43MgrVlAr0LjooBh0B2JfKuc4cQkC5s'
            'F1D3yihIQBBdewcTSU4bQODeyOeHJ6mBup9IIKl9nLp8Ho5QsGBsfSTaGXejUZQzAgAwzAth'
            'x+x1yFoNSRKvHlqPHxqO2bxw2NGpzP2DSsK08eGb7NWdTy2ciAI3dK2nSOLu/DFXvwvcMIw1'
            'TEQMotANAWht/nXZdLaIQeEhRwZgwSAAm/+oQVFwBFLax5TCCZg8/E6kTQY1fx1ESvuQQuJs'
            '4gJc6RAbS2Db1CeAEAJKyev3ANLDtDETceLXM8iVAbxz5GMIIiRSrVg5/RVMGjYO7ZkElhx8'
            'H03pNrhCIUcFOOh6pDM6IYU4rPoQ1x0dCb33wKH/tOWGLZQVGNEWAjkEa1kWuCFyhIKxFvlO'
            'CIIIuSqAEV4eLDMcoWBYGwSVonj2+8a5O8/0CHDpUhM5jlfYnkhj9frNPUK6ysHYWaPQXNAO'
            'kWYLIgEAjalm1F0+h1a/AxnbeSRN1/mjjGFLZgUAGtzTTAAizdQUiVPdjMYFKugV2XhWd53S'
            'a5PGsoUSUuQ60K2pZZfmf7sBVeWShuo2HLWpbIIJ4lNyxDRkLFjb7p0ryJPgrG1HVr918blv'
            'KlFVLjGn2tBgn+ehE6M4Pr6Baisrs/jocS9SKF8G8AJZHt/5aiOwQDOItuu4XdeyYOfxK+IA'
            '8DfWH2+zUuLphwAAAABJRU5ErkJggg=='
        ),
    },
    'new@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACe0lEQVR42pWTTUhUYRSG3/N9'
            'd37uzJ0ZZ9TEsKSSGoNRtE26KCIiGUMkyFVTCUJgWMuglYvAaBFIiwqExFZpQWm1KEKDFhFB'
            'gYvSSs2x1MYf/B29c7/vtAgDQ9LO8hx4OO9zOMB/FDOLv3sGAHR2sqyrI/W2fyQRCocT87Oz'
            'igkSAEDQlt8ChGgholfMbBCRsw6QmwsCgEhubvHT7sfHHj3sQigrC0opCCHQ2HQJhss49Hl8'
            'IU5EfcwsiEj/AayV2+1KDw99Uf0f3jvh7IjhZBy4PW7MTE/xs55us77h/JOvEwu1BLxcg6zL'
            'pLUWbrdHmj6fNE2f9FuWBEiOJZNGdU2tWlpa9E9PTd0GERMRAyBjA1FgZmhmaK0hhEDbnVsw'
            'pKRITg43X23JSCmhlGIAJDYzT0RwuVywHRuaNWkwOY4j1+abAkAAa4ZMA4YjEJJ+JYnU1gAE'
            'kMNgA1g5GqTBqhW+/L01v6DzZOJ33s0ACtA+gblECMvxAOXHdtCo8yOcMbkjryPejuZ/OSCA'
            'bMbyET8WChg/k0ncrbiCi9FTPD48mBFBz9m8oupzYiNpJAiCCSJoYH4n46BVjKYDZ5DtzUJZ'
            'zj66UF4vQmRqWzun151RCKFte1Wll5eV1+0l9hAWHIXKvBLRGK0lnzRRnr0X0axCetc7gDE9'
            'EVi3gW1nzF27i2SstMyzv7RExvbEZNTcJW8OdNH2ezU8Y8/jwUgvtrUfV2OZGeGX3tcGAKRS'
            'YACYSaU+VsWrX1RWVCpFWgakHz2TfeLat7bDAcsyWvvv8+jiJAKRsEstrQ4pUtdpK2+c33Gi'
            'lt3ixmx6rtAlDA6a1pvVpXTDdP3zT78ANTAA508tM7cAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADYElEQVR42p2UXWhcRRTH/2dm'
            '9t692e3dbdZs7LYkSEpLE6qmBj/Ig0awFGMbROsXWn2yVKUPNSiKsC61qNj6po9NwQ+0USgi'
            'YsGyQVotNRUMUR9sw9rGxoRkt7v5unt3Zo4PJSXaD5P+YeDAYX6c8585B7gBMbO4Vk4tBNls'
            'VuRyOXtqeGRbJtN0G2CttvbyRQEwABo9f26EiD5hZklE5r9AWgjy+bzq6urSQ2cm+qvV6qM/'
            'nToJz/PAzCAihGGIlpa12NDWhvGxsd5NG9YcGBwcjHR0dNSuWuGCEol4+dDBw/q9d97SqdRN'
            'ymgDqSRKpRJ2vbibtdHk+/7+3/6c4tbm1PtZzooc5eyiTv4tY1hGo56qr0+pZHKlSq6sv3QS'
            'SZVubIycPfOHfHffXi2EPPDz76Mvt/W30WJPxTVMhzEG1lpYa2C0hlQKw0O/4K6776FdL+0W'
            'xalJVpHI/pb2e28hIrsAVUt5VWstPM/DDyeOo1AoQClF0WiUel99zTauXqOu6+H1pJTCX6Pn'
            'EIY1JJNJWGuF4zh8w0BmhuO6EErB8VxYYlycLcrFv2VZQBDAmoE5A4owEiKO9uZVFQDcj36x'
            'PCABVGVYXyC4I4ba6gh/MPk5Fb4ZfwBA3+P0mAGDlgYUAAWMcJ2DytY4bFJSOZhG34UjNp1o'
            'OJj+rPsJVQ2euoBjRbGkykKGXqVQ3u5DxBXkLOPDTXvw+sZnRTgdaHdF3WZNzqd4E7QkIAww'
            '1+nBusBkuYi/wxKeXrcFnTdvxMXZMVWeKGlR52xOr93S8/8tG4BjAtWMRJ1xsOfO5+FKB6Gt'
            'oXlFBm93voKzlVHqH/uePZJbrwokIkgpIYQAEwOuBEcIrnTwQusjSDgxMBjrE01ou/0ZfDGS'
            'x8fnv0NMxPwrgFKSCYJ5XSxOaSKCMQYoMarjBuW4pPYvd0hLjNMP9+HkxDB25PfCV3Xwo3Gq'
            'zdaGrwCWyzOJBx/qUQ3pRuV5HixbeOzgdHIEffNfozI9YzVYMDNqVqMYlI3jRyQCOycce+gy'
            'cGBgwAJAEMx8lMk0DW3r6bm0YK0FhBCtlVvtkR+P3Tft1+5X8xbd3/YiMFVu8FMSSlhovXP8'
            'yaMFWtakZCHS67v3gWhnEAYJIQRc1/2V58I3Jp47+hUOb5f/ADV3ceauo0bYAAAAAElFTkSu'
            'QmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAEDElEQVR42q2VTWxUVRTH/+fe'
            '++ZN573pxxSKRSG1aFFThRIN4qJqjCkREzfalWbUGj8WKpYVMaa2GEOMQVwQhUKTxhWdlbhg'
            'ZQBjVYhSoi2kYJumxNiP6YTOvPl8797joi0BbUsLnuQu7snJ+d3zcc8B7kCYmW5loxZTnvvj'
            'ygZblUVm02n2iW5yYoWYbdggm4iIhhcgRMS3BDCzICIDsnrDrvs0KWkghLjRhgBorY1Sljg7'
            'OHqQiD44deqUYma9GGTRCFwnyhcGBtB77AicaBRszJxzIVAo5NHQ8IB4Of6qqamp3X1++KrZ'
            'tnnDnqUgiwKUJZFMTvPZX342lVUxMkYDAIQQyHoeCES+79OhLw8Gb7z1dvvA5b/R1FC7Zz5d'
            'BICXBQCAZVnkui45jnMTgJkRcRw4rks/9f+gUqlk8GFHZ/u5oTEkhob2MnNwYxRqmQ6BMeb6'
            'WdAJIZBKJpGencVX3T1Ip9PKy3hBrKq6PUiaE0R0po9ZthLpZQFLQW07jNHREXza9THura9H'
            'oVBAeUWliL/WZqQUakVFXh5iYNs2Ll0cxO8XBlAslVBXV4f4621CMviOAQuRhMNliEQcFItF'
            'OK67uo+2EjHGgMHQrKHZQLNB3hQFGPS/ACAA8hmUNVBFoNKKYou7LgMCJwYTEoC+PcB8l1Oe'
            '4dcqlLZXYHxjgP0j3Tye/evZ6qNPXEw0tmbAHQLUaVYPYAAG8Foc5B8Lw9iEpJ8X3SN9XFVe'
            'tU+6sbbqnp3vzVDnd+h7SYrVvp5KDO85B7mnImDDsAsSWyKb0BTbTJQ3mkB1KmqdWNvb0oLW'
            'hBarynmBUXzIRv7RMFQG8I3GxvJ16H/hML7YsRtF9qUMEIABCPl17Jud5WpVqSEg32SDmFA0'
            'JWSCHLJBYa6r2CDj5wBAhbTSygnVcbb0olpxYQ1gHAHUWPDyWex9+BU0r29CWIYAAI9U34fT'
            'uw5BCoF3+w9gLJjisFRPLgkgIggh5tYBM8AAhwhkSfg6QGNsE5rv2nrdvjLkorl27u5YYZiS'
            'JpB0lwT4vs+e57GyQrwwTTnHVEiGuOKeKH306xF0DvSgProex5/Zh/PTw3jzx/2IqDDGMxOw'
            'bRs6p/9cFBD4GmvWrKXtj+8QTjRKbAyYGFZJYkzn6BKmeCI7g1mdJQGCIgklFAZTo4haEbak'
            'gigJFor6FgV42QxtbWrCg58fAOY3JjPDEhYms1N45/InNINrqChFdMn48vjo97gyexUVIYdt'
            'EQoQC1lBMn9sMn7yN/WvvM8Pfj9e8Lz/LP2sn6VttY1cI2IN0yZ11HLDNRO5FOKnu6BIwg07'
            'ZMqkxdcKJwUF74M7BN3uKLq7Z9f9fhl1EeN5yRRhgLTgcdJ8ePLbyGdIJDQY9A+A/ePI1diW'
            'cQAAAABJRU5ErkJggg=='
        ),
        32: (
            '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'
            'xoYnXzgdHOC/GidkTEqtzLkAAAAASUVORK5CYII='
        ),
    },
    'save': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACFElEQVR42p2TPWgUURDH/zP7'
            'dvd27wjXSo5EUIKWaWJjwEIwrUWqVFpYiIqCVVIqYqFYxMpO/ECIhSiI6IkRi2AhWChYiOeB'
            'CTlMPA/vch/73ozF5ZbbJI1O8eAV83u/+T8G6Bfh34sGBwHQ2dlL0Ua3PTZ/+ZQen56ibreL'
            'MAwzHc/L7/TG4kPyQlkvL91pACADKGbmLoy0bG/ZajKpzikAMsYHALQ7Xbx++x4TB8cRRznt'
            '2S4V40J1Zu780RcPFlcZIGVrR9mYSXE2VVNVAEC93sDCtdt4+WYFuVyOrE3EBMG49OQwADUA'
            '4ERFrRUARES6dyaaQsVZIUYCACZNhIiHXk4BxeIIrs6fw8SBMaytb4CZFESsKpQBOOcQRxHu'
            'PnqGx0/LGGgQM/JxhFfLK9isN1DIx3BOUi8zLMlMqFRXYZ0dklA4JyAi+L5BIR9nBtsFODZ9'
            'BHEcQaTf1B8LYCIkNsGHj5/gRLOAMAjRbLVQGt2Hi2dPw/M8KHRHhorAD7Bw5SY+f/mKQhTs'
            'NiAibLU7wM7m7XBzoU2tMgbMnvZFQcy05y+qKpg5vRKxpgCRxBB7BKgQkYoI7QXoW0KIyIhT'
            'fwAg5nxN3NYP9oKS7wcIAh+imvFQAMbzQGzYOfsnZ6LK9i4AT+5d3zxx8sxU7eevQ5Xqd91f'
            'KlGnYzMJGWPQ/N3UtVqNPM9Vl+7f+jY863+v81+zrOMbNiH5qQAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACiElEQVR42rWUPWgUURCAv/f2'
            '7d9dcpKIGmMQUUGMYGNnsyBWWgmeWFgIgiA2diIWZ2wEG1tJp6UiQRAhiJyniFqoKDH+oAQT'
            'wWghiTGX+9l9Y7Ged8ldgggZGFiYmW/n7w00RUVRwURRZIrFohGRFbVYLJooikxUKBgQxWqJ'
            '+qPsz5/MBcY7+2N2vv/U8cNyLH9AxXGMMaZj4PWbd2T42i161uRm6guVy6Mjw9NQUCaKCk6p'
            'NBQ74pwLsrmzeq5MtisL0Aa7PfqIz1NfOX3iCGt7egFNEHZRr9c2Akfz+V26GSEM1GuVOI7r'
            '8fzcnAFYmuGNkbu8ePWOg/v3Uq0sUK/Vklql7IhIP8Dg4Bv56600dVAmZWOSxGKtkCR2cY8U'
            'iLWISNoypRyldL1h/wsUSXspIvi+h+NoHEcvgh06uI89u3cysKmPsXefmgZpTnlRk0QEz3N5'
            '+2GCew+eYq1F6yZ044Z19G9Yz+NnL3k19p7A9xqZ0hForSUbBjx88pz7pWfp/Fv8E2sBQWuN'
            '73mEmQC7ErCRpYhgjPNnoVqdnZafJ9hEtxE6AGHH9q2EgY8VSxsVUEoRxzEfJyaXL1k7imq1'
            'xrYtm7l4/gwiIAhqCVAAEUsQBFy+cpWnz18T+C7LDiUMfUSgvFBB685PNLEW47pkMuHKQ0l7'
            'kzporVCqM1CrNG9rbbutpTHy3wdBNXeh5emJAWKlJBERtbSUTpsAJOl3c/ymZXIzxnWNcX2T'
            'y2VwK/6yJVtr6e42eL7vuF4ASn4BjI+PK1MqXUhgSBkyl8rVn71fp7/3TX35RjYbqiROQOuO'
            'N69cRiYnv5AktVkvCM+nx2FQWEURlc/nnUKhoEXkn7UR06D8BgWFUrq4SjebAAAAAElFTkSu'
            'QmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAC4klEQVR42rWVS4gcVRSGv3Nv'
            'dXX19PRgfGVCMFsxW0G3ESRIEES0BiHiAyRGFz5QQRdhpkB0Oy4kS7OQCNM7QRA37hQCLoIQ'
            'NQvBhYsQcfKY6cfcuue4mKnuTvoxPagHirpFnfP/5z/n3HuFu2x1ddVV67W1NeaxUb+iKHS6'
            '5wj4vzCZ+gHwdP7Wsb/7W438qSd4540X50JcP/8l7W+/59DiUvjm4vrvo/+SqixFUejJ585+'
            'Iql7l61Yi6YOkBgV73eFmRkiQq/XZycEQFhqNYmmRogqmJ58/vWL/evLr504gRZFoa4CfzI/'
            'c8x595GqZoCr1IkMRZrtvr/46muefek9zn36eVUIAfOqZS2tN15O77/+aFEUmue5H9bc+aaZ'
            'mZlahQeYqtrd606na5s3btrtre3Bv72AqFqq89a6o0QAXk13MxmAjykYrmVS+8BMEOcM4iDv'
            'A43HHuZCI+PQPS1ai82JfmYmYwrmI9jN59XTz3A6PzUKiUxSNIkgxkhzIeOHS5f55WoxMcg5'
            'hxNBzVBVNm/cYmEhI0YlcX42QQVwe2ubzZu3Jkux0SZB4hOcc1g1ZvsRiAgiQi1JDlA+mY9A'
            'RCjLkiyrk6bpxKAx/1DS6XYHG3IqgYgQQuDI8mE+ePsMWT1Fzaa0b1gmEeGz8xe48utVmrX6'
            'LAIIIfLgA/fy0NFltjtdnJOZCmJUlpZaHD1ymMs/X7lj30wpEZRlZGcnEGNEdTaBqhJCIJTl'
            'GPi+Ta6e/Xowy++/OP9n2oDAosrwvDy4DSLN1NSNHxXm0744BDDnREUQm4Ov8vHeYYY5n/jE'
            'hf6AoCgK3buH/7j0218X0ix7pdvb8eI8i4uLwx07ZUwxo1ZL6XR7ZI0GIfS+a1H/CVZdu13o'
            '6PlrAKdeePPx0Nfmh++f5fjxh+n3evhpIwrUk4Q/r13j3MfroPQfe+S+H/cu/gHm/2pj6vM8'
            '9wAbGxsHAlpZWQGg3W7raOb/ADipPNdSkK5pAAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADkElEQVR42u1XT2gcZRT/vTff'
            '7MzuxuyaFHpIQYuCGKReeggVWlIUigi9dBQ8KFJRYg+hUOyp7K7ebXtNK94qdiuVilKo4NGD'
            'p4oEPbRQjMaEJk3ozmR2d77vecjMstvsbnYnDe3BDz6Yf9/7fu/3fu/N+4AnPKjX81Kp1HpX'
            'LpcpjfFyuSzJdaVSEQCy7aJSqcS75W0329TlXqamvOye/Xuf8/1AXj3wijr/+em9/QxHUYQw'
            'jJI7uK4LpRROnzu/dPu336N8vkhhVFv8qTq3DggB1GJCtaOrVCrmdW/mSMayvtRG9gsR+f7D'
            'belXSmFkRG157vs1CJFoE0rGcpbeODEze+saVZO92hkgADjifZJ3IH9kbGciiuomrDf5hef3'
            '4fKFkum2sTEGzIyVB2v46soNiBgQET549zjGny3i5GyZ7977G66TEWaLtI7qFDVfvHn98kLC'
            'NsfeEwBxNO9joolGIzQAUZtouNskIgbAvr/B3/34M1//YXP6/kbyDWIb1Gw2taWUY5T1MgB4'
            'nscdIQAAsiIRIYkNS58s6RjMjGJhBMZsMsDMW3RGtOkxiKOOtUOk5mNJexHpsK8eh1VjDNbX'
            'a9AxA8aYgdcOBMBIj/ohAgGQz2Vx/M1piBgAhHwu23vNsACICEzU6yUAYHysiDOn3uuqjdQA'
            'RAS2Uli+v4qzn13sb0Wkg3ZmBoiwfH8VtlKQPmyo/uomhGEdv/x6O5U2sq4DZtp5CEbyudTi'
            '3JEGiAAi7kvhdvVBRNKHQGuDeiOExRYEw4EgELQxyNgKqo8OVC/atdbIZbP48P13sGd8DFEU'
            'gYiG8t4PAly5egMrqw9gWdbgAJgItbCO16YO4q1j03hYCwZKqQ72jEFhNIe/Fhbx9bXvMfpM'
            'Po0GCH4QIgg2UgFQsde0kyxg5tYcZsiAhWjX2q+BtfI/gB7h260hRCQ9AVhMHDcNkvyQ0lbB'
            '9p9ae2sGMWpLFsSHBrLdzGIUNNaUnSkaqUW2rdiyuNVqDbsxESFj2zAiwmxZWmswy10AmJyc'
            'lPY0lLhVXjt2YuYjI3Ip5+YK/y6toNHQGC0UIEYwKAZpK8gLi8twXBdEXNe6+emtb+fudGvL'
            'WyECSI56H0/knexLS/8sy5nZkzR9+BD8Wg1Qg3dwjutifv5PnKt8IeNjY9SU4N7Nb+buPHow'
            'eeqOZsmX7M3PU9y/w/O8VBtWq0C1+jaSmCe0P1XjP7LDiUi/5T0SAAAAAElFTkSuQmCC'
        ),
    },
    'save@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACP0lEQVR42n2TTU9TURCGnzn3'
            '3JaCUGkrEDSxuOCq8YuYqDGuTNwYExfuNO7YuXOpEWNi/Ack/gb/ggu/EkIMG6IYwwIllIWi'
            'ESi0PffennFRiq0ik0zO5Mx558zMOwMAqLCPGGMQ6X6iuoNpGy9mZnKVDY3uTt4bLxZHo3I5'
            'isrlKCoWRyMgAqLJyfvjlQ2NXs7N5dtYCzC7uDhAPXjt6rUJUVQNIjYgSWJKI8Pcun2HhQ/z'
            '1JJtbdS2Jd9TWp5dXLkCrBoR0dCFh7O53ETsHMYYARAxpGnK4GCBR0+ecf3GTZxzkqaJHxjI'
            'H9VGfEJE1AA0vXrXaPhWVuoBbZmd0roAiGPnEZMA2HZTRMR09EgAwjDD+vovnj5+yMLHecrl'
            'Y6j3CmJk540AvJ9fikxoP4sIa2vfdatalcAEAHjfZLu2TRAElEpDFIpF39vbZ6pb1auXTo+9'
            'sp3UeO8pl8ew1tJKtvVFYAIUJUkSqpubXXTav7jl3ds31Gq1XVCnL7QhZ86dpa/vQHeA2Dn6'
            'e3OsrlZ4Pj1NM00RkQ44iAhJHPNgaorhkVHSH429M8jlcntOo4jgnENV/y0hzGTaFIn3/r8B'
            '2r42rQAGwDXqNsxkxPum35kDr6pdCq3TN5ve2lAgCAGMqooT8y12caVUGjLZbDYwJjDWhl1q'
            'jDVhJmMKpUO2Xq9VAxN/2d2FaxdP/pz79PXCwULheH6woJWVFcn2WEj/lJCmKf2D/To6ckS2'
            'NqrLl8+fWtrdSHT/dd5L2uDfXF0x9Ez0+ukAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACrElEQVR42q2Uz2tUVxTHP+fe'
            'm5nMRENMTdBUalatKagERIook+CPf6AU6j8giK0QoQTp4r0gorgQ7cIuCoLQjZvShXuzcVOI'
            'kIUgxFoV0ox04UyTzHsz8949XTgvyWRmIki/cOFy7znf+z3ne++FFlRVHqu6x6ouCAIHuFKp'
            '5Ng2SqWSA1wQBC6LV1XhY/GhTMnYFxZeDqYFO7t3+JOxez/d0fu/3JOhoSHSNN0IrlQqeO8B'
            'uPjdjF64dJnVarXiNbl17MvxchAE4ubnsdPTkvzx7PXVsf2fzgpKoVhExGCMY2s138/8wIHP'
            'DvLz3duIMRSLRfr7+ymXV/YD34ZhaNyWWg6s/ltNjJUkiiKn6knTBL9F4amp0xydnOThrw9Y'
            'W62ytr6WNqLYqvdjmRWbhKpNwKFgjDhrLc45UtlUmE2NsRhjQVUQsYg0sxi3vd8iQr1ep1J5'
            'h4ghTZONgEe//8bi0wVe/rnE5xMTXb1ybasiNBoNvjg0wdffnKdYHMCr39gvl/9mZWWZY8e/'
            '4vCRSer1OkZMm8tthMYYoijixMkS06fPoqptF8UYAwKqSj2OiWs1du0e7E2YqRSBRqOx430z'
            'xrw/YBu6EMKLpSXiOG4laEeSquJcH+Pj45tObSf0aUoun+evxVfcvH4tc6j7axAhjmMuz1zh'
            'zNlzVCvv6GlKFNUQEQqFwsar6CjXWprNJrXaOtJLYVvjAe99y5ROaOugbj3cuqJ8PLRToaoD'
            'EpBUVUVVeytUhfd7qapHwHYQKlQGB/Mul8856xyurw/12qOHBuMcuVzeDu0pUl5hLbPBTU2R'
            'qqo8ef7mxvLyP8MjIyP7dg0MUFtfF2stXW1JoD+f19HRUd6+rVbrafLj/9C2D3zArY/WhGGo'
            'c3NzBEGwY2IWE4ahhKBzIh7gP5wVIkvyvBuFAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAC80lEQVR42rVVTWsUWRQ9975X'
            'la6kavLZJiCY2SkYdCEoOL8jWSmDOCDoyo0wKJY9ioIbBdeCH4lKyyzcuprdKCgMKEIGnFHU'
            'NJKBaDpUd3VV3TuLTodK+itBvPAoquree847530AWyIMlVWVwzBkANsaYRiyarMOvSIM+yRs'
            'I1SV8u+0NeHF67d7xiZ3e4/n53H9ykUEEwEQb86pVquoNqoI3AAAcO7Cb5g9dgz/VT4nhw9M'
            '/5PPteuoTETy/NW7q85A4WyjFjkgYWUiygwyyvIMMVYsYsrdDUBRqVRArBrXInE9V569+vdB'
            'bebHX/64BCmVSLjV/MXrt3scx/6apElBmt/aZmeMQRRFOH7iJBZ+f4LzpastCQgKE9fqzujI'
            '6M/Bm4+HSiUSVTW2VZw43pBJGioiG2S7aIxCwcPw8Ch8398kt6pkSZIQQ4JNEgGAERFqRqs5'
            'dTOSiECd/xIAJuYNTXmHKwQAEEURvqysYG2t2jEvyzJqm8F2AYZ8Hwt3b6P88D6geR07KtoO'
            'wMyoRRGOHP0Jt+89AhveYN6SR7IMotqUCoSxiXFEUQQ2pj8AAIgIfD/AyMhoR17URFonrUjT'
            'FLnF0R9AVaGqSJJkx/70BVBVWGtRr9fRaDRARH0bO44Dz/OQpmlvAFWF67qoLC3h1s0bqMcx'
            'mLirgfm6U6fPYO++fRCV3gDWWiwvL2Pp0yd4g4Ndtc3v7tXVVVQqFeyfmUGaZduTyHFdGGPA'
            '3HurMDMcx4G1tqMPPU1ujX7y9Mr75vO/X2wAMBFpk8q39hQitB8VFhyT4xKINBMREaFe63vr'
            'xsya5qrjuCapx3GeuKgqH3w49T5JGnf8IKCJ8XEz5PtMxGytZdNlWGuZmNnzBrlYLHLww7D5'
            '+mXlaWOVXoZhyEQk61NRAkgB4K/FD0fsQGHoyqUS/l5cxEChACDtwt0iq9cxOTWJ8PI1DPhu'
            'PDO968910kRE+r09br9UymU1s7PA3NzcjhrNlsvNJyB55v8DqJNrOQm+9QQAAAAASUVORK5C'
            'YII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADlUlEQVR42u1Xz2scZRh+nm9+'
            '7HZ2NimpaZRUou1hq9v0JEZE8B8QROy2gnev9SC24GFz00sLelWxWDyYFQqCFE+CQoylIGoW'
            'LGgh/UHZNpVuzM7O7sz3vR52Z02b7HYybbAHX/jmMMN8z/M+3/O+8w7wKIaIUESUiKhqVRQA'
            'K8uqVnt79BfTgqsdTGzT3va9mZM0CwuLuw4enpkREakv/2afPHF8auiucW+XfN4f3ArDdSAG'
            'Pjj1YaN8aDZmPsfGHys3SDb7GLKJgIgokubCr5dfzhf8T7ud8GnbduiNFUlYQ/HpANoY/LV6'
            'c3DPKxSgHAVvrAixLOkGgTy+f6bxU33lOMlagjUg0D8f+W552SfVF67rTLeDdeO6OfaeGzOM'
            'QBRFmJycwptvvwMqAgKcPfMJVm/dguoFtdYA5QmL6uzSL1d/JHktUSJRgCTNxd+v74OY6bVm'
            '0wCkiAgAAtjSFyRhjIFfLOKVV1+DUhZEBOe++hI3G41EWSHJoNXSvl/MrcXNZwBcq9WgAOi7'
            'PGBEBFoLSbUB/L5hjEGz2YRSCiICc7dgHGRojDiOG298qLbIijtVBSQZa82hVZA1lFIYH989'
            'UECp9JVspwUYuoFto9Vq4Zuvzw1MGLRasG0bIg+BgIigHQSjdMX1q1cw/96JDWXoQSkLxujs'
            'BEgijiNM7p3C+6c/GsEQIAGlrA2m1BABJvdOIY4jjLLVSALGGOTzu/D8Cy9m8kbYDmGMAUnI'
            'kPNIcQQGrfX1zOZ8IA+ICEQEWSszyT7TEQCAZVlwXffexrItBaIoQhzH2TzQbgf4/MxnuL16'
            'u19WkrLh9LL3PA9Hjr2BiYkJRFGUnoAxBgXfx4WlJXx7/jx839+2CkpZWFtrYnrfk3i9UkG3'
            '283mAc/z4HleJgJax/dVzU5jpGRts/OnemfHxq/USv1PYAvjyY6hJZ1tGAGrP8MZYyTpBQ9h'
            'CPn3s0XSspS9VRUIACq3cyMK1B3PK+wmEEdRpLTWA/JZWnGn24WIiO04VrfbATUuA0C9DhkQ'
            'YG/+VCTvXKyvvEXgY8fNje8/cAB79jyGOI5g2w4EKTth/1osjqFUKiGXyyPWuhMG4btzh5/6'
            'c9NY3idh+gNsbfHnS4uGUjpYLsuh2Vku/vA9cgW//xeSbtDqhG08Wy7hubk5CYOQf7c7Ky/1'
            'wJmAP3q/ZokS1WpVlefnCQC1o0cfCLRSWQAqQB2QkZn/V/EPpRzOtcszfbgAAAAASUVORK5C'
            'YII='
        ),
    },
    'help': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACfElEQVR42qWTO2jWZxTGf+e9'
            'fNco0SRKGhKKfNKiGGwoldKAolO3IM1QkELNpIPdiksNsQUdTYduqUscSsG2a0FQCA4KCmlV'
            'xFBMQhtrNF7I9+V/e9/TISa2JeLgMz8XDud5hH9jWC0/SgDYdfzvthArPQDWJH/e/m778v85'
            'ALIuHlXDmMSdIwsfiK1/oTEMomHbKss+FGOnNDTH7010X1vjvjR44doYeXTK2PKYcRUktiAW'
            'AKg41NbQkBCLdHRmovP0msauiz9/cMrXusZi9iwWeRKeNwtZXomspBGNBY4kxFDg650H23cf'
            '06ULmy4zrFYAGkefvGe8v6EhLWIobL1iZf8ez7u9juVEuTKd8dtsQdWjigniKi7m+cDM91tu'
            'mtU7spPGljEEmonIR7tLfHtsM58eqPLlJ3UuftXO3h2elQwRiRhbRshOApj+Iwt1FQZj3kIV'
            'WykJd+YKDn/zlL7PFjn3c4uyF/bucCQZGMHGvIUKg/1HFuousa5XlA7VAhBKHuYWA7/fjww0'
            'HEMflnnWUi5PZ9QqQlRQCkRNR2JNr+MVaPQ4Lp3ZihEY+vopfzwItFWFGP/zfFwlFPMtZx4b'
            'Kb2lmgJCjIq3MP5Lk1uzget3c9rbhBABFBFHlORxNcR5Mz3Z3RRlyvgaqgSAqFD2wq4+x9vb'
            'Ld4LqquJqgTja4gyNT3Z3TSrnqWzMaSIGATVPEDHJuHj98vse8eTZooIoKoihhhSlNJZAMuw'
            '2qUL1b+29J9QX+86FPKWOkNYWo7y09WUX2+mFEEBAiCu3mnDypPRmfNdP6wXaaMqF1mLLMsx'
            'Bkolj7iNq/zKMRHDoEjYpgrK68b0BnP+BzpOWPR6VpoIAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADF0lEQVR42q2VT2hcVRTGf+fc'
            '92Ym05mkmTGx2BQrVQnaKv5pQdy4rAiKhSGrLgQR3QhVN66mCroTRcFFjQhawSJW0p277lot'
            'CGKiQc2iGKSomZo/M5mZ9945LualaZvGuuiBu7nn3u9899z7fRe2hAtNV24WTVdwuX5atix6'
            'QwzgnudaDxLCEcQfxtI7AdDoIi7fk2Wnf/2k9sP1e64FzBMTjdlaeefEuyBHtVARtxS3dLBY'
            'I0QjrL/m4J91/lk8tvjl/tbVoHI12L0v/DXplL4OcXkyW19yhEwVERAcDNwMFyGEUl2ypDMv'
            'dJ/95cTY/AaG0GwqHOfAn8sj3ST7TuPq3Vn3ciKqcWbQ7TtZfqBiDENFwQbISSiNxpas/laK'
            'w6Efx0eW4TihMX5Wf/pQbOSBYx+FUv2JbH0pkRBid6iWhYf2RTx+X4HJPRFm8EfLKEQCosGS'
            'ThIN1ceS7sru1nuV043xsyoA+55fuj9oNOvWz3BUQJIMZpo7ObA3utLmXuK89UWbj79ZZ7gs'
            'ZIYjmGghZJbuX5iuzymAYlMaV3BzB8QcChH8vWK881WbxtvLnDnfoxgLLz9TplZVkgxEEDd3'
            'jSsoNgUwKG9+0C1FJL8kGYwX31+h3XMuXTbuqClPHSqiAnEEnV7+TARxS8H84IDcAGDCLQEf'
            'AAqQDRgQBA4/UuD1qR0EhTPf9rjUMuII3AFH3BIQJjYZ3iCCQi+Bu3YFPn1thFpVmTnf483P'
            '2+woCW433jdg6CyKxvlryxMK7Z7z9GMlRivK/O8pr55YRWSQ801puGgMzuImQ5ULotFhd1xy'
            '7WQG1SFh5lyXcz/3We04CESaH3VD+Y6LRqBy4QpDQ09ZsoaoCHnxoNDuOk8+WuSDl4Z55UiZ'
            'zHyrk6iIJWsYegpAGw0PC9P1OU+7J0OxHtws3VBkZjA2rOwaVfaMhWuYgeBmaSjWg6fdkwvT'
            '9blGw8O20tOgcZLC3tsDu29TVjvO7MUUzVuynfRuag79FOknLkFhqCie9/k/zGE7+xI5qlFF'
            'hBQ8xR1c/q993UKD5VZ/Af8CZ7GxMxHH9NkAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAD8klEQVR42r2WTWyUVRSGn3Pv'
            'nW9+2hlL+QlKWNiCO6ONOyMZiEsTlMQuJIowJsYNQXHhhjCpYWMiho2RkFDYuIKEGFYmJrUh'
            'MewIGDagRWJQLC1MO7Sd+XrvPS5mpj84BV3gXd7vnvOe855z3vPBWqeqZnhYLU84w8NqqapZ'
            '67t0t1LLOQkAAx/VN7morxLjS6qLWwFEMr9jzFVv5KeJk8XJR20eD9B+OLB/crtN8p+hcY9x'
            '+X4xFlTbVoLGQPQL9xFzIaQLX0yc3XSzG4h0c76tMlkRlzthXaEY0llQH1TRpdcKIgjirE1K'
            'BD9fV9/4+JfRTaOPgixxVy6POc5JGKzcPexy/aeJvugb0x71KiLWGnHOiLNGnDHiQCzq1Tem'
            'PdEXXa7/9GDl7mHOSSiXx9zqDNqo2yt/7re5jWdCs+bRaBAxIhAiNBeVEMEIJE7IZlr3rYw0'
            'IibabJ8LjXsHbo4+e7bjU6iqYQTdfmDmeaz+DOSIi3ScN1OlWDBs3WhY12toLiq//RW4Mx0p'
            '5lcwrBoxGYAGQV68eeaZW1QRV+ZHM84uj713xCbrCr4x7UWMswZm55V3d+U59FaB59Yvd+J0'
            'PXL6+wW+vjhPLpFW7UWMxtS73PpCSB8cAamUGbMC8MKHsxtiaEwYcb2qHhBxFiZrysmDJd5+'
            'Lcv1256HDWVo0JG4VuTvH5/hhyspxYIQYysNEUdU/9DY3MCNU6UpA6Ax3eGSvmJUH0EEIEbI'
            'Z2HsWpN9X86we6TGG0cfMPLtHKot/l/ZliH1rbp0+jeqjy7pK2pMdwC0qx2GMFZZ0YpRoZAV'
            'Ll5uEiOUeoQQYUPJoIA18Md0xJrl8Wi3sGKsQhgCLrj25RZU/zF02gYxBu7XlYO7Cxx6s4AR'
            'uH7b893lBsV8h55VhoKyZdUcrKklArU5Zd/rOT5/rxdj4OqEZ9/xGRZSbWXwGHvTnoY7iGg3'
            'HfEBSnnh6N5eoDUPH5yYYbIWySdC1K5RKcKdFTWwV4hBkNXS0bE1Bg5+M0s2I9TmlAcPlZ6c'
            'LA/a6qiEGATslSUAMckln9bq7TbVTietRNrcb+nJCoVsq7Cxm3NUjTjj01rd2NwlAFOujrkb'
            'p0pTInLeJCVR1bCSf9WWNFT39nDknR4+2VPoHjmgqsEkJRGR8zdOlabK1TFnxtkZQYWQORbS'
            '+ryYxKAaH6VqrtkibKGpa3mPYhIT0vo8IXMMVMbZGZ8odqpgLbw8kCFxMNdQrt3yq0l8rNit'
            'kOvx8V1+sHL3cCa34XhIZ9G46EXEgsh8U4kKViCflWVSVIOYjLNJicXG1Ke/jm7+quPrPy0c'
            'I2jneYj6rxfO/7wyn8LS52n/tvwNet5EmhUCZdQAAAAASUVORK5CYII='
        ),
        32: (
            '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'
        ),
    },
    'folder': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABcElEQVR42sWTv4oUYRDEfzXz'
            'rTvj7M4dt5yKJ5iIwUXmRvsCZpqaik+hz3CRGJivGPgGimBsIAoiKAdeoCC47h92Zr6vDO5A'
            '74RFUbHT7q6qrqIFYCPuIE7WXSww/7IE8O7Bxc2tqjh7MF3RP2qc6sPOKLyn3Im8mYnLg+NK'
            'Pp2xbjyM2p9cKOefeV70dGXZOukQNA7LLEzn3b3d2we31ip4tTccna7Pv63KYrPpEpJIxkVP'
            'ajt/qKr6vmTZMkACbwyCvs7iy/ras0fan+xubRSj10U/bDddMiCBbBxyqSh/9pZczKYdUd2l'
            'UNc1NCimTimCdESF1LR20xKPSZYMllHKcRm+uykOE9OPwwLCCX5nkqJpnecp+9MY/z9A0CKK'
            'Xi/Z7gDb1trcJduWIEpWiMPU5UtXZd0PZZNAv6Z7tUxhFWMrgC+Pr94cDMJ4vkgJe/1ZUirL'
            'LFvM04t6dW7v7zyTJ9dztj/qdxafAOPx0+4b8pWZNsGXLrAAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAABf0lEQVR42uWUPW5UQRCEv5qZ'
            '9Xp/MPaiFQEyCYKIC5A5JkIERJbgJnaAOAABKRIXQJCQQsIRCMggdAIY29jvvZki2OWB4WHZ'
            'sBIBFXeXqruqGxYMAdjo5Tbxd0Ub22QJ8y8ggHePLq9pEG9WjRNAthUlA6RUmjAav1ifTnd5'
            'uyeujbuVbrzKEjOCg+iH6+e8+WGvENvBTc6wOg683/n4RHfe3D2NwgQQpEuVh40jucHfdxkp'
            'XxqF8yujG5+eXbmHLKxWYQyzvfZ6sdk9rJ5Pb73+nAAmFy7Wa5OV1DuoJXTMHBvGkauD5fC4'
            'U1IxjBJLO/kpcDsB9PvLohRKKWi21mOoa7uuc+52QWXYlCC43o5sn5wISfpW+zMMRVJAPgQI'
            'i4qL51xh0Tn8DwnT/ACNXUDFdOTmZBTb4FnI09yixDCFpbqEFM7Gl01Ig4iPqn5LWMyDer+Z'
            '5Mb9Cks+ncrZS7PjEQVx/9cs+czjdvd46+/NsbdC+w9/SLv+8Km2t/sVXDKR9g9uFysAAAAA'
            'SUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAABvUlEQVR42u2Vv2tTURTHP9/7'
            '7kvapEkraYtFB3F1cnIqROnoIii4+we4CYIQs/kv+BcoOIl2VxycHAu6OrSIP6oY27y8d+9x'
            'yFOqIQmUBBQ9d7qXw/2eL+f7PQf+9hCAgZ51SKYlt+8SJOzPYmCgV/c3FpuucruS6HRWRJMN'
            'mQGYsDRxQvHjIF+4t7e78bndBt6vj2ey88jUJQJ4gb1ReuNUy9359DXQSEfzQ4y0Go63777F'
            'i93nt+hOr9w6OHWJfngLrSxPi9zSogj4EZpS6A1IavWF8/uPNy+JmBgu/J7nE9nSYqIP+/1d'
            'XX352kAeoF5fKU6srfr0wIBRAMAbsOS0VUm1xTg9mBGj0WxW8i9PN6/o8ottD9BcXhWJJ8YM'
            'SWNp54VZXphN1KSRN1cq1cN+cR3YLquNQ7FOU4QQTKgAMCwhmAllAG5O7pJKj7l5++A/wD8D'
            'YOWZVRhmpbF8aaAULwHBwGF2XP0DBBJ5w6o/ZowOnHuS9fKbjZpfDtEmjovJlRuSqoN+yOXc'
            'w+E+GP5new8unDm5XjvbO8ysCMmxEI5O07Vymv4EnnVzrTPsr355OHdtNkBHNtrc4zulNq0p'
            'N0sICQAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACIUlEQVR42u1Xv2tTURT+vvNu'
            'XopJ+tpGqThEOmUoTgVBdHUVFBJwcvR/cIkOIk7OdRDBLR0c9E+wIOLiFgSDtgWRDm0t5ue7'
            '5zi8pESwbV61zZJve+9y7/nOPb++C0wxYXD0o15HUBl3ZwVKwibK3uxPB04CZwCJxJMvL5eu'
            'htBcpwt42l8PD4SWz8K29+0TubEzuv9EIbAa5CGAu5dKL+Zycq8bD9zioV4jExDtnn5tq95c'
            '3tpqYhlEBTq20ZHQEQAaz0tLWcdmLzYzMz3c/JCExYvzLtze9Q/K9zefpA5dvRKwuuYBwCV/'
            'mO32vFGEQRDIGASk70WdY7T79sa8CJwq4uMMRxGw+T3usLrWNgNJJHH+8KxYXixeaETRAgDa'
            'cQQG1wiAbYKdMevNhLAwlFarEz+eu7W+alYTAkDz1ZXy+Wi2IYGDqtrw+KNq1wCIAMJUVYPQ'
            'EWpAp+XL0Z13nx0AFAsFkALTYR4dndTDVa8wnzL/49j7/LlMYIFdBpAQ+IcuxrSdwEAxgKbo'
            'A4BMrP0O+oxgwpgSmBKYEpgSSAhkxMzOTt9ZIgHsQA+wDycO9GpKEnaaVMyUACnIJJrQwJ+v'
            'uz/MZvZnc67wq6OpRmxKEYvQORd7Az2/JSPBakI+0p0312/nZ9zTbk8X1IPjiJKUE+hwQTKU'
            'Rx9XVzIr1y7m9zb2TuUGhpKsVH1/IMlGHiWV4MyScMQW//dDI60sn+I3Vyzo024cfJ0AAAAA'
            'SUVORK5CYII='
        ),
    },
    'pyfile': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACDElEQVR42q2TzUuUURTGf/fj'
            'nXc+HGciyyIKEonAlUQFgZSgtGmbi8BFmzb9B7UYhiBpLxXRxkUbIxKygoKGwmiVEJotIkO0'
            'EDWj1Pl633tPi0pR0wh6VpcD93ee8xwO/IMKBdEbaxbg7OCgudvT4/oHHvdmGht7y8vfnYAB'
            'UEp5G4QsLHztu3xRPS+USrbY2RmvJ5dKFuDaraGrU3MVqdS9lGteqpHIStXJ8IsxufPgVbnv'
            'xv1TG52ss+RiqRhilwxULZVQLrS4dKjdytJSfPLo4dSBfc3DfdeHuopFpFAo6NUR1iTaezGA'
            '1GNnFAqlYNfORkZeT7hsNpNpyCZvgmotFgFQdqvAEtasvjuPt+FBee9l4N6X6He3TQDvf358'
            'NDrFyPg0gTXs3ZHmfFcbYWBBayWI2rSF1UAs1J3j9pMxRt/Pkk4GxF5x+kgrB3dbvBf+uMaN'
            'LjLJgKZcisAGZIMKxn8Db0Altwd4D9YoEMfkXMyljrdcaH+Dnn5I/XOMbr2CNpltHHgwWlE8'
            'd4IzxxbpSH2kwS9T8wqpLSLVT6CatgZoDfXI0bInT0tzHjeZpjxTxoQpxMeI/DUD5a3RDnCA'
            'Mrl2UivjYNIYvd+TOyRKZt2WAGNVKsaaaoQRBJ3vhlw3IkKklEFDFH3IbwJMzM8LQCYM3z17'
            'Ofp07ZiEXzeFiJdEIqFqUTzD/9QPy4fcvhL0O+8AAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACxUlEQVR42rWUTWgcZRjHf887'
            '7+wkm6bbRGLcQ00LxhQiLXrw5KEX0YvVQ9mLiCBq8Cx48bDOVdrSgwgVQcSPQ05SL34giCIe'
            'qhQqthhp/ChtaGmSTcNudnbmfR4Pu0lT3d2K4H8Y3sP7zH/e5zf/eeA/qF43N2jP3y6quzRN'
            '9e2PvziGxEcajXXFZOdBw6xSqUhEvvzKs/LR4uJiVKvVwkBDOOog1U6WP3fk8NzxEa8gDgEM'
            'EOBmY5Nr19c5/d6n99VqT518+cyZ+J2FhXyAYVdbWb5RnRwt5g5MFX/fP/fTZVtdNdlXrZ54'
            '892z9tqLx05td7Zd8w8WAlFeBA/4IqhXs511s9mOpyb2RI898kBxz8TEybfe/+zV+fl52c20'
            'L1wR6Zl3LyeCiLC/OsnylRvy+bfnXZ61zZfiExvtvQfTVLRer7u+Le9WFMkdL5idqXLvZIW8'
            'CBKCytmvzunGVscPZbhbm60O1v3CjJY8JR9RGS8DEIIiIi4EtaGGeQiUk5gvL1zhjQ+/Y2wk'
            'JqiRxBGnXzrKbHUfJkJehL6H6MvQO+H7SyusrDdpNDOa7Yxfr65y8c+biBho2MEwJIe3ZUA5'
            '8YzEnpJ3tPKIAnC+3D2DAwj/3lAEtjoFrSyDKOHJg5c5/uDPzOgPZBeFaPwQTD/fi/vdDEXI'
            'C+WJh2f4cekq6kZ54fASD03/Qad1jdDIkVvnscrj4EpAZ7hh7BytrODR2Wk+ef1pDKHzyzc0'
            '137DxWOIBHADZ8OgYHdXNUNEEG0TSUBQsADaBtO+Lfc1NOtGS1VRNSjPoSaogWqOJfuxeAIs'
            'vztDgxD7qAAK72MASgcWKN3/TK8gQDRlEAuaE8LY8GCPJnFlZW3Lr9/63W+PLwSQpMcjAr1B'
            'CDlJeS9j5bVBv97XClBK4g8uLS1fuHPAau/eTcqxZ3wE5+PrAGmaGv+H/gIylyUyovyT6QAA'
            'AABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADQElEQVR42r2VT2hcVRSHv3Pv'
            'e3mTZJqSGhtNzUKLFq1FXbTQLiTduHDhouBWuhAKLqSkq67GWQpCROxOpEJX6doSN7YgCiJG'
            'ocRJFxaiTUMT2iQT5997953jYqYmaSdJR8EDd/Eul/O73/mddy78hzAz2etM1G3z0pcz40mx'
            'OKB5w0II25JEUWQAIQQRkVtmJiIAYt1yua0fpZI5AIvlK5N8vtZoVdLc5tNcO8vm6630VqOV'
            'VeKkf/7SlW+mRMRKpRseutN0JWilmb10eJxXXjiGmuLaV8TMEBFWHlTddz9VdKA4dP6zy9f0'
            'w7OnL5RK16PyR5Yj20m6CoQQKPYX7NDosAKP3cw5EScibxwZC3O/R5OfXr7G+bOnL1A26Zy3'
            'XQXEObRtoOSq8ihBluW0siBHnh+LigNJ+P7XfPLzKzMc7Lt6cW7OQrm8SeH26gIR2bYQob+Q'
            '0F9I+OLqt9z48beoWl0Ng4NDk0uN4slyWXR6etrvSrA1VG2bfWbK0wf2ceatEyzfX8c7R6PV'
            'crOVO2ru8Xx7CkT+Uci22ujIfkZH9gNQqzeZrdxxzsx6FvihcpeVaoPIO1SNJPa8efQQSexR'
            'NcQJrTTr7UcLuTJYiJm9vcJ7UzPEUZvCiVCtp1x89wQfvP0ahuEfetOLgGFETlhcbxB5YWRf'
            'P0GV2IMXY3ltAywH69rFT1Yie1h/g6CKqrERYpbrkDIE4iHyW073KACQ54qIEHuhlnuOP3OX'
            'Y0cXePmpPwiLN9E8g4MT4MZ2FNlRQM0YGuij3sq4ty4kPlA+eZ1nD6xhTWgu5JDX0NrP8Nwn'
            'vRHE3lNrZpx6fZyp9ydYWmsw1NdkMPmaeq0AEuFiwVwB0xQ03dGLnT3oEJ859WJnJyX9JUJT'
            'BbRdEcs7w0D+nQcAWchxzmGhiWneNlc65ooHC7uavOcsciI4MZxPMF9EW/fRbA3N1tH0AUTD'
            'mPT1ZrKp4tpz3bx31r5sQuHVj2HjJrhos0TDx0ka3rDuCl0Foijir0ZTFu+tOrXNcY0UwU1A'
            'bv90vyw3qVaXHOKe/EVL+mJZWFxhbv424twmvlmXUrTzDgwWu4/7Xh/9HYgteCd+tfbnuXPv'
            '1Pk/429WuYIGMMMwUQAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAD60lEQVR42s2XTWwbVRDH/zP7'
            '3trr2HFNElCDQNCiwIFSqVQCVUJYijhVRHBojtwIxwqJHjg5e6hAVL1wqJRrEQciThU5wCWF'
            'A0UgAQcKNKBGiKZRU/JhJ/H6Y3eGw9puCXZsEyMY6WllvX1+v5n5z755hH2ssLhoxpeWCH3Y'
            'zMxMSESK/9JUtWdo024xEenF+XnPBumz1rVJEQF3+aNIVR3HUnln/X0i2igUlH2fpG+Apg1j'
            '2KsyvZNKZVAOKiDa36mkw/A8D1DJX7hw+fS5c7RbKBTY9/19IahTBC59+EmuFtKNQ5lM7rnj'
            'R7Tdu/GCeObb68tY+6MomWzWDavVq6vb5dP+G1PlbhAdI5DNZrF2t2SSCWueOvJwZ4CGLS2v'
            'Yt3ZQYI1jIzNH86kFgpzVxoQndPBPQgKkQhEte1ozYlCVPDy5LNmfGQoVDb5w5nUwtzclZTv'
            'k3QSJveiVIcZTLTvUMQQkQgmTx0zubQNjZvIR+nkwqXLnz44OztL7SDMoEov4VqIKj5a+BLM'
            'DAAmqFRro2MP5Ysb6+d9338dyBsA4UABmtXx0qljCMMIm6VdOMyAAsmE5Vq1ImDYvkXYzkQ1'
            'Vv1eCCZYazA1ebKlGyLCyp0NLHzxAxOxHhhAATBRl1ro33oGIAA//b6B7aAGZmp4CjhMOP74'
            'GBwmqAJEAwYQiaP3weKPOD//NRLWgaq28h/UQrzy/FG8+9oLAAHUZ4hMT64D+Pz6LThMGPIs'
            'JGoCANYwvrqxip1KHcMpF6r/UgoS1rQiIo1d4o+IwHOdhkqaA+hVLL2LcI9rBEAABKFBUHcA'
            'TqAVlpZsBylC+uvmdWEkTYQnc5vIpJKgYBkKCxUBuQ8AJt0TRM8AYaRwmGGYUFdCNlHHxRc/'
            'wzNja6hFDviXj1EFASpQk4H39HsAj6GbKHo4jOLn6LCH9e0ApXIFt7ciPJq6jRPjK/HmrQ5M'
            'ADbQ4DegeA3EyUaiDhABbsT+zakTyA0lsFupoS4WTwwxwho3ErJHeOQ2fBtACpq5Hx328Nar'
            'J+9NVIcQfBeBudN3E4OuguZZIAAxtFLrUmg0+CpwiAAlgAjS7MXI2XsyxUOjwQL8fWUakBqg'
            'xT0ADjTcAUxmcACRyH1dMQEigHcUzmNnEW1eA9i9151KHU7yEcihScjdnUaEwoOIkOIGo40y'
            'efwM7PiZjmtdW//nESgWiyCmsFKthz/fXGnfFau0F5sKwA62SrshEUGBqG8Aaw2J0Bg5Lq5+'
            '82vXi0n7yhEzMjKKO6u3sn0DlFAKrKTfLpe3e7qadUigbJe2WEHfx7/zgv+b0aCv5/fbxMSE'
            'Li1lKJe7KdPT02118CcHbbNiC3m09QAAAABJRU5ErkJggg=='
        ),
    },
    'pyfile@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACJUlEQVR42q2QO2sVURRG1z5n'
            'MveVYBKJgagEE5+JjRZio6goAfuUNjb+AtFCGYYUFoKVhSDiD0hrIxZGUANqsFATNSAWMTcP'
            'FJOb+5o5c7aNSry5FoJfudl7sb8F/5AoikzrTADGx8ft5ORkdnXi9oVSsXShXt/IRMX+3PG5'
            'XA5VfyO6culJFD0O4vi0+wUIAEZGRgSgq1Q4ND///tzsm9fk80VUPSLCseMnEGNOTty8e/76'
            '5dNTURSZOI49wB8viQnq376uZuXFL83l8pdsaXEhW1kuZ9Xqhnv9arqwXqk8mLh172wcx/qr'
            'TksnNdZaG+ZC25HL2TBfsGKMXV/7Huw7MJqlSVKq12p3AI3jWAEJ2snySQNvQAFUmXnxDGut'
            'FEudeurMWGqMwXvfDmDAZ4SDR8kP7Ee9g0aF9PNLXNJEVUVFZPNFC8CDCQiHjhD2D+JdE+cN'
            'bvEDrraEGNnybdsK6hJ8s4pzju5cQqETaomQui3S2gBUsQZqpoeLo0+5eHiG2pgQmF6u3bdU'
            '6ooR8O0BBjSj+fYhSedHhobLbCulGO2ga5thsN/wKYXNFrY6sAF+rUy6ugJJD+SLhA0PgdDi'
            'rx1AfOZclqpmGnTI9Lsmo8PQqINZ8P7tJ6vdeyRT/QtAvSv0bu+zfTsGbL5QYGpOeT4PIkKa'
            'OlsodrE7L92+FTA7O6sAlWp9bnjvwUcDO3dlomJF4PeyqIZhKEnSXPDe89/yA9Jp896PAK4w'
            'AAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACzElEQVR42rWUS2hdVRSGv7Uf'
            '955zm9zepsFWSdCA0jbiC4wPrCNx4sCRXJ04jcMOBHFQSI8QEGmdWAdmJuokM8VRcSAVB+JA'
            'KxKhoA31lbSSpmly7uPsvZeDtHrV3LQK/rBZG/bm5///tfeC/4C5uTkz7EwGLxVFkV597a1n'
            'W62xB5KGRMRggAQqqiJWNtbXfnj9xLEPFhcXbbvdjn8ndAN7A6Sa9y+W5eZzP128gPM1UAUR'
            'UgzsGxtn/LYDHJ8/fbDdbp+anX3HLyy8VA0jBCDLsqvnvvoyfHb2k9DI9jjViIil2y15+NEn'
            'NIQgeZ6fLN5Y0LlXZt+84WxQ1V+gmqz3NZdnucvy3GV5Y7tmuRsZafora5ft2U/PBGPdqePz'
            'p19eWrpXBjPdMVxV/ccy1rC6+gsTE3fJzCNHTbl5Ta31J6cfujRVFEW6QeqG91JAE2hCNeGc'
            '48eLy6xfWcMYI955efzJp1Kj2XC7ZvgHUkB89qfqWGFin42Nq6QQyPIGoMZaq7sTGoPGPm7i'
            'PhoPPkMKPRADMdD9+iPk2irJ13BuZy1mZ6uK3X8nkjcRn2N9Ddccx7UOIClgzHbOO2G45diH'
            'WCEaKCsPydDrJKquEo2yr8m/JLQe42ps9pSnp77n+cPf0ZlZp677+fZC5O0Pb1VhUhBD/PU8'
            '6eAUsaO8cM85ZiZ/Rm9vIK7GY9OJj7/o06uUO+o3VZgQ6wmXzlN+vkKnk9g6OkqcHGGrTDir'
            'hKBDje1qGdmeHXldsEaxBqwBX9+uemtdBhFBAGMMimFpOaIIIDhnWF5RLq+Dt9Dv3UShiIlV'
            '1Q+dbicIBkmR+XdL3j9jkQTGwcpvQTshEysQnd/9YXe73b2Hpu93e0ZGnfM1QEGhV+n1fw6T'
            'R6Bec4zubdHbKId+vQTQr6r3Wq2xb+4+dGR7wF4PxpiBoZkgpES33CIYXQUoikL5P/A7+JY2'
            'rtViLGsAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADRklEQVR42r2VTWhdRRTHf2dm'
            '7r3vI68pSTQEI3aj0IVgiMYI1oUrRRA3xqXgQtCVpKs20selLYIL3VRdu607l0Vo8QMCglJd'
            'JNlUS4IhhjagvI/73swcFy/m+5G8CA7M4l6G8zvn/M8H/KejctwLd9TPhaufPS6pVHyzqSHY'
            'fUasdQrgrJVrV2RFVUVEAPQoW2bvR71eN72X8cuSKy2npaGlylB5ee/NyulKUnJLrpQsL1y9'
            '8amIaL1et4CcOIIsK+n6+ho//7hImmWo9pwTEbzvMjr2qHl66rk4dObMBx9e/zzmC+9frNfr'
            'Ls/zcDCSIwFihGajoWtrv8dSqSJ7Ad1OB0DUB1n84Y5/dubF+SsffUF+6b2L21HIXojrJ44x'
            'RtI0kzRN9wEESJKUJEtl9f5vrt1q+pdefnX+8rUbJN3NS4DP81yP1OBQjageuojQajYp2m1e'
            'e2OOZ6ZnXVG0fKVane+YkRfyPI9v3rxpj41gN1+yo58CLknY2nrAd7dvcXZkFO89WZaZqenZ'
            'CNadSOR9UXQLNIYeSHuVb13G5uYGGxt/4L1n+OwIU9OzxpiogwFUceNPQloFDSAGgsdv3sMB'
            'kqRY2yVN08EaDQQNXezYOcozb6Eh/EtEXEaxfJti5Q4mLe9qMxBADGhEshqoop0GiMXgMSbi'
            'KkN4C9ZC9KcYFbspCjtAEaHZzehQxTcMrb8iJlGcUWpyWoAYUEU0UgTLzMQ6z0/epXjiT/z5'
            'GjZNubWorG5tF9tAABHothGXEHSImg1cv/At48MPQEtgzkBZuHAe3vmkvzXXLzViU/zmPdp3'
            'v8bbGpVKBxM7tNtD+AAaI+VCyFJIE+in8zF9oHTv/0SnEylqhhgewRlBI6gFZyHG/sZP1GiS'
            'lBEUmwnWQggQYq+rQ+hB5LQi94Zbr1IaLeXvJoxNWLJi2+Wy4eESFN1tiB8AEGPUTqdQY6wK'
            'SrOlvPvxQ6aecgTfG0/GCN//0iL4Ye230Y4EaFQq1apMTp4zaZaJqiICjQ5886vu7C5BSLPA'
            'Y+M1ozrARiuKtkxMTDL6yuv78isC5kDCo0IIsc/CPADI8zz2PDNvt3274tuHl/5Rx1qnalWc'
            'z1YBvpqbC/xf5x+p13C0Hg8wcQAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAD7UlEQVR42s2Xz2tcVRTHP+e+'
            '+2Ymk0zixLQ1iVapxWBpxbpzZWzpxqor8T+oLsWFUBcynUVRhKB2IRSX7gy4ELoQKthKlVIX'
            'geqipRRdtCmV2GYymR/33XePi0nSJpnJTMwUPfB4M+/Ne/O553y/594rbBGlUsnOz08I24iz'
            'Z9/xIqL8t6E9Q9tNj6qKiOj7MzMD+Vr8njFxzvkGBrPliySKNIoiqTZqZz4ry9+lUsmUy+XQ'
            'DUA6AZRmvhr19ebCUGEEEUGk86BEwDmHtTHVauVCfWH5+MzMB8u9QHQEOHny42I8PHKtXq8X'
            'r85d0U4EghDSlKkDhxgpjoaBgXymXlv+MXL2eLn8bq0bhN2STsT6xNmbN65pa5xtf0OSJDy9'
            'bz+PAXdu3/KTT+2dri5VzpVKZ7tC2K41EiGTzbZL1tp9MQZjDCLC5V8u2IPVw37qwAvTS5X7'
            'axCrmd34vOlJ06pdD2AN4srlS/aPmzd8fnBoOomTc6XSl7tPnTol6GZ32H6YToAkcSDCkWPH'
            'CWmKGGNrtZorFEamq5XF06c/Kp8ogS2D7yuAqhJZy6+XfyaKLIXCMCEEFDCNhsnlskGF+F+J'
            'sK3f2lOQJI5LF394IEzn2DMxyWtvvGV0tUY7BvCOdu8SGyPGgG6/A/cOEAKmOInY7IY/UtL7'
            '8xA8SARonwHEoN6RefZlss8fhdSvdHoBVSSKSW7/TnPuu05O3WkGFMQQ7doHGlDv1mlBQ0o0'
            'uhfJ5lFXBzGPqgT+gRBXAKSVIELiMbIyBwrbyoTdntvXfwuA8zGaJtQdqFMUJRMLRvoOsKHx'
            'BEM2SnmmuEBwTRpPCuosxhoWFpX5vxSRfgKIAQ1AIA2GobjJF0fOc2jsLi6NMG/mUM1hDNxb'
            'hhOfeO7W6AphehqvBrS5jGQGieIcDTPMwT0VDo/fwqUR0cocYwS8hycmDEdfiqk77VoK20Ov'
            'RYzFXb+IJnWiOCZpGBK7iKaZVZ+sPyfgA/0qgYIxaLNK87fvMZHQWA44ySHRKCTatmNL310g'
            'EZLJIwYko0hku2H32wXaasHaKosxiiqkYb1DQ2hdi8wjtKERWKopEkNho8oCMCgs1bR/AK31'
            'qKxqksEB4erNwKdfN3jlxRiXtDyvCtYKf95J+PanhOGiaWVoJwCqims2HwCsfFLg828anJnd'
            'rPY0CLE4BofdzjKgqt7GGb9v/9SmZbkAnZYARoQk8RRGij6EgAjptgGyu8bE15u7Hh/bzavH'
            'Xu+4MZEODhAB773NZHPUqksj2waoUKnnNf6wVq32tDXrNIfmh4aMqM49JNH/V0i/t+cPx/j4'
            'czo/cV3unS+G2dm32+rgH8jJ3M5ZfDuwAAAAAElFTkSuQmCC'
        ),
    },
    'file': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAB6ElEQVR42q2TP2tTURjGn/c9'
            '59ybmzSxiiKSIkIcokK3guigEb+C3foJ/AgOl7sY3EXFrYNLRSxYcCg0qIiLuFha6KCooaKJ'
            'CtYmTXPP+zo0piYhiuCznTP83t9z/gD/kDhWHt6zAHBlYcHcn531N+cfz+UKhbnWj+9eAQMA'
            'RCTWhWg2v1WvXaUnca1mk0olHSTXahYAbtxdvP7uc1vbu6KtjuhOV3V7x+vS09d679GLVvX2'
            'w4vDJgNKPtW2QeozjjpRQD608NmQ/fbWVnphphwdLx5dqt5avJwk0DiOuV9hP8oiagBo6sUw'
            'EUDAkUMFPHu55vP5XG4in7kD0MkkAQCQHXdg1uzLVc6eAQBKRXT+wZfur2kjgFQEzlmsbrzH'
            '6sYHRGEAUYWIIBtlcOncNBERjdxCf8GMNPUol6YwdewwLDO0N4yZYS1DVDAWICIwhrH56Sve'
            '1hsIAwtVhaoicA7Tp06AiccDwAxVRZQJcPBAFs7uAaCAcwZD9qMABnqAEJOFCTjTq6AKYwyI'
            '8PcKzIz6xybW32wiChwEChVFJnQ4P3P6zxWYjYgXXy4VfblUHPaVPUH1YwHGUuTJmvauGlEF'
            'D3Y2ZAhedHIEsNZoKADkwnB95fmr5d8/U/+NKmkQBNTpduv4n/kJ+HrVeMh5xYIAAAAASUVO'
            'RK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACeUlEQVR42rVUS2hTQRQ99755'
            '+dmYJrG2sRQ/VFopWBG6U3EhuLIoSDZFV2LRreA2vK204kKEiiAiusjSgqggiBuFLoq6qBRb'
            'VFCp2k9aa957M2/GRZNnP0laBM9mGO7cM/ecuXeAf0ChYLheTPw9VGDHcfSth8/6QXbvwsK8'
            'hqEw0cCYVCpFFuT0pQF6UCwWrXw+H9QlBI4z4Gjfk+d6D3adjQkNEIMAGAAE4OfCEr7OzOPG'
            '3dG2fP7U8MWREfv24KCsQ7iCsidLuUxcde1pUevjY++mzOysoeZcbujanUfm6oX+61Vl1TMb'
            'vCDAkioQAIQKtNDGhOvSsmu3pJusI4c7VTadHr5578mVnp4eWu1pTXOJqEoOAsBEIAAdbRlM'
            'ff5OT1+Os/RcIyL2UMndvtdxSBcKBa4peTUsiysXrOz378mhvTUDz1fkSUWjz8d0qeyLhh6u'
            'rvDH3CIsXiuCmZCIR5FKJkBEHATaNCQMtIYQFuZKv1B8/ArRiA1jVnKYCMuuj0Pdu3G0rxva'
            'GDRom4pMZkipkEllcXngZCh3PTxfgWsENxBqAMwMXypMfPgCIRjVQogApTR2ZJJozTbDNJqU'
            'cCK0BjOh7Pp48/4TIraAqaQyCK4vcaCzHbt2pkMrtiQ5lUzg/JljdTvA9eQWJVce5bfr4/X4'
            'JGxbhJUQEaRU6Mhlsa+jdWsVVudFa43F5TIiYq1kTyq4ngxba1NCZoZSCk2JGE6f6KsruezW'
            'Jt34KEBgC0sBUA2GyMRjNgEGmzZ2PGqnvs2VxfziR1H9vmoh0AbReBLbErLe6L3QABCJ2vcn'
            'Jqffrv9ga6EpGQMLewYAHMcx+B/4A9M8BoX+Di6NAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACt0lEQVR42r2Vz0tUURTHv+e+'
            'O86v548sTS0DSxKKCIWEVuGigoio/gJ37kJ01Wqav6CI3EUYuBr3Zi3KqIgKpBbjjIuCSIvU'
            'HJ1xZt6bue+eFg44M75xfgRdeIt33+F87+d7zjsX+IfFzFQtRrptTj2Z7/WaZkA7WVZKlSSR'
            'UjIAKKWIiJaZmYgAgNgtlyh+CYVYAAB76CmTE09n7VjO4XjO0YWH4xk7t5y18zGP1x+fmnl+'
            'n4g4FFowAHcaVwI7l+fTp3px5uQ5aNYQu0cEM4OIsL6ZFG8+xXTAbBl/OD2n74yOTIZCr2T4'
            'HjugUhJXAaUUTL+Pjx09pAHsO5kQRIKIBgd6VPSrnHgwPYfx0ZFJhJkK8XygAAkBvVtAcrSm'
            'coJ83oGdVzTQ1yPNgFe9++xMPJqZR2fT7N1olFU4vEchqnUBEZU8IILf54Xf58Xj2ZdY+LAk'
            'k8mECgZbJn5lzYvhMOlIJGIcSFDWitDFG5rR0d6Mm5cvYG1jC1JKWLYtFmMrmsX+fFUFDFEG'
            'WahId0cbujvaAADpjIXF2IoQzFyTQHHU649L2MlYMIQBLvpCDFi5PIbP98MMeuGSuzaCVNrC'
            'dioNaRgoziEIyNp5KMfZT1lNoLgvr48MVR0Zm1spFH7n+gl+riWglAMSVOIdEaAcjc7DrTCM'
            'OgmK3Xzx9gs2Eil4pCzxWRAhY+Vw++owjne111eDYthbV4bBml0t0FrDDPqRzliNW9RqBmoZ'
            '241bFHn2HontnYoWXbs0iM4jrY23af+JLmQtG0IYJdIEQk4ptJh+aK0bb9Ohs31VLfpTb5uy'
            '1hC7c53LHHNdviZPxThXASkldrIWrf5OCM1749qtuESEZCoj3O6NigLeJg99X11HNP4NJMQB'
            'EIW7hRmBYDOq2V3TpV+BmJUhyEikf4yN3cjgf66/xX5DXABQfSkAAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADDklEQVR42s2XTWgUZxjH/88z'
            '7zu7s+5muyYqiVDQQ+Il9OBB0R6WSkHw46IEpGfToycPnjZzKD1ILz0IuQql6FHcg14SSvFS'
            'KG2x0C5FwQ+CH0ndjdkv33keD8kGwd2d2TIhfWAOw/vMzG/+z3/+M0MYUpWlJTNVqxFGqPn5'
            'eUdEit0sVU0MbfodTET63e3bgW3lr1jfZkUEHHOiSFU9z1Lz7er3RLRWqSiHIcnIAL0aw1jQ'
            'Yfo2lyug2WqDaPhNZT1GEASASvn69Ztnrl6ljUqlwmEYDoWgQQrc+OFuqevo708KhdKxzw5r'
            'v97NAzZXfv3zMV6+rkuhWPRdp7O8st48E359vhkHMVCBYrGIl68aJpux5sjhg4MBtqr2eAWr'
            '3ltkWF1kbHmykKtWFu9sQQweBycwFCIRiGrfbXtNFKKCc6eOmqnxPU7ZlCcLueri4p1cGJIM'
            'MiYncarHDCYauik2ISIRnDoxa0p564yfKUf5bPXGzXv7FxYWqB+ESevRy/gWoopb1QdgZgAw'
            'rXanO7HvQLm+tvpNGIaXgbIB4FIF6D0dX56YhXMR/m1swGMGFMhmLHc7bQHDjmzCfiUyOOCs'
            'NTj7xdGeccDMeP5iDdWfHjIRayoAzMOzgHtZQcnTOzFAu/MOD2tPY+YBiAiCjI/ZmU/TAdAt'
            '8ZqtNu7//HusH7rOYf/eYnoAPTXzewJcOH0srhsqAt836Y/AtwYzh6ZSf3MmBlBVdLouSScA'
            'QjZj0/VAY72JH6sPYj3gnMPeYgGXzp1MVwFiQj6XjfWAixyCwE9vBD0TjuVz+Or854kGsC1b'
            'mgp8GLuxHxg7F0RPYuXa4SD6Y3eD6OLp4/EvLBX4doeCaPrQ5O4EUSQCAkETultVwR4n6jdJ'
            'nO8xD/qIHq6ab/87QL1eBzG5dued++vRcx3p6lvdbxobjoigQDQygLWGRGgfeT6Wf/knUQZ8'
            'PAox4+MTeLHyrDgyQAONlpX8tWZzPdGv2YABynrjDSvot839suD/VpT27/mHNT09rbVagUql'
            'RzI3N9fXB+8BR8lcSKmNi+oAAAAASUVORK5CYII='
        ),
    },
    'file@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACEUlEQVR42q2TO2tUYRCG35nv'
            '7N14iQaNiYQYI+umsBMbhYUIYr9lan+BaCOHwxYWgpWFIP6Cbe0svBQKIgaJWVfXcpPsGhTd'
            'S86ey3xjsRtJsmoQnPJjvof3GWaAfyjXdXnvGwFAqVQylUpFbpXvL+WyuSXf7wopmWGPTaVS'
            'ULV33JvXn7vuU8fzivE2wAGAQqFAADCWy5yr12tXqivLSKezULUgIly4eAnEfLl89+G12zeK'
            'z1zXZc/zLADsikTs+N++bkpzfS1oNdekud6QL60N6fW68fKbV5l2p/O4fO/Roud5uq2zx0nZ'
            'GGMSyYRJJJImmU4bIjLt9nfnbH5BojDM+VtbDwCo53kKgJzfDUtEEEUhAIUq8PrlCzAzjR08'
            'pMXFqxEzw1o7CmBmxFGEwsJ5zM3nEYYBAAIzw/d7qK2ukFilnX92Aay1MI6D+scqNjdbsNaC'
            'fqWK4TgJMO+2HklgrcXE8UlMT88gikMQCESEMAiwsd6AWsVfExARgn4f3c4PxBIDQ0AUBlDV'
            'kbGPDJGI0O9vodNpQ0RANNi3OIqgqiDQPgoiODE5hdnT8wjDEEQAESPo+/hcr+2noBbM8v7d'
            'W/lUWyXooFkBqIg9cnRCmUn+CFAbZ8bHj5lTM7MmnckOnIcHIyImlzsAAh0eAVSrVQWATs//'
            'MHcm/+Tk1PTOYxrAVdVJJSiOwoa1Fv+tfgI0T/55/a6Y4QAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACn0lEQVR42rVUT0hUQRz+5s3M'
            '7nu7uj63pToUFEmagRIYEtWhoEuHTrG3rnbsEEQHYXuBEKFd8pJX8ZARHYMQCjt6qDxIlGiE'
            'qOvqrmv23N03b34dnqu77R8l6HeZGWZ+H/P9mQH+oVKplNFoj1UechxHP3z8/JZtx3s1KQ0f'
            'BgwAGiBGxBhnW5vZhSeP7k1MTk7yZDLp/w0oKuYGAB2S8o7rbt9e+rkIIUMAEcAYtK/QHk8g'
            'cfQYBodGjyeTyZGBgRdybOyu1wgQAGCaZv7Lpxn1cXpKRcyoIPLBGEeh4KKv/zIppZhlWcPO'
            '0zFKPRh4VmZWeauqItJcypCwTEuYliVMKxKMpiVaWmIyl83w6Q/vlMHFyODQ6P25ufOsUtO6'
            '4hIRiKhqbXCOtfQKTpw8xS72XzXc7V/EuRzuvrB22nEcXQYVjdwiIijPAyFgwxiwuPAd65k0'
            'uBAsHDbZpSvXdSQWEU01LINJKRE/koDWOsgCBZnQWmPHdbHjugDI4JxTU0BmGFC+gt2ewLUb'
            'N+GVSmAsSBeBEA6bmP/2FbOfZ2AwhmaxCZq0hhQS65lVvHk1ASJd06S1hmVFoIkOBqxsONPR'
            'Bd9XgYCBFuBcIJfbQH4zC1anty5lTRqmFUXH2S6UPK8SD6FQCD8W5pHdyOxJcUjKK3j9chwE'
            'qjFMcAG7PX44ymVT2uw4enr7oJS3bwoRhJBIp5exurx0uBvu2gluCESiUSil9rQiAFJKhHNm'
            'VfAPpCyEQD6/gfdTbwHaJ812o8OYgdbWWF3QWsrM8D2vpIrFoopEZPUT3B2V79GO6zLSBCFk'
            '82AXCoW2zu4eEW1pFXvfV40iQXxito3iltvw6WkAKHneuG3HZzs6z+1/sA2yWnB/QxmUBgDH'
            'cQj/o/4AQcY7Ptm5/DoAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAC5ElEQVR42r2Vz2sUSRTHv6+q'
            'uqqnO0adzC6IUfwHBEOiRgweRNhdFPFirp71JPGkkTSNEY9edPfs1f0DFhWJkV0J7GF3YdV4'
            'EH+NRAwRjclkprurnocJYX704GQEH9Shm+J93vf9KuCbjOlrN1Tez8krN3eRpiCrVNha2eRE'
            'SsUAoKSk6Sl6xsxERADAeb5E40cURaJ+093ylT+v/b6nQV9hvvGYgn7m+eqp8r35ySs3rhMR'
            'R1EkAVDXCozxeWGhjH/+noM2Bsz14IgIWZZioPSj2Du03/X195+/fPVXF0+euxBFkYrj2LYq'
            'yQWQIFRWV7lcful8P6BGQJokAECcWZr760E2cmBsYurab4gvnr2wroIaIapTcYQQpLUhrXUT'
            'gAB4noZnNL159UJV1yrZkaO/TFyavgEvXbwIIIvjmHNr0NYjzG0HRFirVFCrVnH81Dj2DY+q'
            'Wm0tC8JwIhHFQ3Ecu9O3b8uvKthIFzXXzvM8fPz4AX/O3sP2YglpkkAbI4aGRx0gVVdFbrSk'
            'VoN1rrlFCCi/folXL56DSKBYKmFoeFQI4XjTgJGDh1EIAljrQC0U7Wk8efwvKqurbUq7BgRB'
            'iLBvC6y1TU6YGVobSKngnAN6Bczc/6PuPG+OCJBColj6Aexcb4CdO3dDKgVm1zKsDCEklpYW'
            '4aztXcH+0TFs3bYdaZZBNDhxzPCNj9mZO3j/bqH3GjycuQsSAszcEj8ghMDKymcUCkHvKVpe'
            '/rSenrwSEBwzgiDc3LputGM/ncCW/q3Isqyti4zxMfdoFkuL70FC9AZ4W34NY/z1VmzOkVIK'
            'K5+XIaQEmDcPICI8+f8/OGdz1z1RPU3bigMbK71rgHOOk6TGQSFkkrJjAGmaIk0T7vSi5QLY'
            'MYIwpMHBPUIbQ52iIyJYaxGEocifxA6AWq1KO3YMYuDnk53mp0Utd9dFcRy7evuJM9WsGmTV'
            '9kc/z6RUzJJJZeYNAPw+Pm7xvewLaPY4WXH6kmwAAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADFElEQVR42uWXS2vUUBTH/+fm'
            'pvOwYxyftKKCiJWiggvBhYsqdGN1J34DdSkuBF1IOgtxNQguhOJHKLgQCgWlWESl6EJQ0NZS'
            '3Gjd+JpmksnNzT0uho7FNk1aIwoeyCLkPn7nnv85OZewirmuK+fnewlrsJGRC5qIGH/XODO0'
            'XDaVmYiIL9frpbJvXxLCLirdgoBYdSGyLLYsi7yWf/tWjb64ritqtZpJA6AkALd+d7MOws/d'
            'FQdEBKJkp4gApRSktOF5jcngc3OoXr/SzAKRCHD16s2qvdGZDoKg+urlc04iIBBMHKOv/xCc'
            '6mZTKpW7Ar/5yFJyqFa76KdByFXpiKSOlJybnea2nyuOQRRF2LN3HzYB+PTxg965a/eAt9AY'
            'c92RVAiZGiMidBUKKx1W5zsJASEEiAhTzyblQe+I7us/PLDQ+NaBWDzZX+eLTJpmTn0AdCCe'
            'Tz2R7+dmdXlD90BkR2Oue2f78PAwgZdnh8wj6QhAFCmACCcHh2DiGCSE9H1fVSrOgNf4fuPG'
            '9dp5F5A1QOcKwMywpMSLqaewLIlKZSOMMWAAotUSxWLBMMFelwiXxzs5YlpHePp4oqMLFYbY'
            '0bsTp86cFbwYo98BYGYoFaQEggEGhCWw7kqYtHmhUMKB/sNpIyGEgApDTL99nRMAEYwxKJZK'
            'OHrseCqoLSW+ff2SIwC3vfL9JiYnxlOHCxLtjOAcQ0BEiJTC7MybTIsKIUCg/AAWF61UnGxF'
            'gQG/6eWngTiO4WxycHJwKFUDUkosNL5jfOxevidgjEEr8FNyAJCWhbAV5JiGzLAsC37Tw4Px'
            '+8iqmVxF+LMQhRkG/iuF6M1/WYgYIEHQUfRnCtHcu+ksEoAQOWug3RULFEoyUx0CCCpsrdpJ'
            'ZwZgZqgwTOwJk4CVCtv/hN8BYGYt7S69d18fZ3JnSasexxqOU9XGGBAhXjNAYdtW0kG4bcvW'
            '7TgxeHot+3cuK1pr2VUowvcWnDUDNNAIymxf8z0v09UsqYKXu7sFMb9cfMe/ZpT39Xyp9fTs'
            '5/neGfr6sGpGR8+tqIMfb6iY1BQ9ASIAAAAASUVORK5CYII='
        ),
    },
    'close': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABPUlEQVR42s2SsUoDQRRF7+ym'
            'SZ1s8hPKNhKwsvEXtvUDkmlml6AE4stMiuwiamM2VUDb/YVYuBYiWNmkTC+JoGIqY8ZCBtYY'
            'kSCKtxrmHR738i7w76S1Zl6S2Iv/XpLYWmu20qJl70XlshBjTHOhXFjYZowdep5nAwBj7JUH'
            'KsAc5yfH+7eGBYCs1VyapvONza2dolM6WHcr+dN+dzAcDjX3ZVhwSmo6fR7dXF9cGRYAPlgj'
            'IktKOa/6MiwUnd3J+K4NAEWn3LyfjKP4iPYM82V2Y7smSPmNSPuNSNcEqewsK+unV7MXI8Rx'
            '/B7BKTWeHh/as9nLZcEpN9fcSv6s3x0QkZWmqf60iYhyAFAVrTp1epr7MjQz7suQOj1dFa16'
            'll16dy6UywMVmMwmNw9UwIVyv+vFykX6vSr/md4Ae76dNf1kxJ8AAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACOUlEQVR42u1UTWsTURQ9dyb9'
            'TDJpiFgXunE5KHVRQRCtJWJdaBfi68qdEIzFGluxHyivT6EUBOvGKOLGLmfwC0FwGX+BBdtF'
            'EV2oDZhKsJ1MYjMz14UtpDViuhUvb/Pe45x7z+HeC/yPjRBC6FJKrc4XWZalA6CGyWqJmLkW'
            'SNuubIPswuXr/emM3Lu12lRqNDZ09daYlDJUL0los0xLV2rAHxyW/eGI8aLkOAupzMTxh3en'
            '8gDo3MhIuCloexKLJ5KFwtc9AAaFZWn2wIC/wbHJI9OcZ2YmAhZdt/QuEomaLXrL69Sw3CGl'
            '1GOIvowYRrJYLHwC+7PMTOb8PNdy6LWXXC7HALTb06rQfeDoMy+onozGOvZXK+Ve9wefNYx4'
            '0i2tLlU56Hswc/MtAE0pFeBvJgshdNu2/fND451tTa3PQ03NhwCG73mLQeCfvndHLfZIGcop'
            '5W3F1msLmKbJzEwr8eZiAF4F+NdhdiuMZQDYubDA9bD6by/MlOvt5Xwe7QbRKyPakXTd0gfP'
            '8z4bsVgXV9dOdR/uefr4UXZVSqmt2/QHycwkJydp2cUuCmi2PWwky67zxff9Y9zS+k33qm/C'
            '4eg+x/k+F/h8Jjsz+REAiIjrSha2rSmlgsCnI1EjniyXnKWyt9aXnVHv70+PF9e8ygnHWZlL'
            'JDq7SMMEEbFt21pDjZ2+Ii+mh24cBABhWboQQgeAS9fk7szoVDY9NhZfl9XQ9FADY7jd5WDV'
            'XQ7MTEJsczn82/ET2OMAYapXFg0AAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACD0lEQVR42u1Uz2sTQRR+8yOz'
            '00iOhSXQS/C0HotHSUNNPXra/6CwpJhizClgGAYET7GCUljwP8jJYxuLhBw9uyfxEgiBHIPd'
            '3cnMrgd3IdY2BsHood9x3nvfN+8nwC3+a7iuS4QQ+Ca7EAK7rkv+iHyZ+DqR39nXIm+0urXG'
            'cXc3e6NLdgoA0Dju7jZa3doqEXRdWfr9vjl6JvcLlHwwJplFRtXevX7xuZoRD6XUh0+f3+OE'
            'fSQEby+0eXj6Slzksct89KqA4zgpACCcJvMkxVPLsmwUw7nXFnVfygAAwGsLhwE5Z5a1rRZq'
            'itNkDgAoi12dQZ6ulDLxmh2Hsa0B47ys4nhCqH4AAGA0HTHLKqsomigV1v03L4M8Zi2BvM5S'
            'Sp399oJvFe3Lb/MxAEDxTmknCi+nCsy+35NB7rtWD5ZRFYIOpdRHLXGXEHKGEK4AAKRp8tUY'
            '8+j0RH7JfW7iwH97l1YtER1mJSKYjDgvVoxejI1ejDkvVggmI68tnKGUenmE1xLIGqa9Zsdh'
            'QAaMczuKwknBgr2CBXtRFE4Y5zYDMvCaHUf+EFlvDzLy9ElL3EeUvmcFZqs4nigwdb/305gO'
            'mGWV1UJNU60fvz2Rn4QQ6Ook/aIaBAECgDRBuIQRsuM4noVGHfg9GVSFoFUhqN+TQWjUQRzH'
            'M4yQnSBcAoA0i93sqfg3x24j5/oWG8N39P8VwASGNm4AAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACQUlEQVR42u1WzW7aQBCexb87'
            'Nrk0D5BHaBJUpYlS0b4DfQiQImErSg+NlpEaKQcDp/AQyQvklqK+SF6gp5bdtcF2L4AA0WCi'
            'tKgV38naGe98+83OzAJsscUWBVGr1Yw/4VsIQojS+JMVcGcL/7wMGqGoAgDkec5+Q4SNbVPf'
            'IigVODmrN8UZYvmhEVDEGMuFEMYCCSaEMBhjeSOgCLH8UG+Ks/F6aaVcy/N4a9zdfUwboagi'
            'lh+kHMSu4zpKqU6v2wqFECYRpWOiBhGN6s1Wm3Me6FjHiJ4j5Y/3N236OtlrLQITBR4fwfZf'
            'wRfXxVDHSrkuciXllAQAwDQ4YqC1VK7Duday/fM7fN7bg4SIsrUVmLHnAABzAVzkSstOr90K'
            'AQDqYavN3RnbmODiHstQpFyYEMKMrul+v3Kywzm+00pp5N7pQeXYevO2+oFz/0IrpV0+r06/'
            '38+fCl60rKaXbCI1el4gB4ORbVsmAECSDEfoeaYcDBbvR75q48INo9/v5xMlDg6PLcu2q8Nh'
            'MsyyNLNt20q0urrp0qd1gq8sw78B4zkp4J5/obUe2bZtGYZhJMlwxD2/+vrwZCe6pvuZ/L8I'
            'gfngiIFWSiN6dqLVVZam3zj6VaWk5oin+5X1SGy8DDfeiEpPtWIiyvxdOEKvHOpYx67D54IT'
            'UUpEqRDC7HVboZKy4zqc61jH6JVDfxeOiCir1W6fN55nh9H5ZZQ3AorG6+aSYWQCADQCis4v'
            'o7zoMNr4OP53HiQbfZJtscV/jV9m5odkWoqA/QAAAABJRU5ErkJggg=='
        ),
    },
    'close@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABCklEQVR42s2SMWrDQBBF/1jC'
            'N0hhjM+gS4SUaQIu06cWTtLJqBKB1EISalaWigWZRTKuBIovYOwbhJBTGIdJtbB2HIKJHfKr'
            'Zecx/M984N+JmUlKae3/SyktZqajFh1678s2ISLiUJRO1+5eEtGzdkJEH2lRu5vtprm7vVlr'
            'dmfBePxiAdhaZF31+oOnJK8uhsPrRwBI8iro9QcP72+v9wDWmv1ix/O4AwBRpoJZu+RIKD8S'
            'yp+1S44yFZjMt9K2Y6H8ybThybThWCjfnJnqnPSEv4rgea0NAHGmRvPFipO8CvQsyatgvlhx'
            'nKmRyR68eyhKJy1qV2fWudOidkNROj/14ugina/Kf6ZPyiylf8CpZ6QAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACPklEQVR42u2Uy2sTURTGz5mJ'
            'qbZpk8mjCaF1485YxIXgRjCkGMG2apFZKFQqKNquBFduJncv4sbAKIg21MUNobUWxF3jX2Ch'
            '4yJILZTGSptOJqkGMo/jxkBaJhDQlfit7j1wftzz+C7Af7XEORcVRREOx4kIOScRALBrWDuI'
            'iNDt3EkeNxhjzMm+KkyATWuIuM45FzVNI0R0VJX7vQO++xuxY49ZMmn9fim5AjnnoizLtppb'
            'nJACwbdGrfr5iZoblWX5GxGhz3eiD/u8hUgsljI3N4YBYJZzLsiybLcYB3qkaRoREYJllYxa'
            'dS0QkE4O9Ps/qPNL4czKihiI+99JUii1Xd7aJBDmiAg1TaN2hth+KRaLBADCwwezO+nxawuW'
            'aV0KhSMjjXo96as1rofD0ZSh62XTsdP3pq5+AgCBMea0M7DThGVZtp++eBP19fYvenu854AA'
            'zGazZFvm+N1bkyVFUTyMMetwruAGbJUe93t0x7HrQAREBAT0s960dgEAEokEueWi254hIqnq'
            'Uq/go+VgMJLc3fm+DkQ/QoPRkWqloommMDo9Pbbd2oiOQCLCTCaDw8NnYnQU5wJSMFUzjC3H'
            'si+YoljpAeejXwqe0vcqqwKKk7dvXP4KAICI5FpyPp8XGGMOHaHz4chgqlatlhv7jfSdqStf'
            'Zm6O6ca+cVHX91bjQ8dPW1bzESJSPp8XunKJmluYefaycLY1JM65CADwPFcYes3fZ7Pzy1K3'
            '7jnQik42/MufAxf/CP5v6RcXtSG++0WjcAAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACJklEQVR42u2UzWsTQRjG52Oz'
            'G2cTvyCwBHPwmj14KHgrdOkH6MEmfuRQCIopSMSL+AdM5n+QLkUDC72txcST0BhCzl68bI65'
            'KCFQEDW766bZ3fHQBoPZtCIl9dDnOO/M74HnGV4AzvVfyzRNTClFs+aUUmSaJv4n+CQ4yuSk'
            '+V/Bt41dbcuoLRydCRNzAQAAtozawraxqx1nAqNiKRQKweud2jIWpQ++7+8PR0Pt2aMH1hjM'
            'GPNfGm9UKSa1BEFIBQfDlc1ivjl+O8mbcrUsi3POIQ/4IAyCPiFySorF9/RqPcsY8xljvl6t'
            'Z6VYfI8QORUGQZ8HfMA5h5Zl8T95UwW1220OAEAvnj/9cut2/j3nIE9kOQ1gkL9zd6O+fm/j'
            'iiCiFiFy2nPd3oH3c+XJ4/ufAACIMRaeGNHvnFsCY5qv79SzMYSaieRF5fu3r58BAODS5asZ'
            'e/CjPwrD5XIx1xnfjeLMbJ8xzaeUCuViruO53qJt211RlDKiKGVs2+56rrd4CKcz4ccanJbO'
            'JiJKKWJM8/WqmRURbhA5obiO3ROwuCRgccl17B6RE4qIcEOvmtmjOCNZQhS8Uqnwa9dv3ERi'
            '7F38AlEcx+n5XrBaLuW6AACgV+urQeg0CCFpAEHzlfF2ffNh/mPUT5pyVVUVQgg5xDCJMFZc'
            '19kfjry1cumwUEqpUC7lOsORt+a6zj7CWIEYJiGEXFVVOPdVcTbLbi7r+lxz0y+XhiwpV+k+'
            'dAAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACVklEQVR42u1WvW7iQBCeBYPh'
            'vGubPEEeIyV+AnR9FF2TS5cCSiKtVgodpj0BKU4mFNCA6SOTN8kbJLAG28SwV8ARgiJiyB33'
            'I75qpR17vvlmZ78FOOCAAyKi3W7Hf0dsJFBKY4slihCO1r75NfjW6GQBAIQQCEC8QUSg+d5L'
            'bBTENlcuYkIIVLW6l0daxqk1umWEkKC0H39NQiBK+3GEkKg1uuUjLeNUre6lEAJRKmIf6nm9'
            '0cm2evfipmn7zc6dqFq2OSfnSAu50WINVcs2m507cdO0/VbvXtQXSmw6E+g9BY6Pvyefpcy1'
            'gklh5LoeJjjNh27l4ixXoM48MTOMsGrZJlFx3uWup2CcHrncTISPVw8PXyaModlOBBb74md1'
            'qwnGI7dyfporAADUb23zk4Lz6wTX/7ELgWV/GVup0uU+IVqKD55KAABE04ucD3yMSWqpDnUk'
            'xrJTACTeHZltSNQt28SamufDp1CW0xIAQBB4IVF1yR0MK+dbJN+CwDyWUifOmBHWbjvXyWSq'
            'OAn8ZwCApJxKTCZ+6evp56t5cmO6SfbIY7gPxKK3wFm2gBC9OAn8UJbTCVlOJyaBHxKiF+uW'
            'bTJmhJQ68bcvq50IvD6EiorznA98oupS4HulwPdKRNUlzge+ouJ8dUmiH4nE3z2G+7iIYpuu'
            'YsbQLJT0E03LFLyxGyh4JTl1JGYYU2YYU0od6eIsV+BDt6JgnPbGbqBpmUIo6SeModnO9rxq'
            'Rq1eX9Qa3fKLD6yb0VyNWqNbbvX64sNmtC87/nceJH/0SXbAAf81fgCQxKuTVdybnAAAAABJ'
            'RU5ErkJggg=='
        ),
    },
    'close_active': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACF0lEQVR42q2TvWobQRSFvzuj'
            '1UrelUnUBadIY8grCAwmiqMmhcC1CoOLNHkBu1nU2A9gNwEbXKg2qEjjOAoGg14h4CZFTDol'
            'SCuvVuvZm0L+kQMp8nPgwjDcc7ln5hyYg4JREH4DBVEw83eFebJADjBaW3tpjXk9zfPnAEVj'
            'Prs8fy+npx8Bne8VAI0iI+12/m119dmi778rWdswQK4KgBEhBybOnQzT9M2Ts7MvtxzRKDK0'
            '2zpoNJ4WVfuh5y0NksSJtcq9HFXnpFou2zjLLqciterJyVeiSGZ6okhw7ij0vKVBHE9tEFhR'
            'LYiqvamCDQI7iONp6HlLOHdEFMmdhO/1+otF3+/9mEycDQJbOTwk6/e52tkBYGF7G69WY7S5'
            'iRuP3aNSyQ7TtP641/tUAMhF1g2oWKuaJGT9Pn6ziY5GAPjNJmm3iyYJYq0a0FxkHZgNEFjO'
            'VeV2o6vdXXQ0otRqATDpdEj295EwBJBcVQSW4Zc//RsUbjxwYUQasyMsbG3hN5tMOh0ASq0W'
            'UqmQ7O0BqBFRhYu7AUb1OIe36pyYIMCr1Ui73VsCUqng1WpMDg7Ix2PJPU+M6jHAzAfA4Pz8'
            'Q9X364M4ntrFxaImyYNVpVzGDYfTahgWB2naq66svLp/g3ZbsXYjzrLLahgW3XjsVORaRdxN'
            'Xbvx2FXDsBhn2SXWbtBu6/+x8p+EqTIL04Ne/jXOPwEoUR8/HeYcKAAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADD0lEQVR42rWVsWubRxjGf+97'
            '90lusOzEofVoCxVTMheaQiE1NpmzfP9DIMRGxFOGGjpkC6YKWfInRIu3QJBRQwpxoUsWY0yF'
            '4wyBtsTBltxK+u7u7SBbLWm6Oe9wyz33e+Ge596DD9TjPHcGyv+UgT7Oc/ehPfmPOM+dNJsR'
            '4K/r1z83sy+DWQ3Ai3RE5JdPnj799X3tB4FngsPl5W/KIt9F+LbiffZvTTeEwsGPA7PvZ1qt'
            'n96HjoHta9f84rNn4XBpaeWCcxteVbsxklKKImIAZiaq6irOEVJKf8ZYn9naapydHQPPuvy+'
            'tLTyaan0w1FRpCSSJCWHqmA26qqKhWCoRhXRae/1j+Fw9bOtrcYZQyzPHc1mOl5e/qqk+mKY'
            'UoxmIkWhlMtQFFAqjYD9PnLxItbrYSkll2VWEnHDlL6earV+Js9VuXLFBCzAvUyVKGJSFFq6'
            'cYNKo4HMzGD9PjYYIDMzVB484MLaGqKq0cwy5whwT8BOWfDb4mJtwvvdBM7MEJDKo0e4apW4'
            'v09vdRWAyUYDNz9PevOG7s2bpJMTE+dQiP0QvphttzsKUFa9WvHem1kUESEEenfuEA8OcNUq'
            'kxsbTG5s4ObniQcHdG/dIh0dId6LmcWK976sehVOw5ugOrbbDEol0tu39FZWiHt7uFoNV6sR'
            '9/borayQ3r1DJiYgpXFUElTHwPMsPV32bZxMgeEQvXx5dGcLC8ROh9jp4BYWmGw00EuXsH4f'
            'VM+eIgr7Y+Agpe1uCEFEnJkZ3jN5/z5ubm5kSr1Or14nvnqFm5uj8vAhOj2NhWAi4rohhEFK'
            '2wBq6+s62253gtnzinOCSGQ4ZLC5Sdzdpbe2Rjo6Ih0f06vXSa9fE16+xE5OQDVWvJdg9ny2'
            '3e7Y+rp6dnbEQI7hbpHSC2cmMcvScHNTh0+eQFGMDADs8JDu7dv/BNs5KWLEw10DYWdHVJrN'
            'SJ7rdKu13Y1xdSrLnIpg5XIgJSPLRm6mBBMTpF7PTDVoljHlvevGuDrdam2T5yrNZvw4w+Gj'
            'jK/zGrCc9xfwN3pU50GI43+7AAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADoklEQVR42r2Wv0+bZxDHP3fv'
            'L0FijCkeGIrUIgWxofwDHjAW8sTibp2yBkHEkLQbS5sBlIH8B93qzFZkvPAPZCcSrUQHBlMb'
            'YyB639fvcx1swFRphkrktve9e753z9337h74ghiolUq+gXxGJyOd8n/EajVv/Pu8Upnpraw8'
            '6a2sPDmvVGa+ZDsun41spLDT1dXv8iI/OrM1Z7boYAZAoaMiRyryvmf229zBwZ/j5/7TgYHc'
            'GFyUyz97Iq8mfT+XOkfsHAMbnvVFiFQJVLkeDPqZ2eupVuuXf2Pcc3Cb59XVyT78nguC6kWS'
            'kMFAzMREVO5sETNnIuaBPxWG9NO0kYMfODi4Hr/JXYFqNQXomr3LBUG1G8dJBiaqPqqeDAMQ'
            'hhEKqp6o+hlYN46TXBBUu2bvxrFuHVit5km9nnXL5ZeFMFzrxnEiqqGYiV1eQpKAjpFFFZIE'
            'u7xEzERUw24cJ4UwXOuWyy+lXs9uCi8GKuD+rlS+9Z07EogGIGImABPPn5M0mww+fECmp4cp'
            'Oj/Hf/qUsFLh09u3w38i5oMZxAPVxW+azb8MVCmVFECz7NlUGE6k4ERV7Pqayc1NovV1Hu3s'
            '4C0tYVdX2NUV3tISj3Z2iNbXmdzcxK6vEVVJwU2F4YRm2TMASiVVDg+zUQTVJMtMzAQzJIqI'
            'Gw3c2RlaLJLb28Obn8ebnye3t4cWi7izM+JGA4kiMEPMJMkyM5EqAIeHmdw0kTn3hy+ST81s'
            'VETs4gJvcZHcmzdIoYBrt4clKBaxbpf+ixdkR0fI1BQ4h4EFIjIw64nq99PNZkcB0jQtCuQz'
            'szveOofk82THx/Q3NnCnp2ixOIz89JT+xgbZ8TGSz4Nzt5wfYeTTNC3ep+kDiQIEQdA26Hki'
            'dy2oivV6eAsL5Pb30bk5XLuNa7fRuTly+/t4CwtYr3dLYQNGGL0gCNoAaiDTzWbH4GOoapg5'
            'RCBJ8JeXeby7ixQKWKfD5dYWl1tbWKeDFAo83t3FX14e9okImLlQ1Qw+jjBFKZVGDWGN0PPE'
            'RAwRLI6JqlV0dhbXbtPf3iY7OSE7OaG/vT28yewsUbWKxTGIYCIWep6IWWNEU+/BG03GR0Wn'
            'XH5VCMNfb0YFzmGfPiFBAFF0yxZUIY6xNEUmJob1ci4pRFHYTZKfZlqt1zeYcm9p1OuuWy43'
            'buYRIoGoCmbD2O4NehmmxTnDLB2Bvy+0WlVqNZV6Pfsq4/rrLZyHWpkPvvR56GfLP/UiRr6a'
            'gAt0AAAAAElFTkSuQmCC'
        ),
        32: (
            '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'
            'TsdXTNkAAAAASUVORK5CYII='
        ),
    },
    'dot_idle': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABfUlEQVR42rVTvy9DURg933f7'
            'mkdFE0k1TEIs7DYxWCSVsLyaxI+/wWJxvcFg5g+wiER3rZXYGkxiEXaNREPTvr57PwPPK00b'
            'Er7x3pyTc853PuBfR0AQ0O+BGoxjT8VEmqE1/xz8MZljr2/gZK4//msnoTbJBMkczI2Rq3Zg'
            'ZJoAJYrLttbcqqyfXkJrhu/bCMLf2QcPc6OUVOfsOksgGhZQlpMqx73OWfYwNwXft/BiezHB'
            '5A2BIDCyy73OkK0GDYQiMCL2JQjIUSkxdg8AYWJCvlqIpO/P9FE6dQdFGYQC0KfFCGAaoRl/'
            'Xjt9iKx8CcWkexgQ1WWvnFSSaH3hDx0CrflpuVQFqExuggBpxjgJyVUEodtHN30PAUVBxgq2'
            '36mstZvSCGuUcpKfPt2EAwGslQ3kCwYFj9tDJN9Ca6qslK5QN7MS2gsw1UEIYOXavAbzldVi'
            'EVoz8gXTpUhxWbJHCyOZo8WxbkXqTPL9Blqr3bGJndT4vrSs8m/nDWeYllRoOlEAAAAAAElF'
            'TkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAB3ElEQVR42t2Uu25TQRCGv9n1'
            'sYUxhNsBSoQoEA28ASntRJDKrhAVEpcSHuBoO16AAiIh4UBjI4GQcEUBz4AiUSAurYkEEWCI'
            'c84MhY+RHY6JAhXMaovZ2Zn99c8/C/+HGYIhf1+o0/QkifvpJ4mj0/R/Vmyi0IGV+t65R0v7'
            'phDPsOKAJQ4JeqRdP2fl0jUyO4PhKcmqpXr3w4XeCkniCEG3prpCZBI0bjcCtcoTKbk6wlEc'
            'sXiZ97VyO24vLBOCTtFRiLDT9LS62aH7jYavlns2SFPUAHLeTBFRN1eJ9NPwcv/i0zvjnGKE'
            'q6cMQFRuoGaYgVBCxks8Zs6+pwp2nU7T0+zqJDA3RXQIevDx+T2CnbZhJhi/dlTE2UbmwE7E'
            'g8/HEIwkkZkc6nDgQNz2MhBnIn52U0YvuY+tZ+uIvZKyVzAtkIBRdorwfm1X7R0ghGAzED4f'
            '+cotiZxDRDHLABttU5BNV42cwW1a3SHJWZ/HZ+gw11d8b2HZ769csm+b2HAEVCKHVCN0faPX'
            'f/11CeY1R2e/E7aQJEIIGj9YvOq8XLFUT4I4SvKGTNv9aPdNWl3Fcqq2nZRx1/PLhx8uHlfw'
            'ay+/vCW8SCdybeefQ/HZDme5iAJgK1//pv0AMBjBx/9KPwwAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACXElEQVR42u1Vy2pUQRA9VX3v'
            'TCRmIjFRNz6QGMFfyOJmpcGADzCK+EBRko2gf9C5+AWCCoFAEMnCIaKCQgxuZuMHuMhCQTFZ'
            'CD4mjDHJzL19q1zMSF43MxPJMqd3TfepU11Vp4EdbCsUBAVtNy3BBt4aYk3Z+2/Fq9DxtD/X'
            'Pn52z5oz1nJ9dfXICQobeF3H24YJuKQiPQAxGXwmwiv3Z/7hr9vvF2AtIwyl+QAWjBDSlT99'
            'gBxNcqvfq5UE6qoc5DEoayDLbsYtusHiramZzYJwelCL7gf9WZTxglv9XilVIi27BE4VTlXL'
            'TqRUicg3J0yWX+fyJzvSnhQAzEb1gYfwSWKu9Ayb9sywlCoRiDIgYtC/RQQigyiJTC7baZbE'
            'LN4dmwYCD4Wv0iCDPqmpuaqxSKqIlVw9WXYK0AWMDvkIC279s/OGwoah7H15po0I3RolDFCd'
            'LiFCLATVg13Z2UO1rqJGNYBESwyto3xjIFai1PO8LmWFguYvviuB6Av5LCCVupPisQL67acs'
            'zQIAwlDrZzASGABQleeUMQxFsjm9JrzLIyV6g5uFMmzgAWgUoJDAghPSR7IQf6TdmQxUIwBS'
            'u6zVpTG1eL4sxkXnufvVFu1rYg4IClgUr039dome0yj5xO3ZDHlcbVOAyGfiXNZX0e8S6/n5'
            'y9NzGLGUNmjphSwUFNby8r2xH+bUkQnDYCj2Q9EGKEA0ByfP4qhyvXjj7QfkBw3uPJatm91q'
            'Ixsd8vdNDhztnBg4dng8aGnW7Jpz1Grx1iI/aGDBjb1+S/9CbYhGwurXs4PtwF9vRQCgSWB+'
            'TwAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAC5UlEQVR42u1WPWsUYRB+Zt77'
            'iIR4Rr0TRUEQUigoFoJYGBUFPUW0OEHw20KEIPoLNtfqL1AifsYisRHED0TxLFQQghZaaWEh'
            'GqPBix5J7nbnsdhciJpLbqMRhcw2y+68M/POPPPMADMyI/+1EAJC/q5Tz1N4rbFfv7fG0JVz'
            '0+v8JwfNXblUqnN78y8BRsiKRNTj/GtbVzuJHaDZehJLBFA6eafE08DY+WnfrUej5RHwTwQQ'
            'mmmHpFuyp8XpKU06ZdnAwEIFp5C4gr6BQXCJn0ttfW2Fb/UEIZM678opcsuZ7nx23c1O7rbi'
            'sIEwCBWU8LyQoBhA0VTSBV/LT9QqW3rfrBtEe54TBeEmrfme7iC9rPGMSyWP2JehMkQcBA4Q'
            'QfUJ3xUiyiG/7GYnl3KILaWTHV2ApygUGD0DnqfI5y1zcetKScZeMDAfhKuzbBVpjMeDgXL2'
            '06Hbt6sXGU9Ra9t4GP5zchQNDrCIoCUpDsemCsJR1GeuZJ9L0q3isG+AaJ0ERcRVWAl6Ff6y'
            '3gP3SrUAqTUMAACbz25OAVxM3zAKuHqb1jeIIB04LgIAtHsSsQSAZRpDgE1ZRGhuQh86UQGK'
            'u24UQXwQp2Gr1T8jACcA0E/I+zADeUbJAOG1xiAggceI60if1x2BScKRQE///jsD8DytxQW1'
            '07MiUz1wAYFJpJknYuJEaDz/Q0dFZsJczqG7O0hf2nbFzUnus+JwGSKJiS/PijYl4va1Uvj4'
            'Zs0mAEA+b1NjwpevAHjaNPftXatgY8hwgQ+QI+w3pmtoAEybEnEb9F9DXbZ04lwJGwqCAjj1'
            'YTTSv/M6dja5WUGHNMT2AATLBgQ2CjhJOIgTcNC/XykOHuw//uBdlU1/fxyPIZEFV7ftYMwd'
            'hm9rAWRAKBV94qQHlKsf9968NpbK/9Q+EAbR7knV6ILLWxqtoWEhA18txQ/92TsD4wU8PVvR'
            'eKuX5+n0r2Q/Z8TzNOoKNiMz8s/Jd1XCQHfquLZ1AAAAAElFTkSuQmCC'
        ),
    },
    'dot_busy': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABeklEQVR42rVTMUsjURicedlN'
            'NsliQAii1aHY3PXXWVlqG60sRME/YGNzeyksrLWxOBAshPgD7BU7UUsb0V8gGpI1ZnffWByb'
            'TYIRBZ3q433M92a+Nw/4TkigBH6eGMCogVzfIKMA5sPkXt2o+jocH3url4LDkknocb8wUyrl'
            'tm3COUA54/Ci29YffyO8VADDOmzKMcPTn/9Vpj3POXM9s0xiiuCE63LBLfO0fVD8zTpso5bZ'
            'yyT9+n97wminUOJkq6mXKIaiBGq11M07LMtyVwJrP6EBC6l07VX9sNi+dRxWoxggexZFABZI'
            'cnRmi6tP96mVwaVUEiNk8t6AQSxn8AAACSmA4cpDk+BF3iMFRH3Ljb0CCOjGqzTvJDBdZKbg'
            'LyCAkra6Lwr9EvNpq+zRtSAgbHIJCY4zXq8gYRGA/np41enY+TjWuTHoGINubHXdfraL/lp4'
            'ogCGS0g+FqSjwg8djc28F6TRUR76A/3RHpnEUWpYh4Ds7b8Ur6HSovcSUCjHAAAAAElFTkSu'
            'QmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAB2UlEQVR42t2Tu24TURCGv3/O'
            '2sHeYEcgJEqEKJAo4BEooUBUuEcgcSnhAazteAEKSAIoEY0rRJE6LxEJUXB7gSQKdm72DIU3'
            'xiJ2gjvESEc60s7MfnP+f+C/iAgUgf4mNzuxUYfEBiHhANHGuIbUYjA7VRsb3VfPNeJtc2Gc'
            'eFqdpoxoEr69WLtTO2NPfcCNIFIy2+gP/E39fm812piKIfl42CQyCd9ZqhWNRvpYyXRL4qJJ'
            'FyoZN2vzttJdzhdV4ONTTCSMDkktBj+X67fzeVvb7UXfhwypTHGE501Velv+KH/Qe31UM5lw'
            'gwCQeI4THiCRSag8icB8LzzEs+iQuIePg9n4Q6vA48P5sxFcPzwIESOy3yMJ29/HCF3Z22xc'
            'kohoT2g4igM3wOJ0I5gUaaoo5Z9Mrc1t4FO1KofjKgZEtYJDfJ9b2PkWIBXENEIDCOklGYZw'
            'gsGwDxHggsNUl5nxSi0O1tuk8vtkHx75q7uUL9YX9NB3g/3DYcVcBikXva1Yq//o3gW8pIuT'
            'jK1oDwXqvpt/Uk3+uN/X1QDLEl/6g1ip5b0XtHCGLohTN2Wkepkc75uXwROfd76qoF++pQQx'
            '2z53jtsmOqRgxl3+Q1Vx5LOCmJnqn4tfQnDJrInd6tQAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACPklEQVR42u1VPWsUURQ9581X'
            'dtedSESwUfCzsBcC+RMKfjRaaBR/gljNDpZWghZBMIXYLIoKWgvWlhJBRVGLQIqE7O5sxvl4'
            'x2J3IWs2m42mzIUp5sI75957zn0P2I+9DAmUwL0FBagI7mZgaWvunyse+n86E64tTh8cykUw'
            '4zA4DpyE3kVw507WblvhiqzOADA0/Gao1+vL3YeH76CtCIYx7MQEgwOdxeoR1/B5UOUcMiAv'
            'BAHwHQIBkG/YpTQ3l8L5ztJ2JGbUzAFADxAYi5dBlXNJS1mSqswKKC+g5Lds0lLm+easa/RG'
            'j8OZUSMdSYAIDmPYbr0yX5k2s0lLGQmfhEOC/c+Q8JNEWaXO411T3mUMiwacnQnQa1PgVWSw'
            'wNZDmwbsFl1J0EV9gMcYxd9jN1uEjWH16lCdwKk8l9mmiIGAzAsQ4NH0Y3isrx936gDIrJHg'
            'aHJHG2Ya2ekQAQlJIC+vrZP87ruw4Gj7DZp2XUjEcuC1fwIAY2h8B32hBL1AQAOh3A7dCqVX'
            'IQ3wlteRKoLbM+J4glIRTM2berTRtp9rNfoSMgFWgARIgqyQ16bopYldJcp7fYvuvAdkrwJe'
            'W20VhTmf5/pSC+kHLowhaAAGHnigTq+QXckLc6F6I/2FRs8gk9gUjGEVwYS3Op+6K85stqH7'
            'VvgKIBdQWuFHlmqhk9hz4c3O+2aztzu7v+w2XWRagKdn0yfSJ/XTWsTUpJfdZG9AT7zhfBPO'
            'JODczbuAwRI1oIFW+/Hf8Qf6/RX8TcXGAAAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAC00lEQVR42u2WsW9bVRTGf999'
            'fjY8O5gIaASCgRkJia0sICGxIAY6JCyUgjoAUhf+Ascr4h9ABNEUyhDYmRhgoEyV2GFCFUWR'
            'otixHdd+734M9pOiEjt22iBVypHe8nTuOd/57j3fOXBu5/Yom41s9P8mbRHconLM/4p3SM42'
            '+X0JvLPa3L/ZXP0PwCVYWcjRoKmje9vZK6l4P0a9ZvsFTAgJdwL6LbduZh/0fimvR8IPDMAw'
            'CbOJhi9mn4VEn1arCozNuAADaQJKhXMYjb3d6WXX1q7t9hYBoROT7xBYx4fXsx8eXwmXBl1H'
            'm4gIlFQLYyKgelPJ4MC3sqTxJn/+c8gmngeiMrf8HYI2KHpb2ef11XCpv+8RIpWm53SkEBEA'
            '+h2P6k292t8/uN5os24Ik1qWZMAtgtrEgy/rL9dq/F4U5IVJtNi7GWeZ0n4/vtW4OvjROyTa'
            'oDjOMcwJEgCU+GpaE3kELfFoMQY+Osk3zGSmPUEs9LrHRpoL9n4EST62EBd9Y62uDYpZrRlm'
            'KBwC+4vVpu3n8wJYprcF4xxAz9zLB8/BpIuWvQK4EIWQT69dIs7PEWZVAMA7nY7gbppQqsGi'
            'M4JKAth7tVr695QBL8OA3aIiYaxflars80UtplVZcFuX97puEWZpwWx6XpocyBW+dmFJSxKf'
            'oCh9dVKe+Uq4TqLvKbpb2TcrT4b3+h2PJKpzSzfjxorSfjf+XP9r8AaA2rPZCycoYXSL0K+u'
            'fDw88K36E6ra5DaFjc30M7YposkbDaX3BvGPeqZ3aT+MYTQdKLtbT6000sOtx2phA8N4ZPI4'
            'UZ1KAmkqSGA0jD8dDHzl6U8O75Rq+uDj+MhUG25nb0v6MEYu2lywCUnwbgi6bfNt7Ur/u6NS'
            '/lD2gRIEm6gM6htr9SGHz8oOtZDe1eW9bhkwLrgLnHorOm71cotwmpXs1AtlyUgpMmdW8bmd'
            '21nbv2iDTt2RkK63AAAAAElFTkSuQmCC'
        ),
    },
    'dot_input': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABhUlEQVR42rVTP0tbURw95968'
            'FyFpYkFTtIs0CYIfwM3JsV1TN6EUFAS3Ll36yNChs7vatX4Ad8VN1Km0YGw7iiIlQxJf3r2n'
            'Q/OIiVEsxQP3wv3dew6/P+cCjwvx7/pXRDKoyQ6cI5mHk3uYWzvPV9ZVGHWXYjA9iSBVWf5V'
            'ZvbpR8AtQLI0waGLmx8a28+PEMmgTp9SzLB69c3vFwyL+zbMLxGYJvCMmbGXNizsVd9ezqNO'
            'j9oXe1vgKwhSnvEnmy1MufbFtXxXUiLXuYppw5zkNwARczUNlSAC1OTaeX68Yxq0mUn5LgCm'
            'Jaq3O+OS6vfPUz/TUgaaUrTWALLp+6GRApBJMiZzM9oToBDJnG5MNAUemuAJJXX7vVVigjxB'
            'fGs0Sz8gMW2kGWGc9z5ptWx2PEyjNsgFkOA83mGHDq/7vL5AnR4ReLpZOvbX7UXv4gPQdkAb'
            'S/7Ed5uvzrZKu4hksEP3ICPNrrZnKivt8n1Gukdk6A/ctPadTrwrmzqF0aP5f/wBhsunQJ4U'
            'Ha0AAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAB40lEQVR42t2UvW4TQRSFz527'
            '/omlRCSS06QAwfIjGngDhzIFotoaSEAQJBrosdzxAhSEyAWU26eOX4CKoIhAgDKJAQUBjr2z'
            'cyh27WyStSHQIK40xczc+ebc2bMX+E+Ckoy/jYCKOs1gXqdBQP0zWAbk329PnLz+5cS+4OFq'
            'ZSisIc5f2LmqpnTP0V4GqGIKa7Dd5ptm9UU/59fANPHMja1GoTL1iM6C8V6SrCWIlmE7n5bf'
            'Nqu386AHgEFADUOJz93cnjNjkytxd9eSDiLov5sj4QqVasHute9sLFeX+mf6DJMFhhdBAHAG'
            'D8mYCUw8QCQdKgITR98dyQcIqGEIlxVmDlijIe78/M44iEu0HckoyxZlaDtGAN8f2z4FCFGn'
            '5CoEgMhTIznrOWG8ohy5MHNQiDrN5tLULiHromUHwh31OClacqR8NDPVD2llzFVYW03ngiei'
            'ZUPAAYgBEABBOgCRFscNBE9fN6RXq61quj/aNv781jOvMn3L9b6BcRcAIVqEFicQ/WivzLx7'
            'da01O+tSdRxlbEE9+UD+wudFVe+uc9EFEAZa2ERsn298nXyMsP8c++UO/1MGDSFJPrvYOe25'
            'nk6vv3zfal2xh/eP1xwOLwXUUZ3nd1qSDHzWAI+v6l+Ln4Ru1ttEuHXEAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACVElEQVR42u1Vz0tUURg95743'
            'bxqpoWyCEEoSNXIXEggunn9CQUObQEhQCvwDWr0eLVtWi4KstlFEUGuZ/gijNMMiAhV1/DUz'
            '78c9LdRQm3EmcumBu7v3HL5zvu+7wBEOF+LWOWRS3590od3Eoh/I/X8x7SXoHl/Mdw4vn9xz'
            'J5A5iIIHkpOCP+n29lweA3FDSnsBGMLMynHemfjno88Tl9YQyCCkbV1g+0HfnfWzcZy8drz8'
            'oJIKZGMAAo0Hum2w0fqUTdaKM887phqJmPpBAt3jysbVylvHyw8mlcXIJhupbCTZWDbesEll'
            'IaKb7YPJvu8bWWmvZ2ldAT+Ag5AWG4sjTq4wkFQWIpIeQAcgARKkIemlteXIzbVfiBDdRUjr'
            'D8FpKlACtsqkbiqtWpJO4wDp2mhVAK/3jypTKjHZb7v5y56Q9uKthRMEu5VWTX0bdxRIpREJ'
            'nStj/vx2fmySARC7joHktN7OMK6tX+k+AQoQZ5+2lwV+g8laoH77/SnZyUjEr0p85jsAIKSa'
            'hwxA5Bvj5oxk04bs1qYmkyfAD3MvWfV9uQAOFiiFSBHIsA2P0+rSFzd7ypMUQbCABECQJNnY'
            'eMczaW1lSam5D4mlIbQyB1slzjwsrAK1qzapTbu5gkfXM4AhQNLx6OYKGUjzsNVrX1+c/oF7'
            'YIuDBiCkRSAz/azj06ZdHrDR+gPJzgCIAaWC5my8+SSplK9MT3R8RPGV02hVHIxdi6x/VJme'
            '25WurrFyT+ewjrW67Fpf1/tQLMpBEDQl5z99NsH2/RDayeoI/43fP3wgRf/NkvcAAAAASUVO'
            'RK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAC+UlEQVR42u1Wz2tcVRg957v3'
            'pXkZNE1MRyq2i2aoIFJxZzcOFNyImy5GN6KYSFUQpPgHTLPtTroTbf3RupnuuypSF9ZVURcK'
            'JhuxwaSp+WXbSea9e4+Ll9YQkteZpBEKOfA27717v/Od7yewhz083hCL5/9EU1Zvym98Xa9/'
            '59GQ213jGwwcOTU/ePjDxaGNBHtRhd1LTQBQbWzhJTq+DcVXoHhIkNH8NGE/KoRLk+eHv193'
            'Ro+AgAgBOHOGR6c/Pgu600wGDGEVilnxiyUwtw8KHShkX/mlmx/92nrhDiSC5ST4UOMNGJ6H'
            'ajdvX/bpyMnQvh0lRQIGrp0XJCCSoOs/4MLqwvV0ZejVX0bRxgRUpoSVxxyGFkPtz1tnfTpy'
            'Mm/PdQCRpAdpAAmQII2kB+jy9lzH9Q8db/fNfokJRjTLnWRZtmOC8ej4zDFY+rNingPRdRM2'
            'CZnbN5hoZfG13y9UrzQacq0WQ08K1Ne+RXHckgqkvMeklSLx/naTkIAAULXxuZ/Mpy8quxcL'
            '2bsiIFofFbLZ5U4+Onvx4N2tqmKLCwvjR07ND1J6FjHDg4TrsrqLCtGBYe+eKUK6+flSj0JK'
            'di/7pjwYrVw1K4vMH5/uXwI5A/OAoB5mBGgeEuZDhX8BQFGO3Sugel0eoCT8YK5fAmIPvke6'
            'VARuTJ0bWS7aM3sigGvVgrFz8YJiRrD7SEiItIQkvlhfUb13woYcWgyjY7PfJAPVt/J7tzqk'
            '9ZUajzHz6VNJWPn72uSh6olCfsbtdcIWIpqySid+EFYWrvu02gcpFxQgCZCKkpEABSnmPh1O'
            'QvbPVM6BN7eKe+/DCNRzY789Ed3Tn5uvvAEAyttQzItLzIGuH7QEIbtzFavL70x+fXj6fjfd'
            '+TheN9Vq782/bnTvSuFlKFYBGczNgXZDwMWpz/Z/u76VP6J9YE2JJnj/0mOfqHJ3celgQlqe'
            'PjkzdY7L/zXR+NAxvLOtaLPVqylrbGMl28FCuabIgyazWx7vYQ+7jH8BXoBTHOo8AUgAAAAA'
            'SUVORK5CYII='
        ),
    },
    'dot_dead': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABq0lEQVR42rVTv0scQRR+783N'
            'ZW5vuauCxEqUNNrbpUoREkM6N1Uw2pkigWBjk3EKC0vxUNIFRIQ9SBUSmyAkBFJIkkatRP8E'
            'uR9md5mZl+bW884cXCC+auY9vsf3ffMNwE0WMyMz4z8DtdYUx7G4vDOT1kxDg/NzLd4Ptz9+'
            'r/xtlhf2U0ZEXn/3fkKp6qpz/h4ACyHkQfui+eb1wpMfWmsyxvgcQ/3bN3c+jMti5estFTwF'
            'hFEAHJFFORME4Zetnb1pY4yfne3Ku1xwNDWFiMjOibUgKN9pNs5TZy07Z7ndamZSyrJzvAEA'
            'ODl5yD0Scuq1WhxytXJSEOK2tRYQMZfYAbATFu4uzj88y6X0mOKqISGw4IEWIzmRFa52CgAA'
            'iMhaM716ho3a9t6BUsGDdquRAUCxw9CqUkkmv5PjEZWedhj7Hg9gBQCAkbxfTtPkIiiHxXyk'
            'VEkyA7B3S1EUuXq9TtdMNIhe6xV8MffoZ5ak962134goIaTMef8rabcev3w+80lrTVEUuaGC'
            'tLW7P/Z29/NEdzZ0Gpn6/8DVaA9M4iA2xhjuPuV/rj/DjMPGTFcjZAAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACBUlEQVR42t1UPYtTQRQ9d+a9'
            'bDb7svGDRUsRCzv9CVr4VYhVphIrYVW00R8wTGe7yyrouopZbQbBRTCslQF/ggQsxI9KC8Gk'
            'SDZ5eXOvhYmE3Zf4VemFKe69cw+Hc88M8F+EiJCI0F8Dee+1taJGubVWee/1H4GNAy2t1+cf'
            'PH25a5zxpLnchhVRjoiXavWzxULxSgjZUQi0jnRzkIX7V8+fXLfWKuccb59VecwcES/Xnrty'
            'Mv9MR9FpItoPRQtKR8eSpFxbqW2uOufYWqumMvTea2NMuP3oxZliaa6+1e1kwgwBhroRg4Qr'
            'lT1xu9VavHbh1F3vRRtDIZdhs1kVAAgsN5hZRBggiuhHQENI9XpdBuS6916bKnicmBoX2jni'
            'exsbZUCODNI+iWDHRomg0n5fATj0qZscAJFYa2mihiGdU3n1HHcqRaInLoWIxFpRi+ZEG6Te'
            'xIUZBojzkOJCgUH0cd9s5wMg5JyTCQwb33OWW1EcK5CwCAIAGR4GMJgtJYqAO8aY1NqGHvby'
            'fWitKOeIlx/WVyu7917sbXUwSAcABFEco1RK0G5/rX95O3MOaPCQnUwzNllryTnHK483L8e6'
            'cCnLssOAKB1F70IItYW4ddOYKkMAEMlPX8po6zS8vPbk1cEUQX9+Le+dO56Nzcpvfw47a6Kn'
            'EfmVL4lGPtuu178Z3wC+h+4xkZnXGAAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACi0lEQVR42u1VPWhTURQ+5777'
            'XpK+Jg0FqQ4K1p9CcXFSkIKZFEVQUERQMVjooKiT4nRyEVwlEJWgpUPpYFCsUIu6JMXFoZOj'
            'gg4dhAqSn6Z9eT/3OJhirC9pKnXSb7uX98453/m+cy7Af2wmmBmZGTc7LhIVZWtgZv7t7o8r'
            'bj1nJ2cT9yaKydY7IhIdq+sUHBGZiOS2oZExBj6rtd4LgEIY+AlQvKgufc7dGh2tEZFQSumw'
            'OKHZiUggIucKM1sHhkZKMdvOSWmOCGEMCIFbDEMe6In13E32Dr7Ljs8OK6V0OyaiHatsdjYC'
            'jnzeY9uHqpWy6zhO4Pse+77PruPoaqXsStMalhE586jwqj+spaEJiIqGUkrLfuNyvC95sFYp'
            'u4hoIYKBTQCiQERruV5ze+OJnY0G31ZK6UymZHTBoKSb1Zz3PFcDoNFWQES5slJnBjydz8+b'
            'SqX8tbqKtcIqpfTj6ek4IOz2XFcAcCeXoO95CAzbIbK4o6kfrity4NqCmQ0A7tbQwkU2urLp'
            'qj1zk6/nI9Ho/objMAC3a5M2pMTA877YQXRXOp1ymjG5LYNVoZjhmWVFBLMO2s+KDmIxGxnh'
            'ZTqdcoiKEtbQDklwOCAioTG4v1SrfLB74xYzuwCgmz8zM7Nm9iLRmLlcX/omJN75YdGSXtdF'
            'iMgAANcvHKtC4J30XPdjvC9pSWkKREQAQGmamEj0max5UXuNU1fOHV3IZADDpjm0t3Nzc0xE'
            '4uaNsa+pI8enUFgCWA9o5jgAgkBcCPzgiePWL167dOL9mULBeHB1n97wsmsd/3x+3hx/+nbw'
            '4dSbPRMTxejPbzrauLuN2hTvFxQKbKy3STeaColIEJGAv/Do/MP4DrcbOu2FWb/uAAAAAElF'
            'TkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADJUlEQVR42u1WTWhcVRg9373v'
            'zUzNvJkM2ICiK8GFBcVdBRERihJd2MWMCG2suPCHYBFxfd9btls1EKjYNk0XLy5ciDUEibpo'
            'XRXdm2UxWk06L2Mznbn3HhczKSF2JvPapiDkLB/33u98557vvAvsYx//Z5AUkvJAixpDZcxy'
            '8N/vy0GapnpPi+8sMJsuVWfmv6ntJIgcqoy4kNJfypmLS8+KqCl6/wLpHweolNbXQPnZeTc/'
            'fezln7auR0R4HwhQSCCOY5l48vnTgVYfhcWSsp0OnLMAAKUDhGEIZy2ss+dW/16bTqYbrVFI'
            '7EZA6mmqnqrXOTG/+FW5Uju60Vz3JL0IFNnbLwKC8IRIpTquWxvZlcjzyMrK5c04jjmMhBpW'
            'vZ6maqHRcA/PfXc6qtSOZjfWOgBERAJAlPQBiIJIIAKdNdc75ajy3A36s0mS+Dge3qQMc3uS'
            'iP/87LdP62LxV+esJalH9E33obFy2Mqakx+eePVSmqa60Wi4nAr8oADAa/VOsVQCvc9lWpIU'
            'rd8FgIW7UEAAAhB+Nrf4S6FYfKZzq+13u7JtAcUgDMV27R9t/PnEJ1NT/wwypBpwAADh7Gxa'
            'BfxjznaRJ/FEBM5aiOBgWdceBXpTlNuEhYmDAqh7iVqhD4bWUIM6AIATr7/YBLmqdIBRQmW7'
            'glprAFjrgr/3FWAeBWjMctAvejkMQ4L0ORr3YaFIQK6ePD6ZGUM1qIGB8hw6dJ09N9ovnXMC'
            'kVzCax2IePvF9onKnYT1eqoXFhru03OX5irjtWNZc70jIoVhezx9N4qqYWsj+/GvlVdeAmIk'
            'SeLvKgnTtO6NoWqLeq+1kV2JquMFkJakY29U2J86knCkt+WoGrY3b/5WCsI3kgT3/jPamt9T'
            'Z76OogNjZ4qlUgMAOp1b8M7dNlxYKEJrjfbm5vc3m2tvffx+45oxRg3rfuRk2x4iMxeWXpNA'
            '3qblYcJNkFBKqeui9VXSX/jgzSMXe1G+e/Ec0dojEcexbB16/vziWFYqPFJwVh2oRqvHJw9n'
            'dyK8J6+iOz29jKHa8yfZTkWMMcoYox74w3Qf+7if+BeMNJh8vRQRgAAAAABJRU5ErkJggg=='
        ),
    },
    'moon': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABy0lEQVR42p1TPW8TQRB9s7t3'
            'PiehjZQ2DQhKfsCJIjiigShZEqQUVAYcUdHQra6jowNxFMFV5IQGCYpYNP4BVAgRCVFRRHIR'
            'FEj8dd4ZCtvBjpKL4HWzM+9J8/YNcAbi2BnnnMJ/gAChUWGt1RcRzCQZAhBurT2+2+9nN36C'
            'nwL4NezLWQLqL9nRwvqT6dJqZSuMpmpEtPdxJz2MY6fPI58IOOcISJi6rc0omllrHR3ud6Za'
            'rwCg0Uh83goqjp1JkoRLy5XbQRDaXrftCfStUa12hkZKrsDs7LXBAPF9ERECNED+H1wfoLTy'
            '8Ksy5oqwwLPf70235xvVajfPwHETT/SEOQvDwlzhd2ERgJTLZZO7grXbo7/eU0qLkAgzizLB'
            's9hWZtI0za6Xy4G1Vg89oYkcNJtfBg+i3hDhDgmR930OguBy0fsPN1cfrdfTlz8+5XngnFNJ'
            'kvDCyoO3xeKl5W77OBMSMSYI2XNTRF6z79e1idos+nt95/nBKHg0GaSjos7am8aEVkTAvg+l'
            'DIJCBGaPXud422i/8X5r7gBIZFxgLMrAot1YIkX3ROQqRIQUfWZIbbf24t3p2dxjOmdlujAc'
            '1lo9fomn63H8ATUbxid6gBFwAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACO0lEQVR42q1Uv2tTURT+zr33'
            'vaSQOeBUdZIIIu0fkCKYFJyEPitZKhVMA4Furs+7urioHfy5CQ2OHYIIzaR26CDkCQ6Km1RH'
            'bX68e89xSGOLBPMC/aZ7uYdzzznfdz5gKoRwGoiiSOPUEMdqfKyu1s+evM8KGre4vLJx81pt'
            'c78aNTYBUNaKT86H4jgmAHj/6eBJfq6w3j/89bnd2roAyDhUpiVUx13GZK3ld93vz8Mgv+7S'
            'ITPLIwBSLt/TWZIBgBkRsK2tveGXVxqRyefXBoPeUCsTisYeABSLiWSdmQGAUqkrAIgJd9l7'
            'hsAwOyion6P3UuaEKo5jZa3l6mp9noDL3qWKiIhIQTAszMqqSpKEAICZzmtjjIgwIN4EIUiC'
            'S4DQ7i4yy2ZioIBIRABwDSCZqcLxfJSSL945R0SKAJUOB2xMWK1cv7Pc6VgXRVGYWYdHc5RK'
            '1NgzJlhwLhWCkFKaAPrBrn+l/fppt1yODQAsLYEBwFrLE1lOkosEgJXgvtJ6m9I0BVHgvWdt'
            'giKZ3Ntq1LjdbtkdAOh0MmzKmO3KSv1lfq6wNugdpgLRAKC1ViAFYb9DkG0n9NFoMgUfdlut'
            'B72pq/chOXhmwvwtZg/vHATsASAIctqYACyMYb//Iui55uLimb61VsabRBPMAQBJJdqoaWWa'
            'LLyglc6NpOV/k9L77P1Wu/X41TRzwL/tA8DVqHlOKZk/0uq3N62HX4+NdwZJHdnVpA//a2U0'
            '3Wvjv9tUKpVkklRO4g8rJP60PGGsjwAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACp0lEQVR42sVVv2sUQRT+3szu'
            '3l7iD4TcqYWFpIuWFiLCXXMxqAiCGxAPQpqYNLGQ+KPQyxaKlalECVgLDiSNRHNa5BrxLwik'
            'CIpNQDRKQpLbvZl5FpeNZ0yid0Z8zTQz733ve9/7Bvj/wZTLlRyAaddTB0Eg/xXsDbSne/oz'
            '5y5fGzoTDF4AgFKpJJpJ5GxFCUAcBIFcQuamdN1hY0y7gT0GgMKwOaTiV+SEQrHYvkTZKdfz'
            '7kkhD2odj7xR4x9zuZIEQtsSFQAoCAIBAEvoeOml/EIcRTWAVxh+Z1mNfU1abKmDIHgulFLm'
            'G3fcSPlthai6VnUc1wV4tqzGFpm56eSNBUipXtMT9GcE0UgcVS2BJAkCg+YBUD4/2pKiBADU'
            'uQUs++ddzzvAbCyornsC6VaQbz1kwqkkGYOImcHMRwAgn4dtuUDymICjzEwMIjDIGgOwPZ7r'
            '6/PDMLSbRNGSTH80QxDGGuOm/EP+arq7kcqmC8zM1E8G3hMRE3iDc2YGg+5sI+0mO2C8bUxA'
            'gNQ6Np6XOtEdXL1bqYR6YGDAQRN2QQ0n9wT9GUZ6joj2M9sNAAwY1/WkrsXXp9Xjh+t0Odns'
            'LHd1dTEAhGHIW6mNGhZNKtVrCpeGbqfTbfer1ZWYQF7DUIwjHamNHkdNj05Pji/8pVWkC1G0'
            'GhPgAkTr87Beyhe6Fn9h0ATIvoKuzblyTyrm5Q9l9XQxYWO7gREAFIrFNhHvm/A8v7sWR2A2'
            'OtkNgA2BPOm4EEJACImoulZ2HX3lxbPDi8DPVNFOdr0sOm4R5LB0nGyiqMawRi8w7KO99vMD'
            'pZTZjH4nyW1cLFwczLqec9aCT1rLnQAgBM0L0LtarKdeTz75tPnNrn6Zv7vzB0vDlMvVnTSx'
            'lGQxK5VRA1DLRrgr8R2sNx9H1TrQegAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADyklEQVR42u1XTWhcVRg95953'
            'Z5xgxUUZLdWuJYpCo0URnKHaxBIr1PBScFnrNBEsiOD2dbaKC4OimeKi2z5MEC0xxQZH6Ubs'
            'oqUUQRBTEFs3Sqgz8959934u0tEkff2ZzkQXeuFt3uXd73znO9+53wP+60v3/EUUqQqqenm5'
            'Kf8o0jAMdRRF6t9giWsDjx6YfvD5A9OvPBfWdnT3+zr8VnSjXvcAsDec2i1QrwfG7LU2XeoM'
            'tV4qt1o2jmMP4I7LEdw4dqTq9bp/MgxL96rye6R6VesA1ia/d9LWy834eAeIVD/BbyLCSDWb'
            'dT+2v7ZtKLhn0ZjCPmuTVClN77J3Ts99/EWlEgXLy3XXb33zGGAYXiTwRmmFyWc6KIwkSTsl'
            'aLLM2sDxOABWq/DNZv8CC3LUruI4dqMT0zPFUmkk6bQsgEAbQ2ft+ZNzH/4oIiTpB6FwtbHV'
            '4jh2eyZrzwQFcyhN2hlJQ8IrpSDEBQCoVo/qQbVYbl9T1FuKStbriyDk0qB7fC0AFcexGw8P'
            'bye529qUANdl6j2yTQNQqayajQUrxhRKAu/W+4SA5NZ+jefWJfB4DFDgGv4FpIiA5EMApFqF'
            '3zwA5H0bvYWAclkGEdn54sGDW+qr7shNE2GeLr04VygWt6YrhfFrJdObA0DkSn5yhPcennwT'
            'AMrlh2UQLKicN+cAD9lwOAGdZakrFIqPj4a1WhxPupFaLej7qt0Axo+Hh7dnVD9AWAJkY5ZC'
            'UkAmPs2eOjU/e26kVjNnGw07CAZ8GIb6ZDz7s4gsGVMQQNx1WvAeBEu6ECzsmZx65GyjYSuV'
            'KAjD8I40kUuh0L/txY/nlZikci7zOgi2aQm+Hgtfm1qM6ye6211xlssXBQCGh4flWtfc3kDS'
            'vQ9GJ6aPFUulQ0mnZUma67UqXmmtlNJwLptXUO8unHj/zCAmIoZhqIAHCitMvjGmOJIm7VwQ'
            'EBEBxBSKyjsHEf8tRJpecEG8+8mUhrakHXvly08++A4QApTbKYHE8bAA9fbY/to+R35avKv0'
            'RNJpexBCUP0FnCQBWps6AkrrYBeV2qUBGFNE0r56UUk2sRr8KPOmpxsYUd1HUaQW5xu//OZ/'
            'rVibHguMUcYUNUkK4ADJug8hAohzLoOIh3dOOp0/ZmVF7zw11/h+FW++DnobShkcAeVZrc3d'
            '5NqECBGBc/YqhKcp2cxC/NHSxjN6B/D3WM6ukl8Ij+yw8E+D7lER3L9aCVyG6PMG6szn8cyl'
            'NUOt9Du09vxjEkWR6sUTevfyKFKVr/K106zC34zu/1fe+hP+lbswK9mzsAAAAABJRU5ErkJg'
            'gg=='
        ),
    },
    'moon@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABzklEQVR42pVTwWoTURQ9973J'
            'mDZJUylE0oCQlUHqRvIBcedORRQEQf/AjQvBRbb+gxt34ujGhRs3ky4bUxGTQCXoUEobsRKr'
            'm0xn3rzjwo7Ekib17g73nffOuec+YEr5vu+QVPjfIikkJcWe5+l5HGeSLCIEgI+D4e3w8PCK'
            'CpNHJH8BQNo78eUmqT4Mh7n3W7vP935atvvbD1I7p5GuAKDd3/Z2RoYb3WAvCIJsevksrvJ9'
            '3xER+67/5VqhULh18GOUKFGDarUaklQzpQNQjUaDAEDR921iCVCLIDnt4JWIJEc+asYYMcYg'
            'sUnN94PsHwdzLEwCEUFsTLy0tFxeWMFVEeHmJmYOUZHUR+ytjJshAMZxRNd1n/i9Xr5el7jT'
            'YcbzPE1SHVfktFotAQBh8kwrfR2khGFo8/nCBYnOvml3B3frl2TnJAWSxigidqMXvCqVyjf3'
            '97/GtGAut+hGUfTNWj5N4vjtYr4wlvH489ra+VG6eOkM2CTVmZXsvYPR95fF4nKmWCy6xhhk'
            'swulcqXy+Nzq6noUhQ9DR6tms6n+UXB8lTufdm+4St+JE3MRJLXjdG1iX1yuVV5P8Dj3M03r'
            'A7NjTQ/qv+lMwZP1G+otA3TkAFuzAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACS0lEQVR42q1Uz0tUURg93713'
            '3jjvWY6MaC0ya5OUhQVtWtmqoE0bQdwItYkI2rV9+kdEqyBXweyl5ROCCjEVG7UQkpkWUSoj'
            '1TjO+3FPCx0YzB8z4Vnd1fnOOd93D3AMSApOAiQ1Tgq+T1V/v19Z6/N9X/2vKqlbnFkujayU'
            'tuZmPhWfkpR8q4r3yJRPqtnl4svSZsiPK9++NAxpKkvT8BYRsR8W11515HJjlcofG0fRcxFh'
            'QBoAcdOEJLWIJLNLxeHT2c6x8lY5dBzHoZEZAFgH2KxTBQDj4+Pcs/YsDEML0oS1GlIpdwMA'
            'hlsgNCSViNj7I4/6IDJY3a4oAaiNQVTbbm91saoedpLULmYyriFpIZJ4XjuUUtdIyvT0tGrJ'
            '8kEbT6xFEttRESGGhlpSSADQOv21Wt2OlVIKgKr8/mU9z7vzbmH17m2RuFAoOE0Rioj1fV8N'
            '9p8pglzIuK4VwEIEcRLTc09Nvp1fvTIwMBAGQWCCIDAkFckD3cn+s+nIdubLW+VIgBRpbVub'
            'q6xNfpDJw+uXzk0dp1AaclP1w+7u6Rnb2FiPQGqScNJppZVGHMdTEJuPonjRaGVqnizd6u2t'
            'HrYUklRvrvY9KG9uvspmO1Ou6ymttYrCWrKzU00ymcy9XK57squre55Uj52fWvxd6/KPwsbu'
            'ExHOFkqjKSf1JE6SG07aSYNAFIUVo81cLQpf3Lzc+/pIy/vra2JCLAAsfP5+gRrnAUASFAf7'
            'z67Vh4tI0z8I+d385KAbParKpIlaa8yIIrvKD8NfaJ1BwaYLSYMAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACyklEQVR42sVVTU9TQRQ9d+a1'
            'lldoCwF0ocavFUJiIgvFzWMhC2PcwcY/oBs2xigLpSvjyp0b/4BJm+CCBD82JSQQU0PDlwYI'
            'WIgkEKSF2hZK+2auC/pIRVRaIM7qJfPmnnvPmXMG+N+LmSkSYYOZ6TiKy2Pr2vkeGIo1TC8m'
            '70enFu8U90Q5tYz9ihMRh0IheaHl+iPT9HbntnNeAeMyM1MwGDxc58xMY2PL3tj00vvZpRTP'
            'LWd4ZGzuHgBEIhGj3JqipDqFw2EBQNiuwpsan68jnf5RSCYTG766+hAzk2VZ6tCCRifiPV9X'
            'Njk6ubD1Ob7Gn6YWh/fqUvYERd7VUGy2QRjyYSq1riFIGoYBEjQPZhocHJQVAziHPW7XbZ/P'
            'X1soFDQBVAS3QcSVMvPLlRMk2nhnHICZlFIA4wwAWJalKwZwDjPjvFKKwEwgonwhD6VVcyQe'
            '9xCRrkSHv5lGFLa3lc8fOOXNio5SKivRQAAAEeJSSt7lnAhaKxD4yX4uL3sCzXqEiIh5V1O5'
            'mc2qGn+gNTq18LS9vd0eHYXR29t74Lig0ngYis02mB7PjJTSb9v2bgMEKLO6Wm5ltx5cbTr9'
            'wnG1ZVkMwOmGaZ/bRqVGIyIVnYj31DeefLb2fTVPgtzFPUghVJXplbnc1iut7WBr07nlA0/g'
            'REUoHBadnZ0Y/fLtbaCu9mYymciD4SqhTfv8AbGZTScA6mMS72y7MFPjrTqhM7mF5uazSYeN'
            '3wFKBBwfXzG1R/X5A7UdqY112LZtO95ghiJBbtP0wnC54Ha7kUysfeBs9m5//+tkMBjkPwLs'
            'jeuLLW2PDSm6Paa3EcxQaifrhBDQzMhv55aV0i/nJ0eed3V1qb3d7wtQCgIAw2NzjdXVNbdY'
            '29dsW10EAMOQ8ySMj5lMeuDGlUure88c6ZP5r3/oII+Q42AnUhxjWpal6BBBeCTrJ/gpkSEP'
            'tKlFAAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEJElEQVR42u1XTW8bVRQ9983Y'
            'jj8TmUiA0qZIZRGkqgViRVWQwCpSF0GsUOcXlIoVLBBsnWyRkKDLsuoOjRddwA6BHaFabTBK'
            'mw8SNTRt3dJSQuIq9tix/d69LGy3Vps2STtlA281i5n3zjv33HvOAP+vPa5MRlQul7NFhP7V'
            'g13XtURE+b3vjrfo3JSIiAFgfuXW/pah46y3fkgdOlgSESIieVoAaie6iUiIiIvLN4/9unTr'
            'nB2KrjCbDypR9ZfruhbRc6pEpkN3oVAIX1q+fWb+6l258semFJdulmdnrw20AWbUcxJae+Pp'
            '4m8vX7pyZ2bldkVm5q83lktlc3HxxhQA5HI524+z7O1qns1mqVAqhUMefReJRkc31teblqUC'
            'Xs1rkcHZji7YDwCPUJjNZpXjOMbeNKf7+wdGy+X1FhHsvnCYWOu5scMHVtFWJfvOgCtiOUTm'
            '4mLp7UgkfPLevbJWpAIAdMAOqDqpBQDI5/MWAO0/A9lsuzdFPrcsW0SkWxeQUgCkBABIp33T'
            'm+oVnuM4pjBbGlIKxzyvQgCs3pdZRPst+PsA0um0AgArYN6JxRJhNmzuDyoiQASWUoOAEPJ5'
            '3wA80ECHVoI6opQCAdLTGqSNBgQjAEk6Lew7A/dvJfSiiLRv3T0fUI2tLbDwm0tLa3EiYr/M'
            'aFeTjIio1WqZRKJ/sCL193o6wUcAXWWT3KVOzR8CAa01iPnTjmZkN2a25xII+DIzQx7d3KrV'
            'PBPvH0hdmFs9RUSmWCzavgHI5/MMAKZlTVerm3VlKQu9Quy8X/Oq3NcX/urC/OqRVCrVKhYl'
            '4FsecF3XchzHzCzc+D6eSExUK5vm4WkpIhwKhZQI7jRr3vGx119dyOVy9tramjiOY54NQM8o'
            'jkbC01v1uhaRR2hmZg6Hw4pZyprNR6mRfW7XyLriXFtLy4kTwCQgU0/wDdouerVZuPZNMjl4'
            'cn3j71bHDx5yTeZAIKiCwRAajeY5gnz5xsjQ+WeOZB07VvuOHg2GPPo5nugfLZfXHwNCBIDE'
            '4wnVaDZgtJ5h4WkYLDCb6wPJF+LV6r27o68dKD4uuqltel4WFxdlfHi4XvUq79c875dkcjAg'
            'Iiwi5oFDtecDEalKZdM0Gw0JhkJj0Wj8s2g8dnZoeHi6Vqt+IS2uighNTk7SnkJpRkRNEXGh'
            'UAhHkq98bQftDy3bhletgpkNUW+ntkeCiNiRSBTGaBHhM7d/v/zJxMRE40nB9bF9PEXEmYyo'
            '8XGqAzhVXL75ra3Nx8qy3o3F4jGlFLpkEBGYGbV6raq1/lGzPp0a2f9T12VpLyLcKZYvXN0Y'
            'Nrr5loY+zIZfAgBlqT9t2HOWHTx/6GCy1PlOAZBniexP9WMiIsp13V37xK5HaXfIZDIZ1c4O'
            'aQDdXNB+zufz7FdW/O+sfwCTHz7zlSqOaQAAAABJRU5ErkJggg=='
        ),
    },
    'sun': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACT0lEQVR42n2TsWtTURTGf+fm'
            'tsnLTSsW2uIgQgURQSiUutY6OymIo0VsN/8Bldfg0kUEN1PSYBdBV3crTiJCdShS6KAgSguW'
            'NO+9pHnv3eMQI9FKz3bhO9893/nOBwOlLygMvtv14lRr1U0CKAiAhhiOKw0xfVC05t7FdbcC'
            'oK+xqj2SwfrDpuu4pF6ZkyqeZVRBUE4JjCkIl/EiaLM2cu4vgv7Y0aGbDcbYiBrlB9SwBlRz'
            'bmVeHhtQXmKTRvle4PxW51mPREOMkRvkGmJG7sQb8b5/YFSuyhLp+0WGKiV2iyUfvF9kaHd3'
            'fNgY7mZdDYtBa0dDjFTxoiCEFDaA+SoZQKdROW+sPh8qyDRAmuumx9xMEvtjbGm/qS8oMI4w'
            'T35kKdo4U4ryvQ+VE+ZCfKAZgBsVGzf9lsuTaVkiHcRLslY6jdhHQUWLB02zUpI8GQ7MZtzW'
            'TAQLoErmArHdjp/pImllVBaSlnZ9xuMjnqb5UasG/ksRJlCuqDJvjXVHJbzGxjvlj+5/Egrj'
            'M7LwpfO3jSAaYvt27m+fdLZYuJZ2dNMFYl0gNu3opi2Y6/3mwWMzAgp4gKRRvlcuHW43m6Vv'
            'n97Gl7q5nyHTi5/expdKC9HnZM29i9bK96Xaw/cm+O3nYXvkrB2Wqvc8mZjY687WSA87ph11'
            'mJitkepThrzoK3fSPGytustSxf+bHfpnqtqTltRdLaq7rwrSz0FSr8zpOq7fYwcJTiy2tlUR'
            'NjACWQw/Eb4LqC5jNETkdvTm2CQORre16ibb9eLUcZH/BWZ9G2ncKGCQAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACwUlEQVR42rWUz2sUZxjHP8/s'
            '7E7yvpMKPUQigpD2FqiU9iD00OhBi141/4DVfyBNoJculF4M7R+QZjfZEAkmXiTIQnMS8aII'
            'EiGFngoiYtNDo7sz+3P26WFm1tkxwUv7Xmbe5/2+z/v8+D5f+D+XKqLbFJKtpPZm1TwMKuZn'
            'gMw5uk1B9R0OwM1uRFAgUkVERuyfCfwNwH7sIMFE+aCc9DCJ5Gx73c4njjWHcwA4FWNF0Pa6'
            'nW9WzdmsjzjCuzhAhHLRm3KWgpqdNJPBDzwmYgZtvR1c6kfuP7pNYX8f0TpeeGB/9Kacxf6L'
            'aBHYG/oY1qMcRxCs2iXd8TWs+l+P1PcpxfS/sWJndcfXYNUuZe+ONiTThNTZ4bL3SXfDv9Ou'
            'mdftmjno3rb3D1fMF1lMvoEy8sJMUp85olb1xLS4/UeekaluqKBQGhe6PQ36rcEFe6P1RMu4'
            'zAIPgBlU5ojkSPqUcYIzZstOOFebb7UjUEqy6PlWSkEweGKnw6/kPP383bi7FbM15sl0AQg6'
            'erP+W/j88jfmr6IrH/f6IDJMSeMUiMb7nO4Ueh95JfengaLtDi/tt+F3bv6FYgHlGtA4otDv'
            'wnACV0WiwgmEWVVQ4Y+RYuYmxglXbd34cqnZ1K4jScpKz4xRbHX0d+OHn3ONXsLZHLHLOFrG'
            'UcXRMq4IA1X9vtvR0DdSSsF2TIoDBEeYlzm6CfeOmeNMtI0VOwvw5tfxc70N+6hVs53Wmu33'
            'NuyzNxVzBaCxFmOyU/JeZ7PETp0C6KY9qZv2ZDnBNNY+QOxUQZoVs6C7ExrU7C2t42mZkipy'
            'uOJ9GlTGvwTQZYpaxwtq9pbuTmizYhbyKvSeOAzty/G4NavmXlA1jXxWx4pD2in/ergH7CXS'
            'pLyK7Q5EOipVogoiwS856RvNPRXYIRVm4q8qf6ryPK+dRwnsf77+BesZU2ioXGBdAAAAAElF'
            'TkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADWklEQVR42r2VTWhcVRTHf+d9'
            '5DHvzjQZaqVapQtXEkRoBUGo4MKu3BQkCJJurHQtXUS7mZmdO9chTTud6UKC4MZVsihUEARp'
            'kZCFC6UgqaVfY5i5M5n3dVzMR16SSYyLeODyeOeej3vO/Z//hWMWmaRUEAEFUEVEUF15rdBp'
            't75xlJa5Yr/K+eten7w4+4LrwFB1T3LbDkwgVxH9/Mg+kxKIDE4hglYquf3I0W5fLfA8b1+p'
            '4OR99sbzxqeo4DCLdDum5nr63vNe96MzV+lWqzjslO4O18hHpEa2uUh4shD+kCbyU1i0FTZQ'
            'qZHtSgBAEU/b+n5wyr1Qfmy+1wbzVO0zXcGFVi/9u/T2lBslg39gA9WGebmX0gxOOR/YR6lH'
            'EQ+ImdRHBdlcJOzeCld1raSdm+F1rexvY77qzs3wuq6VtHsrXN1cJFSQSXcx7ifAi8Xy9HYj'
            'XNAGBsAuheejprm9XQ/Xe/VwPb5j6nYpPA+gDcx2I1x4sViezsfYB9MRzEawHOnbN8wnQUDT'
            'nxJP44FafCGONOn3mS9dsd/uQpOgechOnoMVXDYQ+3r4lj8lv2iGk2TEuQtOPQdfHLI40nfM'
            'n911ZlGZI/1XmI5Lq5GIw7WpQJwkIxbwBZzh8pOMeCoQRxyuSY3koDgeQHvZfF0s8rHtaCbg'
            'bLX9i7D1B3Aui1Xz0MyJO9w7B7DVnj5rl+NVhcwUxel0+K70mf1yBNMZkDNAquCKl3n/mXO8'
            'zNNkEAPEBZ0ZV1As2S+gvBAlUAYotXpDv/uOL28SaTKhnanji0+k9wFOFNoPaZVPtwAjUCy1'
            'ov/lkr0RRMfArCI7ht0H7Rvm0yCgaQri52Dq7MC0+2AX3VSHkQT2sethgxbfMfVePVzfrofr'
            'UdPcPuqgHTtVyK7y3sW3f4Vr5lX3Qu9xtlpwmed3+4zZgd12OzgbpVPeiZn2QyBlA+UN81Iv'
            'pVk47Vy0j9IfzSvdD/mZeMSmu0/XIRGRe/2n6d1WZC/JZfsEQOZIZY40w1113exXWuWCzJFS'
            'Bblsn7Qie6n/NL0rIvfoHDx0B5HfuEq7HP7WWTYdHfZbFakc0sL970GesAbfbA+UT4aBGJxs'
            'rKvVyPb46KEJxmw44flDZcn2tVwslfqwdTSf45Z/ADHZzxSFTSUxAAAAAElFTkSuQmCC'
        ),
        32: (
            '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'
        ),
    },
    'clear': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACG0lEQVR42q1Tu05UURRda5+Z'
            '+5hJGHmIhTH+AIVKsLBxQkG0opJSan7AwubmNhZSUkCmw4RGeh0MMaAWGoKVP2B4DAkgM0Tm'
            '3svcc7YFTjIMWumqzmOtvdfJXgf4R7C7iKJINjYg3X2lshOmfqUIAEHW6rRat5LuXbUKF8ex'
            'u1SgH1NP5l4WCt5TAMjz81fvVhef/dlBFAni2D2amZsoFIN7nSyxAKCUMUPeBACrukd13wCg'
            '6Icm76Rf668XtxBFUhhvNMw24FS1qornEPjqWDBE4tSdqwJG6FllSNFcFZmqvgCwNd5oGNmu'
            '1TpRFMna6tJ8miWTpDkjeXKWpB1rnaiq/GwnHRInpDlLs2RybXVpPooi2a7VOtL7HpG8CdUR'
            '6+zoxN2x4cHBgaEg8Ice3L8zDHBUnRsRyZuXNAAQx7ECgPHCYyEOkzTT6cdVd+P6sAZ+UWem'
            'p5y1VkEcGi887tV0HSgA1FcWTlV5ZMQwSVJY56gKttsJKEIqj+orC6e9GunNwcVceEARGCPa'
            'nbExoqRAwYNL3N4C3RCR2CcJa1VVf7dSVZKAuP1eLgAU+oMhgl1VaLkc6kVnolwuKQCFcvcK'
            'v//A5XbP9z2+//CZxz+azLJzvl3/RGMMCd3r519xkOd2xws9rG9+Ed/3QBJv1j/KQKUCl9md'
            'v36mLh7OzgZBO7wdBiVN0jYB4FqlpM1Wm2kp+b65vJzif+IXgHX/VmGKpDsAAAAASUVORK5C'
            'YII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACvklEQVR42r1VTYtURxQ951b1'
            'e909PQ5KFGetZMj8gsTNuJD5AzpmK7hRySKQjSDY9C4EhAERjBsRXAgKuhQFmd5oNlkmIuhC'
            'dGxpPyYz0z398erVyaK7Q/ek1Z13U7fqvXPqVNWpW8QXYmmp6lsLDY76f167FgAIXys4qWbJ'
            'A0fRajVYqcxr7tCrUmcz/cUZS6IkiQxxtftx/t3CQoPPns0LWEO9Xg9TCafF8okzz81srxQF'
            'gKXMfXvv3pUPn1PI0Z4snzjzs/eF/VneN5NRFCHOgBqbmG0KMTKq4JIYQvbuwZ2rq6OPfhf/'
            'WUmHKWyCMIICETTGR8qDJIUoaQ7gcwCr/1tytVq1xy9aJR+63xE8H/IggvTOmOUCEFFwDiGP'
            'EiTvPPvQr/TFp0cOVTq1Wi0CwITChzcvtY/9eLaduuR4gQZJaHd6KJdSkB7tThfFNIF3DgDg'
            's+7F+7cutY9Uqzbi+C+p1WoCQB/9+5BlG/1+lqeJCz+dXsmTxOW9Xi8/d+p4/s2+PaGz08lD'
            '1t8yuI8AOMROEg5Dnea+DRL/CHBJktjy0R9cmiQOkDu29L2b2zPrIuSM3IoH3cZuk48TShLr'
            '9VoA1DQjIGm71YY0wGy32shDlNEA4cP9y5d7u20zofDkyds2OCm+MTMA0LAd/GwGM4gkRDRH'
            'hzmucoKw2fyLABCllyA/cWEp0kDwLQCsrU1y2DSIyNejPMaI8VxDs5FoTMPa9EGuKwpGYrYy'
            'A3Jg19nKDJwZIIHm3kzDTvjwwIG/NVS4LsW828v0YO1J6PX6IImH9T+wubWdmxEKofFFwsXF'
            'xcG2xdAsFFKX5XJXrt9BuVREWizh6o27KKYFXyqXsbPTej8u4lPVhgC0snKusgX9BrLsnVPI'
            'AxWBgvcKMRARyBgvPLr9+7qkwc3+KgV2d+n/HLBer+XTnoJ/AfkYRvOqwxsNAAAAAElFTkSu'
            'QmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADN0lEQVR42s2VT2gdVRTGf+fO'
            'zJ1MX6kY09TiRlBQUjcudSeSZuXGILoIuHBhUBCkC6EgjyAUXARBUOLChZCFInHjKg1CV7p0'
            'Y0NFpSItSRN9MTWPl3kzcz8Xb97rS0zS50rParjnzzfnu9+5xxjNrNls2vDBwsKCAPFfm43g'
            '18WXXhtP0zPjeZ4DkKYpeX63dfXLT1v9mFEBDlCxvk48NUX57fWtK6dPP/BOnrdrgAZ7e7vv'
            'P3th8nI/5jjqbJQ2L744P5tk2atlt1MBxD6Lik7ns6tfLa2MRFGz2XQLCwvh+dn5p30SL1ZV'
            'JSAxIRkG6pqsO/gdgUwezN+LoYiiyLpFeemblaXv+zXjHhXrBhA5TSQ+fU75PqqqEusTbAYy'
            'abhtkyFhYAKLojjxKVVVTAzXPEDR9PRcw86dOW+dcN4l8UxVVTJk4GqkUCO4muWAMEVRZKEo'
            'V5W5Dd25u7G2ttw+8g76cpiZfeNC5OMfFAJmRhUCIJxzAIQQACNyDkmYc1Td8qnVlY+vH5bU'
            'AYBms+kAvrux9QilfjRnaQhSNubNzOjs92SajaVIorPflXNmCsqJ7Ylnnpy8XSspHCtTQNNz'
            'lxqWt39O4uTh31s7ent+zibPPsS7Vz4C4L3Lb7K1/QcfLC1rYvxBK8piU2nj8bXlxfbhuXBH'
            'SWttebGN2HHOoSBlWUrjVIYkJNE4lZFlKQqScw7ETl38H3YYQH2aDLdp5gAUgqiqQddUVSAE'
            'AcjMYbjNIYp1EgDXrtVnpg1zDqyXYENkDr4N9WK0cSD3JICBBTYAdMJ7OfDVsaNQdC+5/qtR'
            '7KTY4zuwcKs3ByCJMNRKqC/bDBQCWLh1XJn48MHk5Ho9o9GmJBTk0sSTpT3tA2RpSpp4FOQk'
            'EYg2h3NPBJiamlLPEbbLssD7xG7+dlu7f+0RxxEAN366SWtnF+8TK8uCmLA9nHu/hWOAXnjl'
            'rXPdsvuLuahRFAWS8D4BoNstMDOSJEGhavvYP/b15x/eOWr5HHsHxVn9CbTMjDiOgvfJYNC8'
            'T4jjKFhPr6069t+vzJmXX380jcfSvJsf6U99Sl7u56tffPLr/3Pp95+N+9nw63nY/gZ+GZiL'
            'PGt8WgAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEDElEQVR42tVXz4scVRD+vuof'
            'szO6G2JCQFQCipfV+2y8JJfgIjkJI4IIESEQjZf8ARn25ikXRUjuXhzwFGQ9zkH8cRGSdckh'
            'EkxInB1sN7Puzo/u96o8TPc6m0yS7YmgedCX6npf1at69VU94D9enGVPs9mcum9lZcUAGJ6m'
            'VToCp06dqWUHqi8hHe39EVcQ9Qa3r1y53C+DJ49xbvdrNBoBAKa1oB6oXzPgKoA1AGsGXA3U'
            'r6W1oD6pe983dYWPcGBaLs08oqg6F5IZSOZCQxhFyLZ3ool9+7oL4X5D1VpcNAAQ9dey4fCD'
            'TJ0JjACgoJn3FPXXJnXL3gECsOX3PlnQNFsVBAsGNcuN7CoZndH+mgpmnDdauNcAjRAq/JbE'
            '0fLql59tFbamRmBONBpJeCyeq8FMp3vN6Sk1s4foC9JhHxXR6LEpcNVsoEP5fDjYqcE8/51a'
            'Cwzm+66qg1Jl+GbjzLEwql7M0pEHGJSzaj6KK4HLBue/bV3+vtQlXF5ergwGda/anZcgWArD'
            'CCRhefhFBKoKMxufIJeZKjSXmRkkCKCjYP748WZYrf4YrK6ujvbFA/V6PWu3VxzN30oHfXUu'
            '08xl3rtMh8OBJkmiw+FAvcvUuVTT0VCTJNF+f0d9rutcpumgrzR/q91ecfV6PZtma2pY2+02'
            'AODV19+gQc+KBHMkmKaZvHz0BX784bu8+3uXyZ89kuRzBw/w/Nn3ud0f8vadDuMoJCliZtsi'
            '8ac31n/qF5hlmBDz6PRAbpIECcucw+FDB3HyxBIOHzoI5zxUFc8+U8XJE0s4+uLzSNMMJI0k'
            'QG7Oo9ObmYpbrVYKIKEIYOP8O+fgvcI5h6IaVQ3eK9KsYEcDRQAgyTFY1gFrNBr5P94lCSOt'
            '4IAgkAe4YI+siAB4FwByLCsVgW53sbDQIQnC9k+vhtwBdO7DKncHxkShd2acW/K9s7fjCQdm'
            'GXLsyRw4cmTdxjDSGfcEcr+GjaCZwiCdSayZIqAqG6oKmEmJw4uqQlU2Zo7AYtH/Q7+hzjmI'
            '7LbQaV1vQmYkqc45Cf3GJFYpB/IJFwtqmwb0SAJmGJMSHyjDSVneN3oLapuTWDOloNW6tAUg'
            'EQpAmnMe2zt9OOf3ENH2Tn9MRKD9Q0KXtp6kCqzZbApAA7lhAOYqFbt+4yZOn7uA6zduIo5j'
            'hGGI7h8JTp+7gO9++Bm1WnWcDXIDYI7x8DJ65Ey4vv5aQW0dACpC75zjvd7WmPlAmBm8N9zr'
            'bUFEICJ+TL3s7MWYwYFu95d87NUkjGJRdTEZIYqKI9kuWxQyMx+HUYwsHSV7MGZ7mBgB2ltv'
            'f3Q0iONXRjoyM3s0IGkVqdCn6a/ffP3FbwXG0/40MzYa70gZ4FbrK/1fn7xYfwP4CyZseGDk'
            'zAAAAABJRU5ErkJggg=='
        ),
    },
    'clear@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACGUlEQVR42q1TTWsTURQ9976X'
            'zkyEtiRNqbiQIGSjLhTsUkZqi+g/8ge46N8QBBEXbt0468a0qLU7aUObGkgjadJJM29m7nUR'
            'RqaLutGzuotzDvfcD+AfQUWhqhxFYCACAFTW1oLlGzcrADCKf6Zpv385Z4YIQwgRyV+d2/vd'
            '7YOjYf/gaNhv73e3r+1AVZmIZOfbj0dL9cbD0XCQG1OBityzlcotAMjStEfM+3meYrneMOfD'
            'we76/TttVWXb6XQMAAGbEKIvDVtPVK2KXjrnHIgAkQUiBIZtBtEEbF4BaHc6HUNFfiKSne+H'
            'D7wF/2OSJBIEVeNSRyoKz/f0cjrNFzyPnZttrd9t7hUaLucRQ6MkSVaCoLr69ctuPZ5MapLn'
            'tb3P7brneasuSVbE0KisKQwUAGrshpLnA9/39cP7d9I7OdaLi4m+ffNamI1CdVBjNyxrGACI'
            'SAGg1WqNieiMjaEgqMJYS0RE1WoV1loC8Vmr1RqXNVy+AwAQoG+thagoVAEAuYoaawFov8y9'
            'YhBF0bwbxSkzg4iUaH5nhliZGVA9LXMBwP6ZRhjOB6l6wmx1GseaZZmqKuJ4osysAJ+UuVcN'
            'oqjYRS91CYUbm7TSaJDn+9h89oJEhFTz3lVu2aDIxPZ4Oo3xONzgLEshqni69ZxT56Cg42uf'
            'qcCnw0O/NqvcPh+PlX0iwIPMZrq0uEi//LT7pNmc4X/iN388FEYtpqiGAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAC0UlEQVR42r2Vz24bVRTGv+/c'
            '8TjjxDVZVGKBRCqhoIiyqaXSHRMVHgHegR0SG3YVEkIVEqI73oFHANTMrmolL1BEW6Sof6Sm'
            'DXYS4z+xx56592NhO5BgwgrO6l7NnO/8zj3nnkv8i+1IUb3V4mLfbDZLksL/ZTxDs7MTpWmK'
            'VqvFQbOp1x8fJsMw+oxmCUJQEGimO4OtNzt1gE1AWZZhe3u7XCq4zO7/8mwvctF6KEuJoBrr'
            'm++90Ti6iJAABAAPdp9+Gicrl6fjiQEkCFJhNZCngQ08kRBgUlythuk471x/98qdhV50Rp38'
            'hOBbonoEjYREKymdJiMiAkBJgWCD5B6AhSCiBd0tySo/H1wri7CVrCSf55OJADCUJV00i+tL'
            'D+ecRCipJiyKye1KWX10S7IvyDCLNzdJRjLc23261bjUeKgQQCOSpIbxeARJqNVWkec5vC/h'
            'zKE36L9z4+rGw4Xv7Ej+NElitSgOh4Netyin/rDTLr+5/aU/bLd9Ph75b7/+yj95sleG4P2g'
            '3+sTOpZ0WoMzgiRBUr3efhey3ytR7CZ5bjs//eCm06kjzWV3f3T9btdV4xUnoL8eb3RJ6i81'
            'Q3SekGR5f/dZ2zl3xcy0Vq9j4bC2VodzTmZGEEebm5ycbxtbtifxMooiBFEhhNOP87XMOUBq'
            'L85+acoAkM17g8BzMwMQ/ta4guScQyAPACDLMruIcEYCvdAcdSY8/9kMAEESFvAKAJCmF6Sc'
            'ZQCAsvT7IQRAwnAwgDTLaDgcIHgPgAjUy2UwZ25KJ00FAI7cn+S5r1RipTc/LOM4hhTw/vYH'
            'uPRawxfFBKY54Rxi6XBYNOiDRy/ertdqj10UIUkSjEfzxl5dxWg0QrW6goPfXt28cXXj7veS'
            '+5j0SwkX1ar5yv7JyfA7GmvHRx0ZHWFAt3ssI2nmEAr7FQA+Wla5/2zAnh+2QPqPjmkKv+wp'
            '+AMpNWfb8qrnKQAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADUElEQVR42s1VTY8bRRB9r3o8'
            'HnvsBVZZLRaCKIpYInmFzAVuaDnlF/BLkHJd5QcgRcolfyBSDrlxys03RPaQCHaVQ4gCKMhG'
            'lpxk4/noHruLw3g2trFNbtBSX1r1quq9+mjiHY6qEgBXn0kq/uvDf8ucpJ6e/rFb39vbPR+N'
            'AAA7e3uwo9H48PCTcWWzyYesslZVqe4ZUFNVSVVvtJrR0/r8tprR01T1xqJNdQFdSjpYIaQk'
            'FrNxAPDwl99OJm8mP+RpOgOAyZuJAfSEpK9stkp0fKxy8yb9w7PnXzSj+Ps0zxSqNQpVvZKg'
            '81Anc0U9FAKGCg0rG5BFM2owzZPvvuxeeVT5DACg2y2RpFyKW+1vprMpnHNTKECW0glIaElO'
            'SACqBLTiG9ZqQdxqI7PZpSWfi3QePH4cfxR3OrnLO2E9vJ7nTpc1rUrml2SNopDOugdRGA3+'
            'TAaD671esr6LCECBn85+77aa8WkxLUAQIgIQ8LPSsRgBFPDeQ6GoBTVM0uTwq+7ls8rH2iKr'
            'VwGAk9Nfz5PEZyKmDkDzPKP3ikajAQDIsgwiRBQ1FACdzS11el52ETAv/ro2hZL04aw1JuU1'
            'SWm1d+T+vbty5/YtieOWxHFL7ty+Jffv3ZVWe0dICimvSwz9cv4rAVhWFL1eJ1HVl2IMhNQs'
            'y5CmCUiCJNI0KVmQKsZAVV/2ep1k0cdGBhVNIYeBCQBARQTGmAsjY0xZF0ADE0DI4RwsWxkA'
            'QL/fr94GRgwwHzxVXcyiago1YgBgsILdHABHR1UjDihcyWeVL0Ah/DxAhd0e4CJLP9i+Ct+2'
            'tqofvOOyA9DvzwuuL/zMAywLR3lrSpGymPPZIPXFInZrgNHRUSkKg2FROBAUZy1sll10kc0y'
            'OGtBUIrCAQyGS9jN2xT4dq66935krUUY1vnx5Sva3nkPRVEAAD797Bre/2AXRVHQWgslR4vY'
            'rR9O9YH8/Gy4n+f2WSASUwQiAufKzRyGYbkmvMfU+ySK6lc/v/rhX+s+n39IVA1KNNt/papj'
            'CQI457y1+YWNtTmcc16CAKo6jmb7r9YN2VqJqkE5OKD98cnzr+smqDuvQBgu8Degc6ibAJnJ'
            '7cEB7SL2/3OOF/7aTfd4vlo2nb8BXezNJmdWtcAAAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAERUlEQVR42tVXQW8bVRD+Zubt'
            'urHjxG0JlwQJcogqYXEqKj2AckTc+wP4C0hICCEBN06c+A1I1EjcELdWcECIHlCaSlUkBGlx'
            '5dA4TuyuY6/3vY+D7dShjuPtBTrSXkY7335vZt58s8B/bPI8MSSnxokIARAvkuXOwJ079WLp'
            'UvxKp9MB4njoTFOUy2UkB+nDq1dXu3nw9BxyJ89N0gAISuk1D2zD2ZYEvy3Bb8PZlge2UUqv'
            'nXr39DPV3AwC02rJLNNo6eWKUzOYDvn7ELC4WMaTR91oIm6uXnDzpureZ0NAZ7zbbh28n/R6'
            'BMLoZMowGIgz3p18N1cPkBQR4c7OztJhWvjBOVvyWcZn0ieSMbDzTPECICplkP8+FM05yTLf'
            'rsT9dzc2Ntrjb03NQKtVjAqX3fWXLq8gTVOICEROczab3jreh1OZJwGSiOMY+83HaDUtOrcE'
            'a2tyXD88/urx341ilmUCEOGcbp1mT2MEzjkOsrS7thYf57qGv2z9cX25Uvmy3Wl7DDs7xwUX'
            'v1ResqPDww+uvfHaz7ma8PudncJCve4pWo7jwlsLCwvQUceDgA8epvaU/sinqhBRAEQIAXFc'
            'AEXLt27dcserq/bexkZ/rgyQVBEJd+7Xr9AP7pGAijCQYmYoFkvodhN474d3QBWlUgm9Xg+D'
            'NIWaMgSKCCAWvX71yur9Mea8g4gAoF1pkkicc+pD0EKhoA8f7OqnH3+oDx/sahwX1Mz0sNXS'
            'zz/5SO9u/aYXikXNMq/OOSWRaFeas+aCniEqAIA4PjiCoGVmIEkXRWju7+Pbm1+jub8P5xxU'
            'FUnyBN/VvsFfu7uI4xgAaWaAoBXHB0eTmHOPYpJSrVZTIZpmbuyDcw6VykU450DypATLlQqi'
            'OD7xmTkI0axWq+lZ6jmzBLVaTYfM9ZGZQUYpJAnv/cmHns6AUz6aGUT0EQCMsJgrAysrKzJS'
            '/4aqApJH54XDGDZOYeVSw83N8TSri2rONYMQVZCoT2LlI3D79oiAr5PMuTkISIL09UmsXAQe'
            'b24SADzQ8Fk2//JCAKT4LIMHGpNYeRcSAEAk0d5gMACZSw50MBggkmjvuTeiG6Oqm7q9fr+X'
            'qaqAQ9+0Oz3ho5pJv9/LTN3eJFbeDBAAluJuC8CRmoEgSCLLBs9cwyzLhnUHx7pxNIqduR3p'
            '2WI2PNH6+npbgKYzB5AcDqJLswYRnXMQoLm+vt6eNQXPbayxgPy6/eePxdLi28fdxGfeW7eb'
            'oFgswWyo0CEEJEmChQsXEEWRXyiWrJs8+enN6qvvnCVC8+6EAgCi2lDVEABvZrJcuYgwMflU'
            'BcvLywghIABeVUVUG/McciaB26PgEEJzsVzWftqPzWxY0RiQiYWAo+3Rex8vlsvodNrNSYzn'
            'IrAJeAAwCV8kSa+W9XrszSooAEcySXpiEn6fxHixf81Gcqq12nygN24Me3O8ev+v7R8vNRmB'
            '+awmpQAAAABJRU5ErkJggg=='
        ),
    },
    'test': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAClElEQVR42qWT3UuTcRTHv+f3'
            'PM+cW66xuSnd6E2IlnURhBeJLxSuGUKEkjE130qi+y6f7aa/oAt7seGaGIoQlakJKdKdRaQQ'
            'jQj0JtLaNMntcT6/53ThSyOwG8/l4XzP+R7O5wC5oUOAQTgoGAQdIjf1t1jXBSIRCwCKhhtr'
            'megKTOs0AEAVH4l5bKV1fPbfWtqfHIHlvldXYvM6HitH7fUyZZjM/AkAiKhC8dhV+ct4k02m'
            'u9ZvzyzvaQi6LhCOsGew8ZjmEPMM9rIh+yTxWKptcgMAPE8CLo1EM2xKP8Cr22k+m+oY/4aw'
            'TirCOxuoKsdZIbdcy55K9kwl9p2FwSma3AAw4HkQmNK8ti+qasYB1CMMCFDEKhwKVive/Fre'
            '2LqV7JlKIFpjB4MQgYXZGgUAfNGGNsWJUmsj264UOmoLh4LVoIilAgAxWuX6luFA8VOMNCto'
            'GTWwBIGRZoG6UdM3EDgnXHkxazO7bEmtUq4ZGQJfAzAndhtUIisTy52DBlpGpUuv8iACCy2j'
            '0vPwfDkVaM8YvMkWtSd7nv/mrPxKFp0EAHX/xAI7VmPB64rbdjc/FrxsSC2hOuUr0oTX/Jlu'
            'SvZOz+2eTu7pBAAwYZFU5Tje3dBY8ApvWz5WacKmbL8VTluplcp0JXunX+D+Ga0k2mGHTSlj'
            'wmJug2HFnZdXuLDU9jM0McEpIwjCEbXYcUKuZu786H4dLYpdcOLm++00vl9V3Hl2JgzvetcF'
            'GOSPB2f8Y01pz0CgAgA80UCVP36pLxdb76OGMv9YU9ofD86AQWBdiD0OTJNCJHldLVA/FMWC'
            '3Slnwfxq6GX/Hki+2MVOxaUtkOR106QQACD8P5TXMhZLfAYgSVD5wSgf8plw2Hf+A96kOHUS'
            'WlX9AAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADcklEQVR42rWVX2jbVRTHv+fe'
            '/H75RdzaNEkrfdHN4UNlKopUVNQK0xDUVeUX50NTigwfZPNvHxRHDFNfRGWbL45BbQpzJI4p'
            'hTa+SKvzoYyJUBZhqN2TtUlmmqLt79+9x4cktpQMfZjn6cI993POueee7wU6WcGWyGYFrmXZ'
            'rEDBlp22qCMsXVQAkPh8+FaQfzcUdgMAJH4FGz9Un//yl+2+nYEth8Rk8kEKy7egkJQxiyBb'
            'ySoNddVhSJTYVe9XR0vnt0M3gdmHQ8jNB/GJ1GF5g/hY7AwLVdv4A8xzTFgEAGLsBdEjMh7p'
            '0WuuVuv61drYzPH22U1gO7OJ5CEZtY6zE0ArfldY5omVZ89VthbRd/bpXnbcV0iKN8kKQdWd'
            'w9Wx0ok2g1oL3TuVHCQz9D2IlHL8TC1TOvNPsESlGbjay+3y4lOptLTkaWgm9oIHKiOlBRRs'
            'IWAPMABmpqOiKyz0hv9BLVM6g4JtgkFIFxWG5gMMNUsCgNhnqaHayEyBN9Q7otsSzHQUAMMe'
            'YAKAvvyTu9jgy9C64XrGnsaVu9Zwe5lgFzUIvPVaeieS99GNxnntqIsIYz98/EhSxMij21Yy'
            '00ut9vmDMhoOseJvGmNfraJ/udm5NiybFUgXVV9+3y6Y8ixZIQnwcteyrpPib2XUCgH+IAAI'
            'ANAsbkFIgEgsgkF48aR/06nUzXuOJcPtxsVOPbWDhXFOdof79ao7X12v2D+/XHIBugRJTUYb'
            'uPkqWQBAIp+6X++UF9Z65GkAjFxOSzP4QkatO1Xd/Ul42sZvTygwCER6KyIEAIL0FQQa0HwH'
            'CExTfK8IywQM+UxiKnWSNDzRYz2m1ryKVnq48kKpOlDYYZYJHuf1XgS6ydjM0FhQdTfgED3U'
            'Pzkcq4zMHtOr7uusNIQhDlJEvqT/9Hzl+M/VRmcv49N7jPKlgaBrYn83SXpU1d0AMBaaQM6K'
            'lcz0EvtqLtQTiftwXgOAyujsR/yX/wakAAhgNzh4dezrORRsE9HdhFxOm8Idl7FIjH01t5KZ'
            'XgJnhUCxTACIiI/ohqtFxBjvyycPtKAfasd7nNe9fdXR0iQKtol00UO66MXzyQMiYozrhquJ'
            '+AgAQrFM1x69gN+DyZ9U0zO/bx897XiHhKS3O4/ev4gDM38HxiIE1H8Xh/9Fvq6TwOJ6fwF/'
            'A41H9HbnzMoXAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAEeUlEQVR42r2WT2wUdRTHP+83'
            'M7ub5V/bsN0qoEFETSXhxslkIdq6LJLG4K4xlqokJF5MSAhJ8VL3oJIoGPSGpBG2SOhW6oW2'
            'FkhbifFk4qUkBggeSEy7pIhtobsz83sepkClQrjA3Gbee9/ve/Pe7/t+8LCnq8swknFRZJFN'
            'EUYyLl1d5mEQ8kBLb96hUA7vvK7ubW2YC52VAAknvH6tMDz1IN+HE9zJVtD08Za1Go+1E0oL'
            'qi9i7UoAjLmOyB84elaqtZ6JjrNXF8Y9mECROw6NJ7Z9jGGfSXp1OAYCi9aiJCXmgGsgtNhb'
            '/t9Yvph898xn92P8l2A+g3SpJamu1ysJLyeAveXfBAaxdgRxr0S+wTqM2QJsNUlvhQI65w9I'
            '4Bcmdp69tbAS9y5BOW/Il62K22eSsaxWQ2ygferYzso7Q1fu+5HngSOp463P2zk5II7ZYZKx'
            'nJ3WPiBHOW8g6oksbFKqlOt0lnqfa81i/fBQpX1g7137+KTwcmNU+vhkFFccCwBSPbmvjOfs'
            'kZghnPH3V3YOHLjX+C4MQH1365pUT26m6XSbpkq5/mhMHzKG89+bDmdTAKlSrr/pdJumenIz'
            '9d2tayIfjGFzxgB4rrvLWRZbYm8FN0PsRyjCxUalWLSLwEcyLsWiXXksu0ufSfyeOpZ9RRzn'
            'Q3vbn3aWxZZ4rrsLgM0ZY9g8FkY9JotrVK0dmNo5dI1y3tBc1kUVdGVctowFjcdef83EnCPU'
            'wqdNzL2g1VAI9Ac8RxWyEcFYaBB0+betDYiuJ7Bi0PMowjgORSzFor1L0pt3KI4FqeOtG4l5'
            'P2LR+XE9XFmypGINv+CHguj6CBN1AbyEpASp12oIyNVoxMq1up7cs/EgXDrxfnG8uSsfu1go'
            '1xq+27ZKXDmD1aQkHLGztZOVjsE9AKaUvarVEEHqvYSkgKlFDVRxBOCpE2+8FBMZ1rh3IX20'
            'ZcPFYrnWUMoudz09I4ZVEjOic+FI5cqmdkYyLoCo6P14BsCf04qiNyTugOo6FAkDu8PUxV8Q'
            '1Tqb8M6lT2zb5GJOStzdCKC+veh71Tf5pKhUGk10UHWtxB0UveHPaSUiUOSf3cNTqFzCNapq'
            'tyDo5HsDn9qp21+ScEVE0mrtrwg59S0of0k12HajcO4mhbwBQgS1yKu4RlG5FGEihtGMM3/i'
            'hgisiGO21ne3rkGRyZ2D++yMf8gkXVBCjIAwG87Utk988NOf9OYdmpuVfNk2lLKrxZgcgRWB'
            'IQBGM45hdMwC+EHQHU7XZk3SXeF67tcI2tybj1U6BvaGM/5BU5fwMDJrb9u3r+8e/o2ujMt4'
            's8KoQVAH841JuivC6dqsHwTdEcGYvafn0WnsbOpv0/Sp7ZrqyR1c2Kz097lC+mjLBgAOZ+N3'
            'Yual4mD61HZt6m/TVCnXuRBT/rM08mXb2LN1wCyLZ7UaooH2aVjbX+kYvvx/apE6mV0n1j0g'
            'rrwlcQc7XR2abB+MxK6wUOweQa7Vys+CvYwaRcLnHlWun+DCeSIr8zEsfR73teVfVl1bI3mo'
            'n8wAAAAASUVORK5CYII='
        ),
        32: (
            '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'
        ),
    },
    'package': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACeElEQVR42n1TPWsUURQ9982b'
            'mZ1dNq6GSIyoIIIfYGfhB5hGJIWgETZNwMYiTSD+AGFI5wcWKSQWRrASZkHBwhQWqRUSDJiQ'
            'RggYkl13dzY77ma/Zu61mMRdkujt3rnvnXfeO+cS/lHiZQ1kAeTiNY3lGIDgfyUiJOIZIkKH'
            '9RcWXH1oz3WhxMsavVj589S14vzkXGl+8l1pfvIWAOpV57pQ6AUBIFiaGTCt5P3G5soD6TSu'
            'O44NkIEwErQ74SJI3oatpjd4d66wd4ZEQN9f37tw+sypKTGd0SND546LSqDql6Ud5DlqVABm'
            'SiUd5SQsNNpcBIfvV1d+zFx99GlNE0G+Pi+PR2lMlFoaQakQJfr6yc4MqdTgeQMQdKp5NII8'
            'V4vb7Jf8ATuqTfzKl0tEeKwBQJibhaIf+r/bYlqWmUgWkEpvIHW0H8o5Bqv/LFKZk2rJe6Vq'
            '1Wonk7YpYmoCgI4fAlLK0KapQ2FGPQhQDwJYvo+trQJOnL+CizdGwCwwTZO0aWpqd6hL0LUR'
            'AEEZsSGtxg5CNvBz7Rsq+Q0IcxwE7sZhT4HsC0QME0EpBWZGtbgJw9Agio0TIgEQe6kALbGA'
            '6EDadsm0aQFEECCCgInjy1X8iaiYiiiV0HacDQlFukQCCDNHAJC0DFtrUiDaBgAlAlrfqcz6'
            '9fB2J+IPWiHsc0ytDdolklARKO1oQymSkPljtdYasRvBrAjoQK6XX9y8HAETLDyetHWmUK6j'
            '1gzrRORB8PLOk6XF3v1/CTwva2RXLglNTzMAfHk2PAhED8vVht0KwzejT5fXAUBcqNxqlsZy'
            'uejwiXRdteAO6/2452UN2R2g3voDTHwxeCLTf8gAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADM0lEQVR42o1Uz2tcVRg93733'
            'zcv8yJu0aqUapCgiiFQR0foDpwGxIKKrpIjiWlqQ/gMymZUbfyBduKmLujOFuCzYRWYE0Ra7'
            'yaJBGUuC0oZJMj/y5k3mvbnvHhdJx05jfnzLj+873+Hec47GIYqkAFC1Wo0HzZr9gcqqWoUS'
            'EQuAnJvWVwDMzFxJcdgiKVwomx1WAIDOtfMPda9eOH7/3MIDM/dq2GC5rKqnoaamKvZer/3T'
            'hZdSuo9dmp4l4GuRedFy+ejbF2vDvblpjelnKVJxI4DDgea1YtIOZ3or1z+0UbtUyPmIYgcC'
            'KGQ9xEkKm7rfReFSnMr8Y+9cXBthSEIwW5bGa+2TvpGPCP/sxBPPTMIrIGw1kbT+sYPuuqaz'
            'gDJORKl81hOjBb3Yro35/nzs+P3izzdvnJ6tpQIAC+XnJ448/OjyiROPFxPx4YhUj43DC45r'
            'b/wYQIekcwdJ5y5c0gOUdsbL0NmBtltd/HX7b6yuNp6e+fpW3QCAGRuXrW7IP24tWdG+ygdF'
            'nS8W4ffaGLRWoAuPwD8yidyxJxFvNhDerav60hKa6y3XiyKnlNJjosyIbEQpGKNNMrDc3FhD'
            '2NqAn80hH0wgH4SIGrcRxhpPnXoXjTurWK7Xkc0FkvEzhgQcLXfpkCREBKINQCLuRehHXXQ2'
            'fDSaXfT7MSafewMmk4HnGYgSkO4QwiaHrJUIBoMEdmChlcKvP34HPz8ObfxdYAc6ZYS1CAgg'
            '6rTQbW9AmwwA7gMowsM4SRkD2Tk0PAoMLaMAIOpbgYMBaAVwB1D+D4wgSasEosw2piIgE0ed'
            'BRAGOc8YI5pkSnBvYMKRtFqLCnKecUTMRMVDhq98eiNURk6Fka0IsFLMezrraUXSgUzvI+dA'
            'pp4nKsgZA6DRS+xXVO7ke18sLhOQXV7+7ZuXA9/6Hzjik4ynXhAAm1uWa82IGU8powR96/4U'
            'kUtebC+f+XKx8f9pQ0h1tqSnKjW7nT5QN4PX39fQ5yB8a73dQ3+QXgfxbcFv/TBVWelv27Zk'
            'qqi5SmWPtycgC+XSiJx++fzVN69+9uKZkTwslwy5O632/9C5af3g0s6xPYH+BQRqkyjCMQVq'
            'AAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAD90lEQVR42rVVzWscZRj/Pe/7'
            'zsxmZzfuJn6B0WRBemhAr/ag2Rwq0ko96IRCPbQXRShe/AOGnMSPKtiDRUT8oAi7XgRLD4pb'
            'rFBFi1okWjWWEhuT7OZjv3dm3nkfD5sN2yZp2hSf08z78fye38zveX7A/xx0qwfZ98W5PEQe'
            'AM7B0PS0uWN0BogLnuSCJ7cC5IInmW9eJG1XLfIQNDmte2v/fn48Z9l4HoALpo/vPnByprdX'
            'Kvkqvw0r6q8WBU8AAE0VYwD48QVYuede3g/DRw3zwXTSSgJAoxVFgvClAX9QdxpncpMfdQCg'
            'x5SmiqabchsG7d/fyxElDncWLh8Rwdq4FIRGYMAMzQwQQaWTNhhAEOo/wPypZPFJ5sDJ2S0Z'
            'MIMwdyLR/Ls8GXQaR2G5B4fGxpMsXTSqqyaszrOuLwnWAYEESEhmkGE2NGArMeAo1FthSypx'
            'Jpl2P3QeuKeEB1/pEIFlyZ9Qucmr5tCYOZF16R1pJ8Z1FFr1hau6VV2EtBIiMTwqnOxDJJ0k'
            '2GiYsE0wWggSpI0xoeZYKeVImPHq0sKR7766kH44P3e25E8o1aMSttvDc7OzphVR5GaG7HRm'
            'SNmCECxdRlC5AmvwPtjZEaQyI9DtGqLaPKJ6GYhD0azVxcL8AlfK5dBibTUjDPfybgCQpEhK'
            'S5ggkLXKEtVXKkgkXaSyw0im08DaP4iq12C5Q0gMj0Leuwfu/Xswc/4L/PXLDxBSERFJ17VF'
            'YHS0CQAMAhhEBFISYEa72UC7UYeybSQHM0hnh9BqzGHm+/MYeTSP0Uf2IQg1wAzLthFrDWYG'
            'M9NmgOsagQEAQggQEWKtUassobZSQWUtQKNWRXZstSsnZQFg8PqdG0Pt2M3cZSWUQmwM2MRI'
            'plL48+I3qFy7gqjThlTW7gH6gW58rszNgoSEkNYG610DbHnZdrrtuk3y6wEIfNvDcJvETLSx'
            'IfpUZAEwzIjvYPjHYBjqK1z04S47lhADjnS6SuOYcUusumcZnLCk49hCMHh10yy68NZjCTuW'
            'T0klXmLG/oQt0exoGGbNTJIIZJhRXmnBMIMZDHAsiFTSkQhjA2Z8zeB37dCcffLNSy0i8JbT'
            '9OLbT+wTBi/GbJ5NJVSqGcSItIkNmCrLbcRsWEkhB2yBVmgCQfjMmPjUodcufXszw6FCwROe'
            'VzS0/sN/fuPxXCz4GDOOuQk10g5jLC43YUlCEJpFJj6NmN5/+vWffut9ieKUJ6aKO/gB+74o'
            'js/Q1LrxlPyJzOBd5nCs+Xh5tWWD+ZSm6PQzr/66CAAFz5Pe3iLTNG7Pp30fouRPbCii4EEW'
            '/L32xnvBk77fL5Tdmj+D+oFK/oTayex78R9amAO02Gp5BwAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAFSElEQVR42u1XS2ucVRh+3nP5'
            '5pqZTGrbJC1FEKGmLgQreCkmurO0aS2dLFy0UBEp/oHiZggupMHLooJU0EVwITNYRHTTLlJR'
            'ipRWRXtZVDFabTKZXCb5Mt9Mvu8753UxM80kTU1SGrvxXZ5zOM9znvOc930P8H/cYzCDRkZy'
            'ikdyipnpPwTOCeasvGM8n5XMObHe/WitpwWyAihYIjAAlL86nvGVPKxASvm6kOp/b7K59vz5'
            'nOzrGzTNtfdMoH6iXUQ0YJpjpbNv7BaGjjDz4UTc6SIA81W/JEicCcJweOu+Dy+0qoJsDxMN'
            '2jUTYAahkBXI5i0RMQBcebeno3PnngMko0cZ3JuMalRqPvzAGAbgKCmTMQ1vIYS1fIEEhrWh'
            'M6m9p0qrqbKEQD6flQMDhdunrVw+tVu2dRwxc6XDqjbetVCdx7zng4QMQUIS6uZjBgNsAMhE'
            'zCGtBCp3USWfhRwowNxBgAEigMvfnsiEFfcgmI/q9Lbe1I7HYI1GbaFmQncCweyYDL0ZsPFB'
            'QgIkF3cAwMyWAV6qir1A4GHN8kxq76kSM6ipBC2aDLj+8ctvdW7vPpaIx7qC0GBu3gORDHXb'
            'ZhnJbCeV2AQiQlidRTA3jsCdgFmoAGCQUI0j3CbCYBgGZCoZpYijMOt6k6O/3/zkyeNfngAA'
            'akhITfrfDz13K9MW7zI6ESQzHSISS0gCw4Q+AIKKt8NJd0GnOiGcGGxQQ+iW4M+NI6y0qlJ/'
            'jUopMDNc17Wl8ZKpuWU9M1sZOzj0U3fzBtQyA85UvGpnzXelOz0pookkku0diKfSkErD1Obg'
            'VaYhJkehU1vgpLvhZLZBt3cj9GYRuhMI3CKs74GZMDFexMRYEeWZsgiDEBFHMTPPtGIuIUBE'
            'UghBQmkGMzx3Ft7cLHQkikS6Hcn2DkRicYADLEyNwp/5CyqxCZHMNkTSW6DiaUQ3P4z54h+4'
            'dPZzVOY9EAFSSmitISVRyFbelUCrFAAgZH06DHyUJ8YxN1VCNJFEMtOBeFsaQkpwdQruXBF/'
            'V0Js2fk0kpnNgJNC1atCa9X0A5h5xbSjVkuBDWUgGve5qEoEifYOeLUQxbEivHkXfY8+BSIB'
            'NgGEEA3Qfw+19hqwXJUA0+O3UJyuABBQ2kGlPIn2rduho7E11wJ1L2WwqYpUClppGGaAGT+c'
            'LWD0l4vIdO0ACQG2dgMILFOFG+B1UgKTN39D6c9foZzIBimw2oZOBACB2T4YAnWv8JrXCzzg'
            'EMtKo91oQOKlGEsIMBBjsGVeLJf3EdlwHTx2BwFupCgCbsQdJRJRqesGZ8PrudAVLcGGGRzV'
            'SsccIRh8oxVTAPWSyAyaiiT3uzX/kAntOUcRpeJaCgIBHNabjjWnCmZmQwAlo0o6mihke65S'
            's4citcr+Ru+BJvaKcfn9558RFq9b5mw8KuPegkEQWgMiooZylhmlaQ+2mXIZlsFWSaFijkDV'
            'twtg/oJhP+g/+fN3a+kJKZ/PiqtXCzw4WDfLpaFnHyEhXmXgWCKiti6EFjXfGAJgAVma9mAs'
            'WwKzVkJGtEDNN5Mg+hQGH+0b+vE6AORyELuuZWmgULCt7/SuCnAuJwq7rlGzR7z0Tu9DgvgV'
            'gF9ztHicGXCrIZemK+xoIZQg1ALzGwlx2rA/fODtK8V6D5iV2Z4C0+DKL2zVf0EuB9GHXvHC'
            '4DchAFzJ9Th+uqMfLI4z+MWpsgc/sBeZcZqj4rP+wctes8FtVfL+fMVyvUsy58WTe3q/fvOJ'
            'l1rHRnK9qtljblwuyWflcpB8PivX+tNa99fsbtEAxcDAUmOtJ/4B5Ka+7Xyo+2AAAAAASUVO'
            'RK5CYII='
        ),
    },
    'rename': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAB20lEQVR42pXTvWsUQRgG8Gc+'
            'du/inSvqEZMiKMHGi50iaOEat7GwEIVAsFYJQmyCJtXsdTYxpAoIkYCd/4DNxTOFjRCwWkEw'
            'GNB4iofk7pLs18xrEU8iepvL00z1e+edeWeAHkJK8b3rgUIKHABeAOLARUi5EgCat+fL6cz0'
            'u9bkpPe7iOxlZwkwNJaskeTJxS/0SFEyNdXaeXD/yt5OWDfMKkibi8VyzsKytMKBcP1ckvvm'
            'WSSidmqSm/nZ+Sp8n7GueKFYzhVoWXI2sB1CC3tHmI3zSeHnNSuKm2vfgbNDjhPx/TFpIUjo'
            'uE/3nVq14v7qBts6cWNobi786wg1BTn6XwyhNfShPBOpQT3Ktz1nDAEpcFaB4Z1RjVaQ/lg4'
            'loGpHm3Bc8ZYQMqVrAIDAIwUOHxQ61nxzOF8Uk3JHoxCo/k/mHnORDvoHLPTOffhcsZAd2q3'
            'Hgabw4OStmPDeE8YAMTKyjoBQOn0Zf/15+H+kaNfcdJpaC5tqSkb/7nE6+N3SzplHxOyHCkI'
            's+4rlJ21eqNleaUMDGD3nYdaXrALRxxbaISp+PD47aXFT5uFq6WJdlDLwAAgAYBpQ2kcTRtm'
            'vRw//ub9vaeryfOl3elk4a5RypWdX7hffgFHnQ5FewJQBwAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACcklEQVR42q3UTUhUURQH8P+5'
            '9743H06mC2EmokXRh0PQKghaTDVRLSISGqVVtBECcWoR1Or6oI+dYUSbFi2CCg1qE0U5VCC4'
            'qCAKzSJEC9JaSOR8vrn3nRajIRI6g531uT/uPf/LARos1lpwJiPxP4qZaSm8NmywdqvS2TOb'
            'C9ns8QVUrQn72XEn4Z87/5EvXuBiNtsFANzd7SztpdUxSOokm78diTt+W879eizp5yNGhqzy'
            'y8HJ6PVr91lrRZ5nAECsjsHmb0TijqCc2zqTLGx8YKyal9aXQSgs7hWz2S7yPLM4U1odi8bl'
            'OuTCrkgWCjCkfIVKC2jyKMtSm3WjrCqlSkd4YOARZzJS1I0V2ZBgBRsCQr8QbHlo3ZY5Va3g'
            'G6ScYICQTLKoGyPUEqUAbEKmaX1RVTc9nihXzaFwf/8EtCbyvIAawgAwwzRFofwKxqtcSMdO'
            'Y5YHM5I6hyyAJY0aYjFNKVbCSJX9YNzmkY71YPaFTinqHDKLPQoAtIZAH5j38obSjHgWdrEy'
            'No90rKc4W3vRK7P8HxIzQMTi5dUdI6ltU3t+zzlGSa4Dg12egYDWRAQ+0tGbuPQmvfv5p61B'
            'c6QkzUJejWAAIDLj4wQApPx25Tjyyut9GJ7eTs2hEkxADWEAoCYnWwUAy5A7HUlspa1efntA'
            'WiZ5uP2LKuedMRvgYD0YAKhYLMELq2kXE5HryJBDDvrf7w/CbjCaSkyfoFOlujAAIAaoT2sa'
            'Hfvx2XHcuDVmREp6Ggjknty99QHwoTWE5yGoZzMpAjg1hVBEiN4K23fDQze//x0wATYAEdWH'
            '/bO01iKV0krXtgc1ev4Pl+5srsUaBOYAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACkUlEQVR42rXWz0sUYRgH8O/z'
            'zuvM7rSLSAcr6xBGRD8OEpZhMAN10Q2CYOjoTU8haNChYJpbBLXZIfBPKLvVQpDELOIhTIJA'
            'SCnokJhEiLnuzuy8874d1NpVD+64vceX9/0887zv88wMsI+hAML/Glu4Uqr5QVwXrC6Y67Lm'
            'Pfkmtjg4aEa3R4rB8MjdzXm+23pqDAcjj6Ryc2b196mCntJtSIEwCEdTY2OPlety8jxRu4c1'
            'hkMujh8yw87Jgt753g5KMgqjKDbM9KNgeHiEPE9sz4Q1hsM8aKwWDIPbpey0wDG/RQmdVcNQ'
            'bAvC9nxE9bhZMNLMLpWUYGAcvAxa7gZ9txTxqjRadC2MontGT88DzM0p8jzJEuEEDpKAMKHa'
            'Z4CjRZKRLsE0QMl+TE3xrVKmRDjqT1lq6yKz1surXy/6OuJ+5PMBlAIR7d4ke8cBqSAyGeKV'
            'QPjpIMjREMquC+Z5kAB2bkiChxXpr4RtOXNoqby1f9dLTor/Csu5jiHswOsy2DgyyA/jh802'
            'Y7UpOABoNS8u6rtxIns+8+OVnuZNwf82mm25GnmQd4p9198sXbARlasA7Rvf0ckGE10PZ3vl'
            'i/kuljECxDVFlgT/l4G9sYiROpttqbCnny7T84UuZI0AUlFifLOKFAGkrIGBlFE2v3DGOqSM'
            '5Vqk49a5aXXz5McYuqlXKtJfaRAHAOa69wkADgTmcQLa4zgWCkBrKmbPPl/RCouXdBkKf+Fn'
            '9lqjOABw3wcDIIVSp9PpDBcigpQxlJTfUrQ+9WS2++388pGXo/mJSqP4Rh/YAIoAFJ0RQsxE'
            'UfU1A73LwpidmMhXAGCypk8SfwqvOoOt2+ccx9Esy+LN/Hsgy3K54zgamoT+AavIvI3yZsw3'
            'AAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADY0lEQVR42t3XT2gcVRwH8O/v'
            'vZnZv9mmBKNCChUUtKEpHlq9ZcUSLR48DewKHoyyRw/x4mU7GTz1UsGDYMFIUbp7VKQgKJh6'
            'iqkWLwZUDFIitYup7W52d2Zn5vfzsHVN3E2aktkV+k5zeMzn+34z78d7wIM2BCAB6H/DBz2P'
            'Bpcu+PWsY1y37RQAiOOokeHiQAGAv7Dwqb+wsCKlUno/IVQsK190iFzN3tuvVywr8bJlWc90'
            'stnLUiqlyXV5rxAqHtzl9vkTlQQ9UvA8L2x77dBKJPL7CUEHw0HkgttL2UoyFxbavz4dqN9n'
            'TRgemCVMpdJGx/eXra2tl+jChZY4jiLX5QNXYDveXEpXklkUmnUdyKOrJk8tA2ESSpHRbrfu'
            'WQk6KJ4eU4VmQwICTIgCjBbo5kmojTz6KrG5eYYuXvREhIhI7jvAnnhv0i4hkinD9zqrrYQ5'
            'dziZbMB1hQAxYsUBgBgI05CHr4IBqI08lO4ICCCSG4fDMNw+3YgVHxRCEKRuP2/68kc1+e6H'
            'xX+6JAH7+wT3je9szUEmF5ne9WPV1FvXinIWCosQoi5+zwAHxsfIbDVQzbyxVZRyP77nNowF'
            'b3I1M79VlLIzEN+1AvGsnKuZ+VZRHOyKD6yACGhxRHhfBQToTW1+lL2UGcNQ8f4KOCAiUfWl'
            '7MeZQ1xo1DFUHAB0z3Yc9Zx7hadPR09uRrkPTo2vR5aOdMSKiIaD76jA8nL3+bGJ2sw3Nx7n'
            '8rdzCFiRqSOw0FDwgT+hH+mZiZSvVmtHpLzyIgJWGBQiDnxHgMnJtW5rJDkRRMC45dHV2hQG'
            'hYgL79sFpVLJ/O2W/llrfTSKIjY1q9t+EicnN/DOs1/AJJaAdZjNIRa8VwHn7iFh/U86CsIR'
            '5ghEoJAVDlmerN6cisorL4Qd1pId5257jQHvBVhbmyYAUIaaNk1Ti0gASCQizDDooSzr7289'
            'YZz7YY4adfVJZr7xihMD3gtQq/1IACDMTymloQ1tmlbSMExLAVLzO/zZuFF/8/P14zO519qv'
            'AoTFGPDeeeDfH1CdZo5CjuQ7oHNFBF9qQ65dvvT+X9tbNRGEYrr39F5j27a+oybOsLJ++qry'
            '3i/bJ9m2rWu1Y5TPg93/nGqHNWh21jFs29YY5R3Ptm3tjOo+d3f8DW+Uah58P48BAAAAAElF'
            'TkSuQmCC'
        ),
    },
    'rename@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAB0ElEQVR42pWTv2tTURTHv+fe'
            '+/LSpryhiKZK0A4ORisFRXBqaxZFkOLQxdFJhLoUq9NNFjctnYpDwMFJ/AskJU6CkkAXY+kg'
            'SEl5CqX6kjTv133HoQaqtDH5Lmf6nPM9v4ABxFqLw3EosYYAgDeAHDoJ6xkFAN691Xz89MlG'
            'a3Gx8CeJGqSyAgi7r6yL0YvrTV7WHC0ttbqPHs4edkLHwVRC7JXH8raFdWX5Wf/blcj+XrBY'
            'Bu04ie6mn69WUCwSHQuvjeXtDK8rQdl9H0amujLZuRpl9m5aQeh9/QFcyjlOIP4Ps5GSpQlH'
            'zMi5uhWerOxQ59R8bmXF/6uFqoaaOxKGNAZmNE0yTuAG6XbBWUCDNQSVkIjequZKiL3yeB+Y'
            '3aCDgrNADdYzikpIAIBYQ6AIDl6PXxDmV0VamYn9rjkCpoLzoN3otdlzLt7PVgUR+MvUu8ci'
            'd3sibHmhUGog+MABMxERf2y4G6O2mMrW55PM7gdOOY5ljOkLA4AgIq7VmieE6UwGcSKa02+V'
            'ff6OlUS+G0R2XxjAwZ1HqfDa6dykQyZAjNTW1plnZY/O3nDu7/UGFvc920+ft29tbv9crm+6'
            'l7n20vr3kYZWtarVoPBvZ68QUxeRhIgAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACa0lEQVR42q3UTUhUURQH8P+5'
            '986bNzNPtIU0E+Gi0nAMXEjrIKuVRRIz0rKNEAhTi6BWz7dsY9iHWxctCu1rE0QwuIk2IQSR'
            'SUGaQZnYh72ZeW/evPuOCxWmFjqTne29/Djn3sMfaLLYtgXnchL/o5iZ6uHdYVMbXXmXLh4o'
            'FwpnN1G1K2xl8G4muHzlHV+7ypVCYQgAeHg4Vn+XdsYgKU+6NJlIx4L2orF0JhuUEqGMaxX4'
            '0fnkzRv32bYVOU4IAGJnDLp0O5GOCSoae75my/sfhFq5UgcyipviXqVQGCLHCbfelHbGkmnZ'
            'gqJpiGy5jJBUoFBtA30cYOm1ayPJqupVB83x8Secy0nRMFbhkAQr6DgQ/4Xo4GNttP1QtSo+'
            'Q8p5BgjZLIuGMcLGj1IEDuNhqrWiah1P5/1aeMocG5uHbRM5TkRNYQCYEaaSUEEVczUu91sX'
            'sMxTOUn5aQ2g7qINQXmhS5NmWortMFJ+EM3pEvqtESzP2McU5afDP9aGbQg4YFxHxs+0PDdj'
            '3LMt5qLfGqksb01UP6UAQBgFTzOLla6Bh6Zye9yK+CcMAASzTUTgjg/fM4tdE0e/WbnICH9L'
            'JtU0ttnhKAGA4a91JxMpuXjoFn7uPUcqWEPEoikMANTs7KwAoLVQR1IxwZ4X1JYO35ERQ+7z'
            'HqlqzXqrXZxoBAMA4bp9DABM3CuEooRpxFtbkmqlZ4JXrdMvw1V90hrxG8IAgDYzjl7NfXqf'
            'Slpp3/NfKMXPIGPF3s7ON4jcjZVyEDWSTAQACwsL5mpFHRfCfN3X3f6l/jBiEBF4N6ksZmZY'
            'MbNoJN7+rnXEAnLizyouegAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACkklEQVR42rWWvU8UQRjGn3d2'
            '2b3bHBgCCipgBAs/E9GgBAu35kws/Q/A2JCgBUaTzSaG2CihMNF/gdhovErjHiEWBi0pSERN'
            'FIwYJMByt7O7N6/FcYQDCu7D6WYy7+955515ZgaooTFA+F+tBGfm+os4DkSZmOOI+mW+BVsc'
            'GrKie6PTwcjog61xfb/5VBkcglxS7KStcP10xkgYNlQMGci7icnJp+w4OrluvDNGVAaHWnzR'
            'bsmedxmj56Md+CqSUVQwreSTYGRklFw33r0SURkcVou5ljFN3fYbP8TozDZwbIhQyniXiDhw'
            'icrhVsZMCtv3ORYQOvQc6Hcf6Od1Jj1UZoOhySh6aPb3P8bcHJPrKlEVnKCDFBBb4LZZoGOa'
            'VGQoCA1gNYiZGb10lKkqOMqrrLTNOLVxTQ8XrmYNFAYxMRGAGUS0v0kODgcUI06lSM8HcTYZ'
            'BGkaRs5xIFwXCsDegGrgMq+yq7I5bQ3/ypXi993kauErMpc+Pow98DKBYsnAi68vWy2r8xkz'
            'gZrh2wIMEBzQyqkrqZScfWU2pWx/Q9UM3zZa1vM0cqG+9GVu4sKYLf9uhEJoNcN3ONkudgqy'
            '9+uJcbXceVto0TqYtJrg2wK2XZwkODqPYEUs9YzTcscd6NE6QFrV8NIxJSJSnvctoUBnoyiE'
            'Fkta6n6kwIqP/HhesJobDZnniuHFpLdepKZj5klN09rCMIwBICnyYu3iM417xwzpy+zqn+4b'
            'lcIBQM9mIQAohOHZ1vajei63iTAKUYij7wV/eWb+8P23uTOXXg4M3MpXCi9zcoFwTspgdnPT'
            'f6ML7X2r1fG5q4vyu3yiqn4KPy0sHNpzbTBrnufpzHX6PTAzecz61BRr9fot/AMvgM5nxfNS'
            'LAAAAABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADWklEQVR42t3X3YsbVRgG8Oc9'
            '85mZpDRQWCtqF8GLXWGXIuJlUxRBFISFQtILi1X2D1hvvGmn8w/ofcF1q+KGLIg3XolMvFJq'
            'WBB0QUG61oofcVtpMpnv83qR7XZjststmURwLoaBHPg95zmZMxzg/3YxQAzQf4aPep4Ozn3Q'
            'O+OoN8+dKwAAO46YGs4OBABEKyufRisrX/PysnWUECKXmV9xiFxFhm+/sa7rxqu6rj8XF4uf'
            '8fKyRa4rDwsh8sFdGbyzuG7QI9UwDNMgDFLdMCpHCUHj4SByIYPV4rp5LK0GP51OxK9nNKgh'
            'pOS0ULDUOIqaerf7Ml292mPHEeS6cuwG9uP+qrVuFlH17yoJn7yuyceaQGpCCFKDoPfAJmhc'
            '3CqJqt/hhAANLAC1B/rjWYhbFQw1sbPzEl27FjIzERE/dIBD8b1BB4QwC2oUxtd7hvZi2TQ7'
            'cF0mgNVccQAgCaQWeOYbSADiVgVCiRkEEPFv5TRN9w9Xc8VHhWAkhb+f1yL+vW6++17t3i5J'
            'wNGW4KHxwa05sY9lWnhzvl54a7PGlyFwBUzUxx8YYGy8RFqvg7r9ZrfGl4bxQ1/DXHBf1u2L'
            '3RpfckbiBzaQz8xl3b7Yq7GDA/GRDdzfXiePDzXAQH8oAb210seWzRPFhxtwQBtg4a+WPrSs'
            'pOp3aKL4QAPMLIhINm/w3BO3P9ma+fb1DDISrBhEnE0EH2ig2WwKACh1f1jwTy7JG3NrgNBJ'
            'yAhMykTwwSWoVAAAkqwFM7stuuWzvD3/AZh0jAqRBz4QoL2xsbs18mIqCUqyQ53yWYwKkRc+'
            '9Ba0Wi1Nmid+NExzNgojKZCIVDuB0h0Ps1uvATJmFnpqlzgXfK8BZhYAkBRmZoUQjydxDCIQ'
            'kwYlbvPd45Vse34tlcJgu5hoPR+54PuXgPq39GnLspVMygTgjJmlqttUNmOFTy2p7cX3KQwK'
            'H9kXOufZccbG9z7HzWY/gGDMaboOUzc007KQxDGiKPzTj+RXWvTzF389uuQ9+cz573CBCDw+'
            'vheg3d79NpN4IU2SNM2yVuD7X5IiPtes0ubCqeN39u+WBDDlfe5hZqW1tf3K5ve/PPXv3xqN'
            'huJ5nnrvvzKFkw6T53lqo8EKM0/vjMfMytRmuXv9A/wae28oWyRHAAAAAElFTkSuQmCC'
        ),
    },
    'globe': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACVklEQVR42qWTz0vUURTFz3nf'
            '78zkjxnHmTGDxAh0TKtV23a1kghaWIughZO0SAilFm2UadOiHxJYgTVGUIuUttIfEBG0aBFJ'
            '6NCiRUaj46Qpzvi+77QwJzRdeXeX+97hcs/nANurRx52qx1m/pZOIsigK1NKBCZ00ql8DIQM'
            'Ip89t/52Osfi3zfaJiBiGATp0n2lIUszQM+PG4ZB40PBOmwQlNJ9pZEZ8haGZZCFAIrV1SYZ'
            'tF8uvqTnd8HaV072HICPINrg1GCMeQ0/ckGBnZ59mri4+cfrmZA3nWXQlvk5EGlMXrcrSwVQ'
            'nSSPEmwheZBkC4BmBdaPNCZPN3ReXSq+qH/XMyGPANCVKSUqWP9mvMgdBZUFSbcJPQeYBl0S'
            '4HuJl0jepBdOuqB8I4xQ63QuXjQAYLHWDWluZiyWnc2lRgksx/ymAQe9kfhBtaVBwi3P5lKj'
            'M2OxLKQ5i7Xu6hFFL2382lBbb+EBqJiE1C87/8iQJyDE3GrjQ0CptszPZxCXTKg2pGA1/c8F'
            'wdH4NYQOS6gjZSAckhAnWWOEVhBGQiuhFRq/RhauKkAEeVdeXJ4dP3AWANp7C99Dy6kzNlro'
            'd0LHevD7Wtir/5ofbzq1Mf+RJ5GvCvjYN1WhfZy+sjQkWylKitro/D2BHYRLhv26uxKi7Zn5'
            'fvrhhLOV5hD8KQBgz4S8yfObNjbdLxcLn0haAEcgLICIAKgH8EWSH0k0HS8vFgbzuf0jVRv3'
            'AhK3oJzdQBk0A/QicdBUUVawVoLcyMyT+A4obw2Tdg9T/L8wYa9x/gNK7kSxob6TwgAAAABJ'
            'RU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAD3klEQVR42pWUTWjcVRTFz3nv'
            'P5NMpk4mJDNpSmtAJgZCq4UgfhUmYkVFWvBjpIgotmJ1oVVEt2NW4sKFdCGKaayIUseiXYhC'
            'FqWCVhC/ijXaSZW2SRqTtmmmycxk5v/ecTFpWmIK+paXe+67XM75Add6eZlsXgEAXl3O5hUg'
            'J4v/9VYIMs8r0b1nNrnyQ0BcKV1RuNxA9Tz1980MmndJ7k7Jd0MibTAOmO/pw+ETQ+3fXNFQ'
            'qwwUIQB8jT279rxpY20v+noZNBa+Pg+aKGiboLAKG0vAVUsfzc6e2T1T2DgPiWBjKJeH5WDQ'
            'B904OXuAkZaHVJt7Qd7cB6AN1J+CuZvQRUDHCRxkdM2wd4s/zCN579kuVDEIAZRp3AwGBbrM'
            '6ak3gjVtj/jF0oTEjYC/R0BK4q2Uj0uIQdoujwG3eOlUJJ7cEg+nhzFIj3xjOSL3iUXhUdf7'
            'zIVNYPSYD6unAdUFbDAmEvWuNkGwA1BExJQxkXXe1esgJiiENtae8dWL958Yav8qmz0cmGxf'
            'jgDgnX9W8qF33FIsdfRCfJU2iuqlag8MCwLOwjdvBi0AvDJWSmUUN/1ucW5G8C8BQDo9IHNk'
            'EG7pjtt8WPni5PvtZ1CgE9Tt6+XyeOH6irwcQDM2nJjxrnpJYDcKdGN7O0rwtWHB3NX95F/N'
            'hQIdGz47l0AZ46SZhOq/CAaU7gCQAnkI0O0Q0oIOkWYbhPMiviUpeGVoI/2eyIy9mzwZAEDd'
            'WBNV3cPY9RDbKEBkklIAYABCK4AIYQYARUWmKQyAkKgWeIeAzgKAAYBTbyXnQFYU1kaKQ+nO'
            '4r5UJ4D9IivFoVSnyM8AzhQ3dHRBWoDwQXFfqrP4XsdaCm8D8NGqmwCApbxSgEYYNG/tyym6'
            '5PSfbBCPN6zgyyBqGKSnjSUg/HglDiYH+e+Ofdi1gLwMkZNFgS7z9LnbgmjrUVe9OAJyStAm'
            'Y5s2K1z8VMQthNLwGGHQtN272s8kj0uuJWhJP+grMztODKUPZPMKGklZ8mJm59T+aGvnE7W5'
            'aU/ydwh9AusgapCiIEkgkDRK6YZIMt1UK80cHluf2goAGKRvJKWQ88jLLATuuXB+7mvbnHDy'
            '/nWQX4I4aqCDIKYh/CbocyO8bJoTFVcujfpIbEcjdqvBAVTvztHrZLqGbaz14bB83tFErPe1'
            'BdLEG3CoVIKWjphbnD/C8MJjf+zrnkReBoP0/8bXVdTo2XnhAVizG1I/4NdBXjB2GrC/wmio'
            '+E7y42UuLg1bhYdLm+bBy003PX42Xm6JrQ18zYax1NTYXpaWpfLLC/w3aq+G+rxMNns4uJbs'
            'H7rQ8WZuTUD2AAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAErklEQVR42sVWS2xVVRRd65x7'
            '77uPvta+19JSBPkV0hBpIiUQIOYN1cTEDxQnBgwykmAkoHFGmOmAEIghQjBAwgQ6Ig5wAAE1'
            'kog2CgghVArlI7ZB+n+/e+9ZDl5RQD6J8XOSMzln7b3O2WfvtQ/xxCF2dsIMzAfvXW26AHV1'
            'wQEU/t4QOztln4SqYsRH7T98Y4sMttIBwPx3+jNxVPM8VFksaIbkaKx/FfJOe/741xd2NY89'
            'aPN4gs7DFl2rkhlrroRBkN1E4F16YRNNUIUrBkBICRQXBwTsrFQGt/UdmFW6a/toggnAvDU3'
            '25TKHA5q6xZUhm7fkvAUqITAkGia6ZwnqEia0aC+cUpldOQcy2OrLh14+uKDJOa+sHStStrW'
            'DcxTqvY4baqtPHh7PRxf8zJZn+D7AE/TuXFJH9l01ndKXi8P3l5Pm2pTqvZ427qBeehalWCL'
            'zAME1UeatvFaOoHpsn441ZVHroNog9EuRSVf0IuCloqsIU0HkigwtJ+AaHPlkevWD6cmMF3T'
            'Nl5L3+vTAEA+f9JiK104FG720g3tcfFOYqw/20tlN9CGC125CBvUvWqMP5VgYILMCy4qgDZc'
            '6KWyG4z1Z8fFO4mXbmgPh8LN2EqXz5+0E28gAlT7m7dqiqmgD2AFHl6ySVx0xmsCgi+RFI8m'
            '8N8ziA4BWJgkmudZfkybfkWo5I2LBxLrpRHjKKAgXa7MOHuwZRwQDTqrtygE/nI/k2sQon09'
            'u3NnLu5tuqQIozasMU7ux8uf1f8MoQgQvfubegD9YMIaowijF/c2XerZnTsjRPv8TK6hEPjL'
            'q0kDYzqy3aYaMS2TIMIe+aPUbDydBiBtz8TKxAQk9NBWMX+mpD0iQaKWAUBHttt4mZYOAQCl'
            'mYpjSm5n69r+CgDAsTkuDENwH7au7X8bxAIAaF3b/5WAxnh8GHDc1rq2/4MqqQsUx6Q0EwAy'
            'LR3yHlLHz4HGVE8kqyQCgbmiaQUmpINmKSAqiUBqrmBmT1zrL5Vsxm51sxoiXqXnCQYronhs'
            'srO2UeBqL9MAyWxy1jZK+A4AnLWNBtzgZRogcLWztjGKxybDYAU9TyKvAsDYrW6a7sEOVw0R'
            'T5GgpEV9B2YN9e7JDdPZcxAhKtu7JzdMIAKI3j25YUlZiKCz53r35Ib7DswakrSIBCmeAoDu'
            'wQ53f5qGQR/AyPlanKqMj0eY1Ewb/qS48Hkl8d/yvfgLAkvKQSGXqkz61NhJK11SfNZHob8c'
            '1NSYiKcB+enSvWkKKp8/4Z092DKuJNnhpbNTWIrPRAivADoPJUbQy76NBggsAYigkv5Vciuk'
            '2AA6HyG8wlJ8xktnpyhJdpw92DKez5/wAN7VcRFbwGkj11PpkfS3NswuSEp3hgR+Q6HNBOGc'
            'JCp+T2GOgFqAF6wftruodFnERULLbZirT0qD54p1xSU36qaXsRUCeFeUql3pxvZnipZa6aLC'
            'TePX1oE65pxZzSCMDLlfwEmCoySPwktVSLMG1DHj19a5qHDTUitvbH+meK/Px8n1oSBT114e'
            '/u0XSPWkYgDDommmnJVUAsxIqr6xpTI2cpblsTceJtf/ccP5F1rm/9T0/8Fvy+9NupO8xbyL'
            'awAAAABJRU5ErkJggg=='
        ),
        32: (
            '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'
            'x5knfUqf6xkAAAAASUVORK5CYII='
        ),
    },
    'about': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACFklEQVR42q1TPU9TYRg957lv'
            'b3ubVhYukZhIHFDSuBgkJA4aVzcSYDUujSQuDMwNg5M/gKSLu/UPOBkdSAwStwZhMAwEQ0m0'
            'UGh7e+97HAiIYFj0rM855/kmTlGrGZaXPQCMVneKJZTvww/uAAAs97WDw8+79RvHF7k8UYsA'
            'hUfv3fjte0uAPSOycQb5k2jWhxBsAf711uaXV/jwOD3VEDUZluknqnujmQ/fBoWhBz45hLIe'
            'AsILgBeMQQEWlpH12quBJbMb9ZFd1GTE3JuggkqQXBv56ArD02l3PyHgQFr7SDADyhEByQtI'
            'XTQcpr39T+HB3sMmmpmhMZ8l5XjRRfF02m0lRoYCzQisvCjj5dMS0kyg0UiGabeVuCieTsrx'
            'IhrzmU1WVSS54JOOJ+gAQABI4Nb1ADdjg3Q2ahB0Pul4kguTVRVde9CasiA3pqwrkDwVewHv'
            '1hMc9QQz/jYhTVlXZG6sPWhNGY0TdHkAPFuLBBiBpdkinj+JkGUCiXOgp8uDxgnDFfjREX4e'
            '6SoKTF4bSvsAdMmMPKnkMmRK+5DXhg3l4jVpsM0gEiR/nhaFRD53wUHyDCJJg+2hXLxm63Ue'
            'S1qxsGSC0vPczZ0U375nf/QvKLWwZJJW1us8vvKQLmb++yFV5tRs3E1cgJmsf7DqinFIVzBA'
            'kOQleUCgK5grxmHWP1h1AWaajbsJKnP6D8/0j+/8CzvJLcbXWKAkAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACyklEQVR42rVVwW4cRRSsej29'
            's7vetWJnAcMiQYSTWEi5+5Yv4LgfEIIMkciJC7coNy5xDpESLDA/YA6R+AIkLpyRIjlOFJBY'
            'wAaHCDu7OzvdXRzGo9iOgRxCSSONRu9V16t+7w1xHAM5bDACwMVryn4e7p+nFX0AUMqHb/Y7'
            'm99eZzgeW4NHyK7JcJ3p7fd/ecu7mStUek/QO6TLAUCKBcGHon1Txqd3fvzqjZ/qnOcJD05b'
            'vPz7FbP8M2vMzKZyBKUCUFIVbaTlMN9Gmj79K6Xi0wfrr9w5rNQAYFCTXdq+kTV7t6VyNox3'
            'g8I4QZKRNJKQpDBOYbwbpHI2a/ZuL17avoENxsFArlJ4QHb28m8fuuZrn4fxHyWhDCSrMoHx'
            'tBLYahCsa5IkMGStno+T7Y+21hfWMJAjIC5+sNsnbBNkjhgIwoxAUQqvzzusrnQhAZ98sYdf'
            '/4xoZIQEQEhwmSAVQjr/4MvTQwMopnTV5afailOBlQ21utwDy0sey0seDV99O3SlpjiVy0+1'
            'mdJVgOK7AzXK7s4PzNpnFcYCafVtRQHtnFhe8pCA7zdLjArBDveGlJi1qDDa8nuvXrBJ9/E5'
            'wZ1RKlj7BgAkEIIw3yFurnRxc6WLuQ4Rop75WAVSqaDgzky6j88ZU+ib8/6gNXi8z0mg3STa'
            'TR4lOly4ksx5zxT6GV4AKR3z7l9gsmyYYlmCRgAvmHYEAo0plqUsG1pzb/4+ER/RckEn64ip'
            'ek6mk2i5iPiouTd/3+5tcArwrvkZCnouzQg0sqp9jCfJUzI/Q4B3721wmgGibPdWLJ58TNfI'
            'EUMCYQJgBuxPhK+/mwCo3s2OsCW6BmPxZCSzW4D4n6OXBOyPKyc6LT5T+Q+jZ/Vgb60vrIXR'
            'zmrW6nmYo6QAKRmhuQ4x1yGMEKQkKcAcs1bPh9HO6tb6wlq9YF76+vofF+xL+gX8DfbLxNTe'
            'N+gvAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAADOUlEQVR42r2Wz0tcVxTHP+fe'
            '98Zx/NEq0YEKumh1kU1K6LIJ2fUfyEh/QIMbIdvSVaFE910lkIUbm9CU0oHsuwuhobuSbKag'
            'baBCmqghtlafb96775wunmNGHUOgrQcuvB/3fL/nnp9X6CVmwgLComjn0ztz22OQjZVvlc1f'
            'l4c3D/ZfM8cChogdhZJj4I3vPc3ZAuDt+a3zzuQTTC9iOmWmbwKIuD8R9zvi7qvYnd+WRn4+'
            'qtuboGGephTTn65NSPWNr4APXTSAFW1Mc8xKXRGPuBjxfWjYBfjO0r8+X709+aSDcZzgAPyP'
            'i1Id+tZF/RNF+sIMCgGHIC+3GxhmoALeV0dFw94TS//+ePX2W/e7SeTAh4uiM3Pr7xPXfgBq'
            'GpIg4qIDSwTcPr4amHWHTIOLahGQkCcfrCzXf+xgCtfMAZzd3B3P8/yhuKiueVKION8NngfY'
            'bZeotYpQiY+RFC6uedOwHsfxu62xgQ0AR6vMlnxv57qPh+qaJ6Eb3AmkmTEz4blxdYgbV4d4'
            'bzoiadvBifYD7zVPgo+H6vneznUWRWkhjqYU03Pr5ySuNYr2VtHtlo717QBT457ZC1VmL1Q5'
            'OxXRzsp/h/e6qGhvFRLXGtNz6+doSlGCibvi4gFCSE2OaKlBf0VorQUWvtkB4KdfcmpVQa1X'
            'CZn5eIAitK8An+0T6CUNKQKOE0QEvJcTiudQ3jsNKYheAohm5rfPaJFOimaUqXhYOjGYnvB8'
            '+dEAAF98bTx8HOivCIUdYxA0w5DJmfntM5Hm2Tgiw2Z6om0ikOUQ9ssnzeyY/7sZzBRMhjXP'
            'xiNeU0Qg8i+fX1eciysbiG2LuLJC/7UYIg7Etl1c2XArS8PPBVvDVcD+AwbDcBUEW1tZGn5e'
            'Zo25ey6qYqAn6hkUWi6zV+GjLqqCuXtlJQOY3tJ8F5He3jWDOALvynW0TRyOlYjmu2B6qyRo'
            'mF9drj+yPGn6vhFvpuEoeCWCpy+Uuw9S7j5Iefy06ElipsH3jXjLk+bqcv0RDfOn0Oz2x2Lr'
            '5uAzCdlljMRFtUMn6bhodFAYHewJHlxU8xiJhOxy6+bgM4CyXZ/KwDmVkXkqQ/9/uLb8A9HE'
            'AEKB9nXhAAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEH0lEQVR42s1XT2gcZRT/vffN'
            '7G7S3bZJSqRRBNvEePMiyXHNQRCl4MGBBBFiW4qnXjxX48Wbl9KDhAYDHoSuh1AxBDwkPUmL'
            'CF5qikmEql1s0435Q7K7M9/38zCTbWyym0n9k34wMMy8eb/f/N773vsekGYFNAhokHYdwN5r'
            '+ZYUjEHwsVgA6D2//Jxq5hU4OwDwBYKdACCQCiC/QM0t5+rfL1yV3wAAH1ExBkKEzSCk5V+U'
            'EuBzf74mKhdA97r67XlRD6QD6BIvChEFXQQXbm5AdIaO4wsTx7993Fc6AsVZDzeGolPv/v68'
            'l8t/Kuq/DTVw4QZAa0kQIhBQAIAQgskjMUb9POAs6MKvourGB0tfPHt32+f+BBLD3tHyGfXb'
            'r6rf3m2rFUcRCqCACPaJGwEnpJhcp7pw874LN88vTJ78ei8S+jfsxKDvbHnYZAvXAXZH1UoE'
            'URWI2R8cAEQEYiCqUbUSAew22cL1vrPlYdwYiorFWW9vBZI4nRq994afPfaNs1UHFwGiuheM'
            '2aEFCVjXTBDnoB7U5DSsrb65NNkzvTMnZGe29r3/sAfW/CginbQ1NgMXATa2iDBJK88AhTYB'
            '2ZyEmKyQrMDYl3/+rOtesrucAkBwuyQQIev2isnku5yt2Vbg9ZAYLuZwaeQILo0cwTtDOdQj'
            'Nt9SoupszZpMvot1ewUiDG6XJFYgkaP/3Mqr8LOzNtywcbz3XqrA2iYx9eFxDLzoAwB+WIxw'
            'ZmwFhZzAsUV6gtb4eYOwNnRnomMOAY0GyUuL8CLEIwimqWCSqpjsZgDxaBFeBIBg+9uXLtw/'
            'aa0uQqQNdGzlUwQII2Cg38eJo7HZw3Xi1p0QnmI/9oSogNwyxp2eH+8uKwC4SAZNptBGWrvf'
            'D5GACrC86vDrcnw9WHUQQRrphLTWZAptLpLBRi+gchDqJRK19qAKbFSJT0bzGOg/WA40wqBe'
            'jAlMecnD0426njL+mzU2wDarTJ8H8baMMRsKEB2ki2t5WhISh2L7/gDfCelAomNXKT6MpQmr'
            'FREFU27Bf7JIUEQhgpVHCggWIf+jGKIxZkMBJzfjxnOwXHoycAhcFGNuE1CPN219fUvEGOA/'
            'DQNFjLH19S31GBMIApr58e4y4WbUL5CkTePJOiCy8WVd2vjTql8g4Wbmx7vLQUCjpe3+Dv8y'
            'GEmaMJDA0XaBZ+JWfKy9RSt+XH5GYuBfBoASAA8lsUFwzZQmOuZ63/tjymvrfCuqViIR9ZqB'
            'Z3zgy7kqvvspBADcfWCR8dCSBOkiL9fpRVuVqYXPn5kLgmumVBJ76AeSQz+SPXJeElssznpL'
            'kz3TLlwbUZNVMVklXfSkSUi6SExW1WTVhWsjS5M908XirLdzRjj0Y/lTOJg8FaPZ7uHUHWw4'
            'PZF6OP3Xx+2D2v8FnpqxaNHVvK0AAAAASUVORK5CYII='
        ),
    },
    'book': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAC0ElEQVR42oXTzWtcVRjH8e9z'
            'zrl37p2XxDQ2oaYvUJqqrSlqUSg0nW661s24UrAI7vwLXAwB/wldCeKm4roBwdBatEgHUWqI'
            'kVpbCmlemoRMZjL3zjnncWEwVUG/28/it3ke4SChrdIEc2MR5QsJTxmtltq1M8hliHNzooDu'
            'k0qzueD4V0KzueBa19SiKv/UZnvBgcrf4PT76y9g8teI5f3lTw7detpmPypfJzHT3vvOdx9m'
            'S3/NnHx7ZcJWkraKvWgknE0qozb6PjHyfQjlp5Mnaj3rzHuCXLKVlLK/FxTzMxpvxRDm5OS7'
            'mzOukv8kRtnr9dgrQlAwtWpDqrWEw0cTigC9bh/QkKXGVmv5n/Pd8pwbHY1+9Ul3780LWeXy'
            'TIPVrWA3diK3l4rw60qPQa/K9BHLKy87O1YXO9Ew8dt7JfM/+uLIuPWuu4PUUnHznaH55m6p'
            'zx0yTE9ZGrlYVUERqpmw1YfO74G1HS+90kgtxe1sI65eh40t5cqrCdNThuVHnsWHgcebgcQJ'
            'iYXlx5HtnjA1JlyYttxfh5tLgdERcOUupE64+8Az9IZjhy0Xz6bcWR5yvVNSeJh90XLumOHh'
            'RmR5JXJvHVIHZQmOFMJAGR8x9AtlvlOw2Y1ohDw3ZA6+XgwsLAaeqcLxccNYTdjsQg64FNiN'
            'UM+E5kuON6qVWM9FvvqhlOt3SgYersxYZp832huodgfI7d8g7t+hnLq6ccZY7fQLXFFGm1Yy'
            'Gck8zkQ/8Jhnj+ZUM4k+WLc7TCiKgabOhDyNXrw979SKYPOsMZrTKLeJWj4Yep0M6XhmXB/r'
            'MobOmmHRH1RdWK0n9oTJKs4PcVFLcagvNBRfRvU3o6Q3yqL2S56sHw++95ZY/04IiZOhfpaI'
            '/bx8svbITkyelmLY1BAuhUDBf3X+Y01OfaAV/reW2mZbHW01oEJbTbOt7uDzDqy9b61ragH+'
            'AIrDVQ3bVmUCAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADuklEQVR42q2UTWyUVRSGn3Pv'
            '/b75a+mPbalSCw2BxGJkYaKpm0HjwgUbjMNCXWhM3OhCogt1M3YjWxZGEjeYKInSmBhZGBMV'
            'MJEIxhgLliBBUmhtsfSH/sx05vvuPS5m2lIVV97Vyb1vnpPz3pMX/ucjG6UKZaQI5szYiEKp'
            'cT0iAdA1Val0wlIqMfgrehrMPgjDwyiIbrBKJ+x/dS0WT7li+ZQDlbtpSk3GumCwdDFOuncM'
            'alIvCvK4YJYV/fDKfW3fMixhTffYu5Uho9ELSNiGyjeifJ/kogs/vC7VdeCul24eEVfYb7S2'
            '02baUO9RhBAS1Ke/BJ8c6xnIVoyJXhQxQzZyoGAs+FqCx46HpPb52XL+Nde074Bx2f65W8sh'
            'DbMhckjkILYiLs7vdbn8ERc5EKhXK1qp1kLiIUlRZ5HOzsL2kMoBoAlEFtJate+NZwoYEXd5'
            '0nNjxjM1F6iuVoLX1ZBUs2KcUMiI7W41tq/TsHOroEHDxz8SBF0AaALVGiNmbjmEvQOOh3dF'
            'tLcYrIG3ji2Zi9e9CSp0FwyHD8YYgdtV+HMxMDapGDBBsXcAG26+f7LCUhWsgY4Ww7YuQ62u'
            'xE6wBuYryqHjdW7eDsyvQBqUlhi2dsXrGCfSWDIr8OnbbUTWcOlGytj1lEs3UqbnFLljWVqy'
            'sLffsbvXsPtewXtl+CR4QASc6sbufPBllT39EQ/0O55/IkdHQXj16BLXbnqCwpaMMPx0TOph'
            '/Fbg/NXA5WmPNgdVvWNkr/DTbwlf/5ywXFWshXtaDYWMEEXS9E157ugqtyuQeKWQEdpykM1v'
            'TODW/NMA772yhfu7HJOznolbgSt/pHx3oc7cSqN7PhaeetCyvcvQ1yn0tgtT84F3vgCzCahg'
            'DBz+ZIW+bsv2HstAr2XfQzGjv6fMLHkCkI1gaJdlZlE5d9VzfVaZWggY4/CbgA0DwtR8SMdn'
            'vDk9ivUBNULYkhObiY1YgbmVoIeOr4YQEGtEnMXHlpDJbXDWChGXNVkbxXnj0HQFMUbEZk2y'
            'ukzQ1Cuq1kZua1ds1UPwKSZ2TkMjMny98beOctkwIT741Wvik3NB5Lym/izQKk6fVdjvsu3d'
            'Uc4R0tpivVb/SlP9KOCnjaaPiMqQuOhRAU9ZjVA6YXe0PtmXX+qYGhuR+t9jaffLi13GcaCj'
            'J5uPs8lnZ94sTPwj3srq6q66rW80N7E530pqi4PIGQiMNddzRPzm3FNLifWA7dmDjhzcrIGy'
            'mruGp6oUy+qKZXUN3b+KZO3tL/r1qfMVhh13AAAAAElFTkSuQmCC'
        ),
        24: (
            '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'
            'D3O0UKgMTPzvAAAAAElFTkSuQmCC'
        ),
        32: (
            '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'
        ),
    },
    'step': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABgElEQVR42rWSL3NTURTEf3vv'
            'e0lKp+kUA4Pkj0FgMHWvGo+joiCYQSCxHSRfAoPsp6hEVIILg4EOBQptaZO83HcX8SIaSDrM'
            'AMfdnT17ds898JelP2JtO1QQzkO7bzE7avi/DrYdeK58c+ugKpYub6ThYSagUPbV1EfvBi+v'
            'vCrmd1oAd68R97Ctz/diLz5z7iOJ0OuQa70GFgnIAHuPmbR6B8dpmFJTHyeBsvtR8A1grsCd'
            'B/vLXrnaGY72i7p3KTGqV6QpV0hSNET4ZbNV5QLgrFu+qDUZKJRvuuN6EIKeNuMjJP02sAXu'
            'O1a3Ee8pqg3z8cPX1RDKtQwoltgZnOeGbQV21Oy27wRw69GXH87Jzk4wmU6VFgrcePhpM3ZW'
            'r3t8Isu2vZ7TSIi4qHFGIKAnxVJ3PQtQQU6nOJ1ZCgHwnB/ybAT0PQ3HyZOTxhCFI4qa8mYd'
            'OIfzrgoAk4ugUNgO7VRdcKgt5umxtQ5C3MJ5OQbs7AszK2A7ixBP+Rf1E90Kn7B8J2IZAAAA'
            'AElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAABq0lEQVR42s2UvW5TQRBGz+zu'
            'jR0nAiJ+8gIgJCQKJHr7JdJRQRUKXiGi5RWoqFMgUdIQyrwAHRWSIxKRpAB8be/OR3FxSGRi'
            '6yIhmHJ25+w3szMD/7tZ24B+/11iMIC9mWcPBgPeg/Pc/F8plIFp89HB2pUqvrCUeu4ZMIR7'
            '1b0RppPj1x9f3nyT2rxedVY7aLIdOxsWfAoY7pnYCeSaIbAIKGOLAMAhxi2pxGFQrr7k+uSa'
            'PAswjJzrKhn6DrAAaGKXct5zsKPTO5+OgpklDIGZJMwsiebxdFm97m+fbowVH9ikliiBEFWG'
            'J+sYFdKlMuaBWwR2KaNJflh1r771BGZN5hEhd6QCmC0BNspm+QZT8ek39zxyfqbTnFhY9HHp'
            'Qs0A7iFAF4KXQM7b/MUP7adnTuHtx5+fptXrz/LoOGNHiSeHSOqp1K3UnQEthE1L8a6FCgup'
            'mR85KpM/Uwgaey4Tec5SbnySYU23LRneLAkDPwNKtpY6cUVlfSWEVtOIe06pGxmPrfcLGNjP'
            'tb/S9GvJUmy1XcxKrleiAvt/ccHuKPR/10ItbLZgfwDQgbrF1gAVkQAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAABpklEQVR42u2VvW4TQRSFvzsz'
            '+XGUiMIISgpSUEMBnQ0NT+A+SiQq6lRIgTeh9zMg8IMgkCAFtguEZa1l78yh2PVfYrBZR4iC'
            'qUajuefcc3/h/1lzrLKlZLz+jf0bS/+mglZLvt22eHzWOw97t57H0fco8AWaE0oGDiU7+fi2'
            '/iX8KUG3WzolHrrdnWcpr+HczjW/02RwCBAqSzeGaTyJyrNclpU4JpCB4UTaiKDReB9oNucP'
            'nwmNprj82gtgvkA0P009mBWRFxsRdDpPczpLTznA8Wk/w9ancC3B/bNvL72v1VMcCWFWZhL0'
            'OE0yAFeFYKbR5F752tFdN94Hm2OlfIjyDDNzWynA6OfZoK58lBa9NcyxBnyZoCU/r8UPxp1m'
            'kSV6wcwCkDYB/DVB2+LKH6fdrVo+ADx6cXkwSLtP5gGOhvMqRo4OUao8twLAj7h3z4WDd9Pa'
            'xS/MtDhCcQxm1QmclNJkmMo+EZIttKzbOkTTslh5n8naaIDo6vewNF1mPVB1Teia4Sr52iIi'
            'WhkiP7j9iaP+g5tbMyow/+5Gu5C7UeRyJ/8EtOmZfZLf4ewAAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACBElEQVR42u1XzWoTURT+vjt3'
            'JkkDiSHdCFqIoAu39Rn6Bu0TSJZuXZYu+wriE7Rv4CNI3boQpKCCm4LWTZKZO+dz0cSknZA6'
            'cEdFPXCZy53DPd/5zt8M8F/+dWHc61TjPurvY+DB+H2/mwzd5QadPvr4cvFx+ul0ZwIAPpIT'
            'AgAXeq+mSB62wsQAuDW6IW8Hv9XvHAM43h2fpT4unRq6xA9kCcCqfVmAcx4B6C7OfOQULGSF'
            'pNKgsoJAQpAFT6hsBMBVOEgIBMn1VUJKy3eufpndXIcr+/pSEwBVXUe23KN2bf98CPZPkp3t'
            'vd7NY8u/0WW9K8Oz3NfFcDuAQzkc0R739kbFLH+9ZGJBeRuY5fNj9hRygHTRGQih8MzSwcYM'
            'sRLxGVhEP4HMClUZuKbF5nKgYoBR2rjbXGIi3oKAqDL25KwAWFdiFE5ZApS10qIJAD9CcG//'
            'Q2ewfb99ieuzLDg6bzLmk2H8xgn43fFZ+ubFk2Kr33mWMzxvTfOwCqy1VHUrQWB0BgR0E+cH'
            'RoJujacStJwh8UNAqJQFSQqwwt9eBbEZEDk3wCYMRRpGDVYBKUEyADZ/NiEGyUip2gnFzKXe'
            'udDK1iZhjC8mC5lLPSxntpJ7Ikg9evp5BL89KvOvSlwzXa80KMnuEOHi/N3Lu+eQ+LtTYMVT'
            'iTj4RUl5AgP/kD+j7ywd2BfrP/1cAAAAAElFTkSuQmCC'
        ),
    },
    'layout_below': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABtUlEQVR42rWTP2tUQRTFz7kz'
            '+94+BGUr3UbQThF7BSHin1ipENYPEEXU0i+wBPwQGsTKLvoB1AjZJrVomhW0sHBF1pjGNe/N'
            'zL0Wz12esEpEPNUwh3vnN2fuAP8o/ma9F9msaLF365H32ekQKgUpfy4zbbUyibHafLZ2f9n/'
            'bHUiaXpolHXCnIFpPq45o6Sk6bwB1wDA1wYr1bD1Ym311V7YL/ZuHiLc1VkDwGiuVfT7fRmN'
            'Rq7b7c4lmHqbw3HBlNhoAFCTbGxAiiKX4bAO6BctLKDIX8sQJy3XJwLUUU0zYIy6PRisRABx'
            'LvdgBVPv0tLSDqTTJGDZzvO7i73blwFzBmi9LxBUKHlwt5Tud4coRqbSp2MM22UjRKMZxgp+'
            'IOBgZnUyIrSgX9vnroTO2TNW7dTHZQdQffvyHLg3u0IWQvl4/enqy3n0R64/QBZxKoUUCZKM'
            'HmZsEEDhfD5/UA1ik5zmBKYCgDSlmVozxMyTxy/07nxsDpK5fT5Ln+N7/XQUviMSswwA2Mph'
            'ge0mwZYTd0NTtQxSOH3FNAEU2B/ecDw5/NbZLgySECpH47u//UyG/6EfxWvAr1+9j6oAAAAA'
            'SUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACLUlEQVR42rWVQU8TURSFz3nv'
            'dRiggrLTlTG4aVyZGJfsyg+QxqWJMYEY/4KWxh+BbtwL7A2sZKd/oBsM0YUYDBKVAm1n3j0u'
            'WmgRrIJ6k7d5uTlz7vnuzBAAUK26Sr1O/EUtlUpCrWb410UAmL47ezUpDF9rtprwZmdyGp1T'
            'OpSinR1srLx8/j4AgOTu+5A8DlkG+sLZHMngQwK1W08BPOkKyjX3d3dMvG2xTVkkndcgocMe'
            '572a+7tvJTkACN25nUy2urzw7jy5Tc/MGYmeYDdNVqtVBwD1ep2lUmmgw/6eN/Wto9xDf1Ot'
            'h50A9AdABQDTlTmcKjg1VQ0A0Gh8YrF4eaDg8Z7PR8/vQIEI0NbWavl5MizPzEkUe1DosuD8'
            'SLky+whylESSxxw6AEYK0p7IDlIAosw7n8YY876RGZ33Q4z5PRGe5Im4hAjDSGH74oMb8qMA'
            'YufecqAwjqy50wIWuiMrpu2WfV1dfnZr4GyL8pMr3zdhYUKWqwsmDxxLMxb6RgZFgr+C0mhc'
            'YbG4qY+v1i+R4wWiEIRMACkJxCgc2j9RFvRbKDfnG9e/batj7PAcbpDrpwxzjq5ceThpMZ54'
            '9WSBdLmaWwtjW+kdSrKOBRGAQTKyszddyrR05MJE62BvPfjk1B0mgIAP+BI8IofBHpTEJR6x'
            'zaRP0F7EvP06twhv2SmfrwAgR44MMTlQHnSUVTQIOeh82MD/KJ71F7CExRN3FQBLpXmhVrMf'
            '1BASEUb50jIAAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACZ0lEQVR42r2Vv2pUQRTGf9/M'
            '3NVkTSMRtLBLEXwLAyrESuHGLipaqOgjSAwKPkBAsRDFzlyxV8RXsJIUsbOJQWIkWePevTPH'
            'YjebZNnEbNCcZoZhzr/vnPMd+M+izcvMzIz7l4ZnZ2cThyECOH/l9mklXhpkQt4wHcyYzLAo'
            'aJnj2vvXT78GAFq+ng2FibJsllj6jiSZ2SDGTRKWDGk0qx2plRtVHSAAZMTSlEWhR+/ePH0I'
            'JpANFn9b50J+575JMxmxBHDbsPJgHiDPi4ELvqVjvm2rLaEflMvLn7W9w/Yju+n0c2A950A4'
            '9T64/92moadMLs9zv7a24vM8HyiDTZ2f2hl06BmKjaIoIhAPEGwEuDB1bwO5nQ5iFuRTAtP4'
            'ufzWhPDeiHG3lCsCR6tvBFa7LxXBB6rYjCvjquqE9FtdB5ZaoUpCzk1nyqb3Ko/hqNFkdegi'
            'G2EMWXPH32QRiwlX9wFetR2olSpfH6Yqy7kylnOOzCdafTNwHPeO5bhUn3xstROXYqtRyTpQ'
            'SwbJKTiFVG1B5J03SQj79uHts8X9AD52c+5HptKR1p3UAd0wQGJrJHZ2Eaq1u+hkGBlZqvp3'
            'y/UwMvKi+pRSZrgOPOqBUagzEj2DZlYURczzeYpiKvanhHmKYjKO3XhiA82BQQRFgKLId10W'
            'RUHqFDvSpuZIl95l9FB9ex9cvjteGwoLZdksZfbd9qDrJK9g67Y0fPVU49hZufQL2+K2rtnU'
            'Wjuz+Hx0oZ1BFhutMn4EMuQ8mEzanW5MyJpfYrNRGQ2sm4AzLAkclrR+eCvzIEt/lgd/+aDD'
            'Wfp/ANQrEbG7EnwZAAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACp0lEQVR42u2Xz2sTQRTHv2/m'
            'bXZjqxIVUTxZC/4Beoin5KC9iOjBjSdBEIu9+BcIIdT/oaIXz02FevBSL82pF3MUbz0IouTQ'
            'IC3t/pid5yGJjUlam3RrCvpg2WXe7LzPzLwfM8C/LtT5KJfLanUV6m8YLRZhK5WKPR4r4Pu+'
            'rlaryUxp7l7G8e5GUWCO0mAm43EUB+9WFheWfd/XvJ7LKQCJErrhZNxHRAA77pEYN3EIdlyY'
            'KGwAWF7P5RR3lCJ2M0mMCcPgYxDsvCciJSKp7FNnLCK6TUpfF7GbHR13d9TaYRDqH6ovXxzF'
            'CsyU5i5o7eS72/j3LgIBsoVCmdu6tPyBARhBIwsI9gEASGBrtYopFMqo1SqpAHTGmvHn+rZU'
            'jTsM/wOMHYD3Ct2trW/UXSsOI/uNxQOqkwUg9fqrOK1Z1uuv43ZGsr0cA1ZAvJv+7GmJHSYn'
            'HioMz2+vKeBHX3ucnGFHb5gNCTySLHRXeuGufMlxFEKAB1p0CWwB0UPN9PvknUDEkd5ks2vD'
            'umInEOkT3AdAREJEAGhbgA0QqJUYhwDIPrxsnEsKEg70b7Gx1d45JE4TwDyA2V0AsTZhJ4Mw'
            '3Hm7srTwxPcXdXWplAwDMP14/rNSdFUMLGD7CATK9pJxukFlW94uQmgt5+hh2Gh8OmgYEjDc'
            'Vh0EQHref5L0AISgOuW4UCgfKMlMTl4UAPgqQocEIBCw0y7DQ5fiK9PPzKEAkiQ2EFy7df/p'
            '81GOZF/s5tkkyZnWyWbAvwQjIiDs6rrygDqpNbPrenl23Pwo++l6LgKcgqJ4oP9aa5g9RhRi'
            '4hfAVLNp6wAsyVochW+iKDBhGIzkULE02eosLKKBAAJrFbEi0BoATDXXx385SflqVmw/e8kq'
            'UCyiBlhU6HhczcYuPwES9Rhqy7hvDwAAAABJRU5ErkJggg=='
        ),
    },
    'layout_below@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAB0ElEQVR42rWTzWtTQRTFz7kz'
            '770kmqghi2I3IhS/Cq5EqrgouHClrrq36D/g/+JOBMGNa3ei+FaFki5cvIIo2iJVsKQSk5D3'
            'kvdmrot8GCGWinhhYJiZc+/9He4A/xicbFSVfyUkdZqgub37pHq8dq3b7XiQcqhS1VerNen2'
            'OhtXLp1Zt+PD5SzrP/bQVyo0dMbN1Rpn6NRlWf8mVNcAwAKAAsNBniZXl5feHqX9zeTDAmHv'
            'AoCMOWjEllVVtlQDVZV5a3JnxJY5xrczpkgcQ9JFSLwE/a1kDMQA6ouQF1+gtxoU0dETO5Hn'
            'Wfp9dZUFgOKQ7gsAuLf3rt3uhZz1YFA92XjYTHZvK2lI9QDgPRBZYK8l2ad9pKXAiFN1zZ3K'
            'hYi9wTQBAXrvWgA/AzTeewUA54zYyPnnG8Gd7f2FG8YPoVB4E6HbKl7OehB2eu1n1y+ffz2v'
            '71NrB2jU3UqR/SgA0EQ1S2IWQX1oo+hP4LWKRkZUVCAEKAQ9R0ZPEMLABhc3k52vamQ6SP2B'
            's6frvnjwyJ39lloRE4YAwCCC5lr6hUAmpVLlfp531uEh4GgQyyHgHLFyruDTNwfvTxxTOKcO'
            '+dBQ+fHIn4kEACr+R/wEQVDZ6MhRoe0AAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAACU0lEQVR42rWVv2oUURTGf+fe'
            'u5PZNYoaRRSLKLogxEKDWuchUlmI1j6BoFv4BIK1D5DG3iaWaggWBoQoJlgkJMSwIf92d+be'
            'z2KTzSZBExUPHBiGwzff/X2cuQA0Gg0nyf9LNxoNx/8oA/j4eXH45OnBqys/fmDWfXfcktC5'
            'oSHWmxvfbt24OB8AYiof5dXa0zxbx4fwR45iWZJXazRXm8+BZwEgKbqlxYVVou5tF9GKomOV'
            'SqbfCe3OZJKWFhfeJ0UHEADMcDHGdHdk+OvfcPswM5/McACuD6ZJcpLcxMSE333+VffPGHvc'
            '9wEzs9QXlo4RqACmZuY5LGjG5ORkAJidnbV6vf5bwf0ze98Pu8dNKaWxsbHybxi+/zQnb7I+'
            'h1bk1Wptamb+MThLKZlzrs9h6uJ2SCluCrSL34lUybO8026VPcEkxWwgG2i3th+AvHMHERrO'
            'ibUtKi/fnB9plxWcCQGKJQU1tjdX2nsOlfK1ZrN57+aVO0fshb98f2XBQnFWqRRgEmVWq+ax'
            'zd6RzTk5zCalbijT01YfHe1ZnJ3G6qPo6ZP1M8vLqpgnKElgJomQQYwHUk6SxsyOCEUb1x+2'
            'hAOpt8tIXco9QYnkvXfTM9+vdcwOrV5RdGywkund3OKpF6+DJaUECMmAhJTMutADgDOfLly8'
            'dHZleenLYAhQHdjvKx8geLh9xThxssraplEJO+5SmbnMEzuW9QS9C69a21tvW50OVnQO/75K'
            'CAG2WlCWSAWkHf8xIUrM+fCN/1bHvQImJD8+Ls+BHh+XZ+cK+Am1eJH0DFopOgAAAABJRU5E'
            'rkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAChUlEQVR42r1VQUtUURT+vnPf'
            'e1qjo6gREdbGRIzARQQt3PgPWjhLifobRUqBP8B10HpsES1bRCG0KBdiksQEWa4ksxnHGJt3'
            '7z0t3htmtDfiSHo2717eO+e873znnA84ZWPjoKryXwOTHmdhBID3H0vDlOiZqoYiYtQrm9iO'
            'aQpQqN57RzJWX79768a1zQAARINcb1//VKVSrqv6bQVJqHYWn4R6BTmU7+uPqjs7OQAIAMB3'
            'SV0AJ+STm+NXH6sqSXaWIPVZ/vT9oQCPfJfUAUBaWDGqatLbSQiXNJEB2YiTIDjMy5uEm45Y'
            'aOcTZNN14Nkh1RmwTtMOIFDvpahqaiWYonbWRQ0fXduQzAQkAUqtQDoA7gQ/6wDg3eq3mlfi'
            'T2sCIRjHMUAdW17bnFLxhl5cO8zWApcHHYZ6LKxtRKEB1G399GNRWMfF7oTwZA5qLtiLqwiD'
            'aCYIg5kjWfRAPge8+BBgdcPgXAT4lmLaOEZsY4Q0QROBGNub70N1t7Kwb91CaMTEzmci2C+L'
            'Gb5Scwsv8/O79fN3YKsWmpaaVEKFDAmYZol8BDXGQIGt29eHS8cp+Mi97V+DeSNxTYVCacwz'
            'ABIKdYdITpsmKhaLpmdiIthbWbFZgZeWJoLJyRX74JWGziflyVrM0mbQtFAoOFUFR0czSzQ9'
            'rSgURt3I/R/HEpCgZVs5Ji0KAG3FYnExeacKB6gj4ABNVwS1eW7Rg+XVr2O9AwPrlUq5Tuh2'
            'uhgzB805Mp9TnX8eXXr7+QJ7ui2c5z8y4+PqeOnp0HpCMu3v3Ur5NVRDihiosu2uY7JwukL9'
            'Eu9XrDeAcylgikI9AYF67p2dZJ5E9GdngbmjPpg7I9H/C8R6LIVTdECqAAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACyklEQVR42u1Xv08UQRT+vrnx'
            'dgnsyQUKK3OsiRbECqJYedQW2nC2hvgj/g8Wmlj5H2hlfYkRC+pbGhEDFRATDQQoKAjcnneG'
            'uz325lmYxQMW5WAJJDrJJJuZ2W+++d57894A/3pj9CEiyvOgAO+Ut8wjn4chac6HAsViMVUo'
            'FFqzi2v3Mr29d6u+H5pIG0lQZwEUgEw2q6uVyofhwcsTxWIxpV3XVQBaRuRWJuM8IAAn40Da'
            '7XPCFmHVqjU4GQcV398AMOG6rtK7JMlaEASh7/uz5XJ5koQSQSJ2irBI3klb6WGStWhOty+0'
            'bUuLYO7m9dzL07D3zPzqJdu2RtrH9hAQAQDpKolorKxo5HJhIjtHWAurXbLPr/RBuWhGybBU'
            'KmF0YCARAhHW54XVAyZVZx2G/wmcTwIiQsdxKCKJ9Agrbq/YKCApAHYSPOgOAHyaXzMigDGH'
            '3gMCEWPPLi1dbG0GOtVvdRSGQ64+xKSBBqxw8Zux01pgp2MJiK7VfoCC+1LXBdWtIfXOjjn5'
            'kY3mDoQHxO4CICBgbQbb+F6hPkCApCilIOQ2KGUKKZSO8uGr9/bAesVSaS2I+7MVNo2ybLQC'
            'GwDw5E0bARG0enq6Ud7aendjMPcoStOdELgyvvFFaXWt2WyYOAcXoVH7xvVhYGNjY8fJeiRJ'
            'AATJ+MT8lyiIsDzP4xFLghOVLvoPNQQ6AE6OgIioKB2XjuCDX+fmeHVoSADg8cNNnojAL6ux'
            'PkqGADpOxe74RniB7EiOPQQajSAkMTQzv/LsOCXZ09fSV6k3wxQgImJivCUUERC/59rCUBzL'
            'snQ2mx1xMs7IcYrS/r4Q/rpApxl7DxgTam1rNAN07xJYXl42AKDI6Wq19rbq+6Hv+8fy7ca2'
            'pVtBCi2DWOkExihqRXAaAFx/+ewfJ4k+zZ57wJSXx+1DV3hAPo8pwODFOXmanXn7CXSGcaVw'
            '/jpeAAAAAElFTkSuQmCC'
        ),
    },
    'layout_side': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABcUlEQVR42sWTvUpDQRCFz8z9'
            'MRrBTohdKht9AatYiPgA9wWChYr4Cpv7GlexTCP4AlrEwl7QSrGRQAJqQBF/drMzFvcmBjQ2'
            'EZxqYeDMnjPfABMWjXn/VDpWYD3ZOgzDeMU5KyDi0TbDwnIFd+W9YoB6jucCtU/nN4fz9bCQ'
            'XvLiD5T4lKCBgjwAeIq5pFZew+UqR6VjAFDx4ChG32kXAMJ8DlkRd3VylF389M2F7f3H8se9'
            'AIAS9dV9hCT0PhQAlDSIpo0x3Ol0gkql4gGghRrX0JJmuzMLigbWGEQMyu2HQ7cimqapJElC'
            'WZYJAMA0cJauymJ9V2RMxDzpGv9fYJiBMlMRIhtjNA+xxTVj0Gw7BqLfBEjJu7c0TQWAfLVT'
            'OQOwsN14GawRRAJVgeZkFiBpzBwtrSU73e8gvUjv+ajam93I7YqPKZqCOi2NgISrgINN8bYO'
            'IqYC+1AtBMBM/xIPbvV6gLI4G5DS7Z8c08T1CUWIo91oP1wkAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAABvUlEQVR42u2VP2tUURDFfzP3'
            'vkc20SLBVhTZ6mEv2KTT2mIRLFUQxMYPoC+Lha2d2NilWj+BlV/CB6IGYYuAhVkxm928PzMW'
            'G3RXdjcB187TXO4tzsycOTNXAMhz7RSFcCZ06NH54wV62Y7T7RqrhgDcvP3gcpq0royPxwSz'
            'uZnWRCJDvrbu+GDtOpFDINIYHtYviFSDvQ+vNr9EAHe9G2L6JFYVEpK5kROU4AmattC4gTo4'
            'SpCaGKEa18+ApyeEruOjH9/M5Zo1pbg1Ihp8mlDZCsr35tAvPg9Ut+pqVAtEh9rKJoKXAPGk'
            'bnVze/vm5afTNGrff3EQVRVQRBR3RUTdJ/LFKTUlz3MFKIpCsiybybAoOjHLevVuv0xgY2HA'
            'OH3p/m67ADOE29s71utdtfa9R76sAl21bf4T/j1murzcNu81z3Pd7bucjdDx7tJt0S0nxn5c'
            'nUroYKqiNzoP29Y0C0cvYb/53BxsurUMMNx/nSIT305GT8TW1s9vHY+GH2NI50Z2jhCPnJM+'
            'Ay4Rk1bqKG51qmmgKSWdIrTXTV2+q60hWLVwfTkVVo7cdIhNrS9qREPc419AVv0F/AQt3dEB'
            'UY9eOgAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAABgUlEQVR42u2VwWoUQRCGv79n'
            'ZiG4CGIIHvRkDhLfwoMPIIxeBU+CePa2Bn2HnIScHV/Aiw8haATxouAh5BQjuj3p/j1kQ7LL'
            'zBiVBIT8UFTT3dXV1V1/FZwydDiYTCbhT43XeTqwqMxZQAC37z28psymoRIqjDVkFGiJuuLP'
            '48c/508LxlkQcNb9T5uXv5QAtMWFaqm8FeM04ryDJNnuOtwKwtihHBWji8t9987ttzFACVCR'
            'olUloeevX208Awvk/qDN9Qc/VkO7+2E25yMbC0Qw+SDaI7MCXADUddP/4c4CKL1XgGbCglZx'
            'uL3suuL29jsdz7A53G0CcOIM6XLgBT2Ptdq9a50Jcco4d3Du4N9RDpTwbqK9b/pJeFKirazc'
            '7CfTyzqjvyCaIYESQNPU/aVAwQD7GifwTFjQTvP94M6jG6OlcivGaZS949+U6+DoaXF19PXS'
            'k6FyvfbxxfLWwRNV6Xsb0xugQqEAy+p7ZoNA3neKu28HGs7e2bXM/7rp/wJH85xXHyY+GQAA'
            'AABJRU5ErkJggg=='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACC0lEQVR42u2XQWsTURDH//Pe'
            '7G6aEjGCp9JDAyp4VbCeNhc9eFHQ9SjioSj4EYRtwA/hRenZXOpBKnhJTkWwX0BKbi1U0Gij'
            'ye7mvTdemrSYWJJ4iODO6fHmveHHzMD8B/jfjQaHOI5VowE1e6gGgCqA9dPfVKtoAg41cv9G'
            'BqIo0vV63d68/+SO7xVuZ1liZkmkcgm6/mXaL65pIDmZ3KEJnPP8c8ql3958enV+M4pea26V'
            'ywqAVULXPT94SASwF0wJoKCkC8dnoIISlBTGAjhnoAsMm8pnAJutckXxkE5cx1pj0jT5mCS9'
            't0SkRGSyOhGTkq4c+t6KUOeBsYmMJSAYQ8xE+Dm44pN+rT0GYed9/cXzWeq5vPbyapG6j5yF'
            'A9FIQ4sIiIgdjn38e5UEWAjDmI98E/XD3sI1vdT7YA/sfln47FTQPJIlgWs2ayYMYzSbtcka'
            'MhLZfXfLXrzw1NLU3TNnywFygBwgB8gBcoCRaSgENRjHYRhPFGSvs6WXwpgOJNOC4t8AEAjo'
            'HY3habSh2QWwfGm9XUR3dgBr+waCKzfuPX42iyT7/mNj5cviXSOAYNxfghEREI59QwAiVdKa'
            'OQgKq+wFq9OLUoZwH1/9EvSfRSlzgZGlWBwCVNpttwPAkWz3s3QjyxKTpslMsjzxD8lJR7tT'
            'ZLkiVgTaBoBKuzX/5SRfzeZuvwAEluJH8MxCRAAAAABJRU5ErkJggg=='
        ),
    },
    'layout_side@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABbElEQVR42s1TPUscURQ9586b'
            'cTQhKYT0imPj9oIg+FuW/I/g/xDLFCHkFwhaaOFHYbEpkkVjUm0IS4iG7Lgzc0+KmR1WWG02'
            'RW7zLvc9zj333POAOYOTRBKffEhqVj0AwPnHm/1P335u3d3dOkibXLqAhRj4+t2w1v3RNFBl'
            'yctI418n/f1X3dC07+T5nz2HDmSMWEUVAORVac/i4Kd9rlicfgAAeQWLE5SFBi0DAeP7YtTb'
            '7GSXM/lvD4dZNnIAEFmquA905gBgjRCMLCxKsgsplmSS7M2hgiTbWNdzkNaMV5+s9WvnhSCS'
            'fg04SSfpu0d1Xkr+mLg27xr/JwCCkmwVsFbEnToPU96YaSQBci9HJB3AtGC+W6/xd5a5N5Z0'
            'SA5BLQCBJIkXO6e9LwNF9sBIy2nwt8f5yvuzFzULrxLGC1ChtAUA2UvTpddFcduFw8AKAJBG'
            'RIkKm5nh3Un+eWJlL8YRxat/8pnmjr9kbLJko+tV8gAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAABzUlEQVR42u2VP28TQRDFf7O7'
            'Pl/ORhCEiKCyUAoKWqBMvgKFS4rA54BTREEJLQ0fwCVCoqWPgAYJEChCFEQBByIFYWvvdobi'
            'lOD8cULhdDxptKMp3mjfvpkFoCxLZ2b+X6I/ME/ffL/fnHt5WTpOAwLw5t1G78y57pXh1hYi'
            'Te0Qauh24NGztr14HejkTTkp5osLItX2+ocn859DU6zv5HPFvTzbwYdwJJ8qFIXhsxx8i9Ay'
            'koKXmhCgGtcPgPsBQC25zY2vP0h2c1QlqaoorVZmk4TjbefDwiitvZeHnbx9K8adWsyCQa0x'
            'BbAIEABEcCklvXGt9+kkjXorw5/5nHdamUPEYc1p1kjlJsQUM3Nm5gaDgd/Nd6MsLTMzl3lr'
            'Hddwn2AiohOPte/KS0umIqKLd7/bcf6YuXf+E86YcMI27qBtlpdxZubctNE8aBsDm7DNUYir'
            'q9BbGVb5SYRmqPfevXr7ZTGKTB29iwujdPuxzv+qkiKimCmgmKlI49sA4MTrwqXL54ffNj92'
            'Q4C59qHORRuKInD9apvna8rZosiSgmmducyTomR7hN6Fp+PR75fjGJEqTl1fAUhRjRSoq7/r'
            'ixpxPqxzapjlF/AHRVss1KyLk18AAAAASUVORK5CYII='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAABgklEQVR42u1Vu0rEUBA9Z5LN'
            'Kj7RtVNsLGRrP0D8B60s/Ac7K0V/Q9xO0H8Qa7FSUEFFxEbEYrMqSNbcY5GsGkmCDxQED4S5'
            'YSZ37kzuOQP8MNhZSLJPf7xc4lyhw2+AALB3eDpGCxqSKmbmyYmvtWUhAUEFuLyhFje6HrO7'
            'mSBHwCDHhfPG8JUPACa/p29gcCYMm5HkbgWSkPITJL4nZ4EX9NeKzu3ad70A4AOAq1pkQGzk'
            '2lR9fFUSSaqs9NH55kR3tXWSbihAfGNhgntJkMTQk+SlbwYgLugRQaonaHsO7MQLIF9tuswk'
            'eFPfbhKR/xfmtg3Ah29IXgK9s1nUZ1Xoy4H99DX9T/Cf4PvwSyQ8n2hH28Uk/CjRphMi5ZNp'
            'a9aBXyGaFJPs6E+xFKQi+BBVYkDpg3dWcaYd+wcXk31DQ8dh2IwI3aZimntK58iuQDq79oKl'
            'zZEyua6frteOE7nm00MrbO5AqtDMg8SiNpOAQPgmxVHroGTg3P/eyPzTQ/8ZDRGqodf58/sA'
            'AAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAACJUlEQVR42u2Xz2sTQRTHv29m'
            'Nrv+2KURvCehSC+CRcF6MgEvetFLchQRj/0TPLTgX9BeRbwJOZSKlJ5k46m0RBCkF8EQelGU'
            'ZkpKTTeZneehpI02arIeIrjvNMx7vPnwfQzzHeB/D+ovmFnUahBALXGzGoDFhSJu/q6iWMQb'
            'wGKR7L+hQLValZVKJa5v79wLpqbutrU2tq8Nj9bEAjifsdj66NDCC1d6ztHez8Gw1slcEDba'
            'e/nh2cXVcrkqVaFQEABiy3wjCPwHBMAPfPDgfP4QMQO+B+x8AyjTg3QJYgi8tQbSU4gj/gJg'
            'tZEtCHUsBdF+FEVGa11vtVprRBDMGGlOhgUFruV3205e2rP3TafHPIyfYAwpRYSD/pYazHue'
            'q5jx9vrl3JNEA721d21mOvMw7vYsEYlTI2AGESmLk5z6sQAA+EzIrNBsKuRyZpRzV9Yhl24j'
            'np3fzXaMMxazOqUSkS0RmTAMUcrnRwJAmXn5DsWXHn2NSY4nmpj0NUwBUoAUIAVIAVIANeTN'
            'Fv3nOOTRPNnKOuRSlWl2fld2zF8AEAEAdUpEBsA4rczykSHRM9OUHODwMDJEuLr5vvk4iSV7'
            'VT/IP33NRgLMzHaYJWNmEE5yakB633Vdlc1m5/zAn0tiSq90gDjswXUJPNyUKuUpdCOcOwZo'
            'NBoWAATRRru9/7yttdFaJ7Llnz85xF1XxvxrWy5ICQJtAEBBNyb/OUm/ZhOP7wwV+4Bn3h0t'
            'AAAAAElFTkSuQmCC'
        ),
    },
    'zoom_in': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACbUlEQVR42pWSS0hUYRiG3+8/'
            '/5lxZiIwcgyLaNHGDNq0sNVZNI6iJIIcg2yVhVabpPans3BZuOhC5UYiUA5G1nTRZjNB1Coi'
            '0IRsIzWElBd0nDkz//m/Fl6YBgt7l//l5fm+9wU25DiOwF/0rzvafOC6rk60n6uT0chlaE4A'
            'pEggVfo5fyed9pbhOAKuqysNxNbnjgtWKBabBaOfmWeZdRZMA+befTOJjp56uK7ejoQAUKt9'
            'qRZSzjLrzFp+pTskIycMg0kJ+TEE8YKZq41csT6VupffgOYtAgAcMF9h1uLlyK22zPjwEgm6'
            'pllcTY/czpb8xaSQ8mAxIrsBYstyjHICuW7HTaqkHrd09baa4WhfsVA4DABtZ/qfsp8bKBUL'
            '75jRCuBB5QgSAIhIgTis2dAAAcy0PiCTEsRgmAIUbJfCxlJ4XEqz81d+7s2zhzfbNdEMiGae'
            'Pxo8BaiFcCR2nAyMwnFEPN7AFUtkSti9u00ZngZjPggCm6BqNJEwBK0JNlOa9be8v9qcGR9e'
            'sm3b8DwvKIvxOqW9+8t+brUJQLWU8gvDuCFYDJoy8oGh51gHb3fFqt8nTl+s9zwvsCxH/lEk'
            'wBGAqxsb7Uj1odqz0JwEsQLEk5XVYDIWxaeqSOyAX8h/58BvnhgbmrIsR2YyrqKyvm7bNABo'
            '6uo7KiBehULh/aWin+WgmJwYG5qybdugymKV5xyPTzMAeJ4XtNi9R0DGazMUriv5flYJTqRH'
            '734m7ECbuM2d5xvICE2Gq6J1hXzuh1Z8TOzEIJNxlWU5cmJsaEordVKp0lcGBhdq9CL+R7Zt'
            'GwCQTPbs2Tz7DVL3Ih5MkX0jAAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADh0lEQVR42qWUW2gdRRzGv7ns'
            '7SSpp6mpikRNwaYcq6mx1SLohkKTxjxUK5ti+uKDnBIrDU30IVpYF4o+aIwXJC19kBSqxlOp'
            'BNSegglLLXihINqnVsUo9JJKTJqcc3Z3dmd8aIIx2VqK3+vw/8038818wGK5LoVSBClyHIcB'
            'SF1bLPIPy6We50kAaOvc00xANhOCLAH5I0F0qjhy6LdFM+oGQJcCnrS3777HNPn7hm4+wTiH'
            'UgAhBGFQRhLHbweTpX7fHw7nZ1OhzHVd6vuvqtadk/UG418bVmZjWCkdF0G4XwSV10UUfg8l'
            '66tqsk8pLd7YfF/DR47jwPf9VId03qhCIg/rllUflOf6ioWhHUTy78xM1XMaVUXM8kdLs9Mf'
            'Z6qz266qW/s8z5OO8wm97pFbO3c3mUb1D0FQHj1ZGNoOAFt35B9fUVvnl2amWk4Uhnzbtnnm'
            'tvW/SyX1GZj13xQGK2n3eW0XxR5jXFOQ6nD7zj1rO3b1tFBCNwTluRgKD3Ts6mvR7li/WiZy'
            'xDAzq7Kssm4++WUu+TWgXAUoQJc/qxj9lpV9tiwVRBSCa/q7VsaCmK70E8rOUsalDGX2eilT'
            'ACCEToAQQmK6CVQ7EJXLW6QQezXdiKUQe6OwtMVg/INECjuJI0oUvQAAuVxOpQKjBONhpSRB'
            '6L4TI+/9Mvrh4DgIfrQyNVwp+dPokcHxsHJV13Tz6TAIzv+5Uv4KKOJ53jIgcxyHff7p8F8N'
            'jRtqq1esfPLue+9vbGzaNBaF9Aoj6oKUZGxN08N3UaaNGqZ1Z5JEXaeOHDr/UP6idvHMmSQt'
            'ZeK6Lvl2akpTl+LPMtW3bCuXZi5BqYJK1DlQ8ghl7BnDrGLluekXQMllCrK2WDj4mm273Pe9'
            'OO3rEQDKcRw2i7qXQGmPrhu3U8YRiwhJIs5KIfcrJjmj2jHGGEQU9hULQ28thZIlcAUAm519'
            'Vq0mGwkhNTHUZPHoO+cAqFan+xVdNw6IKAy5phuxiFKh/3I83yrLlM/nNQDY6uR7O7p6VFvn'
            '80FHV49qc7p7AcC2XY7/qCOy8GhzuZxaaKEFJ21Ody/X9IE4FiHnmiGi8MWTxw4OwHXpDftt'
            'qVKgEWdcjxPxcnB59RvsZoETE760bZd/9cWbpxsaH5zTuNZOOUccx3pSd+XoTQMXQ8e+HDi9'
            'Zl1zJJUkgVVq94eHA/wfua67tBzI38vOn8PFU48IAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAEWElEQVR42q1VTWxUVRT+zn2/'
            'M9MZNKlp3RiJmCI1muJGTMgUUpkGtAv0gtANAiktcSQsjBIXj7chMUEJQejYpMSfWH4eEKMY'
            '2/rHI3GlMTHK4EY2lIbUGmVmOvP+7rsuytRSW2iAb/du3j3f+c75zrnAPOCcK5xzZe55Nmup'
            'lmUx3AtmB+jszmc2bHn98dzmPY92duaN2QksNh7NDW7bdpzb1NfBwHZJKVeDUZOMY8mIroBo'
            'RIThkdFzA79zzhXHccSiCeoX1vHeA5pq7NN0A0HgIYrCMkmpaYZpqqoO36+W4zDcOXL2g9OL'
            'IWH1zB3HEete6j1gmql9cSxQq1YGIaNn9Zpo9kLjYRFF671q5RtFUdNM007meG+X4zjiTuWi'
            'mcw39qzRzMR3cRwLIcKeUadwnHOulGTjZ5Dyz5Gzhe0AkOO9R3UjuTvwa5OaKp44f2Lgr5ux'
            '5IIKAIAUJa/phozD4ONRp3AcAP7Ggw1MUV6QROvr/404hdcCr/abmUw1hpHSDUBms9aCKlTH'
            'cURX1xtpH5XVge8RFPX9rq7t6arxEGOslBFCVIlQ7uA9SxpMTdW8xvINOTFAxA4DWAfgcHs7'
            'Yte9TQ+qaqmZGGuMwqBMJXapZhhDhlq7TgKXiZAE8JgCNiZifayEiT4w5WIsBEkplwKAbdvx'
            'XEfeQkCKFkkpYxBUXZ/SCXISRNckcB2AhEQkgXEQjRNQ0SQMIgKA8E42ZQCglGkcMr6q64lE'
            'TTNWjTqFV78cOryMGepKQE5JwpVRp9BSuppuGXb6BwNEXYwpkgiXpy1+WlmwydmspQ4PH/Gl'
            'xFeqqoGRfGumQbGvq6rRAImmbNZSXdeO1r64o4mRsiMSIUngcwCYmLhECypob0c8baLokFet'
            'eJphrsnx3Uc783nj/ImBySgK9xDRXte1ow7e84hq6o5pJpr9avXXUacwBEhyXVvcdpLrK+L5'
            'l/u4qqqnVFWjwK/9Ikl+yATcGJQghdYDcodpppo9rzpGmrKKCbk6/ofODQ8f8QFJAMl5e2Db'
            'dsw5V74+0++IINoYhcG4mUg9nUxmDunJ1M9mKvVDIpl+WzcSzUHg/UhB1C78cJthpoZkRhyf'
            'TnI/TZPcipkBKRaLknOufHH2o8vLVrR+Ekk2FodBFIZBJER0TYTR97EI3xk+NbF32ZMNa1Pp'
            'B/qnKqWqYZgrl7a0LR88dvCMZYG57gUA9vzbdPbSW9h4kjr4rowC5ahumN2+X6sZRiIR+N7J'
            'Ead/y3S598t6uf434sViUQKSslmo27a1w3VdWSdubW1lxeIlXCm+5/1R/Onc0pa25YaRaLtJ'
            '0jafElrkmyHnqrCs/WTbdpzjfSd0w3xlrpL6Xbr7t28hkmQi8GtDN2DuzK3I+MrdE9hw3Quw'
            'LLDBYwfPzJTLq02l0kueUYJKdfDYuxcJ94xZSjbt/jSZymytTpW/jUOx9bmnmiZxf/Cf/zds'
            'zr/Z2Z3PzD2/H6D5vv8FFVgmynYUZgUAAAAASUVORK5CYII='
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAGS0lEQVR42r1XXXBVVxX+1tp7'
            'n3OTkNROJDNBGcNATUn9oTJ0EDq9ONMEHAtMOznqaB7aoheCUtDqS304vU5/fChWGw0Rpwgd'
            'ai0HmY5WJl6w5tbfsYN1HL0iBWtGh9R0KEb5ufeevffy4SY0tQ25tND1dM6cffb+1rfX+tZa'
            'hNmNoiji8fEuOtM5RnPa2wUjwKpV8Pl83uMKGkVRpC62II5jjuOY39IhM+zMmPQum83qzLz3'
            'LSOP94vHPECqxPyCYv7DT5545AUAiKJIJUniLguAOI65Rm2kVn9y7udYOAfIdcwKoNpyEYF3'
            'tgzQzx3ka4f2DT4LCAEklwpAvdHhH7lt83sWf2DOj7QON4r3bUQM4leZJiJAoFnxNYr4jgVd'
            'S4MTf77lZ1EUqVKp9OYYmDq85xP98xn8G8XqXdamYFYQ8b/z3v2UiY+JSAZMNwD0UaX0u51N'
            'bZhp1OXy2d2FZOiOS72O1wB4emxMtb6injUmWO5c6onoX0785sK+HU9Nug5IjeWbo9xVmsxX'
            'iPnLztlKGGbCSrl8V2H/joFLAUG1QIt1sZi3PdHGz4dB40A1rTgCnfIiKwvJ4HEAtDra1KdN'
            '+O00rVo4t6JwYOdRAOjp7d9ijHnEOutIUEagrh1+fOCfQMzA7GnKAKhYzLsoigICbbU29czM'
            '3rkNhWTw+JpPb2nJZmNFoIBZNRNwNZFWS3M50913d1Nh/46BNE0TxUopY5qkmn625hTqSk+O'
            'oogByGlq/RCxWkRE7Jz7feGHQ08DwPDjA/8pFvMW8BMiXgBJFePUkZ0700N7t58FACF6wHvn'
            'xXuB0HoAKBbzbsY0n2Z6fLyLAEAJLVFqMtWs/LhG++Y+AgzgnQfd6L0jAbGFv72nt/9kYIxK'
            'XfVki7x8eMK3nmClrwGhY020Ze5wMvByPQD4TOcYTcbXvKk898LHao7RYybMPKqDzG6tzWec'
            'tSBAGRM+aIJgjw4bdkHo/iRJHBH9g4ggIs2W7TsnA3t2BqYeBFK9IA6MEAB58afTarlZREQA'
            'pkndsGnVCsQBogQ4Xfsf4WRcO/aU1puGes5f2wUAvMdxEQERQSAfBrAbTq2AIgZSx8CtyoQP'
            'pmnFAbyWIC86EuXhzqxbd2dzGfJe8QIiOeXD/44BQD6fn1UZ9apV8MUioJR/zrm0yqQCAGuj'
            '6AvbkuTho1ML13x8099B5ABY7fCXgweGRqe+dffmIqODuRARAH88tHfv2VclfZYYyOfzPo5j'
            'Hn5y5wmIjBCzaG3aJ3D+PgDo7utrWprLGQi1GBMorU2Yat+cy+UMILRi3Z3Nis0D3llPrEhE'
            'HgNAIyP1paECgLa2Ni6VSrJw8bK/MfMG51yqlb5xQdfSVw49seuXY0eO+EWLl7WCaH5qqydE'
            'qe8ne4Ymbo7GrmrQwT5W6gYQk0vTPxX2D/XHccx79tTXK1yI0in57O7deH9Dw5x7yuVzFaNN'
            'aL39gXh+uJB867larAHr1299RzXjVgskz8SdzjtPzCLOXldNvb3pg+0v5vP3yuT2Um85piiK'
            'OEkS1xP1fy8IM7enlTKU0vDeQbw/JkQnAQkJtFBp0+adBTGDwBVbqawlyCnd0PiLNC1/t5AM'
            'bZuUeHcxEK8px6VSCXEc867Bh55a0Hn9v5nVclYqAxBY6ValdIdSej4RNYEAVhri/fOumt7C'
            'TOfZmF97cRljwuUd1y5peebg9uFsNtajo8X6ANQktChxHPOjgw/9duGi65+EwoRAmsX7jHfO'
            'OO9SgbwEwa8E8tVmP35XRTdpZn1UIMp7571zPgwbVnZ0zg5iRqX6/5LafeumNm4MrybrrTPB'
            'S1N1ABDq7vtSI1fO3WeCcFtardiaY+KCsEFXKue/XkiG7p7pOi4ulXHM2RFwrRi9vnUrlUqU'
            'JImf2rQn2rQ9DBu+WK2ctwDVBYLqb56E4vhemqZw0z2hbDZWtZ7i0kAQLp+9KRDqcg4So6NF'
            'yWZj/czB7cMdnUtawrBhpXOpA0g5l7rpgXmhv70SA83MTMCZINRptfKNFmTu6epqqVwJADOA'
            'KFuBELNiCGCt7Tx84DvH1RUC8LrrCILMShEhAp1zSLsP79/5/Fsd6+plQgPAmt7+b37sU1vP'
            'dt+Wu2lKZ/A2GdXGNqBn7YZFb/fhbzhRT3//HyqEWIO+VOdKAAAAAElFTkSuQmCC'
        ),
    },
    'zoom_in@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACeklEQVR42pWS30uTYRTHz3ne'
            '123OOTdNk0GFaMjSKJkXCf3YSguMghBH4H033QR1/+IfEHjV/9AbFImU5IUr8wfifkDpdFuh'
            'tk0b4n61re193ud0YaNhGfW9fJ5zPnzP9xyAnyIiBkfob39ytQARxZv3fkdbu+O+4PogInJk'
            'bCqymXiCiFlFUdj4+Lg4DMBq80IgcsVqs7/mmgacay8EgMFoMIwgk74WMumrA67ucLX2MACX'
            'VzePWxqsMS60t/u50liDAQYQAMvfWchmq3/Fdd3Oc8LpcjlKAACISFUAQ0RCYg90nbNzne03'
            'PX0dGRDwiIA9vOg6lUzsJq+bTKaTYNbGEJF8Pp9U6+AgHIShYqn4PLD6ZTi2+20SGHYBQNdG'
            'IjfZYmvpyGXTi0LA8J9CrAI4ERlJInEwFyACIAiBRESArA6B9KMBQry0WCwjK5HQu652y20C'
            'WCei9e4Ttltaubzfcqy1H5E9VRRibrebfgvR7/9sNTY3rgFgqlIsjXKmtzIdGTG5WG8yTGma'
            'Ft/aidy44/FkVJUkrxf1WgfY39+ZTadSQyDIbrKYo4zYY2Bswm5vCuicb3NNm3d2nl9a/LDh'
            '9HpRn52dlWu3IBRFYZcv9K6FAz5nRSvfkyU5IdfJsUIuezef2htmEo7Wm83dxjrLzFww2uPx'
            'eHgtBAAAFOXoc10OxXr94Xg8msxTYD2emAtGewAAVFWV8NDN4689u8HtBnoGAF5Efenj5hmD'
            'LM80Wpsc+XwuWa5UBgfOdoThX1S1OxeM9gQ3EomtvTKtrG3vzIdibexfANWZL/WdXi2WK9cK'
            'xcInApow8kwa/keqqkoAANPTC83Vtx9jZzzwct/dMQAAAABJRU5ErkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADaUlEQVR42qWUS2wbVRSG/3vn'
            '3aSZpE5K08Z5VJAWWpW2uCoIlT5WVGKHWLBjT1UgpZUCSFYlxAZRJLpkwQaBcJGABaIbNAtE'
            'wHVCcTqJG7vxZPxI7LpxHNtxbHc8h0ViCMEJr39xF/fqfPecX+ccYIP8fj8nIoYWChAJW71t'
            'FPsDRvzqVeYCQDiWPt4g9rQkiJ1glHRq7g/HHu+dAwAiYowx2pbq9/s5ABg/RQZv301/G89W'
            'aKFINF8kypSIzHiOJiKpDw3DUImIbZcpIyIOgEJmuk9WhB893d3e+9nMVw3H+bT2sD4rifJT'
            'kiS+6u3vO27P2Td9Twy8AIAYQGiV6ToQP09aN5N5h0KmPQIA4Wiy716mfP32TGJfNBpVxiPJ'
            'zzNlotDU3JX1OGHLkn+ZST4Zz1YoeGfum+ZdMBx/Ll8nujWdOA0AhmGIv0bn50NT9oOxsYTW'
            '9HMziwNAo0GntB0aAfg4OD07HFsonQHD0Wym4DDXPWItrJ6R9uzfXatWv+ju2e0R9cZBALix'
            'Hr9RIgCQ63rIBRyiexIJox5P+yv1ag2l5QLa2to/6upRcX8Jo5KsmJqmutxF51bV8rWD2YIA'
            'Jrh0gkvs3cVs+VxlpXxxp647lcrKxaVc9ZzrKJ/Uaquni8Uyd0VpHgBeAqglsMYaRi636Mqq'
            '8oZveGD2Me9Og1x3sndvlwiiO0O9mlGvlmRd3/ViIb8Y4yv74lv1Iyci4dlD++1yafl6n3fv'
            'sYlI8rNJ2+4iUTbzDyqvC4oyNX43fVDX277r0PUdXJAu+Hzs4cSaXdSqDxkAFgOk5enE197+'
            '/ufTqVSm4bo3nIYTFTg/KUvyy909jwiJpH1BEISsyNiw79DAewaReJYx5y+j10w/EAgIjx55'
            '5jLn4msdeuceVVNRLpVQrayatXr1HeJcVGX5S0VRUSjkL508PHStFRSbe2psLKGZVvbojJ0/'
            'FY7nDjQ/Dk3Zb8+klml8OlmNJJYoZFojAGAQiduNYssJGCeSACA4aY1EEks0EUn9YyiIiAUC'
            'AYHWVtbvzdsMCpl/hgZN61JzY/3tftuspmch0xpp7+j8oFJZqauqJq+Wy2+VcvH3+b8FnmXM'
            'MYjEE4eHrhWLhTdVVZNVVYULOo/BQRH/Vc3yb5nWaDiW+d6wLBX/Vxv9bXr/G1068GaaREY7'
            'AAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAELklEQVR42q1WX0ybVRQ/596v'
            'X8PXP/zZV8qyWWBTlrE5E4ElxOyBhCc0xhglI3uZzmSJUWN82dQHTEx4MjHG8GS2GKNuFuPD'
            'TFyMJsW9CLSQWWgLZbSUQpGthULpn6/td48Po6SwjhHZebr35N7zO+f3/e45H0AFcxJxJxHf'
            '7Xe5XBIRMTiIlQcYCcatE77oc4HwWlMwGDRuJ+B08v3Gw93BEVGM+SLdsixf1nX9HEO067pO'
            'nPMQMvZ7Opv7+qUzzdNExBFRfxIAK88KEYXbNz9gNpn/UFXbG0bZaC8UCikhhKaYzMdV1fau'
            'WakaG/WGehFRr0RjxQpKmY9OhgZs9Q0fb6wnoVjUrwGHbyC1Msn5IZlZjJ2Fgv6RxWLt1nJZ'
            'yuW0186ebrzldDp5b2+vvhfnHABgZDLc5Z9PkPfeSnHMF367VJV7KvKr2zd/vXTe7YsM3lve'
            'JI8v8sAzvaQSERIRPpaioaGHC47sfWt1DWWz6e/Onmq+DgBwrK3NbJDlVwCwp3ShvdXx3loi'
            'PmWzH1ZFoXgBEWkYgO9JUSDwwJLS0yHFZFJz2XxbbnVj9nCrnSUSCStohmlkGMNMsV1pUCWR'
            'jKbSwnz5qKPxq+XYwu321saXSxRXApAAALIi12AwGNTM5maqxljwiRrlZy1F3Zg36ICokKDj'
            'YOSLBs6kNVKuEophTcuiENQMALAVHAGAKqqIcb0ohBCIIN2/r8uIFEfEJSL4l4gIEIuAEEOC'
            'GALbNMqSkTEGAFDYl0wVlo/puohW1x6qkqqVzo5TTW+ddNQ9K+T8i4iQRoBQx+mmE9EZ84mO'
            '55uuaVrxVVk2EgIEyoRCFQFcLpJaWlo0ALqtKAowpKvb/AmTbDJZzARgJyKpqwuLf3vn7LIs'
            'X8pmM4hAtwAAhoeHcc/WQEQ46p9rGQ8sZmei6+T2RQaDQTICAHh88x94ApGLAACeqTmH279w'
            'JxLXaHQy7N26v6dMdz40b+jNKsX0k2IyYXJt9R8A+laQ+AuYoUpC6iGCS6qtviERjy9yJjqB'
            'Gc4tBSd+6enp0YgIEZEqqggRxVZvGRrxhgtENGirb3iBS/zLvKYBYwwMBhlyuSysJ5PuTCHd'
            'ZwT54hHHkc+L+TM/AsAFAMCHetgJgrvbdC+ifmciaLOaLH0EolvX9WOImOeMBwjpt4FPP7x5'
            '5bMvXj/qcDgXFiKZ2to6ZX19/Wb7yWf6tjoxVaoE9tuKiQg9c6vV4/7o97OxFI1NhTOzsRR5'
            'AtEb5d/0STMBXS7aMVyIiBMR7+/v3/Z5AtEb/xvkcTSWKYftBVI6J+1nyD2CiEhEVFJfnycQ'
            'hdo69fzaajxbW6ee9/ijIp+kdwBAO+h4faSS0cnw5nKKaMwX+QSehpWDjPsXf1jeIJqYif55'
            '9+5y/YF/EMpBSuup0MqVkWDQutv/VEHK9/8B6t2GmfXNn6cAAAAASUVORK5CYII='
        ),
        32: (
            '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'
            'gD3+/R/XE/1096OsQwAAAABJRU5ErkJggg=='
        ),
    },
    'zoom_out': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACU0lEQVR42pVSTUtUYRg973vf'
            'uXc+grIPjSn6gIjUIIIW7i7lOMqAYsQVIVuURqab+gWXC7lpFYRJ5KadMhhIg/kxENPGaFmo'
            'QbnMIuy7cebe+973aaFXpsnCzvJ5znM4POcAG7Btm+Mv+NeOhQTHcVSq40pSxGODUHQWgGSc'
            'PfFXP97L57PfYNscjqOqBfjmcedVU48nlkG4SaRWFdEaiA1F9u5/nersrYfjqK2cMAAsYw3U'
            'QYi3IHpaLH2/VJh8+BUAUt2DSZ1pOVJqj1b06nO5+6UN07TpAAAFRDeIFJ8au9seHgNAfmx4'
            'RX4qprgQh7yYuAgwMk1bq3Qg1uWoRfryUVvXQEboxnXPLfkAENFjgsrFId8rzxMhA+DBHz8A'
            'AMaYZByGIlQ9iZjSNAVChIMFW6UgNoiTQkRuqS9venLZ6elKQkt739Horp1nfG/tNmyb1y42'
            'UpUDYgHUMAHvec3x+bQ1cCxctnX3n44k4s98t/yiVF6bW48x+3sKYYznOi43GPEdU4yxw4H0'
            'XwGI6Eb0hPS95yoI5oUezbiBez4/PrJkmrYoFBy5WSTA5oCjmpqsWM2Ruh5SqpkxJgH2+MfP'
            'YDYRx8toLHHQLZfeUeC2zkyMLoQirKKvWzYNAFq6+k9y8GldNw74nrtCgZeemRhdsCxLY9XF'
            'qsy5tnaRACCbzQZt1rUGMG0uohtJ33VXJKdUfnxkiWEbCO22XuhrZJo+a0TjyXKp+EFJOsW3'
            'I1AoONI0bTEzMbqgpGyW0l8m4M7nfeoL/geWZWkAkE737g5nvwDQlRUfDNuasAAAAABJRU5E'
            'rkJggg=='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADWklEQVR42qWUXWhcRRiG3/k5'
            '5+xuNrqmVESNGNEmRqQ1ttAb2RvNDwHr32whV+LFhrSVmFQvosL0gHphjVaQNqUgrBKk3YhV'
            'UEmg1kMtKlgUWhCaIgbFprHWxmR3z8+cGS/M4ro9Worv7XzfwzvfN/MCjZKSwhiCBAkhGIDE'
            's0aRv1mSuq6rAaCvsLOHgGwlBDkC8lOM8MTs4YM/NvSYqwAlBVyd3zZ8ezrF37Lt1CBjHNpo'
            'UEoR+DXEKtrnL1UnPK8UrPUmQpmUknreHtO7fandYfwLJ53ZHNQqH0RRbY8Kgv1hFH4JrW9p'
            'ac09aiy1ueeejveEEPA8L9EhXzNqEA8fsluy7bXKytjczNS+hprP+/ufLlXI8tuZbG7ojxWy'
            '23XdV4U4wsrlQpx45d7C8MaUk/3O96sfzZUPbEuejqQDhYs/a6PtZaTavyq/UUua518ODXuA'
            'cctAm0MD23duYNxpDyI/onFMNWPasVKWH1/8Xkf6sJPJPJOLKl0AvhVC0HK5HCcA9TrAALY+'
            'ZxQmnHTqSUCD2BTGaDiZDMLL/gSh7AxlXOtA5/5tyxwACKELIIQQRbdo0Jf9anU6VGFYd2j8'
            'VVsxfppFwd5YhZQY+gsAdHd3m0RgGOM4q1U0CB2bO7L/XQDnmgsffPipm62W1scD35//rU3/'
            'ABjiuuQKIBNCsI/fL/3e0bmpLXvdDY/cdue9d3Vt2nJ8/vQ3fr2o97FdXcyxPnRS6VvjOBw6'
            '8c7B+fuL563zp04lbplIKcnXly5ZZlEdzWSv769WlheNNkcBLBKCuwllTzipFlZdvbwLlFyg'
            'IBtmy1Ov5POSe56rkr4eAWCEEGwF658DpaO27dxEKEWsIsSxOqMj/aJhmjNqzTDGEIXB7tny'
            'gdeboaQJbgBgqxhLt1m6kxDSqmCWZqffPAvA9IqRF2zbeSkKg4BbtqOiMBH6D8drqXKFisWi'
            'BQAPieL44NCo6Svs8AeHRk2fGBkHgHxecvxHHBEhBK0/jXoK1Z30iZFxbtmTSkUB55YThcGz'
            'czNTk5CSXjXfmpUADTnjtoqj5/0LN+5l1wpcWPB0Pi/5sU9eO9nRed+qxa0ByjmUUna8/tfp'
            'awY2Qj/7dPLkHV09oTaa+OnKgFcq+fg/klLS5tn/CXNojX+WXsUdAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAELUlEQVR42q1VTUxcVRQ+5937'
            'fmaGGW3SWFYqCaa1GA2ywoTM1ABDbEJi7aW2bNBWOtSgUWNs4+LxEtPEpNY0baFOgqY20p8H'
            'XWgTB6jKuFUWpvLqRja2XRBMBIZ5837uvS4GkNIZS9qe3bv3nfOd77vfuRegQjDGCGOMbFxP'
            'Jk1qmqYCDxPrC3R09yd273/nmfS+d5/u6OjX1zew2Xq4sbhlWSLd1deqgHJYStkCiNukFFJB'
            'nAXEcR4EpyeuZv9gjBHbtvmmAVYT2lnmuEr1Y6qmg++7wMNwQUpQNV2PUqqB5xWXRBAcGh/7'
            '4spmQJTVzm3b5u2vZY4bRuyYEBzcYmFY8KBZpbweuV7Pw/CVUrFwnRAaV1T1UpplOm3b5veT'
            'C9c639O7SzUiPwohOA/DtyZGh76qlJBmmbOaHj3ie+68Svmz1y5m/17ZklUZAAAgIf2qpksR'
            '+F+Xi0uslDBun3vbL7m/G9HY1iAk3QAgk0mzKgtq2zbv7Pww7kGhxfdKCISe6ex8M17S31cF'
            '9N6lr0Fr1EgYX1yQc1lE5RQAtAPAqVQKRD5fBQAAoEgXa6lCt4aBv6QU1Bk3ro9qlLeGAeEA'
            'UO4OZYiKpIswdxQUMiU4RyllHQCAZVlixTCyIgASNZRSCECgmraslUCbB8TbEkGAXJORAyJF'
            'gAKVoCMiAEBwP5tSAACyhHdkXPylaZGnXIHNk/bQG4xdIbbddZdETU296vR0NmhjmU80hUhE'
            'uFm2+L3/rgEkkybN5SyvfW/me0rVTIDuUQCYsO0unkyaNJUC4TgOzm7Zokxns0Hbq5knFCQH'
            'Qx6gBPgWAGBubgarMlg5ICQk/LxULPSourGrvavvjLJIP8jlLG/d4fFW1vukAnjBMCK17nLh'
            'xsTYuREAifk88v+d5NUrom1vH6OUXqZURd9zf0PA85LLG0BAB8RmAHnQMGK1pVLxFqqkWeGy'
            'RfyDV3O5017Z1igrzoFlWYIxRiZHh2zuh3vCwL9jRGIvGLGak1rUmNT0yLVINP6xpkdqfb/0'
            'C/phintBj27ERmSCf1lucgArzc7agDiOIxlj5Lux8zfrdzZcCKVySwR+GIRBKAS/zYPwJ8GD'
            'T3OX596rf67m5Vj88aHlwmJR140X67Y37hgePDFqmqDk81MAYFW+TddfetWNJ7GVHU4QIGc1'
            '3ej2PNfV9UjE90qXxu2h/WW5B+SqXPeMuOM4EkBiMgm0pycF+XxergI3NDQojjMDs87J0p/O'
            'r1frtjfu0PVI4wpIYyUmuMk3Q25kYZoDaFmWSLO+i5puvL6RyWouPvjbVw0kGvE9d2QBjEPp'
            'nQmPPDiABfn8FJgmKMODJ0bX5Cq5y7H4Y03ELxSHBz/7GeGhYx2TriPfRGOJA8XlpR9EwA+8'
            '9Py2eXg08Z//d+/r/6ijuz+xcf1RBFb6/hd3UxHdAkE5+wAAAABJRU5ErkJggg=='
        ),
        32: (
            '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'
        ),
    },
    'zoom_out@dark': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAACXklEQVR42pWSy08TURTGv3Nn'
            'aBWhQzGi6caQaJDXgrCRhUp9LbpzgXHjUhPjf+BmwsLEpWzc+B/URDdGGzGZKlhq0wexL6At'
            'ttAiFKEvp9h2Zq4LWxKqGPyW5577u+c73wWa4pwzHKJ/nYmtBiIy3s0HbH1nbA+5Ztg5uMYE'
            '4e1KOveMiEqyLLPp6WmjHUCty57gypVuyerS9QZvNLT3ADeZTKabxIQttVi4OjE+EG/1tgPI'
            'F02f7jphSeq6puxUqnftY/1FAJgPZGxSz7HXum6c1MrG4Pi4bQ8AiIgfGMMXzjz5ktyq/s2j'
            'y+PpXVorcH8sfQ8AFEUR/9gBCDeqe9WXweV1h6W758Hu7k4DIEhWq1gplh6XS4UFEHMAeN7+'
            'AGsCNM65mXNugDVLBMAwiAmCAWIdBK4flgR84a+Pwqt5Y2Zmxtx+9sG72J/aVLk/mpmSZc44'
            '50J7xuT3p6Twaj4XTm0HA5G1c/vgaHYssppfDy7lPr9SlB4AcDoPAvZj/OiNDFlP9b1hAju7'
            'p6phgDokq/WCqv7w1n/WFiyS5CiU8rcmRgfiiqKIdrtdAwBGRIYsy+zyxZHYu4B7sN6o3RdE'
            'MSaKYkAtl+5UNrcdTKCp452dA+aOrtm5UGLYbrdr7WlAlg//rr7F5Eggns0mNio8uJTNzYUS'
            'w7/tOAVq34fb7W56nMTkJPgLALeJdG8kPWQSxdlui2SrVMobtXr9+sRofxxHUWvcuVBiOLSc'
            'y2W+17g/tvbt02Kyjx0F0PJ8aex8tFqrX1OraoqDPzVrxQL+R06nUwAAl8vT26r9AgdhPTxA'
            'Gl71AAAAAElFTkSuQmCC'
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAADGElEQVR42qVUS2wTVxQ9772Z'
            '8bigfJSE8qlJkFAaVERb1KiwYMEGgdol7NkgNkhEgVYKrWSxaDeIz77bIhVTqSChqhtkibaB'
            'xE6aOBM7ccDjXxw7Dk5sHGOHmXdZJKOGxA6FnuV7955777kfYB28Xi8nIoY68BGJRn/rwf4l'
            'I371KpMAMD4ze9gmdkQVSgsYpaya/PPzA7viAEBEjDFGW7J6vV4OAP7Hka6xaOZBLFehTIko'
            'VbBorkRkxPI0Eknf9Pv9OhGxrTJViIgDoK9On/NoLvGorb3DM5+b+82S8hcu5Twx6hZCPe/Z'
            '+1FfQlo9AL4GQCAC6mW6RognIfOPVMGi4XCib6PN79GoKxhO3c6WiQKT8W/X/ETDkkenU5/G'
            'chUamojf30qWsWgmE5hMLAwOJt2OnptKBgDbpmPuD9wE4KehcLq7uWmbZ7n44pWUNudcyOa2'
            'VrW4WIjUqtU7O3bu6ssj2wPgn7sAB2BvIiQp20gCFtFTlVYGOjr2nGXgEELAtiy0t2/H80Jh'
            'QNVchtutSy7R0rApAMDBEkKACUm9Frd/WMgXb5eLpRUnQzBo0rImavTqWqlU5lJRMwBwBqg/'
            'Pn9PxjoNc8EenZodbRT5r5HI7nC8sDw8EY8Gg6Su6cfqdVmsdvnZrfllopGp9M+hUKJ1vU1w'
            'yuwZi2ZC6UWbguHZEwAQJFLrbooTaQZQi+HkPU/n3pOzqXTWtu17ALIEOqCp2un2HR+KZDJx'
            'QQiRUxjr/uKTzh/9RMpxxqxNq+esk8/nE/sPHf2Gc+ViU3PzTlVVUalUUHtZNWor1e+Jc0XX'
            'tF9dLh1LS4VLXx7cd6MeKTbO1OBg0m2Yuc+mE4Vj47H8x07gwGTiu+l0kYLhVDWSXKSAYfYD'
            'gJ9IaXgsGm2Ao9lQyOyPJBdpJJL+z6QgIubz+QStnizuvDtOAeNN0iHDvORcrLfet41wNAsY'
            'Zv/2ppbrlcryiq67tZfl8pUX+dg1/q6Exxmz/ERK78F9N0qlpcu67tZ0XYcEnUJXl4L3hVP+'
            'sGEOjM9kH/pNU8f/xXp9He1fA7D03CVtOYCwAAAAAElFTkSuQmCC'
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAAD9ElEQVR42q2WTWwbVRDHZ97a'
            '68R2QhzsNFWLQ0FE4kMFCVMpQj0g5RQuCEHUiAtVkSpxAXFpgUOQQDkhJAS9ARIS0LKgHnqg'
            'QiA5cIrtTRT8EbdOYsdxPtTUieN8eP319s8hduSkTlIR5rT79HZ+b2b+b2aJmpgGKBqg7F/3'
            '+/0WAIKOY40OxhLZ9olY5ql4Kvd4IpGw7R5A05SH9cf7nTOzGYyl+1VVvSylPM/MJ0wpoShK'
            'koX4fdsofvXy2TN3ACjMLI8CiMZTMbMZis2NOB3OP9xuzxs21XaiWqnkTdM07A7nk263512n'
            'vTUYCCcHmVk2S2PTCOonD0SSI56u7g838utUrcpviegbEmKGzIrVqqovVCryg7a29v5S0UCx'
            'WHrt3HM9tzRNUwYHB+VhOVeIiMYiqVem5lYRnrlXDUZTFw/aH4qlr80sb0GPpe/rdxbdABgA'
            'HwjQtB1AKJq+uZCTZiCS/K4GPvCjUHQuks6WEYyk3yMi8gOWQ1MUj99v25TbSbvD4S4a5ReL'
            'vDHd4ThpLa6sSnLVduaInCdbrNVcbmPbdF4+7e35cnlp/rbvmZ5X6yluBrAQERlmsdtqtboL'
            'W1ubHbZKzCzbfxWQ/WhRJBm8U0gbqopot2ygdBVsjpZKBpsmzhAR1ZwzEaEpQCiyKk0ymcmy'
            'siJV1YUsMy8SyITYuRdMJBlkYRJbNlXYhBBERJWjVGQhIrKL8tJ62ZbpcD3as4Zc37lney4C'
            'UNjbuUcduq5bX/L5KmPh5GeqagMTxetCOehOCL8flt7e3hIRbtvtdhKMq7WwpR+wABCapim6'
            'rlt9Pl9lcnKmS1XVS4ZRYCbcIiIaHR3lQ1sDAA5MzfaOxxeMu5k8QrH0142tYTeC6KxXj2f+'
            'SmdLCERS4braDlPc3osWTr7Zanf87HA4OJdb+4cJ38tqNWKSYlNVpQ+gS25PV/dqNrugCLOP'
            'hPX8YmLi5sDAQAkAM3PzIjOzWcvjL2PhVAXANU9X9/OKonxhGAUSQlBLSysViwbl19dDhcr2'
            'kI3Ut095T31aLZ/9iYjeIiIGQPshvL9NDzLLvycSnnZH2xDI7JdSPsHMZUUocTB+G/n4/RtX'
            'Pvn89dNerzY/ny64XJ32fD5/w/f0Y0O1ToxmkdDDtmIArM+uPTI+lflhemkTwWiqML20CT2e'
            'ud5Y06NmAvv92DNcACgAlOHh4d01PZ65/p8hB6WxQTniMEh9n+VhhtwDRGYAqKtvSI9nyNXp'
            'vpBbyxquTvcFfSpjltfxDhGVjjteH4gkEEltLW8CwVj6I/o/rBEyPrXw4/IGMHE38+fk5HLX'
            'sX8QGiH152jy3pWxRKL9qJlyLEjj+79lYH90FfvpmwAAAABJRU5ErkJggg=='
        ),
        32: (
            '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'
            'Nh/7x+mayQEPo36zAAAAAElFTkSuQmCC'
        ),
    },
    'count': {
        16: (
            'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAABxElEQVR42rWSMYtTQRSFvzvz'
            '3osrarIRFwQFF9fGylYs0ugPsLGz0Nj6G4KFWNjYywoLdvkFIgj+ANuF1UoQjUokxri7ee/N'
            'HIv3kqzrxka8MAzM3HvOPede+McwgIt3h1f9sZPXtT+SrHqrwuHM8kT+6fZm6xvIwHQQIKnS'
            'ykdJI+1EtcD5+adU4hsZxXg4ALY6PfzrB5R/AGAWy71pqWIchbm63IACVjNUZsskJPX9wbkk'
            'CZLM+VqCQHIKucB9pCc3+YTRU0Ww3Tf6t8Jc78Z9nWNv+Bu6UrNyd1y831of/NXEjXtfuj5r'
            '3Yz7oyibSZihYGZakZiZF32j6WL+/dW7zbWHlYTIHZem1wjHwZJDHKrPrDxiPkNiHagBUFQA'
            'xRws1vqX9KwIIceqxMpEM3uhUKzGUEaz0gFOsgSTjtAcIHqhl3MPAC53R+1Jhk7kTRtOB9PP'
            'z8/+PGpxFtZpYeKl7tcnLmvejvkoYN4ZftdicWPn2ZmdpSCSYVbPVFwB2ojTxLLt0pXzuHgB'
            'gA6+JrJFx1Xx3AMh7xspcMoZhiUZMbhqZdcOjwEOdlQD2ONyWryN+Y9gLnUUk3FeJG8A6BP5'
            'n/EL8orG/WZR8tAAAAAASUVORK5CYII='
        ),
        20: (
            'iVBORw0KGgoAAAANSUhEUgAAABQAAAAUCAYAAACNiR0NAAAB80lEQVR42q2Uu25TQRCGv9nd'
            '45PgQxRMBBIhAiWkScsLIKTUVK4J8CAojwESAiQ6dwgaU5BUFFQ0boiriKuUKMGXmOPdHQrL'
            '5GIf2aBMtVqN/pmd75+Fcw4ZHlbuf73t0otzPvQUPb4fZDlNjNVDaX389nSxCyogOk7QAdx6'
            '9H3dlSp11T7OlEeSNAYkzSh3fr8ENqhiqBEKBa1xS4gh5O1cVNyYvBDFWYjLAKyhRU92AFGJ'
            'FgJIVIgjcxGigoCESTMcCEbdd85aS8WKyGhWDM7MJOQHrV9U1a41sI2qnhavDYo5gGbr/dtV'
            'vbtOUpoj5mOgoJFMO0m/Tk1CA8JEyssbu6tm5lImvqMax7WZI6aUCZJ473HOIRFV4yT4vNd8'
            'ceUDiMpfyulCXdWfrXMGdwA9zUM1YkoZ/ujnw51nV58fUwZCflhEuTAUvElmExFzc2rKEyKC'
            'BEXjZMoaiw130gGJQXq6N4FyQNSUB80XIbWKWNF2p5v77utCylACm+jnJ9mn//ocRijHgEkv'
            'kLf3Xl1fuvzgyz52sVLsPba22N6+E0C0iHIAY4VwY3tTPI817mzKVLDMkDInKQ92N06zu+N3'
            'WYaU560gqAZn05Tctw4AaBQ5vUCweW3hzcruj3smyealf6QAPkQNzL4bLP4/e/P84g/YRv6g'
            'nIu2YAAAAABJRU5ErkJggg=='
        ),
        24: (
            'iVBORw0KGgoAAAANSUhEUgAAABgAAAAYCAYAAADgdz34AAACdklEQVR42r1VPU9UQRQ9d2be'
            'sh8syxZIY2GioiGx2kSNFf4CK2yNCY2xt0U6GwsTExM/ahPpLOxMFgsbtdHEZBFDhMQogvLx'
            'doF9M/dYPBAQVxZWPPW9OefeOfcMsIlRGrSL/dTuhOBfQwDK4DCipOfbQ7G5c+pXFZAWCqkm'
            'Khj19adTj/puYBSCMdE9JZ8emRugK9bIAICtq0mIzSCsLzeTYtT/6U55EaAA0rLJpbpENIkD'
            'SIEIQUoLOYR6Ecgym9LWPlMCB4GHENBUTQuCVKkANNpE+wSy7tbQFRkb5QwZIC16SYVxGST1'
            '+cwqk6TtRwaEA1e/XpdM93n6hpJ/tiFF1Lq80Wb92Ye470mlDNNdqxIY2qioAkNDQLWKiYmL'
            'Hv8D+5pgq8uQYNj9QqS4gmgS10rR7O039yveAcJTV34cYxTdFZcFbATTycGRsJkjWIzxApCX'
            'qYvgs/RevW8oxBDUTk5abaZg6Ux2y0UWpKS7AoiWNmprgrRXNL1YBwBeNLioaCEWoHaWSVRr'
            'ohxMsx5SAlI+Xsb0ydLCLbG5C0wa5K4JxKfEe1qGYrOi9YVa7JLXrQ/2MGx6fOTLJWdLFfWx'
            'gjAQqHF5E5ork1Nx/+NhAOODf0vCbXgPwbiEX2l6YmT+qMDM2mwZ0PBb2Co0WTw7+aDvFYZp'
            'NxvbhduIsCIQ6BtzATDbw06tyzvV0HvQFTkAsKIhUFRE7MaHINv/C2ut74hAEzGSzVtoc+e/'
            'qcFKlIdfi10HBJSVrs8zBS/Pjc1U6NcUAkOKGhuZsP59OgBvAQrGoQdw0RbOXGN5aWkGKJUg'
            'DbIn3yvv7t1cAsb0kN188IP5CR46KmLu+65oAAAAAElFTkSuQmCC'
        ),
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAADXElEQVR42s2WvW+bVRTGn+fc'
            'e+04X02iiCgSqlSKGhpYkGF2ZhYkpCyNkFCFMiAm+AOMFwb+AloJdaADomslJBiI93qAASEG'
            'KiBgQRTSJk5i+33vOQx2HIeY4K8IjnS3e+75/t1DnBEjiiAGlg+AUkkxkphxJP1iUYZRYydy'
            '0K7e+ml+YmFpiUcH1rfffobJ/q97jz+7/vtwDhRNUIJdf2vnZclkH0LjEjQChPSTNtApXfYA'
            'zaNbP9x75gusm8MDxn4dkHy14gAaxd7w2dll01RB9plOoWk0F6bmTGQDAAp/DNZDvvOUMLE0'
            'aadeDX2907puMTHQmsOUwHf1IEFpW+VgDUnSDBzJgbYX2grLbJD5aethZAcYvLABoYT+rcck'
            'MASgMWQGKsv5CBgVT+/H4/3X4cJVjQnYRxMYYBRvsV77E8KPAWN5DYrywBxoSX7zUdiT/Lw0'
            'qgZM96Feg2aXebxdqVUfvnKU33wUppfzF5dvCyiXEQH+/d6IJBxSzpDw+ds7G85P3ojpoRKU'
            'AV7pRKMAaD2amGLiMjRNqrOycK9yFylA84Xi175cYrry9s6G5Bbva0zg/cLQEbkLuRnhczPY'
            'P9hdBBY/LBTN+1p1hgBgai9ajDHWnyTnxnN8kpJzwRBfOj+GgkY7ACN5KQ60KkMHY+PU7H8h'
            '0hNEDABSAKkNBMLBSmCtzu+Qzp/MrRl+keC801lPcZdi3TT1LuOhDWx3jSEBKFfXEZLZ3ffp'
            'siumdTU16fHpDJ0aGowuS2j8LXX20Y935/fxf5Bz9CsU7R8noFxiinVzhVUQW1sA1gY0twWs'
            'raFcOkUxTxC8+s7hUtpMPjHhc5YmBnaVwKD0ObH0+Ksr/uf3Knfy6SjlOLuSbVY8QEvqR7f9'
            '1NxrUHtBwsRN8bmVzgm5m4St+NziuzW79ipIw7qNpVO7QMSsJmk0TSI06VUGNToqbHKcPeC7'
            '/hMF6ABYz6W0xQbhCNvPvzDp1MoFG4hSvF1KBqDIgp4EIqwHA2BKl/Fp82Cs/4RU9vLaXmy/'
            '1PSwLpnpLMOkSJjqHIZJcRPzPjafPo7At4ARD6Bj5EBrIbn25vaNMLX0bGw+MSenjIgKc5lp'
            'ymHzm+8/vbJ7cn/cpOZ47w1DwqIJvrtgG/4cOi4AnchfzqBuvYxawisAAAAASUVORK5CYII='
        ),
    },
    'dlg_info': {
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEH0lEQVR42s1XT2gcZRT/vffN'
            '7G7S3bZJSqRRBNvEePMiyXHNQRCl4MGBBBFiW4qnXjxX48Wbl9KDhAYDHoSuh1AxBDwkPUmL'
            'CF5qikmEql1s0435Q7K7M9/38zCTbWyym0n9k34wMMy8eb/f/N773vsekGYFNAhokHYdwN5r'
            '+ZYUjEHwsVgA6D2//Jxq5hU4OwDwBYKdACCQCiC/QM0t5+rfL1yV3wAAH1ExBkKEzSCk5V+U'
            'EuBzf74mKhdA97r67XlRD6QD6BIvChEFXQQXbm5AdIaO4wsTx7993Fc6AsVZDzeGolPv/v68'
            'l8t/Kuq/DTVw4QZAa0kQIhBQAIAQgskjMUb9POAs6MKvourGB0tfPHt32+f+BBLD3tHyGfXb'
            'r6rf3m2rFUcRCqCACPaJGwEnpJhcp7pw874LN88vTJ78ei8S+jfsxKDvbHnYZAvXAXZH1UoE'
            'URWI2R8cAEQEYiCqUbUSAew22cL1vrPlYdwYiorFWW9vBZI4nRq994afPfaNs1UHFwGiuheM'
            '2aEFCVjXTBDnoB7U5DSsrb65NNkzvTMnZGe29r3/sAfW/CginbQ1NgMXATa2iDBJK88AhTYB'
            '2ZyEmKyQrMDYl3/+rOtesrucAkBwuyQQIev2isnku5yt2Vbg9ZAYLuZwaeQILo0cwTtDOdQj'
            'Nt9SoupszZpMvot1ewUiDG6XJFYgkaP/3Mqr8LOzNtywcbz3XqrA2iYx9eFxDLzoAwB+WIxw'
            'ZmwFhZzAsUV6gtb4eYOwNnRnomMOAY0GyUuL8CLEIwimqWCSqpjsZgDxaBFeBIBg+9uXLtw/'
            'aa0uQqQNdGzlUwQII2Cg38eJo7HZw3Xi1p0QnmI/9oSogNwyxp2eH+8uKwC4SAZNptBGWrvf'
            'D5GACrC86vDrcnw9WHUQQRrphLTWZAptLpLBRi+gchDqJRK19qAKbFSJT0bzGOg/WA40wqBe'
            'jAlMecnD0426njL+mzU2wDarTJ8H8baMMRsKEB2ki2t5WhISh2L7/gDfCelAomNXKT6MpQmr'
            'FREFU27Bf7JIUEQhgpVHCggWIf+jGKIxZkMBJzfjxnOwXHoycAhcFGNuE1CPN219fUvEGOA/'
            'DQNFjLH19S31GBMIApr58e4y4WbUL5CkTePJOiCy8WVd2vjTql8g4Wbmx7vLQUCjpe3+Dv8y'
            'GEmaMJDA0XaBZ+JWfKy9RSt+XH5GYuBfBoASAA8lsUFwzZQmOuZ63/tjymvrfCuqViIR9ZqB'
            'Z3zgy7kqvvspBADcfWCR8dCSBOkiL9fpRVuVqYXPn5kLgmumVBJ76AeSQz+SPXJeElssznpL'
            'kz3TLlwbUZNVMVklXfSkSUi6SExW1WTVhWsjS5M908XirLdzRjj0Y/lTOJg8FaPZ7uHUHWw4'
            'PZF6OP3Xx+2D2v8FnpqxaNHVvK0AAAAASUVORK5CYII='
        ),
        48: (
            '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'
        ),
    },
    'dlg_question': {
        32: (
            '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'
            'AElFTkSuQmCC'
        ),
        48: (
            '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'
        ),
    },
    'dlg_warning': {
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEp0lEQVR42sVWTYgcZRB9VV/P'
            'b/fusFFjjAcTczG7ak6BnDQ5GBJBhMCuEFADWfASJAfx7+DsqIckJnjyEJNsgiDC7NWDILg5'
            'CJ7MbdFL9BDFgKBmZ7p7pru/73mYmc2uzmx6kogFPXQf6vuq3rx69YD7FATkbvK8sS+qQ9EA'
            '24v+k+WS7IJ1nTR1bTne+ZZ1qDTg/tMCMAMRwLWIs14JB2EV3RQ/cBlP43cQPSSY9zgdq/sm'
            'jMzBxperh6oVORitMm23mfqB7g5/rh6TOdjlOsw4Z45TgGAJ4DI863CGBEmoCEyW0KlIgxcf'
            'mNgPODI/H3IXsFyHkSXY1vXKvD+hT8UxnQiMANpN4Cq+bG9r9IY04LCQH4VclZIQLECwfWoi'
            'LiQ/egVsTVJA+g0QoKcggZhipyuvdG5gAZKHkPkQWOqxu22SdyuBbEsSOFmXK4BkFq5cEd9m'
            '5kMREDP5mpNcY7cAdq7UHhOTrdChbB1Ehuc6z4Nkjnv9Y9H3A9LeGwIzEBHQ2vR0qSTVLANH'
            'XA4SLBZEmOFMH7l7Q2DQQXh5Yl+h4L7LElhiQDABRNZuHow+CetXxYSReyE4Hn15JxRyccBZ'
            '+7GnArdeXpgCWdh7XLqhJWsJEKe5DA8ra+I0XgGDyluX/Lkg0H1RTCsCAwhAByk9CN2yB7pl'
            'D6T6MEAHQCCAiTuw/qROt65X5qUBx+boe3Tk2K2APP9IVYWn0pTsnQ1ADZjEMLteQvnINZSP'
            'XIO3+zUwiQHt/TuikLRL56nW2ZyqYQUcJU7DK1uAkQZc6N06UQ10Z7e7cexyEEuTBK4SyLZ2'
            'K3lTGnBYGp6vQ8cOcGwGDxmDt5MOnch4O6NfhelEdAUPJ+NPazsxC9c/+w4IzPQUrN1y75er'
            'OpUkoMj4u14AsRauVJaqNelIcdpQQHMWBnNwnUvBdKEg83FIpzqie7rh7+uLEHhRSFcsytFk'
            'sbJX5mDZ3LgnNhw+O9vjeEqeLRXFs27ICLHnfRjd7M8+++/DXQAJFjxB4uSjTTmwNnaL/nN+'
            'VQ5HIa3KsK1GiAKMfu3XJmD4y+219G8UTBjR+oE+Gy5WXvwnCrpu4YDL8JQ869jTtpHuTwtg'
            '9BsY3wS7f4LtGxDR0UZIIDYjQTnF8yhgZYBj/2fQ/eqF6vzEpF5ot2hV77TTBVKcBETB5NZI'
            'HqypqYMNJsVELZ7wj4efsA5PGsh0TXSaUzXPyAdpQie6CesHQvT4HErPf43S4a/gPTG/QYiG'
            'pikkiUlRvsfPa1PoOye92hed9mry1rBdP3TA6CCVrdCpaejUDMR/dE2KN9u8aQZb8XVru5O9'
            'Iw24qwsw3v4F2HhHbYdodrIT0UFy2CkRIF0Fu3/0vrt/3d6M+cTp9b+uTJ6vvbr6kwBA65L/'
            'WRDIy2GbmUgeq07AlCFepfeVdQAb53J4jrBBICZsuS+C+eiorF4MnikV+I21EI7jkuluE0+0'
            '9+RXSWcM0E3lgKfKc54B0wwW42i+KCAGIxVoc5PrSgaaWp7zAFa1op5v1nTlLmKMpIF5KgJI'
            'XNXrwh0qhziQZBCXj4L3FhZQBYsp2IVbxv8dwjoU++9i39+PuAr3N/IqQxWcBetUAAAAAElF'
            'TkSuQmCC'
        ),
        48: (
            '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'
        ),
    },
    'dlg_error': {
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEeUlEQVR42s1Xz2tUVxg957s3'
            'mclMYhoNKSntlGjGpFLowlIXLqZZFKSl0EWf6EYQiktBuvVfcKOuStcufF2IpSJ0EReCWAJS'
            'KDbxRaWN0WLEWDOaxNx7vy7ey2RaMjMv1VIvPHg83v3O+X6dez8gx1LAKGCQc23lf9vBEAGQ'
            'gAeAW6OjbxdFPgzARwEYUWA7ABB4LMBdAX5aCWGKs7P3sv0CQAloKwy282Id+Lfx8U8QwjEF'
            'DvSI9FoSAUDQ1K6QEABOFcsh1Alchsg3705P//hPW7kITAJ2AnC/7NxZ2WbtKSvypQHwLAR4'
            'wENVCUBJAgBVUyokDWDKIvAAXAjfPXXu6/fv3Pl93WZHAus//jo6+nnZmG97RIYWvQ9UVZDC'
            'NlHLvFWoBiU5YIwsh/DwmfdfvTc7+/1mJORv4LWanQDcTLV6aJu1FxUYeuKcE0BImk7gmUck'
            'aQSQJ845BYa2WXtxplo9NAG4yVrNbhqB84A5CPiZavXTXmN+WA0huJSh4CVWAIIFUBCRuvef'
            'jSXJpXWsBoH1ap2rVt8K5M8kt6+q6suCN5MokFTVx6L6wTtJcj/rriAAEEcRCegKcLZszI4X'
            'IfhXBZ7lWV6E4MvG7FgBzhLQOIqyAs5a5O7Y2MdFcrLuvU+LuZU1QXj+HG+eOoWevXsBACs3'
            'buCPEycgpRIQQusCVfW9xpgV1YmRmZkrChhBFAFpDx83ZFvR2IhpQFelgq6RkfSpVNoCNxWc'
            'GlKd6nEAQBRBGMf+5vj4MIEDde+p7bxv9mZ1NQUNIX3Ps4c0de9J4MDN8fFhxrEXAOgKYV+f'
            'MT1e1edptdQdAiLpw5xbAHpV32dMT1cI+zZ0QHWfbejIf77UZpjNQrQrIK/rjYra/L1zFJBV'
            'y64NAuRAUG1oe/vIE3AO/tGjxje3sAA4lysVSjKoAuRAx+O4Ve41BKzduwf16QHn5uehIYDk'
            'lnNosxAuConswOkYepLwCwugSRvGPXyYSWpneKqqkIDqYnMEbktWgeyYegWLRaxMTeFpHKdC'
            'NDUFFovQHAR0o/BubxAgr7sOF5RmEWKhgLW5OSycPJlu6u4Gi8VcYgSALsNsEFgTub7k/bIh'
            'e3x6hWJbKa7XMXzmDEr79wMAlq9dw/2jRyG9ve2lOFVCs+T98prIdQAQjSKzZ3r6gQKXe41R'
            'qvpcB0ypBCmX06dUyle/6VmgClzeMz39QKPICLI8WvK0V6XmSYMqpFzeIFMu5ypATZWQljwN'
            'AIhjWAL+fBSZkTi+cqtavTBg7RdPnHMkbcsu6O7Gn+fO4fnVq2kXzM2B3d1tSaiqe8Nau+jc'
            'hd1JcuV8FBnGsf93FxISYWkJ6tLSpbWQvr6WBDpeSAiEGJBKksyvqh6xmfuhoZqbpKC/H3Zw'
            'EHZwENLf3xbcpinmquqRSpLMx4Aws93w8CDgJ2s1O5Ykl+reHy6ISIEUVXWbWvYe6lwaBe9b'
            'hr1ASnYfPDyWJJcmazV7sGlG+N+v5a/fYPJajGabDKdhK8Pp7i0Mp6983N7q/38BVG2RdqXJ'
            'o1UAAAAASUVORK5CYII='
        ),
        48: (
            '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'
            'RK5CYII='
        ),
    },
    'app': {
        32: (
            'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAESUlEQVR42rWXTWhcVRTHf+fe'
            '9+bNZCYftQTSUi1IxA/cVroQF4KlVNRaTUBQatqNRerCIloXSkEICF0FsYofaUEXiRHEj4UF'
            'K+Ku0EURhNrWllJUmjadmcwkb+bde1y8ZJJJpg1tZi48hpl57/1/95z/PfceWD7eV0Onx5Da'
            '5V+DpT8mLEfEDe48F5n7Nu1G3U5Vvxl1oCp3JSaiiEWMnUbkl3j+wtTl43KTIbVMigOQxsyP'
            'iB/c++92k8l/bsLcI6CousYtdz8UxCBYfFK54muV18+Pb/p+EUIYmrBMDrsH9k8/JjZzSkzQ'
            '5WrlJH1IpR1RVwBVNUEuELFoXN59bnzgO4bUCqqyZfhKNtedPWsyhUFXm62LSNiJ9Kt6Z4Ks'
            'Ve9mXBA/dPHYwDWDiOa6s8/Z7MZBVysnnRJPLWGsT+YTG/VtMHWzD6Th+qfBa6t8G7N+FzRD'
            'iKiLVZSdAAZAhQFVLyLNWtbA7JymaO2iUETVCUh/A0AQv5oUihXliUczRBmhnoCR9lqiAbBy'
            'nRuBaqy88HiWr9/u5cN9BRKnON92CFZVPiMwV1Mevjdg7EA3zsOubRHHDvZQS9qcjlYAXiGb'
            'Ef666hidqGANxHVl17aIsQM9lKraSFFHANKMQCaAo1MVRicqRKEwX1ee3R4xOlKgWGkfRHA7'
            'h/T3Go5OVQgMvPVinriujDyVA4XD47P0dKXLRtsdgUY6/ALEt1W+PDlHFAq1RBnZkWP01QLV'
            'WNddJMxa68Qr9OWFd8dn+eiHKqFdgnj5yRzFimJNhwAW/WAMJA6mi77x22Kh6pgHllfDa0Xl'
            '0J4u3hnOU0uUKBR+PB3z1al5ersE5zsEYA1Ml5Q3F8Tjeir+0+mYA2MlMqGArG0D1bsAEOBa'
            'yXNoT57DK8RfGysRhYI1kPjUrLedpb1DABGo1VlT3HnIhkIuSmfZVBc0nYUqlOf0llEIblWK'
            'H9wScHg4j/O0FBdJX/zM9oj3XkrvW27KRaBSFfZ8MMONshIGq9PRshTnMsKfVxIOflzGGlaJ'
            'e12qE12R0FcwbOwx9BWWrg3d6efmjQZj1kqBNBczr+mLp36f53rJc/ZSQmCbxQGshZlZ5eI/'
            'DqdgZXUEynOKcy2MKqINAEVtK+f25oXf/qiRywhh0CzuPHTnhJNnYk6eiddcbtauCL+mp7GF'
            'AwnXRURVmyPhPBRygpHbL6U7O5OhIlaBm8uOZPZnxEqrbcX79W02qyOrKjYSRU8tAKh4Y75x'
            'czP/mSAXoN51rC1T9WJC4+NiXHf+sxRgCHPx03uKiN8nYhEbWVWtgzpUfVsucKo+wVhjo16j'
            'Ln7j8vFNl9LGZLFhnBR3/8jV54Ow5xMT5vvVxQut2XrSLShKOrEMvl6p+qR66PwXA8eWWrPl'
            'XeukuK17/x7IRv2vKG6H+voA3q9vxzeBipgbKvZXnb9x4vyJrRcW28E1W2fa0RuuPLet0Pgf'
            'vAI8daqiVaYAAAAASUVORK5CYII='
        ),
        64: (
            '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'
            '4/9FGJpaD3CACAAAAABJRU5ErkJggg=='
        ),
    },
}
# --- fim dos ícones ---


# --- src/ui.py ---
import os
import re
import sys
import time



# ======================================================================
# Interface gráfica
# ======================================================================

try:
    import tkinter as tk
    from tkinter import filedialog, ttk
    import tkinter.font as tkfont
except ImportError as _tk_error:
    if __name__ == "__main__":
        set_language(detect_language())
        message = _("This Python installation does not include Tkinter.\nReinstall "
                    "Python from python.org and keep the \"tcl/tk and IDLE\" option "
                    "selected.")
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, APP_NAME, 0x10)
        else:
            print(message, file=sys.stderr)
        raise SystemExit(1)
    raise


# Paletas da interface. THEME e COLORS são atualizados no lugar por
# set_palette(), para que todo o código leia sempre o tema atual.
THEME_LIGHT = {
    "window": "#eef1f5", "panel": "#ffffff", "panel_alt": "#f7f8fa",
    "border": "#dde2e8", "text": "#1f2328", "muted": "#6b7280",
    "accent": "#2563eb", "accent_soft": "#dbeafe", "hover": "#eef1f5",
    "pressed": "#e2e7ee", "run": "#16a34a", "run_hover": "#15803d",
    "run_pressed": "#166534", "thumb": "#cfd5dd", "thumb_hover": "#b3bcc8",
    "kbd": "#eef1f5", "code_bg": "#f6f8fa", "tooltip": "#ffffe8",
}

COLORS_LIGHT = {
    "bg": "#ffffff", "fg": "#1f2328", "gutter_bg": "#ffffff",
    "gutter_fg": "#a0a7b1", "gutter_current": "#1f2328",
    "gutter_line": "#edf0f3", "select": "#cfe3ff",
    "current_line": "#f4f7fb",
    "hl_comment": "#7c8591", "hl_string": "#1a7f37",
    "hl_keyword": "#8250df", "hl_builtin": "#0a58ca",
    "hl_definition": "#b35900",
    "console_bg": "#fbfcfd",
    "out": "#1f2328", "err": "#b91c1c", "stdin": "#1e40af",
    "prompt": "#94a3b8", "info": "#5f6368", "found": "#fff3a3",
    "error_line": "#fde2e1",
    "banner_run_bg": "#e8f5ec", "banner_run_fg": "#166534",
    "banner_info_bg": "#eef1f5", "banner_info_fg": "#4b5563",
    "banner_ok_bg": "#e8f5ec", "banner_ok_fg": "#166534",
    "banner_fail_bg": "#fdecec", "banner_fail_fg": "#991b1b",
    "hint_bg": "#fff8e1", "hint_fg": "#6b4e00",
    "syntax_error": "#dc2626", "bracket": "#d9e8ff", "bracket_bad": "#fcd4d4",
    "test_pass": "#15803d", "test_fail": "#b91c1c",
    "step_next": "#fff0b3", "step_done": "#e3f3e6", "step_arrow": "#d97706",
    "breakpoint": "#dc2626", "breakpoint_fg": "#ffffff",
}

THEME_DARK = {
    "window": "#16181d", "panel": "#1e2127", "panel_alt": "#1a1c21",
    "border": "#2c313a", "text": "#d7dae0", "muted": "#8b93a1",
    "accent": "#6ea2ff", "accent_soft": "#26344d", "hover": "#272b33",
    "pressed": "#30353f", "run": "#15803d", "run_hover": "#16a34a",
    "run_pressed": "#166534", "thumb": "#3a404b", "thumb_hover": "#4a515e",
    "kbd": "#2a2f38", "code_bg": "#252931", "tooltip": "#2a2f38",
}

COLORS_DARK = {
    "bg": "#1e2127", "fg": "#d7dae0", "gutter_bg": "#1e2127",
    "gutter_fg": "#5c6370", "gutter_current": "#d7dae0",
    "gutter_line": "#2a2e35", "select": "#2f4a73",
    "current_line": "#252931",
    "hl_comment": "#7f8896", "hl_string": "#98c379",
    "hl_keyword": "#c678dd", "hl_builtin": "#61afef",
    "hl_definition": "#e5a65b",
    "console_bg": "#1a1d22",
    "out": "#d7dae0", "err": "#f07178", "stdin": "#82aaff",
    "prompt": "#5c6370", "info": "#9aa3b0", "found": "#5a4d16",
    "error_line": "#4b2427",
    "banner_run_bg": "#183324", "banner_run_fg": "#8fd6a6",
    "banner_info_bg": "#262a31", "banner_info_fg": "#aab2bf",
    "banner_ok_bg": "#183324", "banner_ok_fg": "#8fd6a6",
    "banner_fail_bg": "#3a1d21", "banner_fail_fg": "#f4a7a7",
    "hint_bg": "#332b17", "hint_fg": "#f0d58c",
    "syntax_error": "#f87171", "bracket": "#2f4566", "bracket_bad": "#5c2328",
    "test_pass": "#8fd6a6", "test_fail": "#f07178",
    "step_next": "#4a4119", "step_done": "#1f3527", "step_arrow": "#fbbf24",
    "breakpoint": "#d9454a", "breakpoint_fg": "#ffffff",
}

THEME = dict(THEME_LIGHT)
COLORS = dict(COLORS_LIGHT)
_PALETTE = {"mode": "light"}


def set_palette(mode):
    """Escolhe o tema (claro ou escuro); aplicado ao construir a janela."""
    mode = "dark" if mode == "dark" else "light"
    _PALETTE["mode"] = mode
    THEME.clear()
    THEME.update(THEME_DARK if mode == "dark" else THEME_LIGHT)
    COLORS.clear()
    COLORS.update(COLORS_DARK if mode == "dark" else COLORS_LIGHT)


TEXT_EXTENSIONS = {".py", ".pyw", ".txt", ".csv", ".json", ".md", ".dat",
                   ".tsv", ".ini", ".cfg", ".toml", ".xml", ".html", ".log",
                   ".yaml", ".yml"}
HIDDEN_NAMES = {"__pycache__", ".git", ".venv", "venv", ".idea", ".vscode",
                ".mypy_cache", ".pytest_cache", "desktop.ini", "Thumbs.db"}
MAX_OPEN_BYTES = 2_000_000
GC_INTERVAL_S = 2.0
# Enquanto o aluno não arrastar a divisória, o explorador acompanha a largura da janela:
# parte da largura e máximo em px a 100 %. Um mínimo maior do que o de baixo tirava à ficha
# o espaço ao lado do código, num portátil com o ecrã a 150 %.
EXPLORER_SHARE = (0.2, 420)
CONTROL_MASK = 0x0004         # em event.state
EXPLORER_MIN_WIDTH = 160     # px a 100 %; o editor fica sempre com pelo menos
EDITOR_MIN_WIDTH = 320       # esta largura
SIDE_WIDTH = 360             # px a 100 %: as variáveis ao lado, de início
COURSE_FOLDER = "Python"


def monospace_family(root):
    available = set(tkfont.families(root))
    for family in ("Consolas", "Cascadia Mono", "Menlo", "SF Mono",
                   "DejaVu Sans Mono", "Liberation Mono", "Courier New"):
        if family in available:
            return family
    return "TkFixedFont"


def load_icon(master, name, px):
    """Ícone PNG embutido (variante escura no tema escuro), no tamanho
    disponível mais próximo de ``px``."""
    if _PALETTE["mode"] == "dark" and name + "@dark" in ICON_DATA:
        name += "@dark"
    sizes = ICON_DATA.get(name)
    if not sizes:
        return tk.PhotoImage(master=master, width=px, height=px)
    size = min((s for s in sizes if s >= px), default=max(sizes))
    return tk.PhotoImage(master=master, data=sizes[size], format="png")


def grey_icon(image, color):
    """Cópia de ``image`` numa só cor, para um botão desativado. Só copia a cor do
    centro: os píxeis quase transparentes das margens ficavam opacos."""
    copy = tk.PhotoImage(master=image.tk, width=image.width(), height=image.height())
    center = image.get(image.width() // 2, image.height() // 2)
    for x in range(image.width()):
        for y in range(image.height()):
            if not image.transparency_get(x, y) and all(
                    abs(a - b) <= 20 for a, b in zip(image.get(x, y), center)):
                copy.put(color, (x, y))
    return copy


def set_title_bar_dark(root, dark):
    """Barra de título escura no Windows 10/11 (sem efeito noutros sistemas)."""
    if os.name != "nt":
        return
    try:
        import ctypes
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1 if dark else 0)
        for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (e versão antiga)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                break
    except Exception:
        pass


def bind_caps_lock(widget):
    """Repete os atalhos Ctrl+letra de ``widget`` para quando o Caps Lock está
    ligado: o Tk recebe então Ctrl+«S», que não é o mesmo que Ctrl+«s»."""
    for sequence in widget.bind():
        match = re.fullmatch(r"<Control-(?:Key-)?([a-z])>", sequence)
        if match:
            widget.tk.call("bind", widget, f"<Control-Lock-{match[1].upper()}>",
                           widget.bind(sequence))


class Completer:
    """Lista de sugestões para completar nomes (Ctrl+Espaço ou Ctrl+J).

    ``provider(base, show)`` obtém os nomes possíveis e chama ``show(items)``,
    já ou mais tarde (na consola a resposta vem do processo auxiliar).
    Com uma só sugestão, o nome é completado logo.
    """

    MAX_ROWS = 10

    def __init__(self, app, text, provider, enabled=lambda: True):
        self.app = app
        self.text = text
        self.provider = provider
        self.enabled = enabled
        self.popup = None
        self.listbox = None
        self.items = []
        self.request = 0
        self.tag = f"Completion{id(self)}"
        for sequence in ("<Control-space>", "<Control-j>", "<Control-J>"):
            text.bind(sequence, self.trigger)
        text.bind_class(self.tag, "<Up>", lambda e: self._move(-1))
        text.bind_class(self.tag, "<Down>", lambda e: self._move(+1))
        text.bind_class(self.tag, "<Prior>", lambda e: self._move(-self.MAX_ROWS))
        text.bind_class(self.tag, "<Next>", lambda e: self._move(+self.MAX_ROWS))
        for key in ("<Return>", "<KP_Enter>", "<Tab>"):
            text.bind_class(self.tag, key, lambda e: self._accept())
        text.bind_class(self.tag, "<Escape>", lambda e: self.close() or "break")
        text.bind_class(self.tag, "<KeyRelease>", self._refilter)
        text.bind_class(self.tag, "<Button-1>", lambda e: self.close())
        text.bind_class(self.tag, "<FocusOut>",
                        lambda e: text.after(150, self._close_if_unfocused))

    # -- pedir sugestões ------------------------------------------------------

    def _token(self):
        return completion_token(self.text.get("insert linestart", "insert"))

    def trigger(self, event=None):
        self.close()
        token = self._token()
        if not self.enabled() or token is None:
            return "break"
        base, prefix = token
        self.request += 1
        request, position = self.request, self.text.index("insert")

        def show(items):
            # A resposta pode chegar tarde: só se o cursor não se mexeu.
            if request == self.request and self.text.index("insert") == position:
                self._show(items, prefix)

        self.provider(base, show)
        return "break"

    def _show(self, items, prefix):
        # O que já está escrito não é sugestão (no editor, "pri" é um nome do ficheiro).
        matches = [m for m in filter_completions(items, prefix) if m != prefix]
        if not matches:
            self.app.set_status(_("No suggestions"))
            return
        if len(matches) == 1:
            self._insert(prefix, matches[0])
            return
        self.items = items
        self._open(matches)

    def _insert(self, prefix, word):
        if prefix:
            self.text.delete(f"insert-{len(prefix)}c", "insert")
        self.text.insert("insert", word)
        self.text.see("insert")

    # -- a lista ----------------------------------------------------------------

    def _open(self, matches):
        T = THEME
        self.text.see("insert")
        self.text.update_idletasks()
        bbox = self.text.bbox("insert") or (0, 0, 0, 0)
        popup = tk.Toplevel(self.text)
        popup.wm_overrideredirect(True)
        listbox = tk.Listbox(
            popup, font=self.text.cget("font"), activestyle="none", exportselection=False,
            background=T["panel"], foreground=T["text"], highlightthickness=1,
            highlightbackground=T["border"], highlightcolor=T["border"], relief="flat",
            borderwidth=0, selectbackground=T["accent_soft"], selectforeground=T["text"],
            height=min(self.MAX_ROWS, len(matches)),
            width=max(12, min(40, max(len(m) for m in matches) + 2)))
        listbox.pack()
        listbox.bind("<ButtonRelease-1>", lambda e: self._accept())
        self.popup, self.listbox = popup, listbox
        self._fill(matches)
        popup.update_idletasks()
        x = self.text.winfo_rootx() + bbox[0]
        y = self.text.winfo_rooty() + bbox[1] + bbox[3] + 2
        if y + popup.winfo_reqheight() > self.text.winfo_screenheight():
            y = self.text.winfo_rooty() + bbox[1] - popup.winfo_reqheight() - 2
        popup.wm_geometry(f"+{x}+{y}")
        self.text.bindtags((self.tag,) + self.text.bindtags())

    def _fill(self, matches):
        self.listbox.delete(0, "end")
        for word in matches:
            self.listbox.insert("end", " " + word)
        self.listbox.configure(height=min(self.MAX_ROWS, len(matches)))
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(0)
        self.listbox.see(0)

    def _move(self, step):
        size = self.listbox.size()
        current = (self.listbox.curselection() or (0,))[0]
        new = max(0, min(size - 1, current + step))
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(new)
        self.listbox.see(new)
        return "break"

    def _accept(self):
        if self.listbox is None:
            return None
        selection = self.listbox.curselection()
        word = self.listbox.get(selection[0] if selection else 0).strip()
        token = self._token()
        self.close()
        if token is not None:
            self._insert(token[1], word)
        return "break"

    def _refilter(self, event):
        if event.keysym in ("Up", "Down", "Prior", "Next", "Return", "KP_Enter",
                            "Tab", "Escape"):
            return None
        token = self._token()
        matches = filter_completions(self.items, token[1]) if token else []
        if not matches or (token and token[1] in matches and len(matches) == 1):
            self.close()
        else:
            self._fill(matches)
        return None

    def _close_if_unfocused(self):
        if self.popup is not None and self.app.root.focus_get() is not self.text:
            self.close()

    def close(self):
        if self.popup is not None:
            self.popup.destroy()
            self.popup = self.listbox = None
            tags = tuple(t for t in self.text.bindtags() if t != self.tag)
            self.text.bindtags(tags)


class Tooltip:
    """Dica que aparece ao deixar o rato sobre um widget."""

    def __init__(self, widget, text, delay=500):
        self.widget = widget
        self.text = text           # texto ou função que devolve o texto
        self.delay = delay
        self._after = None
        self._tip = None
        widget.bind("<Enter>", self._schedule, add=True)
        widget.bind("<Leave>", self._hide, add=True)
        widget.bind("<ButtonPress>", self._hide, add=True)

    def _schedule(self, event=None):
        self._hide()
        self._after = self.widget.after(self.delay, self._show)

    def _show(self):
        self._after = None
        text = self.text() if callable(self.text) else self.text
        if not text:
            return
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tk.Label(tip, text=text, background=THEME["tooltip"], foreground=THEME["text"],
                 relief="solid", borderwidth=1, padx=6, pady=2).pack()
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        tip.wm_geometry(f"+{x}+{y}")
        self._tip = tip

    def _hide(self, event=None):
        if self._after is not None:
            self.widget.after_cancel(self._after)
            self._after = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None


class GuardedText(tk.Text):
    """Text com um filtro antes de cada insert/delete/replace."""

    def __init__(self, master, guard, **kw):
        super().__init__(master, **kw)
        self._guard = guard
        self._orig = self._w + "_orig"
        self.tk.call("rename", self._w, self._orig)
        self.tk.createcommand(self._w, self._dispatch)

    def _dispatch(self, op, *args):
        if op in ("insert", "delete", "replace") and not self._guard(op, args):
            return ""
        try:
            return self.tk.call((self._orig, op) + args)
        except tk.TclError:
            # Os bindings do Tk fazem verificações que falham de propósito
            # dentro de "catch" (por exemplo, "compare sel.first" sem seleção).
            # Um erro que saísse deste comando Python terminaria o mainloop;
            # como no IDLE (WidgetRedirector), devolve-se uma resposta vazia.
            return ""

    def raw(self, op, *args):
        """Operação sem filtro (escritas do próprio editor)."""
        return self.tk.call((self._orig, op) + args)

    def destroy(self):
        super().destroy()
        try:
            self.tk.deletecommand(self._w)
        except tk.TclError:
            pass


DIALOG_MIN_WIDTH = 560   # largura mínima dos diálogos, a 96 dpi
DIALOG_WRAP = 480        # largura do texto dos diálogos, a 96 dpi


def dialog_scale(widget):
    return max(1.0, widget.winfo_fpixels("1i") / 96)


def _dialog_window(parent, title):
    """Janela de diálogo com o tema: corpo (body) e barra de botões (footer)."""
    T = THEME
    scale = dialog_scale(parent)
    dialog = tk.Toplevel(parent, background=T["panel"], highlightthickness=1,
                         highlightbackground=T["border"], highlightcolor=T["border"])
    dialog.withdraw()
    dialog.title(title)
    dialog.transient(parent)
    dialog.resizable(False, False)
    # A barra dos botões primeiro (em baixo): se a janela não couber no ecrã,
    # encolhe o corpo e os botões continuam visíveis.
    footer = tk.Frame(dialog, background=T["panel_alt"])
    footer.pack(side="bottom", fill="x")
    tk.Frame(dialog, height=1, background=T["border"]).pack(side="bottom", fill="x")
    buttons = tk.Frame(footer, background=T["panel_alt"])
    buttons.pack(side="right", padx=int(18 * scale), pady=int(14 * scale))
    body = tk.Frame(dialog, background=T["panel"])
    body.pack(fill="both", expand=True, padx=int(32 * scale),
              pady=(int(30 * scale), int(28 * scale)))
    return dialog, body, buttons


def dialog_button_pack(button, scale):
    """Coloca um botão na barra do diálogo, maior do que os da barra de ferramentas."""
    button.pack(side="left", padx=(int(10 * scale), 0), ipadx=int(6 * scale),
                ipady=int(2 * scale))


def choose_first_language(theme=None):
    """A primeira janela de todas, antes do editor: a língua. None se a fecharem."""
    set_palette(theme)
    T = THEME
    root = tk.Tk(className=APP_NAME)
    root.withdraw()
    root.title(APP_NAME)
    root.resizable(False, False)
    root.configure(background=T["panel"])
    scale = dialog_scale(root)
    result = {"code": None}
    base = tkfont.nametofont("TkDefaultFont", root=root)
    size = max(10, base.actual("size"))
    fonts = root._fonts = [base.copy() for _k in range(3)]
    for font, points, weight in zip(fonts, (size + 5, size + 2, size), ("bold", "bold", "normal")):
        font.configure(size=points, weight=weight)
    body = tk.Frame(root, background=T["panel"])
    body.pack(padx=int(48 * scale), pady=int(32 * scale))
    image = root._icon = load_icon(root, "app", 64)
    tk.Label(body, image=image, background=T["panel"]).pack()
    tk.Label(body, text="Language · Língua · Idioma\nLangue · Sprache", font=fonts[0],
             background=T["panel"], foreground=T["text"]).pack(pady=(int(14 * scale), int(18 * scale)))

    def choose(code):
        result["code"] = code
        root.destroy()

    buttons = root.language_buttons = {}
    likely = detect_language()
    for code in sorted(LANGUAGES, key=lambda c: c != likely):
        button = buttons[code] = tk.Button(
            body, text=LANGUAGES[code].split(" (")[0], font=fonts[1], width=22, relief="flat",
            cursor="hand2", background=T["accent_soft"], foreground=T["accent"],
            activebackground=T["hover"], activeforeground=T["accent"], borderwidth=0,
            highlightthickness=2, highlightbackground=T["panel"], highlightcolor=T["accent"],
            command=lambda c=code: choose(c))
        button.bind("<Return>", lambda e, c=code: choose(c))
        button.pack(fill="x", ipady=int(7 * scale), pady=int(4 * scale))
    tk.Label(body, text="The course worksheets are only in Portuguese for now.", font=fonts[2],
             background=T["panel"], foreground=T["muted"]).pack(pady=(int(14 * scale), 0))
    order = [buttons[c] for c in sorted(LANGUAGES, key=lambda c: c != likely)]
    for k, button in enumerate(order):
        button.bind("<Down>", lambda e, k=k: order[(k + 1) % len(order)].focus_set())
        button.bind("<Up>", lambda e, k=k: order[k - 1].focus_set())
    root.bind("<Escape>", lambda e: root.destroy())
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    y = (root.winfo_screenheight() - root.winfo_reqheight()) // 3
    root.geometry(f"+{max(0, x)}+{max(0, y)}")
    root.deiconify()
    root.lift()
    order[0].focus_force()
    root.mainloop()
    return result["code"]


def _run_dialog(parent, dialog, focus):
    dialog.update_idletasks()
    # Tamanho fixo, nunca abaixo do mínimo: um diálogo à medida do texto
    # fica apertado quando a mensagem é curta.
    scale = dialog_scale(parent)
    width = max(dialog.winfo_reqwidth(), int(DIALOG_MIN_WIDTH * scale))
    height = dialog.winfo_reqheight()
    # Sempre dentro do ecrã, com espaço para a barra de tarefas e a barra do título.
    screen_w, screen_h = dialog.winfo_screenwidth(), dialog.winfo_screenheight()
    margin = int(60 * scale)
    width = min(width, screen_w - 20)
    height = min(height, screen_h - 2 * margin)
    x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - height) // 3
    x = max(0, min(x, screen_w - width))
    y = max(margin // 2, min(y, screen_h - height - margin))
    dialog.geometry(f"{width}x{height}+{x}+{y}")
    dialog.deiconify()
    dialog.lift()
    # focus_force: o diálogo recebe o teclado (Enter/Escape) mesmo que a janela
    # principal tenha perdido o foco entretanto.
    focus.focus_force()
    try:
        dialog.grab_set()
    except tk.TclError:
        pass
    parent.wait_window(dialog)


def show_dialog(parent, title, message, detail="", icon=None,
                buttons=None, default=-1, cancel=None):
    """Diálogo com o tema do editor.

    ``buttons``: (texto, valor devolvido, estilo), da esquerda para a direita.
    ``default`` é o botão do Enter; Escape e fechar a janela devolvem ``cancel``.
    """
    T = THEME
    if buttons is None:
        buttons = ((_("OK"), True, "Run.TButton"),)
    dialog, body, footer = _dialog_window(parent, title)
    result = {"value": cancel}
    scale = dialog_scale(parent)
    wrap = int(DIALOG_WRAP * scale)
    if icon:
        image = load_icon(dialog, f"dlg_{icon}", int(32 * scale))
        dialog._icon = image
        tk.Label(body, image=image, background=T["panel"]).grid(
            row=0, column=0, rowspan=2, sticky="n", padx=(0, int(18 * scale)))
    bold = tkfont.nametofont("TkDefaultFont").copy()
    bold.configure(weight="bold", size=bold.actual("size") + 2)
    dialog._bold = bold
    tk.Label(body, text=message, font=bold, justify="left", wraplength=wrap,
             background=T["panel"], foreground=T["text"]).grid(row=0, column=1, sticky="w")
    if detail:
        tk.Label(body, text=detail, justify="left", wraplength=wrap,
                 background=T["panel"], foreground=T["muted"]).grid(
                     row=1, column=1, sticky="w", pady=(int(8 * scale), 0))

    def choose(value):
        result["value"] = value
        dialog.destroy()

    widgets = []
    for text, value, style in buttons:
        b = ttk.Button(footer, text=text, style=style, command=lambda v=value: choose(v))
        dialog_button_pack(b, scale)
        b.bind("<Return>", lambda e, v=value: choose(v))
        widgets.append(b)
    focus = widgets[default]
    dialog.bind("<Escape>", lambda e: choose(cancel))
    dialog.protocol("WM_DELETE_WINDOW", lambda: choose(cancel))
    _run_dialog(parent, dialog, focus)
    return result["value"]


def ask_choice(parent, title, message, detail="", yes=None, no=None):
    """Pergunta com dois botões; True se escolher ``yes``."""
    yes = yes or _("Yes")
    no = no or _("No")
    return bool(show_dialog(parent, title, message, detail, icon="question",
                            buttons=((no, False, "Tool.TButton"), (yes, True, "Run.TButton")),
                            default=1, cancel=False))


class _Dialogs:
    """Substitui tkinter.messagebox, com o tema e a língua do editor.

    A primeira parte da mensagem (até uma linha em branco) aparece a negrito;
    o resto aparece por baixo, como detalhe.
    """

    @staticmethod
    def _parent(parent):
        return parent or tk._default_root

    @staticmethod
    def _split(message):
        head, _, detail = message.partition("\n\n")
        return head, detail

    def showinfo(self, title, message, parent=None, **kw):
        head, detail = self._split(message)
        show_dialog(self._parent(parent), title, head, detail, icon="info")

    def showerror(self, title, message, parent=None, **kw):
        head, detail = self._split(message)
        show_dialog(self._parent(parent), title, head, detail, icon="error")

    def askyesno(self, title, message, parent=None, yes=None, no=None,
                 danger=False, icon="question", **kw):
        head, detail = self._split(message)
        yes = yes or _("Yes")
        no = no or _("No")
        # Numa ação perigosa (eliminar), o Enter escolhe a opção segura.
        buttons = ((no, False, "Tool.TButton"),
                   (yes, True, "Danger.TButton" if danger else "Run.TButton"))
        return bool(show_dialog(self._parent(parent), title, head, detail, icon=icon,
                                buttons=buttons, default=0 if danger else 1, cancel=False))

    def askyesnocancel(self, title, message, parent=None, yes=None,
                       no=None, cancel=None, **kw):
        head, detail = self._split(message)
        yes = yes or _("Save")
        no = no or _("Don't save")
        cancel = cancel or _("Cancel")
        buttons = ((cancel, None, "Tool.TButton"), (no, False, "Tool.TButton"),
                   (yes, True, "Run.TButton"))
        return show_dialog(self._parent(parent), title, head, detail, icon="question",
                           buttons=buttons, default=2, cancel=None)


dialogs = _Dialogs()


def ask_string(parent, title, prompt, initial=""):
    """Pede um texto (por exemplo, um nome de ficheiro); devolve-o ou None."""
    T = THEME
    dialog, body, footer = _dialog_window(parent, title)
    result = {"value": None}
    scale = dialog_scale(parent)
    bold = tkfont.nametofont("TkDefaultFont").copy()
    bold.configure(weight="bold", size=bold.actual("size") + 2)
    dialog._bold = bold
    tk.Label(body, text=prompt, font=bold, justify="left", wraplength=int(DIALOG_WRAP * scale),
             background=T["panel"], foreground=T["text"]).pack(anchor="w")
    var = tk.StringVar(value=initial)
    entry = ttk.Entry(body, textvariable=var, width=50)
    entry.pack(fill="x", pady=(int(12 * scale), 0), ipady=int(3 * scale))

    def accept(event=None):
        result["value"] = var.get().strip()
        dialog.destroy()

    def cancel(event=None):
        dialog.destroy()

    dialog_button_pack(ttk.Button(footer, text=_("Cancel"), style="Tool.TButton",
                                  command=cancel), scale)
    dialog_button_pack(ttk.Button(footer, text=_("OK"), style="Run.TButton",
                                  command=accept), scale)
    dialog.bind("<Return>", accept)
    dialog.bind("<Escape>", cancel)
    dialog.protocol("WM_DELETE_WINDOW", cancel)
    stem = os.path.splitext(initial)[0]
    entry.selection_range(0, len(stem) if stem else "end")
    entry.icursor(len(stem) if stem else "end")
    _run_dialog(parent, dialog, entry)
    return result["value"] or None


class FolderDialog:
    """Escolher uma pasta, com «Nova pasta…» (no Linux; noutros sistemas usa-se a
    janela do próprio sistema, que já tem esse botão)."""

    def __init__(self, parent, title, initialdir=None):
        T = THEME
        self.parent = parent
        self.result = None
        self.dialog, body, footer = _dialog_window(parent, title)
        self.dialog.resizable(True, True)
        scale = self.scale = dialog_scale(parent)
        size = max(16, int(16 * scale))
        self.icon = load_icon(self.dialog, "folder", size)
        self.dialog._icons = [self.icon]
        # O título também no corpo: a barra da janela passa facilmente despercebida.
        bold = tkfont.nametofont("TkDefaultFont").copy()
        bold.configure(weight="bold", size=bold.actual("size") + 2)
        self.dialog._bold = bold
        tk.Label(body, text=title, font=bold, anchor="w", background=T["panel"],
                 foreground=T["text"]).pack(fill="x", pady=(0, int(10 * scale)))

        places = tk.Frame(body, background=T["panel"])
        places.pack(fill="x")
        home = os.path.expanduser("~")
        documents = default_folder()
        for label, path in ((_("Home folder"), home), (_("Documents"), documents)):
            if label == _("Documents") and documents == home:
                continue
            ttk.Button(places, text=label, style="Small.TButton",
                       command=lambda p=path: self.go(p)).pack(side="left", padx=(0, 6))
        ttk.Button(places, text="↑ " + _("Up"), style="Small.TButton",
                   command=self.up).pack(side="left", padx=(0, 6))
        ttk.Button(places, text=" " + _("New folder…"), style="Small.TButton",
                   image=self.icon, compound="left",
                   command=self.new_folder).pack(side="right")

        self.path_var = tk.StringVar()
        entry = ttk.Entry(body, textvariable=self.path_var)
        entry.pack(fill="x", pady=(int(10 * scale), int(6 * scale)), ipady=int(2 * scale))
        entry.bind("<Return>", lambda e: (self.go(self.path_var.get()), "break")[1])

        frame = tk.Frame(body, background=T["border"], padx=1, pady=1)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, show="tree", selectmode="browse", height=10,
                                 style="Files.Treeview")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=autohide(scroll))
        # autohide() esconde a barra com grid_remove: a lista tem de usar grid.
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.tree.column("#0", width=int(520 * scale))
        self.tree.bind("<Double-Button-1>", self._enter)
        self.tree.bind("<Return>", self._enter)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._update_choice())

        self.choice = tk.Label(body, anchor="w", justify="left", background=T["panel"],
                               foreground=T["muted"], wraplength=int(540 * scale))
        self.choice.pack(fill="x", pady=(int(8 * scale), 0))

        dialog_button_pack(ttk.Button(footer, text=_("Cancel"), style="Tool.TButton",
                                      command=self.dialog.destroy), scale)
        self.ok = ttk.Button(footer, text=_("Choose"), style="Run.TButton", command=self.accept)
        dialog_button_pack(self.ok, scale)
        self.dialog.bind("<Escape>", lambda e: self.dialog.destroy())
        self.dialog.protocol("WM_DELETE_WINDOW", self.dialog.destroy)
        self.current = default_folder()
        self.go(initialdir if initialdir and os.path.isdir(initialdir) else self.current)

    def go(self, path):
        path = os.path.abspath(os.path.expanduser(path.strip() if path else ""))
        if not os.path.isdir(path):
            self.path_var.set(self.current)
            return
        self.current = path
        self.path_var.set(path)
        self.tree.delete(*self.tree.get_children())
        try:
            names = sorted((n for n in os.listdir(path) if not n.startswith(".")
                            and os.path.isdir(os.path.join(path, n))), key=str.lower)
        except OSError:
            names = []
        for name in names:
            self.tree.insert("", "end", iid=os.path.join(path, name), text=" " + name,
                             image=self.icon)
        self._update_choice()

    def up(self):
        self.go(os.path.dirname(self.current))

    def _enter(self, event=None):
        selection = self.tree.selection()
        if selection:
            self.go(selection[0])
        return "break"

    def selected(self):
        """A pasta escolhida: a selecionada na lista ou, sem seleção, a atual."""
        selection = self.tree.selection()
        return selection[0] if selection else self.current

    def _update_choice(self):
        self.choice.configure(text=_("Chosen folder: {path}").format(path=self.selected()))

    def new_folder(self, name=None):
        if name is None:
            name = ask_string(self.dialog, _("New folder"), _("Name of the new folder:"),
                              _("folder"))
        if not name:
            return None
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"),
                              _("\"{name}\" is not a valid name.").format(name=name),
                              parent=self.dialog)
            return None
        path = os.path.join(self.current, name)
        try:
            os.mkdir(path)
        except OSError as exc:
            dialogs.showerror(_("New folder"), str(exc), parent=self.dialog)
            return None
        self.go(self.current)
        self.tree.selection_set(path)
        self.tree.see(path)
        return path

    def accept(self):
        self.result = self.selected()
        self.dialog.destroy()

    def run(self):
        _run_dialog(self.parent, self.dialog, self.tree)
        return self.result


def ask_directory(parent, title, initialdir=None):
    """Escolher uma pasta: a janela do sistema no Windows e no macOS (já tem
    «Nova pasta»); no Linux, a do tpy (a do Tk não deixa criar pastas)."""
    if parent.tk.call("tk", "windowingsystem") != "x11":
        return filedialog.askdirectory(parent=parent, initialdir=initialdir, title=title) or None
    return FolderDialog(parent, title, initialdir).run()


# -- menus com o tema -------------------------------------------------------

def menu_label(text):
    """Texto de um item de menu, com espaço à volta."""
    return f"  {text}    "


def themed_menu(master):
    """Menu com as cores do tema."""
    T = THEME
    menu = tk.Menu(master, tearoff=False)
    menu.configure(background=T["panel"], foreground=T["text"],
                   activebackground=T["accent_soft"], activeforeground=T["text"],
                   disabledforeground=T["muted"], selectcolor=T["accent"],
                   relief="solid", borderwidth=1, activeborderwidth=0,
                   font=tkfont.nametofont("TkMenuFont"))
    return menu


def autohide(scrollbar, steady=False):
    """yscrollcommand/xscrollcommand que esconde a barra quando tudo cabe.

    Só para widgets sem quebra de linha (o tamanho do conteúdo não muda
    quando a barra aparece). A barra tem de estar colocada com grid.

    ``steady``: para a barra horizontal de um Text, cuja largura só conta as linhas à
    vista. Se a última for a mais comprida, a barra tapa-a e deixa de fazer falta. Sem
    esperar, aparecia e desaparecia sem parar.
    """
    shown = [0.0]

    def set_view(first, last):
        scrollbar.set(first, last)
        if float(first) > 0.0 or float(last) < 1.0:
            if not scrollbar.winfo_manager():
                shown[0] = time.monotonic()
                scrollbar.grid()
        elif not steady or time.monotonic() - shown[0] > 0.5:
            scrollbar.grid_remove()
    return set_view


def valid_name(name):
    return (name and name not in (".", "..")
            and not any(c in name for c in '/\\:*?"<>|'))


# --- src/math_view.py ---
def math_family(root):
    available = set(tkfont.families(root))
    for family in ("Cambria Math", "Cambria", "STIX Two Math", "STIX Two Text",
                   "Latin Modern Math", "Latin Modern Roman", "Times New Roman",
                   "DejaVu Serif", "Liberation Serif", "Noto Serif", "Georgia"):
        if family in available:
            return family
    return "Times"


class MathBox:
    """Caixa de uma fórmula: largura, altura acima e abaixo da linha de base e
    os elementos a desenhar (coordenadas relativas, y para cima)."""

    __slots__ = ("w", "a", "d", "items", "kind")

    def __init__(self, w=0.0, a=0.0, d=0.0, items=None, kind="ord"):
        self.w, self.a, self.d = w, a, d
        self.items = items or []
        self.kind = kind

    def place(self, other, dx, dy):
        for item in other.items:
            if item[0] == "text":
                _k, x, y, text, font, color = item
                self.items.append(("text", x + dx, y + dy, text, font, color))
            else:
                _k, points, width = item
                self.items.append(("line", [(x + dx, y + dy) for x, y in points], width))


class MathLayout:
    """Compõe as fórmulas em bloco. ``size`` é o tamanho da letra em pontos."""

    def __init__(self, widget, size, color, family=None):
        self.widget = widget
        self.size = size
        self.color = color
        self.family = family or math_family(widget)
        self.fonts = {}
        self.px = widget.winfo_fpixels(f"{size}p")      # 1 em, em píxeis

    def font(self, size, style="rm"):
        key = (round(size, 1), style)
        font = self.fonts.get(key)
        if font is None:
            options = {"family": self.family, "size": -max(6, round(size))}
            if style == "it":
                options["slant"] = "italic"
            elif style == "bf":
                options["weight"] = "bold"
            elif style == "tt":
                options["family"] = monospace_family(self.widget)
            font = self.fonts[key] = tkfont.Font(self.widget, **options)
        return font

    # Medidas, em píxeis, para um tamanho em píxeis.
    def axis(self, size):
        return size * 0.26

    def symbol(self, text, size, style="rm", kind="ord"):
        font = self.font(size, style)
        w = font.measure(text)
        # Altura aproximada do texto (sem a margem da fonte, para frações mais justas).
        a = size * (0.72 if any(c.isupper() or c.isdigit() or c in "()[]{}|/∑∫√" or
                                c.isalpha() and c in "bdfhklt" for c in text) else 0.5)
        if any(c in "()[]{}|∫∑∏/" for c in text):
            a = size * 0.78
        d = size * (0.22 if any(c in "gjpqy(),;[]{}|/∫∑∏ρβγημξφχψζς" for c in text)
                    else 0.02)
        if style == "it":
            w += size * 0.06      # o itálico inclina-se para a direita
        return MathBox(w, a, d, [("text", 0, 0, text, font, self.color)], kind)

    def build(self, source):
        return self.hlist(parse_tex(source), self.px, 0)

    def hlist(self, nodes, size, depth):
        boxes = []
        for node in nodes:
            box = self.node(node, size, depth)
            if box is not None:
                boxes.append(box)
        return self.join(boxes, size, depth)

    def join(self, boxes, size, depth):
        result = MathBox()
        x = 0.0
        previous = None
        for box in boxes:
            kind = box.kind
            if kind == "bin" and (previous is None or previous in ("bin", "rel", "open",
                                                                   "punct")):
                kind = "ord"      # sinal: −x
            if previous is not None and size > self.px * 0.75:
                gap = 0.0
                if kind == "rel" or previous == "rel":
                    gap = 5 / 18
                elif kind == "bin" or previous == "bin":
                    gap = 4 / 18
                elif previous == "punct":
                    gap = 3 / 18
                elif kind == "op" or previous == "op" and kind not in ("open", "punct",
                                                                         "close"):
                    gap = 3 / 18
                x += gap * size
            elif previous is not None and (kind in ("rel", "bin") or
                                           previous in ("rel", "bin")):
                x += 1.5 / 18 * size
            result.place(box, x, 0)
            x += box.w
            result.a = max(result.a, box.a)
            result.d = max(result.d, box.d)
            previous = kind
        result.w = x
        return result

    def node(self, node, size, depth):
        kind = node[0]
        if kind == "group":
            box = self.hlist(node[1], size, depth)
            return box
        if kind == "styled":
            style = node[2]
            boxes = []
            for child in node[1]:
                if child[0] == "sym" and style != "bin":
                    boxes.append(self.symbol(child[1], size, "rm" if style == "rm" else style,
                                             "ord" if child[2] == "it" else child[2]))
                else:
                    b = self.node(child, size, depth)
                    if b is not None:
                        boxes.append(b)
            box = self.join(boxes, size, depth)
            if style == "bin":
                box.kind = "bin"
            return box
        if kind == "sym":
            text, cls = node[1], node[2]
            style = "it" if cls == "it" else "rm"
            return self.symbol(text, size, style, {"it": "ord", "rm": "ord"}.get(cls, cls))
        if kind == "text":
            return self.symbol(node[1], size, node[2] if node[2] in ("it", "bf", "tt")
                               else "rm")
        if kind == "func":
            box = self.symbol(node[1], size, "rm", "op")
            box.kind = "op"
            return box
        if kind == "large":
            return self.symbol(node[1], size * 1.45, "rm", "op")
        if kind == "space":
            return MathBox(node[1] * size, 0, 0, kind="space")
        if kind == "frac":
            return self.frac(node, size, depth)
        if kind == "sqrt":
            return self.sqrt(node, size, depth)
        if kind == "scripts":
            return self.scripts(node, size, depth)
        if kind == "accent":
            return self.accent(node, size, depth)
        if kind == "delim":
            body = self.node(node[2], size, depth)
            return self.fence(body, node[1], node[3], size)
        if kind == "matrix":
            return self.matrix(node, size, depth)
        if kind == "right":
            return self.symbol(node[1], size)
        return None

    def frac(self, node, size, depth):
        inner = size if depth == 0 else size * 0.82
        num = self.node(node[1], inner, depth + 1)
        den = self.node(node[2], inner, depth + 1)
        rule = max(1.0, size * 0.05) if node[3] else 0.0
        gap = size * 0.14
        pad = size * 0.12
        w = max(num.w, den.w) + 2 * pad
        axis = self.axis(size)
        box = MathBox(w, kind="ord")
        num_y = axis + rule / 2 + gap + num.d
        den_y = axis - rule / 2 - gap - den.a
        box.place(num, (w - num.w) / 2, num_y)
        box.place(den, (w - den.w) / 2, den_y)
        if rule:
            box.items.append(("line", [(pad * 0.4, axis), (w - pad * 0.4, axis)], rule))
        box.a = num_y + num.a
        box.d = -den_y + den.d
        return box

    def sqrt(self, node, size, depth):
        body = self.node(node[1], size, depth + 1)
        rule = max(1.0, size * 0.05)
        gap = size * 0.12
        top = body.a + gap + rule / 2
        bottom = -body.d
        sign_w = size * 0.55
        box = MathBox(kind="ord")
        x0 = 0.0
        index_box = None
        if node[2] is not None:
            index_box = self.node(node[2], size * 0.6, depth + 2)
            x0 = max(0.0, index_box.w - sign_w * 0.45)
        points = [(x0, (top + bottom) * 0.45), (x0 + sign_w * 0.25, (top + bottom) * 0.52),
                  (x0 + sign_w * 0.55, bottom), (x0 + sign_w, top),
                  (x0 + sign_w + body.w + size * 0.1, top)]
        box.items.append(("line", points, rule))
        box.place(body, x0 + sign_w + size * 0.05, 0)
        if index_box is not None:
            box.place(index_box, 0, (top + bottom) * 0.5 + index_box.d + size * 0.05)
        box.w = x0 + sign_w + body.w + size * 0.15
        box.a = top + rule
        box.d = body.d
        return box

    def scripts(self, node, size, depth):
        base_node = node[1]
        small = size * (0.7 if depth < 2 else 0.85)
        sub = self.node(node[2], small, depth + 2) if node[2] is not None else None
        sup = self.node(node[3], small, depth + 2) if node[3] is not None else None
        limits = base_node[0] in ("large", "func") and base_node[2] and depth == 0
        base = self.node(base_node, size, depth)
        box = MathBox(kind=base.kind)
        if limits:
            w = max(base.w, sub.w if sub else 0, sup.w if sup else 0)
            box.place(base, (w - base.w) / 2, 0)
            box.a, box.d = base.a, base.d
            if sup is not None:
                y = base.a + size * 0.1 + sup.d
                box.place(sup, (w - sup.w) / 2, y)
                box.a = y + sup.a
            if sub is not None:
                y = -(base.d + size * 0.1 + sub.a)
                box.place(sub, (w - sub.w) / 2, y)
                box.d = -y + sub.d
            box.w = w
            return box
        simple = base_node[0] in ("sym", "text", "func", "accent", "styled") or \
            base_node[0] == "group" and base.a <= size * 0.8
        box.place(base, 0, 0)
        x = base.w
        if base_node[0] == "sym" and base_node[2] == "it":
            x -= size * 0.03
        up = size * 0.42 if simple else max(size * 0.42, base.a - small * 0.4)
        down = size * 0.18 if simple else max(size * 0.18, base.d + small * 0.2)
        if sub is not None and sup is not None:
            # Afastar os dois índices se se tocarem.
            clash = (up - sup.d) - (sub.a - down)
            if clash < size * 0.15:
                up += (size * 0.15 - clash) / 2
                down += (size * 0.15 - clash) / 2
        w = x
        a, d = base.a, base.d
        if sup is not None:
            box.place(sup, x + size * 0.03, up)
            w = max(w, x + size * 0.03 + sup.w)
            a = max(a, up + sup.a)
        if sub is not None:
            box.place(sub, x, -down)
            w = max(w, x + sub.w)
            d = max(d, down + sub.d)
        box.w, box.a, box.d = w + size * 0.04, a, d
        return box

    def accent(self, node, size, depth):
        body = self.node(node[1], size, depth)
        mark = node[2]
        box = MathBox(body.w, body.a, body.d, kind=body.kind)
        box.place(body, 0, 0)
        italic = node[1][0] == "sym" and node[1][2] == "it" or (
            node[1][0] == "group" and len(node[1][1]) == 1 and node[1][1][0][0] == "sym"
            and node[1][1][0][2] == "it")
        shift = size * 0.08 if italic else 0
        rule = max(1.0, size * 0.045)
        if mark == "bar":
            y = body.a + size * 0.1
            box.items.append(("line", [(shift + size * 0.05, y), (body.w + shift - size * 0.05,
                                                                   y)], rule))
            box.a = y + rule
        elif mark == "under":
            y = -body.d - size * 0.08
            box.items.append(("line", [(0, y), (body.w, y)], rule))
            box.d = -y + rule
        elif mark == "vec":
            y = body.a + size * 0.14
            x0, x1 = shift + size * 0.02, body.w + shift
            head = size * 0.1
            box.items.append(("line", [(x0, y), (x1, y)], rule))
            box.items.append(("line", [(x1 - head, y + head * 0.8), (x1, y),
                                       (x1 - head, y - head * 0.8)], rule))
            box.a = y + head
        else:
            mark_box = self.symbol(mark, size, "rm")
            # O carácter do acento fica no topo da sua caixa: subir só o necessário.
            y = body.a - size * 0.58
            box.place(mark_box, (body.w - mark_box.w) / 2 + shift, y)
            box.a = body.a + size * 0.2
        return box

    def fence(self, body, left, right, size):
        axis = self.axis(size)
        half = max(body.a - axis, body.d + axis, size * 0.5) + size * 0.06
        box = MathBox(kind="ord")
        x = 0.0
        if left:
            lbox = self.delimiter(left, half, axis, size)
            box.place(lbox, 0, 0)
            x = lbox.w
        box.place(body, x, 0)
        x += body.w
        if right:
            rbox = self.delimiter(right, half, axis, size)
            box.place(rbox, x, 0)
            x += rbox.w
        box.w = x
        box.a = max(body.a, axis + half)
        box.d = max(body.d, half - axis)
        return box

    def delimiter(self, char, half, axis, size):
        """Um parêntese com a altura 2 × ``half`` à volta do eixo."""
        if half <= size * 0.62:
            box = self.symbol(char, size, "rm", "open")
            return box
        rule = max(1.0, size * 0.055)
        top, bottom = axis + half, axis - half
        w = size * 0.42
        box = MathBox(w, top, -bottom)
        mid = (top + bottom) / 2
        left = char in "([{⟨⌊⌈"
        x_out, x_in = (w * 0.75, w * 0.25) if left else (w * 0.25, w * 0.75)
        if char in "()":
            # Arco aproximado por segmentos.
            points = []
            steps = 12
            for k in range(steps + 1):
                t = k / steps
                y = top + (bottom - top) * t
                bulge = 4 * t * (1 - t)
                x = x_out + (x_in - x_out) * bulge
                points.append((x, y))
            box.items.append(("line", points, rule * 1.1))
        elif char in "[]⌊⌋⌈⌉":
            pts = [(x_out, top), (x_in, top), (x_in, bottom), (x_out, bottom)]
            if char in "⌊⌋":
                pts = pts[1:]
            if char in "⌈⌉":
                pts = pts[:3]
            box.items.append(("line", pts, rule))
        elif char in "{}":
            tip = x_in - (x_out - x_in) * 0.6
            q = (top - bottom) * 0.25
            box.items.append(("line", [(x_out, top), (x_in, top - q * 0.3), (x_in, mid + q * 0.25),
                                       (tip, mid), (x_in, mid - q * 0.25),
                                       (x_in, bottom + q * 0.3), (x_out, bottom)], rule))
        elif char in "|‖":
            xs = [w / 2] if char == "|" else [w * 0.35, w * 0.65]
            for x in xs:
                box.items.append(("line", [(x, top), (x, bottom)], rule))
        elif char in "⟨⟩":
            box.items.append(("line", [(x_out, top), (x_in, mid), (x_out, bottom)], rule))
        else:
            return self.symbol(char, size, "rm", "open")
        return box

    def matrix(self, node, size, depth):
        rows, left, right, small, aligned = node[1], node[2], node[3], node[4], node[5]
        csize = size * (0.75 if small else 1.0)
        cells = [[self.node(cell, csize, depth + 1) for cell in row] for row in rows]
        if not cells:
            return MathBox()
        columns = max(len(row) for row in cells)
        widths = [max((row[c].w for row in cells if c < len(row)), default=0)
                  for c in range(columns)]
        col_gap = csize * (1.0 if aligned == "cases" else 0.3 if aligned else 0.8)
        row_gap = csize * 0.25
        heights = [(max((b.a for b in row), default=csize * 0.7),
                    max((b.d for b in row), default=csize * 0.2)) for row in cells]
        total = sum(a + d for a, d in heights) + row_gap * (len(heights) - 1)
        axis = self.axis(size)
        y = axis + total / 2
        body = MathBox(kind="ord")
        for r, row in enumerate(cells):
            a, d = heights[r]
            y -= a
            x = 0.0
            for c, cell in enumerate(row):
                if aligned == "cases":
                    dx = 0
                elif aligned:
                    # Ambientes alinhados: colunas alternadas à direita/à esquerda.
                    dx = widths[c] - cell.w if c % 2 == 0 else 0
                else:
                    dx = (widths[c] - cell.w) / 2
                body.place(cell, x + dx, y)
                x += widths[c] + col_gap
            y -= d + row_gap
        body.w = sum(widths) + col_gap * (columns - 1)
        body.a = axis + total / 2
        body.d = total / 2 - axis
        if left or right:
            pad = MathBox(size * 0.1, 0, 0)
            inner = self.join([pad, body, pad], size, 1)
            return self.fence(inner, left, right, size)
        return body


def math_canvas(master, source, size, color, background, family=None):
    """Canvas com a fórmula desenhada (ou None se não conseguir)."""
    layout = MathLayout(master, size, color, family)
    try:
        box = layout.build(source)
    except (IndexError, RecursionError, ValueError, TypeError):
        return None
    pad = layout.px * 0.25
    # anchor="sw" põe a base da caixa da fonte (com o descendente) na linha:
    # compensar com o descendente real da fonte.
    canvas = tk.Canvas(master, width=int(box.w + 2 * pad) + 1,
                       height=int(box.a + box.d + 2 * pad) + 1, background=background,
                       highlightthickness=0, borderwidth=0)
    canvas._fonts = layout.fonts          # manter as fontes vivas
    baseline = pad + box.a
    for item in box.items:
        if item[0] == "text":
            _k, x, y, text, font, col = item
            descent = font.metrics("descent")
            canvas.create_text(pad + x, baseline - y + descent, text=text, font=font,
                               fill=col, anchor="sw")
        else:
            _k, points, width = item
            flat = []
            for x, y in points:
                flat += [pad + x, baseline - y]
            canvas.create_line(*flat, fill=color, width=width, capstyle="round",
                               joinstyle="round")
    return canvas


# --- src/explorer.py ---
import os
import shutil



# -- explorador de ficheiros ----------------------------------------------

class FileTree(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        self.roots = []              # pastas abertas no explorador, pela ordem
        size = max(16, int(16 * app.ui_scale))
        self.icon_size = size
        self.icons = {"folder": load_icon(self, "folder", size),
                      "python": load_icon(self, "pyfile", size),
                      "file": load_icon(self, "file", size)}
        # No Windows (Tk 8.6) a altura das linhas é fixa (20 px) e corta o
        # texto quando o ecrã tem escala > 100 %: calculá-la a partir da fonte.
        style = ttk.Style(self)
        # O estilo base é também o da janela para escolher uma pasta, que não tem zoom.
        style.configure("Files.Treeview", rowheight=self._row_height(
            tkfont.nametofont("TkDefaultFont")))
        self.item_font = app.explorer_font
        style.configure("Explorer.Files.Treeview", font=self.item_font,
                        rowheight=self._row_height(self.item_font))
        try:
            # Pode vir com unidades (Tk 9), por exemplo "20p".
            self.indent = int(self.winfo_fpixels(
                str(style.lookup("Files.Treeview", "indent") or 0)))
        except (ValueError, tk.TclError):
            self.indent = 0
        self.indent = max(self.indent, int(20 * app.ui_scale))
        self._fit_id = None

        ttk.Label(self, text=_("EXPLORER"), style="Pane.TLabel",
                  anchor="w").pack(fill="x")
        self.folder_icon = load_icon(self, "open", size)
        body = ttk.Frame(self, style="Panel.TFrame")
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, show="tree", selectmode="browse",
                                 style="Explorer.Files.Treeview")
        vscroll = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.hscroll = ttk.Scrollbar(body, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=autohide(vscroll),
                            xscrollcommand=autohide(self.hscroll))
        self.tree.grid(row=0, column=0, sticky="nsew")
        vscroll.grid(row=0, column=1, sticky="ns")
        self.hscroll.grid(row=1, column=0, sticky="ew")
        self.hscroll.grid_remove()
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.tree.tag_configure("root", font=app.explorer_bold)
        # Sem pastas abertas: uma indicação e o botão «Abrir pasta».
        self.empty = ttk.Frame(body, style="Panel.TFrame", padding=(14, 12))
        ttk.Label(self.empty, text=_("No folder open."), style="Hint.TLabel",
                  anchor="w").pack(fill="x")
        open_button = ttk.Button(self.empty, text=" " + _("Open folder"),
                                 image=app.icons["open"], compound="left",
                                 style="Link.TButton",
                                 command=lambda: app.choose_folder(anchor=open_button))
        open_button.pack(anchor="w", pady=(8, 0))
        self.tree.bind("<<TreeviewOpen>>", self._on_open)
        self.tree.bind("<<TreeviewClose>>", lambda e: self.schedule_fit())
        self.tree.bind("<Configure>", lambda e: self.schedule_fit())
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Motion>", self._on_motion)
        self.tree.bind("<Leave>", lambda e: self._hide_tip())
        self.tree.bind("<ButtonPress>", lambda e: self._hide_tip(), add=True)
        self._tip = None
        self._tip_iid = None
        self._tip_id = None
        self.tree.bind("<Double-Button-1>", self._on_activate)
        self.tree.bind("<Return>", self._on_activate)
        self.tree.bind("<Button-3>", self._on_menu)
        self.tree.bind("<Button-2>", self._on_menu)  # macOS
        self.menu = themed_menu(self)
        icons = app.icons
        self.menu.add_command(label=menu_label(_("New file…")), command=app.new_file,
                              image=icons["new"], compound="left")
        self.menu.add_command(label=menu_label(_("New folder…")), command=self.new_folder,
                              image=icons["folder"], compound="left")
        self.menu.add_separator()
        self.menu.add_command(label=menu_label(_("Rename…")), command=self.rename,
                              image=icons["rename"], compound="left")
        self.menu_rename = self.menu.index("end")
        self.menu.add_command(label=menu_label(_("Delete…")), command=self.delete,
                              image=icons["clear"], compound="left")
        self.menu_delete = self.menu.index("end")
        self.menu.add_separator()
        self.menu.add_command(label=menu_label(_("Open folder…")),
                              command=lambda: app.choose_folder(anchor="pointer"),
                              image=icons["open"], compound="left")
        self.menu.add_command(label=menu_label(_("Close folder")), command=self.close_root,
                              image=icons["close"], compound="left")
        self.menu_close = self.menu.index("end")
        self.menu.add_command(label=menu_label(_("Refresh")), command=self.refresh,
                              image=icons["restart"], compound="left")

    def set_roots(self, paths):
        """Mostra estas pastas; as que já estavam abertas mantêm as subpastas abertas."""
        added = [p for p in paths if p not in self.roots]
        self.roots = list(paths)
        open_dirs = self._open_iids() | set(added)
        self.refresh(open_dirs=open_dirs)

    def root_of(self, path):
        """A pasta aberta onde fica ``path`` (ou None)."""
        for root in self.roots:
            if is_inside(path, root):
                return root
        return None

    def close_root(self):
        path = self.selected_path()
        root = self.root_of(path) if path else None
        if root:
            self.app.close_folder(root)

    def _entries(self, folder):
        try:
            names = os.listdir(folder)
        except OSError:
            return []
        result = []
        for name in names:
            if name.startswith(".") or name in HIDDEN_NAMES:
                continue
            full = os.path.join(folder, name)
            result.append((not os.path.isdir(full), name.lower(), name, full))
        result.sort()
        return [(name, full, not is_file) for is_file, _, name, full in result]

    def _fill(self, parent_iid, folder):
        self.tree.delete(*self.tree.get_children(parent_iid))
        for name, full, is_dir in self._entries(folder):
            if is_dir:
                icon = self.icons["folder"]
            elif name.endswith((".py", ".pyw")):
                icon = self.icons["python"]
            else:
                icon = self.icons["file"]
            self.tree.insert(parent_iid, "end", iid=full, text=" " + name,
                             image=icon, values=("dir" if is_dir else "file",))
            if is_dir:
                # Filho provisório: mostra o triângulo até a pasta ser aberta.
                self.tree.insert(full, "end", text="")

    def _on_open(self, event=None):
        iid = self.tree.focus()
        if iid and os.path.isdir(iid):
            self._fill(iid, iid)
        self.schedule_fit()

    def _row_height(self, font):
        return max(font.metrics("linespace"), self.icon_size) + max(4, int(6 * self.app.ui_scale))

    def font_changed(self):
        ttk.Style(self).configure("Explorer.Files.Treeview",
                                  rowheight=self._row_height(self.item_font))
        self._hide_tip()
        self.schedule_fit()

    def schedule_fit(self):
        if self._fit_id is None:
            self._fit_id = self.after_idle(self._fit_width)

    def _fit_width(self):
        """Coluna tão larga como o nome visível mais comprido (sem cortes)."""
        self._fit_id = None
        widest = 0

        def walk(parent, depth):
            nonlocal widest
            for iid in self.tree.get_children(parent):
                text = self.tree.item(iid, "text")
                if not text:
                    continue
                width = ((depth + 1) * self.indent + self.icon_size
                         + self.item_font.measure(text) + 16)
                widest = max(widest, width)
                if self.tree.item(iid, "open"):
                    walk(iid, depth + 1)

        walk("", 0)
        self._widest = widest
        visible = self.tree.winfo_width()
        self.tree.column("#0", minwidth=widest, width=max(widest, visible),
                         stretch=True)

    def _item_width(self, iid):
        depth = 0
        parent = self.tree.parent(iid)
        while parent:
            depth += 1
            parent = self.tree.parent(parent)
        return ((depth + 1) * self.indent + self.icon_size
                + self.item_font.measure(self.tree.item(iid, "text")) + 16)

    def _on_motion(self, event):
        iid = self.tree.identify_row(event.y)
        if iid == self._tip_iid:
            return
        self._hide_tip()
        if not iid or not self.tree.item(iid, "text"):
            return
        # Só para nomes que não cabem na parte visível.
        offset = self.tree.xview()[0] * self.tree.column("#0", "width")
        if self._item_width(iid) - offset <= self.tree.winfo_width():
            return
        self._tip_iid = iid
        self._tip_id = self.after(400, lambda: self._show_tip(iid, event))

    def _show_tip(self, iid, event):
        self._tip_id = None
        bbox = self.tree.bbox(iid)
        if not bbox:
            return
        tip = tk.Toplevel(self)
        tip.wm_overrideredirect(True)
        ttk.Label(tip, text=self.tree.item(iid, "text").strip(), padding=(6, 2),
                  background=THEME["tooltip"], relief="solid", borderwidth=1).pack()
        x = self.tree.winfo_rootx() + event.x + 12
        y = self.tree.winfo_rooty() + bbox[1] + bbox[3] + 2
        tip.wm_geometry(f"+{x}+{y}")
        self._tip = tip

    def _hide_tip(self):
        if self._tip_id is not None:
            self.after_cancel(self._tip_id)
            self._tip_id = None
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None
        self._tip_iid = None

    def _on_select(self, event=None):
        path = self.selected_path()
        if path:
            root = self.root_of(path)
            if path in self.roots or root is None:
                shown = path
            else:
                shown = os.path.join(os.path.basename(root), os.path.relpath(path, root))
            self.app.set_status(shown)

    def _open_iids(self, parent=""):
        result = set()
        for iid in self.tree.get_children(parent):
            if self.tree.item(iid, "open"):
                result.add(iid)
                result |= self._open_iids(iid)
        return result

    def refresh(self, open_dirs=None):
        if open_dirs is None:
            open_dirs = self._open_iids()
        selection = self.tree.selection()
        self.tree.delete(*self.tree.get_children(""))
        for root in self.roots:
            if not os.path.isdir(root):
                continue
            self.tree.insert("", "end", iid=root, text=" " + (os.path.basename(root) or root),
                             image=self.folder_icon, values=("dir",), tags=("root",))
            self.tree.insert(root, "end", text="")
        if self.tree.get_children(""):
            self.empty.place_forget()
        else:
            self.empty.place(x=0, y=0, relwidth=1, relheight=1)

        def reopen(parent):
            for iid in self.tree.get_children(parent):
                if iid in open_dirs and os.path.isdir(iid):
                    self._fill(iid, iid)
                    self.tree.item(iid, open=True)
                    reopen(iid)

        reopen("")
        self.schedule_fit()
        for iid in selection:
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.see(iid)

    def selected_path(self):
        selection = self.tree.selection()
        return selection[0] if selection else None

    def target_folder(self):
        path = self.selected_path()
        if path is None:
            if self.root_of(self.app.folder):
                return self.app.folder
            return self.roots[0] if self.roots else None
        return path if os.path.isdir(path) else os.path.dirname(path)

    def reveal(self, path):
        """Abre as pastas até ``path`` e seleciona-o."""
        root = self.root_of(path)
        if root is None:
            return
        parents = []
        current = os.path.dirname(path)
        while current and is_inside(current, root) and current != root:
            parents.append(current)
            current = os.path.dirname(current)
        if path != root:
            parents.append(root)
        for folder in reversed(parents):
            if self.tree.exists(folder):
                self._fill(folder, folder)
                self.tree.item(folder, open=True)
        self.schedule_fit()
        if self.tree.exists(path):
            self.tree.selection_set(path)
            self.tree.see(path)

    def open_folder(self, folder, selected=None):
        """Mostra o conteúdo de ``folder`` e seleciona um dos ficheiros."""
        self.reveal(folder)
        if not self.tree.exists(folder):
            return
        self._fill(folder, folder)
        self.tree.item(folder, open=True)
        children = self.tree.get_children(folder)
        if children:
            self.tree.see(children[-1])            # o máximo de ficheiros à vista
        if selected and self.tree.exists(selected):
            self.tree.selection_set(selected)
            self.tree.focus(selected)
        self.tree.see(folder)
        self.schedule_fit()

    def _on_activate(self, event=None):
        path = self.selected_path()
        if path and os.path.isfile(path):
            self.app.open_file(path)
            return "break"

    def _on_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
        else:
            self.tree.selection_remove(*self.tree.selection())
        # As pastas abertas não se mudam de nome nem se eliminam daqui.
        state = "normal" if iid and iid not in self.roots else "disabled"
        self.menu.entryconfigure(self.menu_rename, state=state)
        self.menu.entryconfigure(self.menu_delete, state=state)
        root = self.root_of(iid) if iid else None
        name = (os.path.basename(root) or root) if root else ""
        self.menu.entryconfigure(
            self.menu_close, state="normal" if root else "disabled",
            label=menu_label(_("Close folder \"{name}\"").format(name=name) if root
                             else _("Close folder")))
        self.menu.tk_popup(event.x_root, event.y_root)

    def new_folder(self):
        folder = self.target_folder()
        name = ask_string(self.app.root, _("New folder"), _("Name of the new folder:"),
                          _("folder"))
        if not name:
            return
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"), _("\"{name}\" is not a valid name.").format(name=name),
                                 parent=self.app.root)
            return
        path = os.path.join(folder, name)
        try:
            os.mkdir(path)
        except OSError as exc:
            dialogs.showerror(_("New folder"), str(exc), parent=self.app.root)
            return
        self.refresh()
        self.reveal(path)

    def rename(self):
        path = self.selected_path()
        if not path:
            return
        old = os.path.basename(path)
        name = ask_string(self.app.root, _("Rename"), _("New name:"), old)
        if not name or name == old:
            return
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"), _("\"{name}\" is not a valid name.").format(name=name),
                                 parent=self.app.root)
            return
        new = os.path.join(os.path.dirname(path), name)
        # No Windows, "Prog.py" → "prog.py" é o mesmo ficheiro: pode mudar.
        if os.path.exists(new) and not same_file(path, new):
            dialogs.showerror(_("Rename"), _("\"{name}\" already exists.").format(name=name),
                                 parent=self.app.root)
            return
        with self.app.folder_released(path):
            try:
                os.rename(path, new)
            except OSError as exc:
                dialogs.showerror(_("Rename"), str(exc), parent=self.app.root)
                return
            self.app.paths_renamed(path, new)
        self.refresh()
        self.reveal(new)

    def delete(self):
        path = self.selected_path()
        if not path:
            return
        name = os.path.basename(path)
        is_dir = os.path.isdir(path)
        question = (_("Delete the folder \"{name}\" and everything in it?") if is_dir
                    else _("Delete \"{name}\"?")).format(name=name)
        if not dialogs.askyesno(
                _("Delete"), question + "\n\n" + _("This cannot be undone."),
                icon="warning", parent=self.app.root, yes=_("Delete"), no=_("Cancel"),
                danger=True):
            return
        with self.app.folder_released(path):
            try:
                if is_dir:
                    shutil.rmtree(path)
                else:
                    os.remove(path)
            except OSError as exc:
                dialogs.showerror(_("Delete"), str(exc), parent=self.app.root)
                return
            self.app.paths_deleted(path)
        self.refresh()


# --- src/editor.py ---
import bisect
import math
import os
import re



# -- editor ----------------------------------------------------------------

class EditorTab(ttk.Frame):
    INDENT = " " * INDENT_WIDTH

    def __init__(self, master, app, path):
        super().__init__(master)
        self.app = app
        self.path = path
        self.saved_text = ""
        self.crlf = False
        self.converted_from = None
        self.kept_disk_version = False
        self.mtime = None
        self.dirty = False
        self._refresh_id = None
        self.is_python = path.lower().endswith((".py", ".pyw"))

        body = ttk.Frame(self, style="Panel.TFrame")
        body.pack(fill="both", expand=True)
        self.text = tk.Text(
            body, wrap="none", undo=True, autoseparators=True, maxundo=-1,
            font=app.font, bg=COLORS["bg"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], insertwidth=2,
            selectbackground=COLORS["select"], selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"], relief="flat",
            borderwidth=0, padx=8, pady=6, highlightthickness=0,
            spacing1=1, spacing3=1)
        self.gutter = tk.Canvas(body, width=40, bg=COLORS["gutter_bg"],
                                highlightthickness=0, borderwidth=0)
        vscroll = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        hscroll = ttk.Scrollbar(body, orient="horizontal", command=self.text.xview)
        self._vscroll = vscroll
        self.text.configure(yscrollcommand=self._on_yscroll,
                            xscrollcommand=autohide(hscroll, steady=True))
        self.gutter.grid(row=0, column=0, sticky="ns")
        self.text.grid(row=0, column=1, sticky="nsew")
        vscroll.grid(row=0, column=2, sticky="ns")
        hscroll.grid(row=1, column=1, sticky="ew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        self.apply_colors()
        self.text.tag_lower("current_line")
        self.text.tag_raise("step_done")
        self.text.tag_raise("step_next")
        self.text.tag_raise("sel")
        self.step_line = None         # passo a passo: a próxima linha a executar
        self.counts = None            # Contar: {linha: vezes}, até à próxima alteração
        self._breakpoint_count = 0
        if self.is_python:
            self.gutter.configure(cursor="hand2")
            self.gutter.bind("<Button-1>", self._on_gutter_click)
            self.gutter.bind("<Button-3>", self._on_gutter_menu)
            self.gutter.bind("<Button-2>", self._on_gutter_menu)
            self.gutter_menu = themed_menu(self)
        self._masked = ""
        self._syntax_id = None
        self._recovery_id = None
        self.has_recovery = False
        self.syntax_error = None      # (linha, mensagem para a barra de estado)

        self._build_find_bar()
        self._bind_keys()
        if self.is_python and app.autocomplete:
            self.completer = Completer(
                app, self.text,
                lambda base, show: show(editor_completions(self.content(), base)))
        self.update_tabs()
        self.load()
        if self.is_python:
            self.set_breakpoints(app.saved_breakpoints(path))

    def apply_colors(self):
        self.text.configure(
            bg=COLORS["bg"], fg=COLORS["fg"], insertbackground=COLORS["fg"],
            selectbackground=COLORS["select"], selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"])
        self.gutter.configure(bg=COLORS["gutter_bg"])
        for _group, tag in HIGHLIGHT_GROUPS:
            self.text.tag_configure(tag, foreground=COLORS[tag])
        self.text.tag_configure("current_line", background=COLORS["current_line"])
        self.text.tag_configure("found", background=COLORS["found"])
        self.text.tag_configure("error_line", background=COLORS["error_line"])
        self.text.tag_configure("bracket", background=COLORS["bracket"])
        self.text.tag_configure("bracket_bad", background=COLORS["bracket_bad"])
        self.text.tag_configure("step_next", background=COLORS["step_next"])
        self.text.tag_configure("step_done", background=COLORS["step_done"])
        try:
            self.text.tag_configure("syntax_error", underline=True,
                                    underlinefg=COLORS["syntax_error"])
        except tk.TclError:   # Tk antigo, sem underlinefg
            self.text.tag_configure("syntax_error", underline=True,
                                    foreground=COLORS["syntax_error"])

    # -- ficheiro --------------------------------------------------------

    def load(self):
        with open(self.path, "rb") as f:
            data = f.read()
        text, encoding = decode_source(data)
        self.crlf = "\r\n" in text
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        shown = expand_leading_tabs(text) if self.is_python else text
        self.tabs_converted = shown != text
        # Ao recarregar do disco, as marcas iriam todas para a linha 1.
        breakpoints = self.breakpoint_lines()
        self.text.delete("1.0", "end")
        self.text.insert("1.0", shown)
        if breakpoints:
            self.set_breakpoints(breakpoints, remember=False)
        self.text.edit_reset()
        self.text.edit_modified(False)
        self.text.mark_set("insert", "1.0")
        self.saved_text = text        # com tabulações convertidas, fica "por guardar"
        self.mtime = self._disk_mtime()
        self._keep_version(text)
        self.converted_from = encoding if encoding != "utf-8" else None
        self.refresh_now()
        self.schedule_syntax_check(delay=50)

    def _disk_mtime(self):
        try:
            return os.path.getmtime(self.path)
        except OSError:
            return None

    def content(self):
        return self.text.get("1.0", "end-1c")

    def save(self):
        text = self.content()
        data = text.replace("\n", "\r\n") if self.crlf else text
        self.kept_disk_version = self._keep_disk_version()
        atomic_write(self.path, data.encode("utf-8"))
        self.saved_text = text
        self.converted_from = None
        self.mtime = self._disk_mtime()
        self._keep_version(text)
        self.refresh_now()
        if self.is_python:
            self.app.remember_breakpoints(self)

    def _keep_disk_version(self):
        """Se o ficheiro mudou no disco desde que foi aberto (e não foi
        recarregado por haver alterações aqui), guarda essa versão no histórico
        antes de a substituir. Devolve True se a guardou."""
        disk = self._disk_mtime()
        if not self.app.keep_history or None in (disk, self.mtime) or disk == self.mtime:
            return False
        try:
            with open(self.path, "rb") as f:
                text = decode_source(f.read())[0]
            save_version(self.path, text.replace("\r\n", "\n").replace("\r", "\n"))
            return True
        except OSError:
            return False

    def _keep_version(self, text):
        """Cópia no histórico local (só se mudou); um erro aqui nunca impede guardar."""
        if not self.app.keep_history:
            return
        try:
            save_version(self.path, text)
        except OSError:
            pass

    def reload_if_changed(self):
        """Recarrega se o ficheiro mudou no disco e não há alterações."""
        mtime = self._disk_mtime()
        if mtime is None or mtime == self.mtime or self.dirty:
            return
        insert = self.text.index("insert")
        top = self.text.yview()[0]
        try:
            self.load()
        except OSError:
            return
        self.text.mark_set("insert", insert)
        self.text.yview_moveto(top)

    # -- aparência -------------------------------------------------------

    def update_tabs(self):
        width = self.app.font.measure(" " * INDENT_WIDTH)
        self.text.configure(tabs=(width,))
        self.schedule_refresh()

    def _on_yscroll(self, first, last):
        self._vscroll.set(first, last)
        self.draw_gutter()

    def destroy(self):
        self.cancel_refresh()
        if self._recovery_id is not None:
            self.after_cancel(self._recovery_id)
            self._recovery_id = None
        super().destroy()

    def _write_recovery(self):
        self._recovery_id = None
        text = self.content()
        if text == self.saved_text:
            self.discard_recovery()
            return
        try:
            write_recovery(self.path, text)
            self.has_recovery = True
        except OSError:
            pass

    def discard_recovery(self):
        drop_recovery(self.path)
        self.has_recovery = False

    def cancel_refresh(self):
        if self._refresh_id is not None:
            try:
                self.after_cancel(self._refresh_id)
            except tk.TclError:
                pass  # já cancelado (App.shutdown cancela todos)
            self._refresh_id = None

    def schedule_refresh(self, delay=120):
        if self._refresh_id is not None:
            self.after_cancel(self._refresh_id)
        self._refresh_id = self.after(delay, self.refresh_now)

    def refresh_now(self):
        self._refresh_id = None
        text = self.content()
        # Um programa noutra codificação fica por guardar: o Python só lê UTF-8,
        # por isso Executar tem de o gravar primeiro.
        dirty = text != self.saved_text or bool(self.is_python and self.converted_from)
        if dirty != self.dirty:
            self.dirty = dirty
            self.app.update_tab_title(self)
            if dirty:
                self.app.step_file_edited(self)
        if dirty and self._recovery_id is None:
            self._recovery_id = self.after(RECOVERY_DELAY_MS, self._write_recovery)
        elif not dirty and self.has_recovery:
            self.discard_recovery()
        if self.is_python:
            self._highlight(text)
            self._masked = mask_strings_and_comments(text)
        self.mark_current_line()
        self.match_brackets()

    def schedule_syntax_check(self, delay=800):
        if not self.is_python:
            return
        if self._syntax_id is not None:
            self.after_cancel(self._syntax_id)
        self._syntax_id = self.after(delay, self.check_syntax)

    def check_syntax(self):
        """Sublinha o erro de sintaxe (sem executar) e explica-o na barra de estado."""
        self._syntax_id = None
        self.text.tag_remove("syntax_error", "1.0", "end")
        result = check_syntax(self.content(), self.path)
        previous = self.syntax_error
        if result is None:
            self.syntax_error = None
            if previous and self.app.current_tab() is self:
                self.app.set_status(_("Ready"))
        else:
            line, start, end, exc = result
            last_col = int(self.text.index(f"{line}.end").split(".")[1])
            start = min(start, max(0, last_col - 1))
            end = max(start + 1, min(end, last_col))
            self.text.tag_add("syntax_error", f"{line}.{start}", f"{line}.{end}")
            tip = explain_exception({"type": type(exc).__name__, "message": exc.msg or ""})
            message = _("Line {line}: {message}").format(line=line, message=tip or exc.msg)
            self.syntax_error = (line, message)
            if self.app.current_tab() is self:
                self.app.set_status(message)
        if previous != self.syntax_error:
            self.draw_gutter()

    def match_brackets(self):
        """Realça o parêntese junto ao cursor e o seu par (a vermelho se não tiver)."""
        self.text.tag_remove("bracket", "1.0", "end")
        self.text.tag_remove("bracket_bad", "1.0", "end")
        if not self.is_python or not self._masked:
            return
        offset = len(self.text.get("1.0", "insert"))
        if offset > len(self._masked):
            return
        found = matching_bracket(self._masked, offset)
        if found is None:
            return
        mine, other = found
        if other is None:
            self.text.tag_add("bracket_bad", f"1.0+{mine}c", f"1.0+{mine + 1}c")
        else:
            for pos in (mine, other):
                self.text.tag_add("bracket", f"1.0+{pos}c", f"1.0+{pos + 1}c")

    def mark_current_line(self):
        self.text.tag_remove("current_line", "1.0", "end")
        if not self.text.tag_ranges("sel"):
            self.text.tag_add("current_line", "insert linestart", "insert lineend+1c")
        self.draw_gutter()

    def _highlight(self, text):
        for _group, tag in HIGHLIGHT_GROUPS:
            self.text.tag_remove(tag, "1.0", "end")
        if len(text) > HIGHLIGHT_MAX_CHARS:
            return
        starts = [0]
        for match in re.finditer("\n", text):
            starts.append(match.end())

        def index(offset):
            line = bisect.bisect_right(starts, offset) - 1
            return f"{line + 1}.{offset - starts[line]}"

        by_tag = {}
        for tag, start, end in highlight_spans(text):
            by_tag.setdefault(tag, []).extend((index(start), index(end)))
        for tag, indexes in by_tag.items():
            self.text.tag_add(tag, *indexes)

    def set_counts(self, counts):
        """Contar: {linha: vezes} na margem, à esquerda dos números (None tira)."""
        if counts != self.counts:
            self.counts = counts
            self.draw_gutter()

    def draw_gutter(self):
        canvas = self.gutter
        canvas.delete("all")
        last_line = int(self.text.index("end-1c").split(".")[0])
        counts = getattr(self, "counts", None) or {}
        most = max(counts.values(), default=0)
        # Contar: uma coluna com as vezes, e uma barra (escala logarítmica:
        # 1, 10 e 100 vêem-se todas).
        count_w = self.app.font.measure(format_count(most)) + 14 if counts else 0
        width = count_w + self.app.font.measure("0" * max(3, len(str(last_line)))) + 22
        if int(canvas.cget("width")) != width:
            canvas.configure(width=width)
        canvas.create_line(width - 1, 0, width - 1, canvas.winfo_height(),
                           fill=COLORS["gutter_line"])
        current_line = self.text.index("insert").split(".")[0]
        breakpoints = set(self.breakpoint_lines())
        index = self.text.index("@0,0")
        while True:
            info = self.text.dlineinfo(index)
            if info is None:
                break
            line = index.split(".")[0]
            current = line == current_line
            if int(line) in counts:
                n = counts[int(line)]
                if n:
                    bar = (count_w - 8) * math.log(n + 1) / math.log(most + 1)
                    canvas.create_rectangle(2, info[1] + 1, 2 + max(3, bar),
                                            info[1] + info[3] - 1,
                                            fill=THEME["accent_soft"], outline="")
                canvas.create_text(count_w - 6, info[1] + 1, anchor="ne",
                                   text=format_count(n), font=self.app.font,
                                   fill=THEME["accent"] if n else COLORS["gutter_fg"],
                                   tags=("count",))
            error = getattr(self, "syntax_error", None)
            if error and str(error[0]) == line:
                r = max(3, self.app.font.metrics("linespace") // 6)
                y = info[1] + info[3] // 2
                canvas.create_oval(count_w + 4, y - r, count_w + 4 + 2 * r, y + r,
                                   fill=COLORS["syntax_error"], outline="")
            number_color = COLORS["gutter_current" if current else "gutter_fg"]
            if int(line) in breakpoints:
                # Ponto de paragem: o número fica numa etiqueta vermelha.
                font = self.app.bold_font
                x1 = width - 5
                x0 = x1 - font.measure(line) - 10
                y0, y1 = info[1] + 1, info[1] + info[3] - 1
                r = min(6, (y1 - y0) // 2)
                canvas.create_polygon(
                    x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
                    x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
                    smooth=True, fill=COLORS["breakpoint"], outline="")
                number_color = COLORS["breakpoint_fg"]
                current = True
            if self.step_line is not None and int(line) == self.step_line:
                h = max(8, self.app.font.metrics("linespace") * 0.55)
                y = info[1] + info[3] / 2
                canvas.create_polygon(count_w + 3, y - h / 2, count_w + 3 + h * 0.8, y,
                                      count_w + 3, y + h / 2,
                                      fill=COLORS["step_arrow"], outline="")
            canvas.create_text(width - 10, info[1] + 1, anchor="ne", text=line,
                               font=self.app.bold_font if current else self.app.font,
                               fill=number_color)
            following = self.text.index(f"{index}+1line linestart")
            if following == self.text.index(f"{index} linestart"):
                break
            index = following

    def goto_line(self, line, mark_error=False):
        self.text.tag_remove("error_line", "1.0", "end")
        self.text.mark_set("insert", f"{line}.0")
        self.text.see("insert")
        if mark_error:
            self.text.tag_add("error_line", f"{line}.0", f"{line}.0+1line")
        self.text.focus_set()

    def clear_error_mark(self):
        self.text.tag_remove("error_line", "1.0", "end")

    # -- passo a passo ---------------------------------------------------

    def show_step(self, line, done=None):
        """Marca a próxima linha a executar e, mais clara, a que acabou de correr."""
        self.text.tag_remove("step_next", "1.0", "end")
        self.text.tag_remove("step_done", "1.0", "end")
        if done is not None and done != line:
            self.text.tag_add("step_done", f"{done}.0", f"{done}.0+1line")
        self.text.tag_add("step_next", f"{line}.0", f"{line}.0+1line")
        self.step_line = line
        self.text.see(f"{line}.0")
        self.draw_gutter()

    def clear_step(self):
        if self.step_line is None and not self.text.tag_ranges("step_done"):
            return
        self.text.tag_remove("step_next", "1.0", "end")
        self.text.tag_remove("step_done", "1.0", "end")
        self.step_line = None
        self.draw_gutter()

    def _breakpoint_marks(self):
        return [m for m in self.text.mark_names() if str(m).startswith("tpy_bp")]

    def breakpoint_lines(self):
        """Linhas com ponto de paragem. São marcas do Text: acompanham a linha
        quando se escrevem ou apagam linhas acima."""
        return sorted({int(self.text.index(m).split(".")[0]) for m in self._breakpoint_marks()})

    def toggle_breakpoint(self, line):
        marks = [m for m in self._breakpoint_marks()
                 if int(self.text.index(m).split(".")[0]) == line]
        for mark in marks:
            self.text.mark_unset(mark)
        if not marks:
            self._breakpoint_count += 1
            self.text.mark_set(f"tpy_bp{self._breakpoint_count}", f"{line}.0")
        self.draw_gutter()
        self.app.remember_breakpoints(self)

    def set_breakpoints(self, lines, remember=True):
        for mark in self._breakpoint_marks():
            self.text.mark_unset(mark)
        last = int(self.text.index("end-1c").split(".")[0])
        for line in sorted(set(lines)):
            if 1 <= line <= last:
                self._breakpoint_count += 1
                self.text.mark_set(f"tpy_bp{self._breakpoint_count}", f"{line}.0")
        self.draw_gutter()
        if remember:
            self.app.remember_breakpoints(self)

    def _on_gutter_menu(self, event):
        """Botão direito na margem: pôr/tirar nesta linha, tirar todos."""
        self.fill_gutter_menu(int(self.text.index(f"@0,{event.y}").split(".")[0]))
        self.gutter_menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def fill_gutter_menu(self, line):
        here = line in self.breakpoint_lines()
        menu = self.gutter_menu
        menu.delete(0, "end")
        label = (_("Remove the breakpoint on line {line}") if here
                 else _("Add a breakpoint on line {line}")).format(line=line)
        menu.add_command(label=menu_label(label), command=lambda: self.toggle_breakpoint(line))
        menu.add_separator()
        menu.add_command(label=menu_label(_("Remove the breakpoints in this file")),
                         command=lambda: self.set_breakpoints([]),
                         state="normal" if self.breakpoint_lines() else "disabled")
        menu.add_command(label=menu_label(_("Remove all breakpoints (all files)")),
                         command=self.app.clear_breakpoints,
                         state="normal" if self.app.has_breakpoints() else "disabled")

    def _on_gutter_click(self, event):
        index = self.text.index(f"@0,{event.y}")
        info = self.text.dlineinfo(index)
        if info is not None and info[1] <= event.y < info[1] + info[3]:
            self.toggle_breakpoint(int(index.split(".")[0]))

    # -- teclas ----------------------------------------------------------

    def _bind_keys(self):
        t = self.text
        t.bind("<<Modified>>", self._on_modified)
        t.bind("<Tab>", self._on_tab)
        t.bind("<Shift-Tab>", self._on_shift_tab)
        t.bind("<ISO_Left_Tab>", self._on_shift_tab)
        t.bind("<Return>", self._on_return)
        t.bind("<KP_Enter>", self._on_return)
        t.bind("<BackSpace>", self._on_backspace)
        bind_shortcut(t, "comment", self._toggle_comment)
        bind_shortcut(t, "select_all", self._select_all)
        bind_shortcut(t, "redo", self._redo)
        t.bind("<Control-Z>", self._redo)
        bind_shortcut(t, "find", self.show_find)
        # Ctrl+H e Ctrl+D apagam caracteres nos bindings do Tk: tratar aqui.
        bind_shortcut(t, "replace", self.show_replace)
        bind_shortcut(t, "duplicate", self._duplicate)
        bind_shortcut(t, "goto", lambda e: self.go_to_line() or "break")
        t.bind("<<Paste>>", self._paste)
        bind_caps_lock(t)
        # Com Caps Lock, Ctrl+Z também chega como «Z» (que com Shift é refazer).
        t.bind("<Control-Lock-Z>", lambda e: t.event_generate("<<Undo>>") or "break")
        t.bind("<Configure>", lambda e: self.draw_gutter())
        t.bind("<KeyRelease>", self._on_cursor_moved)
        t.bind("<ButtonRelease-1>", self._on_cursor_moved)
        self.gutter.bind("<MouseWheel>", lambda e: e.state & CONTROL_MASK or t.event_generate(
            "<MouseWheel>", delta=e.delta))

    def _on_cursor_moved(self, event=None):
        self.mark_current_line()
        self.match_brackets()
        self.app.update_position()

    def _on_modified(self, event=None):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            self.clear_error_mark()
            self.set_counts(None)        # as linhas mudaram de sítio
            self.schedule_refresh()
            self.schedule_syntax_check()

    def _selected_lines(self):
        try:
            first = int(self.text.index("sel.first").split(".")[0])
            last_index = self.text.index("sel.last")
        except tk.TclError:
            return None
        last = int(last_index.split(".")[0])
        if last_index.endswith(".0") and last > first:
            last -= 1
        return first, last

    def _on_tab(self, event):
        lines = self._selected_lines()
        if lines and lines[0] != lines[1]:
            self._indent_lines(*lines, +1)
            return "break"
        self.text.edit_separator()
        try:
            self.text.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        col = int(self.text.index("insert").split(".")[1])
        self.text.insert("insert", " " * (INDENT_WIDTH - col % INDENT_WIDTH))
        self.text.edit_separator()
        return "break"

    def _on_shift_tab(self, event):
        lines = self._selected_lines()
        if lines is None:
            line = int(self.text.index("insert").split(".")[0])
            lines = (line, line)
        self._indent_lines(*lines, -1)
        return "break"

    def _indent_lines(self, first, last, direction):
        self.text.edit_separator()
        for line in range(first, last + 1):
            if direction > 0:
                if self.text.get(f"{line}.0", f"{line}.end").strip():
                    self.text.insert(f"{line}.0", self.INDENT)
            else:
                start = self.text.get(f"{line}.0", f"{line}.{INDENT_WIDTH}")
                spaces = len(start) - len(start.lstrip(" "))
                if spaces:
                    self.text.delete(f"{line}.0", f"{line}.{spaces}")
        self.text.edit_separator()
        self.text.tag_add("sel", f"{first}.0", f"{last}.end")

    def _on_return(self, event):
        t = self.text
        t.edit_separator()
        try:
            t.delete("sel.first", "sel.last")
        except tk.TclError:
            pass
        before = t.get("insert linestart", "insert")
        indent = before[:len(before) - len(before.lstrip(" \t"))]
        stripped = before.strip()
        if stripped.endswith(":") and not stripped.startswith("#"):
            indent += self.INDENT
        elif re.match(r"(return|pass|break|continue|raise)\b", stripped):
            # Um bloco colado pode ter quatro espaços. Voltar ao nível
            # exterior real, sem deixar o cursor a meio de dois níveis.
            for line in reversed(t.get("1.0", "insert linestart").splitlines()):
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                outer = line[:len(line) - len(line.lstrip())]
                if len(outer) < len(indent) and line.split("#", 1)[0].rstrip().endswith(":"):
                    indent = outer
                    break
            else:
                indent = indent[:-INDENT_WIDTH]
        # Retirar espaços à direita do cursor (como os outros editores).
        after = t.get("insert", "insert lineend")
        spaces = len(after) - len(after.lstrip(" "))
        if spaces:
            t.delete("insert", f"insert+{spaces}c")
        t.insert("insert", "\n" + indent)
        t.see("insert")
        t.edit_separator()
        return "break"

    def _on_backspace(self, event):
        t = self.text
        if t.tag_ranges("sel"):
            return None
        before = t.get("insert linestart", "insert")
        if before and not before.strip(" "):
            remove = len(before) % INDENT_WIDTH or INDENT_WIDTH
            t.delete(f"insert-{remove}c", "insert")
            return "break"
        return None

    def _toggle_comment(self, event=None):
        lines = self._selected_lines()
        if lines is None:
            line = int(self.text.index("insert").split(".")[0])
            lines = (line, line)
        first, last = lines
        contents = [self.text.get(f"{n}.0", f"{n}.end") for n in range(first, last + 1)]
        filled = [c for c in contents if c.strip()]
        if not filled:
            return "break"
        uncomment = all(c.lstrip().startswith("#") for c in filled)
        column = min(len(c) - len(c.lstrip()) for c in filled)
        self.text.edit_separator()
        for n, c in zip(range(first, last + 1), contents):
            if not c.strip():
                continue
            if uncomment:
                pos = c.index("#")
                width = 2 if c[pos + 1:pos + 2] == " " else 1
                self.text.delete(f"{n}.{pos}", f"{n}.{pos + width}")
            else:
                self.text.insert(f"{n}.{column}", "# ")
        self.text.edit_separator()
        return "break"

    def _select_all(self, event=None):
        self.text.tag_add("sel", "1.0", "end-1c")
        self.text.mark_set("insert", "end-1c")
        return "break"

    def _redo(self, event=None):
        try:
            self.text.edit_redo()
        except tk.TclError:
            pass
        return "break"

    # -- procurar --------------------------------------------------------

    def _build_find_bar(self):
        self.find_bar = ttk.Frame(self, padding=(6, 3))
        find_row = ttk.Frame(self.find_bar)
        find_row.pack(fill="x")
        width = max(len(_("Find:")), len(_("Replace with:"))) + 1
        ttk.Label(find_row, text=_("Find:"), width=width).pack(side="left")
        self.find_var = tk.StringVar()
        entry = ttk.Entry(find_row, textvariable=self.find_var, width=30)
        entry.pack(side="left", padx=4)
        ttk.Button(find_row, text=_("Next"), command=self.find_next).pack(side="left")
        ttk.Button(find_row, text=_("Close"), command=self.hide_find).pack(side="left", padx=4)
        self.find_info = ttk.Label(find_row, text="")
        self.find_info.pack(side="left", padx=6)
        entry.bind("<Return>", lambda e: self.find_next())
        entry.bind("<Escape>", lambda e: self.hide_find())
        self.find_var.trace_add("write", lambda *a: self._mark_matches())
        self.find_entry = entry
        # Segunda linha (Ctrl+H): substituir
        self.replace_row = ttk.Frame(self.find_bar)
        ttk.Label(self.replace_row, text=_("Replace with:"), width=width).pack(side="left")
        self.replace_var = tk.StringVar()
        self.replace_entry = ttk.Entry(self.replace_row, textvariable=self.replace_var, width=30)
        self.replace_entry.pack(side="left", padx=4)
        ttk.Button(self.replace_row, text=_("Replace"), command=self.replace_one).pack(side="left")
        ttk.Button(self.replace_row, text=_("Replace all"), command=self.replace_all).pack(
            side="left", padx=4)
        self.replace_entry.bind("<Return>", lambda e: self.replace_one())
        self.replace_entry.bind("<Escape>", lambda e: self.hide_find())

    def show_replace(self, event=None):
        self.replace_row.pack(fill="x", pady=(3, 0))
        return self.show_find(keep_replace=True)

    def show_find(self, event=None, keep_replace=False):
        if not keep_replace:
            self.replace_row.pack_forget()
        self.find_bar.pack(side="bottom", fill="x")
        try:
            selected = self.text.get("sel.first", "sel.last")
            if selected and "\n" not in selected:
                self.find_var.set(selected)
        except tk.TclError:
            pass
        self.find_entry.focus_set()
        self.find_entry.select_range(0, "end")
        return "break"

    def _undo_group(self):
        """Contexto: as alterações lá dentro desfazem-se com um só Ctrl+Z.

        Com autoseparators, o Tk cria um ponto de desfazer sempre que se
        alterna entre apagar e inserir; aqui fica desligado temporariamente.
        """
        import contextlib
        text = self.text

        @contextlib.contextmanager
        def group():
            text.edit_separator()
            text.configure(autoseparators=False)
            try:
                yield
            finally:
                text.configure(autoseparators=True)
                text.edit_separator()
        return group()

    def replace_one(self):
        """Substitui a ocorrência selecionada e passa à seguinte."""
        needle = self.find_var.get()
        if not needle:
            return
        try:
            selected = self.text.get("sel.first", "sel.last")
        except tk.TclError:
            selected = ""
        if selected.lower() == needle.lower():
            with self._undo_group():
                start = self.text.index("sel.first")
                self.text.delete("sel.first", "sel.last")
                self.text.insert(start, self.replace_var.get())
                self.text.mark_set("insert", f"{start}+{len(self.replace_var.get())}c")
        self.find_next()

    def replace_all(self):
        needle = self.find_var.get()
        if not needle:
            return
        replacement = self.replace_var.get()
        count = 0
        with self._undo_group():
            start = "1.0"
            while True:
                pos = self.text.search(needle, start, "end", nocase=True)
                if not pos:
                    break
                self.text.delete(pos, f"{pos}+{len(needle)}c")
                self.text.insert(pos, replacement)
                start = f"{pos}+{len(replacement)}c"
                count += 1
        self._mark_matches()
        self.app.set_status(_n("{n} replacement", "{n} replacements", count))

    def go_to_line(self):
        last = int(self.text.index("end-1c").split(".")[0])
        answer = ask_string(self.app.root, _("Go to line"),
                            _("Line number (1–{count}):").format(count=last), "")
        if answer and answer.strip().isdigit():
            self.goto_line(max(1, min(last, int(answer))))

    def _duplicate(self, event=None):
        """Ctrl+D: duplica a seleção ou a linha atual."""
        t = self.text
        with self._undo_group():
            try:
                first, last = t.index("sel.first"), t.index("sel.last")
                selected = t.get(first, last)
                t.insert(last, selected)
                t.tag_remove("sel", "1.0", "end")
                t.tag_add("sel", last, f"{last}+{len(selected)}c")
            except tk.TclError:
                line = t.get("insert linestart", "insert lineend")
                column = t.index("insert").split(".")[1]
                t.insert("insert lineend", "\n" + line)
                t.mark_set("insert", f"insert+1line linestart+{column}c")
        t.see("insert")
        return "break"

    def _paste(self, event=None):
        """Colar com as tabulações da indentação trocadas por espaços."""
        try:
            pasted = self.text.clipboard_get()
        except tk.TclError:
            return None
        if not self.is_python or "\t" not in pasted:
            return None
        left, right = self.text.tag_ranges("sel") or ("insert", "insert")
        converted = expand_leading_tabs(pasted, prefix=self.text.get("1.0", left),
                                        suffix=self.text.get(right, "end-1c"))
        if converted == pasted:
            return None          # colar normal do Tk
        with self._undo_group():
            try:
                self.text.delete("sel.first", "sel.last")
            except tk.TclError:
                pass
            self.text.insert("insert", converted)
        self.text.see("insert")
        return "break"

    def hide_find(self):
        self.find_bar.pack_forget()
        self.text.tag_remove("found", "1.0", "end")
        self.text.focus_set()

    def _mark_matches(self):
        self.text.tag_remove("found", "1.0", "end")
        needle = self.find_var.get()
        count = 0
        if needle:
            start = "1.0"
            while True:
                pos = self.text.search(needle, start, "end", nocase=True)
                if not pos:
                    break
                end = f"{pos}+{len(needle)}c"
                self.text.tag_add("found", pos, end)
                start = end
                count += 1
        self.find_info.configure(
            text="" if not needle else _n("{n} match", "{n} matches", count))
        return count

    def find_next(self):
        needle = self.find_var.get()
        if not needle:
            return
        self._mark_matches()
        pos = self.text.search(needle, "insert+1c", "end", nocase=True)
        if not pos:
            pos = self.text.search(needle, "1.0", "end", nocase=True)
        if pos:
            end = f"{pos}+{len(needle)}c"
            self.text.tag_remove("sel", "1.0", "end")
            self.text.tag_add("sel", pos, end)
            self.text.mark_set("insert", pos)
            self.text.see(pos)


# --- src/debugger.py ---
# -- passo a passo e chamadas ---------------------------------------------

def step_edited_text():
    return _("The code changed: the program keeps running the previous version; "
             "the changes count the next time it runs.")


class StepBar(ttk.Frame):
    """Botões do passo a passo, por cima do editor (só enquanto dura).

    Sem espaço numa linha (janela estreita, escala grande), «Recuar», «Avançar»
    e o número do passo passam para uma segunda linha.
    """

    MAIN = ("into", "out", "continue")

    def __init__(self, master, app):
        super().__init__(master, style="Toolbar.TFrame")
        self.app = app
        box = ttk.Frame(self, style="Toolbar.TFrame", padding=(6, 3))
        box.pack(fill="x")
        tk.Frame(self, background=THEME["border"], height=1).pack(fill="x")
        # Os botões são filhos de ``box`` e arrumam-se numa das duas linhas.
        self.lines = [ttk.Frame(box, style="Toolbar.TFrame") for _ in range(2)]
        self.separator = tk.Frame(box, background=THEME["border"], width=1)
        self.buttons = {}
        for key, text, tip in (
                ("into", _("Next step"),
                 with_keys(_("Run the marked line. If it calls a function you wrote, the next "
                             "step is inside that function."), "next")),
                ("out", _("To the end of the function"),
                 with_keys(_("Run the rest of this function in one go and stop at the line "
                             "that called it"), "out")),
                ("continue", _("Continue"),
                 with_keys(_("Run until the next breakpoint or the end. Click a line number "
                             "to add a breakpoint."), "step")),
                ("back", "◀ " + _("Back"),
                 with_keys(_("Show the previous step again (the program does not go back)"),
                           "back")),
                ("forward", _("Forward") + " ▶",
                 with_keys(_("Show the next step you already saw"), "next"))):
            button = ttk.Button(box, text=text, style="Small.TButton",
                                command=lambda k=key: app.step_command(k))
            Tooltip(button, tip)
            self.buttons[key] = button
        self.label = ttk.Label(box, text="", style="Hint.TLabel")
        self.two_lines = None
        self.one_line_width = 0
        self._arrange(False)
        self.bind("<Configure>", self._fit, add=True)

    def _arrange(self, two_lines):
        if two_lines == self.two_lines:
            return
        self.two_lines = two_lines
        for widget in (self.lines + [self.separator, self.label]
                       + list(self.buttons.values())):
            widget.pack_forget()
        first, second = self.lines
        rest = second if two_lines else first
        first.pack(fill="x")
        if two_lines:
            second.pack(fill="x", pady=(2, 0))
        for key in self.MAIN:
            self.buttons[key].pack(in_=first, side="left", padx=1)
        if not two_lines:
            self.separator.pack(in_=first, side="left", fill="y", padx=8, pady=2)
        self.buttons["back"].pack(in_=rest, side="left", padx=1)
        self.buttons["forward"].pack(in_=rest, side="left", padx=1)
        self.label.pack(in_=rest, side="right", padx=6)

    def _fit(self, event=None):
        if not self.two_lines:
            self.one_line_width = self.lines[0].winfo_reqwidth() + 12
        self._arrange(self.one_line_width > self.winfo_width() > 1)

    def refresh(self, number, total, live, waiting, in_function=False):
        for key, button in self.buttons.items():
            if key == "back":
                enabled = number > 1 and total > 0
            elif key == "forward":
                enabled = not live
            else:
                enabled = live and not waiting and total > 0 and (
                    key != "out" or in_function)
            button.state(["!disabled"] if enabled else ["disabled"])
        if total == 0:
            text = ""
        elif live:
            text = _("Step {n}").format(n=number)
        else:
            text = _("Step {n} of {total}").format(n=number, total=total)
        self.label.configure(text=text)
        self.update_idletasks()
        self._fit()


def new_call_tree(console=False):
    """A árvore das chamadas que o editor vai juntando (ver _CallTree): os nós
    por número, cada um com ``s`` (o passo em que apareceu; 0 fora do passo a
    passo) e, depois de terminar, ``ret`` (None: erro) e ``e`` (o passo)."""
    return {"nodes": {}, "more": 0, "console": console}


def add_calls(tree, update, step=0):
    for node in update.get("calls", []):
        node["s"] = step
        tree["nodes"][node["id"]] = node
    for number, value in update.get("returns", []):
        node = tree["nodes"].get(number)
        if node is not None:
            node["ret"] = value
            node["e"] = step
    tree["more"] = update.get("more", tree["more"])


# --- src/memory.py ---
import itertools
import json



class ZoomCanvas(ttk.Frame):
    """Desenho com deslocamento e zoom próprio (base das Caixas e da árvore das
    chamadas). As subclasses definem draw(); o zoom guarda-se em
    ``config[zoom_key]``."""

    MAX_TEXT = 22          # caracteres de um valor escrito numa célula
    MAX_NAME = 16          # caracteres de um nome
    ZOOM_LEVELS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)

    def __init__(self, master, app, zoom_key):
        super().__init__(master, style="Panel.TFrame")
        self.app = app
        self.zoom_key = zoom_key
        self.canvas = tk.Canvas(self, background=THEME["panel"], highlightthickness=0,
                                borderwidth=0)
        vscroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        hscroll = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=autohide(vscroll),
                              xscrollcommand=autohide(hscroll))
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vscroll.grid(row=0, column=1, sticky="ns")
        hscroll.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        # Zoom próprio (Ctrl + roda do rato, ou os botões no canto): as letras
        # mudam de tamanho e o desenho é refeito, para ficarem nítidas.
        family = app.small_mono.actual("family")
        size = app.small_mono.actual("size")
        point = self.winfo_fpixels("1p")
        self.base_px = -size if size < 0 else size * point
        self.small_px = max(7 * point, self.base_px - 2 * point)
        self.font = tkfont.Font(self, family=family)
        self.small = tkfont.Font(self, family=family)
        try:
            zoom = float(app.config.get(zoom_key, 1.0))
        except (TypeError, ValueError):
            zoom = 1.0
        self.zoom = min(self.ZOOM_LEVELS, key=lambda level: abs(level - zoom))
        self.zoom_bar = tk.Frame(self, background=THEME["panel"], highlightthickness=1,
                                 highlightbackground=THEME["border"],
                                 highlightcolor=THEME["border"])
        self.zoom_label = ttk.Button(self.zoom_bar, style="Small.TButton", width=5,
                                     command=lambda: self.set_zoom(1.0))
        for icon, command, tip in (
                ("zoom_out", lambda: self.zoom_by(-1), _("Smaller (Ctrl + mouse wheel)")),
                (None, None, _("Back to 100%")),
                ("zoom_in", lambda: self.zoom_by(+1), _("Larger (Ctrl + mouse wheel)"))):
            button = self.zoom_label if icon is None else ttk.Button(
                self.zoom_bar, image=app.icons[icon], style="Small.TButton", command=command)
            button.pack(side="left")
            Tooltip(button, tip)
        self._apply_zoom()
        self.last_draw = None      # os argumentos do último desenho (para o zoom)
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>",
                         "<Shift-MouseWheel>", "<Shift-Button-4>", "<Shift-Button-5>"):
            self.canvas.bind(sequence, self._on_wheel)
        # No Windows, juntar dois dedos no touchpad também chega como Ctrl + roda.
        for sequence in ("<Control-MouseWheel>", "<Control-Button-4>", "<Control-Button-5>"):
            self.canvas.bind(sequence, self._on_zoom_wheel)

    def _apply_zoom(self):
        self.font.configure(size=-max(6, round(self.base_px * self.zoom)))
        self.small.configure(size=-max(6, round(self.small_px * self.zoom)))
        self.zoom_label.configure(text=f"{round(self.zoom * 100)}%")

    def zoom_by(self, step, x=0, y=0):
        """Um nível de zoom acima (``step`` 1) ou abaixo (-1); o ponto (x, y)
        da janela fica no mesmo sítio do desenho."""
        index = self.ZOOM_LEVELS.index(self.zoom) + step
        if 0 <= index < len(self.ZOOM_LEVELS):
            self.set_zoom(self.ZOOM_LEVELS[index], x, y)

    def set_zoom(self, zoom, x=0, y=0):
        if zoom == self.zoom:
            return
        c = self.canvas
        cx, cy = c.canvasx(x), c.canvasy(y)
        ratio = zoom / self.zoom
        self.zoom = zoom
        self.app.config[self.zoom_key] = zoom
        self._apply_zoom()
        if self.last_draw is None:
            return
        args, kwargs = self.last_draw
        self.draw(*args, **kwargs)
        region = [float(n) for n in str(c.cget("scrollregion")).split()] or [0, 0, 0, 0]
        width, height = region[2] - region[0], region[3] - region[1]
        if width > 0:
            c.xview_moveto(max(0.0, (cx * ratio - x) / width))
        if height > 0:
            c.yview_moveto(max(0.0, (cy * ratio - y) / height))

    def _on_zoom_wheel(self, event):
        up = event.num == 4 or getattr(event, "delta", 0) > 0
        self.zoom_by(1 if up else -1, event.x, event.y)
        return "break"

    def _on_wheel(self, event):
        if event.num == 4 or getattr(event, "delta", 0) > 0:
            units = -1
        else:
            units = 1
        horizontal = event.state & 0x0001
        view = self.canvas.xview if horizontal else self.canvas.yview
        first, last = view()
        if first > 0 or last < 1:
            (self.canvas.xview_scroll if horizontal else self.canvas.yview_scroll)(
                units * 2, "units")
        return "break"

    @classmethod
    def _clip(cls, text, limit=None):
        limit = limit or cls.MAX_TEXT
        return text if len(text) <= limit else text[:limit - 1] + "…"

    def show_zoom_bar(self, shown=True):
        if shown:
            self.zoom_bar.grid(row=2, column=0, sticky="e")
        else:
            self.zoom_bar.grid_remove()

    def set_region(self, pad):
        bbox = self.canvas.bbox("all")
        if bbox:
            self.show_zoom_bar()
            self.canvas.configure(scrollregion=(0, 0, bbox[2] + 2 * pad, bbox[3] + 2 * pad))


class MemoryView(ZoomCanvas):
    """Modo Caixas do painel de variáveis: cada função em curso numa caixa com
    as suas variáveis, e setas para os objetos (listas, dicionários, objetos
    das classes do estudante). Dois nomes com setas para a mesma caixa
    partilham o mesmo objeto: alterar um altera o outro.

    Números, textos, None, funções… ficam escritos dentro da caixa de quem os
    refere (são imutáveis: as setas só encheriam o desenho).
    """

    def __init__(self, master, app):
        super().__init__(master, app, "variables_zoom")
        self.active_band = None
        self.canvas.bind("<Configure>", self._follow_call)
        self.frames = []           # as chamadas desenhadas (para os cliques)
        self.object_boxes = {}     # id -> (x0, y0, x1, y1) das células de cada objeto
        self.arrows = []           # (x, y, id, …): onde começa cada seta
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.canvas.tag_bind("title", "<Button-1>", self._on_title_click)
        self.canvas.tag_bind("title", "<Enter>", lambda e: self.canvas.configure(cursor="hand2"))
        self.canvas.tag_bind("title", "<Leave>", lambda e: self.canvas.configure(cursor=""))

    def draw(self, memory, previous=None, titles=None, hidden=0, frames=None,
             previous_frames=None):
        """Desenha ``memory`` (de memory_graph). ``previous``: o desenho
        anterior, para realçar o que mudou. ``titles``: o nome de cada
        chamada em curso (passo a passo); a última é a atual. ``frames`` e
        ``previous_frames``: as chamadas (para saber que caixas comparar)."""
        c = self.canvas
        c.delete("all")
        self.active_band = None
        self.frames = frames or []
        self.object_boxes, self.arrows = {}, []
        self.last_draw = ((memory, previous), dict(
            titles=titles, hidden=hidden, frames=frames, previous_frames=previous_frames))
        if not memory:
            self.show_zoom_bar(False)
            return
        T = THEME
        s = self.app.ui_scale * self.zoom
        f = self.font
        line = f.metrics("linespace")
        row_h = line + int(8 * s)
        pad = int(6 * s)
        gap = int(44 * s)
        small_h = self.small.metrics("linespace")
        label_h = small_h + int(2 * s)
        digit = f.measure("0")
        dot_r = max(3, int(3.5 * s))
        objects = {key: entry for key, entry in memory["objects"]}
        order = [key for key, entry in memory["objects"]]
        old_objects = dict(previous["objects"]) if previous else {}
        old_frames = previous["frames"] if previous else []

        def same_frame(index):
            """A caixa ``index`` do desenho anterior é a mesma chamada?"""
            if previous is None or index >= len(old_frames):
                return False
            if frames is None or previous_frames is None:
                return True
            if index >= len(previous_frames):
                return False
            a, b = frames[index], previous_frames[index]
            return a["name"] == b["name"] and a["file"] == b["file"]

        def text_of(ref):
            if "k" in ref:
                return ref["k"]          # def / class: o nome já está à esquerda
            return self._clip(ref["v"]) if "v" in ref else ""

        def color_of(ref):
            return T["muted"] if "k" in ref else T["text"]

        def cell_width(ref):
            if "v" in ref:
                return max(f.measure(text_of(ref)), 2 * digit) + 2 * pad
            return 2 * digit + 2 * pad

        # -- caixas das variáveis (à esquerda) --------------------------------
        names = [self._clip(name, self.MAX_NAME) for rows in memory["frames"]
                 for name, ref in rows]
        name_w = max([f.measure(n) for n in names] + [3 * digit])
        value_w = max([cell_width(ref) for rows in memory["frames"] for name, ref in rows]
                      + [3 * digit + 2 * pad])
        x0 = 2 * pad
        frame_w = pad + name_w + pad + value_w + pad
        if titles:
            # As setas começam depois dos títulos das chamadas.
            frame_w = max([frame_w] + [self.small.measure(t) for t in titles])
        y = 2 * pad
        sources = []          # (x, y, id): onde começa cada seta
        current = len(memory["frames"]) - 1
        for index, rows in enumerate(memory["frames"]):
            if titles:
                if index == 1 and hidden:
                    c.create_text(x0, y, anchor="nw", font=self.small, fill=T["muted"],
                                  text="⋯  " + _n("{n} more call", "{n} more calls",
                                                         hidden))
                    y += small_h + pad
                c.create_text(x0, y, anchor="nw", font=self.small, text=titles[index],
                              fill=T["accent"] if index == current else T["muted"],
                              tags=("title", f"frame{index}"))
                y += small_h + int(3 * s)
            old = {}
            if same_frame(index):
                old = {name: ref for name, ref in old_frames[index]}
            height = max(1, len(rows)) * row_h + pad
            if titles and index == current:
                self.active_band = (y - small_h - int(3 * s), y, y + height)
            outline = T["accent"] if titles and index == current else T["border"]
            c.create_rectangle(x0, y, x0 + frame_w, y + height, fill=T["panel_alt"],
                               outline=outline, width=max(1, int(s)))
            row_y = y + pad // 2
            if not rows:
                c.create_text(x0 + pad, row_y + row_h / 2, anchor="w", font=self.small,
                              fill=T["muted"], text=_("no variables"))
            for name, ref in rows:
                middle = row_y + row_h / 2
                changed = previous is not None and same_frame(index) and old.get(name) != ref
                c.create_text(x0 + pad + name_w, middle, anchor="e", font=f, fill=T["text"],
                              text=self._clip(name, self.MAX_NAME), tags=("name",))
                cx0 = x0 + pad + name_w + pad
                cx1 = cx0 + cell_width(ref)
                c.create_rectangle(cx0, row_y + 2, cx1, row_y + row_h - 2,
                                   fill=T["accent_soft"] if changed else COLORS["bg"],
                                   outline=T["border"])
                if "v" in ref:
                    c.create_text(cx0 + pad, middle, anchor="w", font=f, fill=color_of(ref),
                                  text=text_of(ref))
                else:
                    sources.append(((cx0 + cx1) / 2, middle, ref["id"], None))
                row_y += row_h
            y += height + pad * 2
        frames_bottom = y

        # -- índices (v[i]): setas por baixo das células, só os da função atual --
        pointers = {}         # id da lista -> [(nome, valor)]
        all_indices = memory.get("indices") or []
        if len(all_indices) == len(memory["frames"]):
            for key, name, value in all_indices[-1]:
                if key in objects and objects[key]["kind"] == "list":
                    pointers.setdefault(key, []).append((name, value))
        old_pointers = set()
        old_indices = (previous or {}).get("indices") or []
        if old_indices and len(old_indices) == len(old_frames) and same_frame(current):
            old_pointers = {(key, name, value) for key, name, value in old_indices[-1]}
        arrow_h = int(10 * s)

        def pointer_layout(key, values, more, total):
            """[(x relativo à caixa, texto, nome, valor, fila)] e quantas filas."""
            starts = list(itertools.accumulate([0] + [cell_width(v) for v in values]))
            empty = 2 * digit + 2 * pad
            labels = []
            same = {}         # valor -> nomes (i e j na mesma célula: «i, j»)
            for name, value in pointers.get(key, []):
                same.setdefault(value, []).append(name)
            for value, names in same.items():
                name = self._clip(", ".join(names))
                if value < len(values):
                    x, text = (starts[value] + starts[value + 1]) / 2, name
                elif more:
                    # Para lá das células desenhadas: ao lado do «+N».
                    x, text = starts[-1] + pad + f.measure("+" + str(more)) / 2, \
                        f"{name}={value}"
                elif value == total:
                    # Logo a seguir à última (o fim da lista, como em v[i:]).
                    x, text = max(starts[-1], empty if not values else 0) + empty / 2, name
                else:
                    continue
                labels.append([x, text, names, value])
            rows = []         # a última x ocupada em cada fila
            for label in sorted(labels):
                w = self.small.measure(label[1])
                for row, end in enumerate(rows):
                    if label[0] - w / 2 > end + pad:
                        rows[row] = label[0] + w / 2
                        label.append(row)
                        break
                else:
                    rows.append(label[0] + w / 2)
                    label.append(len(rows) - 1)
            ghost = empty if any(label[0] > starts[-1] and not more for label in labels) else 0
            return labels, len(rows), max([r - starts[-1] for r in rows] + [ghost])

        # -- tamanho de cada objeto -------------------------------------------
        def entry_cells(entry):
            items = entry.get("items", [])
            if entry["kind"] in ("dict", "object"):
                keys = [{"v": self._clip(k, self.MAX_NAME)} if isinstance(k, str) else k
                        for k, v in items]
                return keys, [v for k, v in items]
            return None, items

        sizes = {}
        layouts = {}          # id da lista -> as etiquetas dos índices
        overflow = {}         # id da lista -> o que as etiquetas passam do fim
        for key in order:
            entry = objects[key]
            keys, values = entry_cells(entry)
            more = entry.get("more")
            if keys is None:
                width = sum(cell_width(v) for v in values) or 2 * digit + 2 * pad
                if more:
                    width += f.measure("+" + str(more)) + 2 * pad
                height = row_h + (small_h if entry["kind"] == "list" and values else 0)
                if key in pointers:
                    labels, rows, beyond = pointer_layout(
                        key, values, more, len(values) + (more or 0))
                    layouts[key] = labels
                    if labels:
                        height += arrow_h + rows * small_h + pad
                        overflow[key] = beyond
            else:
                key_w = max([cell_width(k) for k in keys] + [2 * digit + 2 * pad])
                val_w = max([cell_width(v) for v in values] + [2 * digit + 2 * pad])
                width = key_w + val_w
                height = max(1, len(values) + (1 if more else 0)) * row_h
            sizes[key] = (width, label_h + height)

        # -- posições ----------------------------------------------------------
        # Uma faixa por variável, pela ordem: o objeto para onde aponta fica à
        # direita das variáveis, à altura dela (ou logo abaixo da faixa
        # anterior), e o que está dentro dele fica à sua direita, na mesma
        # faixa, uns por baixo dos outros. Assim as setas são curtas e vão para
        # a direita; um objeto partilhado fica onde apareceu primeiro.
        placed = [(x0, 0, x0 + frame_w, frames_bottom)]
        boxes = {}            # id -> (x0, y0 das células, x1, y1)

        def place(key, bx0, top):
            """Põe ``key`` e, à direita, o que ainda não foi posto; devolve o fundo."""
            width, height = sizes[key]
            extra = f.measure("+" + str(objects[key]["more"])) + 2 * pad \
                if objects[key].get("more") and objects[key]["kind"] in ("list", "set") else 0
            if key in overflow:
                extra = max(extra, overflow[key] + pad)
            placed.append((bx0, top, bx0 + width + extra, top + height))
            boxes[key] = (bx0, top + label_h, bx0 + width, top + height)
            keys, values = entry_cells(objects[key])
            cells_y = top + label_h
            if keys is None:
                targets = [(ref, cells_y) for ref in values]
            else:
                targets = [(ref, cells_y + n * row_h) for n, pair in enumerate(zip(keys, values))
                           for ref in pair]
            bottom = top + height
            next_top = top
            for ref, row_top in targets:
                if "id" in ref and ref["id"] not in boxes:
                    # Alinhado com a célula de onde sai a seta, se houver espaço.
                    child_top = max(next_top, row_top - label_h)
                    child_bottom = place(ref["id"], bx0 + width + extra + gap, child_top)
                    next_top = child_bottom + 2 * pad
                    bottom = max(bottom, child_bottom)
            return bottom

        band_top = 2 * pad
        for sx, sy, key, below in list(sources):        # as setas das variáveis
            if key in objects and key not in boxes:
                top = max(band_top, sy - label_h - row_h / 2)
                band_top = place(key, x0 + frame_w + gap, top) + 3 * pad
        for key in order:                               # (não deve sobrar nenhum)
            if key not in boxes:
                band_top = place(key, x0 + frame_w + gap, band_top) + 3 * pad

        # -- desenhar os objetos ---------------------------------------------
        for key in order:
            entry = objects[key]
            bx0, by0, bx1, by1 = boxes[key]
            old = old_objects.get(key)
            new = previous is not None and old is None
            label = entry["type"]
            c.create_text(bx0, by0 - int(2 * s), anchor="sw", font=self.small,
                          fill=T["muted"], text=label)
            keys, values = entry_cells(entry)
            old_items = old.get("items", []) if old else []

            def cell(cx0, cy0, cx1, ref, changed, below=None):
                cy1 = cy0 + row_h
                c.create_rectangle(cx0, cy0, cx1, cy1,
                                   fill=T["accent_soft"] if changed else COLORS["bg"],
                                   outline=T["muted"])
                if "v" in ref:
                    c.create_text(cx0 + pad, cy0 + row_h / 2, anchor="w", font=f,
                                  fill=color_of(ref), text=text_of(ref))
                else:
                    sources.append(((cx0 + cx1) / 2, cy0 + row_h / 2, ref["id"], below))

            if keys is None:
                cx = bx0
                if not values:
                    c.create_rectangle(bx0, by0, bx0 + 2 * digit + 2 * pad, by0 + row_h,
                                       fill=COLORS["bg"], outline=T["muted"])
                for n, ref in enumerate(values):
                    width = cell_width(ref)
                    changed = new or (old is not None and
                                      (n >= len(old_items) or old_items[n] != ref))
                    # Uma seta que sai do meio da lista passa por baixo dela
                    # (senão atravessava as células seguintes).
                    below = by1 + pad if n < len(values) - 1 else None
                    cell(cx, by0, cx + width, ref, changed, below)
                    if entry["kind"] == "list":
                        c.create_text(cx + width / 2, by0 + row_h + 1, anchor="n",
                                      font=self.small, fill=T["muted"], text=str(n))
                    cx += width
                if entry.get("more"):
                    c.create_text(cx + pad, by0 + row_h / 2, anchor="w", font=f,
                                  fill=T["muted"], text="+" + str(entry["more"]))
                top = by0 + row_h + (small_h if values else 0) + 2
                for x, text, names, value, row in layouts.get(key, []):
                    x += bx0
                    if x > cx and not entry.get("more"):
                        # O fim da lista: uma célula vazia, a tracejado.
                        empty = 2 * digit + 2 * pad
                        c.create_rectangle(x - empty / 2, by0, x + empty / 2, by0 + row_h,
                                           outline=T["muted"], dash=(2, 3))
                    y = top + arrow_h + row * small_h
                    c.create_line(x, y, x, top, fill=T["accent"], width=max(1.0, 1.4 * s),
                                  arrow="last", arrowshape=(5 * s, 6 * s, 2.5 * s))
                    changed = previous is not None and any(
                        (key, name, value) not in old_pointers for name in names)
                    item = c.create_text(x, y, anchor="n", font=self.small, fill=T["accent"],
                                         text=text, tags=("index",))
                    if changed:
                        lx0, ly0, lx1, ly1 = c.bbox(item)
                        c.tag_lower(c.create_rectangle(lx0 - 2, ly0, lx1 + 2, ly1,
                                                       fill=T["accent_soft"], outline=""),
                                    item)
            else:
                key_w = max([cell_width(k) for k in keys] + [2 * digit + 2 * pad])
                old_map = {json.dumps(k, sort_keys=True): v for k, v in old_items}
                if not values:
                    c.create_rectangle(bx0, by0, bx1, by0 + row_h, fill=COLORS["bg"],
                                       outline=T["muted"])
                for n, (k, v) in enumerate(zip(keys, values)):
                    cy = by0 + n * row_h
                    lookup = json.dumps(entry["items"][n][0], sort_keys=True)
                    changed = new or (old is not None and old_map.get(lookup) != v)
                    c.create_rectangle(bx0, cy, bx0 + key_w, cy + row_h,
                                       fill=T["panel_alt"], outline=T["muted"])
                    if "v" in k:
                        c.create_text(bx0 + pad, cy + row_h / 2, anchor="w", font=f,
                                      fill=T["text"] if entry["kind"] == "dict"
                                      else T["muted"], text=text_of(k))
                    else:
                        sources.append((bx0 + key_w / 2, cy + row_h / 2, k["id"], None))
                    cell(bx0 + key_w, cy, bx1, v, changed)
                if entry.get("more"):
                    cy = by0 + len(values) * row_h
                    c.create_text(bx0 + pad, cy + row_h / 2, anchor="w", font=f,
                                  fill=T["muted"], text="+" + str(entry["more"]))

        # -- setas --------------------------------------------------------------
        width = max(1.0, 1.4 * s)
        shape = (8 * s, 10 * s, 3.5 * s)
        for sx, sy, key, below in sources:
            if key not in boxes:
                continue
            bx0, by0, bx1, by1 = boxes[key]
            c.create_oval(sx - dot_r, sy - dot_r, sx + dot_r, sy + dot_r,
                          fill=T["accent"], outline="")
            ty = by0 + row_h / 2
            if bx0 > sx + 2 * pad:
                bend = min(gap, (bx0 - sx) / 2)
                if below is not None:
                    points = (sx, sy, sx, below, bx0 - bend, below, bx0 - bend, ty, bx0, ty)
                else:
                    points = (sx, sy, sx + bend, sy, bx0 - bend, ty, bx0, ty)
            else:
                # Para trás (o próprio objeto, ou um que está à esquerda):
                # uma curva por fora, a entrar pelo lado direito da caixa.
                bend = gap * 0.8
                start = right = max(sx, bx1) + bend
                # Pela direita das caixas que estão entre as duas pontas
                # (se não obrigar a uma volta demasiado grande).
                low, high = min(sy, ty) - row_h, max(sy, ty) + row_h
                moved = True
                while moved:
                    moved = False
                    for rx0, ry0, rx1, ry1 in placed[1:]:
                        if ry0 < high and low < ry1 and rx0 - pad < right < rx1 + pad:
                            right = rx1 + bend
                            moved = True
                if right > start + 4 * gap:
                    right = start
                if abs(sy - ty) < row_h / 2:
                    # Na mesma linha (uma lista dentro de si própria): por cima.
                    above = by0 - label_h - pad
                    points = (sx, sy, sx, above, right, above, right, ty, bx1, ty)
                else:
                    points = (sx, sy, right, sy, right, ty, bx1, ty)
            c.create_line(*points, smooth=True, fill=T["accent"], width=width,
                          arrow="last", arrowshape=shape)
        self.object_boxes, self.arrows = boxes, sources
        self.set_region(pad)
        self._follow_call()

    def _follow_call(self, event=None):
        """Mostrar a função atual. Se não couber, dar prioridade às variáveis."""
        if not self.active_band:
            return
        c = self.canvas
        title, top, bottom = self.active_band
        height = c.winfo_height()
        if height <= 1:
            return
        start = title if bottom - title <= height else top
        if start < c.canvasy(0) or bottom > c.canvasy(height):
            total = float(str(c.cget("scrollregion")).split()[3])
            c.yview_moveto(max(0, min(start, bottom - height)) / total)
        c.xview_moveto(0)

    def _on_double_click(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for item in self.canvas.find_overlapping(x - 2, y - 2, x + 2, y + 2):
            if "name" in self.canvas.gettags(item):
                text = self.canvas.itemcget(item, "text")
                if text.endswith("…"):
                    return
                console = self.app.console
                console._move_to_input()
                console.text.insert("insert", text)
                console.text.focus_set()
                return

    def _on_title_click(self, event):
        item = self.canvas.find_withtag("current")
        for tag in self.canvas.gettags(item[0]) if item else ():
            if tag.startswith("frame") and tag[5:].isdigit():
                index = int(tag[5:])
                if index < len(self.frames):
                    self.app.show_call(self.frames[index])


class CallTreeView(ZoomCanvas):
    """Vista «Chamadas» do painel de variáveis: a árvore das chamadas das
    funções do estudante, de cima para baixo (quem chamou quem), com os
    argumentos e o que cada chamada devolveu. No passo a passo, mostra a
    árvore até ao passo à vista: as chamadas em curso a azul (a atual
    preenchida), as que acabaram com o valor devolvido."""

    def __init__(self, master, app):
        super().__init__(master, app, "calls_zoom")
        self.node_boxes = {}       # número -> (x0, y0, x1, y1)
        self.places = {}           # número -> (ficheiro, linha) da chamada
        c = self.canvas
        c.bind("<Configure>", self._fit_message)
        c.tag_bind("node", "<Button-1>", self._on_click)
        c.tag_bind("node", "<Enter>", lambda e: c.configure(cursor="hand2"))
        c.tag_bind("node", "<Leave>", lambda e: c.configure(cursor=""))

    def _fit_message(self, event=None):
        """A primeira chamada a draw pode preceder a abertura do painel."""
        c = self.canvas
        if not c.find_withtag("message"):
            return
        margin = int(12 * self.app.ui_scale)
        width = max(100, c.winfo_width() - 2 * margin)
        c.coords("message", margin, margin)
        c.itemconfigure("message", width=width)
        c.configure(scrollregion=(0, 0, width + 2 * margin, c.bbox("message")[3] + margin))

    def draw(self, tree, upto=None, active=()):
        """``upto``: o passo à vista (None: tudo); ``active``: as chamadas em
        curso nesse passo, da mais antiga à atual."""
        c = self.canvas
        c.delete("all")
        self.node_boxes, self.places = {}, {}
        self.last_draw = ((tree, upto, tuple(active)), {})
        T = THEME
        s = self.app.ui_scale * self.zoom
        f, small = self.font, self.small
        pad = int(6 * s)
        nodes = [node for number, node in sorted(tree["nodes"].items())
                 if upto is None or node["s"] <= upto]
        if not nodes:
            self.show_zoom_bar(False)
            c.create_text(0, 0, anchor="nw", fill=T["muted"], tags="message",
                          font=tkfont.nametofont("TkDefaultFont"),
                          text=_("The tree of the function calls appears here: run a program "
                                 "(or Step by step) with this view open, or call a function "
                                 "in the console."))
            self._fit_message()
            return
        hgap, vgap = int(10 * s), int(26 * s)
        line_h = f.metrics("linespace")
        node_h = line_h + small.metrics("linespace") + pad
        arrow_w = int(12 * s)      # a seta antes do valor devolvido (desenhada)
        current = active[-1] if active else None
        active = set(active)

        def finished(node):
            return "ret" in node and (upto is None or node["e"] <= upto)

        def label(node):
            return self._clip(f"{node['name']}({node['args']})", 2 * self.MAX_TEXT)

        def result(node):
            if not finished(node):
                return ""
            return _("error") if node["ret"] is None else node["ret"]

        # -- disposição: cada subárvore ocupa a largura dos filhos (ou a sua) --
        children = {None: []}
        for node in nodes:
            children.setdefault(node["id"], [])
            children.setdefault(node["parent"], []).append(node["id"])
        root_text = ">>>" if tree.get("console") else _("main program")
        width = {None: f.measure(root_text) + 2 * pad}
        for node in nodes:
            width[node["id"]] = max(f.measure(label(node)),
                                    small.measure(result(node)) + arrow_w + pad) + 2 * pad
        span = {}
        for number in sorted(children, key=lambda n: -1 if n is None else n, reverse=True):
            kids = children[number]
            inner = sum(span[k] for k in kids) + hgap * max(0, len(kids) - 1)
            span[number] = max(width[number], inner)
        place = {}                 # número -> (centro x, profundidade)
        pending = [(None, 2 * pad, 0)]
        while pending:
            number, left, depth = pending.pop()
            place[number] = (left + span[number] / 2, depth)
            kids = children[number]
            inner = sum(span[k] for k in kids) + hgap * max(0, len(kids) - 1)
            x = left + (span[number] - inner) / 2
            for kid in kids:
                pending.append((kid, x, depth + 1))
                x += span[kid] + hgap

        def box(number):
            cx, depth = place[number]
            y0 = 2 * pad + depth * (node_h + vgap)
            return cx - width[number] / 2, y0, cx + width[number] / 2, y0 + node_h

        # -- ligações, depois as caixas por cima ---------------------------------
        for node in nodes:
            px0, py0, px1, py1 = box(node["parent"])
            x0, y0, x1, y1 = box(node["id"])
            on_path = node["id"] in active
            c.create_line((px0 + px1) / 2, py1, (x0 + x1) / 2, y0,
                          fill=T["accent"] if on_path else T["border"],
                          width=max(1.0, (2 if on_path else 1) * s))
        x0, y0, x1, y1 = box(None)
        c.create_rectangle(x0, y0, x1, y1, fill=T["panel_alt"], outline=T["border"])
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, font=f, fill=T["muted"], text=root_text)
        for node in nodes:
            number = node["id"]
            x0, y0, x1, y1 = box(number)
            self.node_boxes[number] = (x0, y0, x1, y1)
            self.places[number] = (node["file"], node["line"])
            if number == current:
                fill, outline, thick = T["accent_soft"], T["accent"], 2
            elif number in active:
                fill, outline, thick = COLORS["bg"], T["accent"], 2
            else:
                fill, outline, thick = T["panel_alt"], T["border"], 1
            tags = ("node", f"n{number}")
            c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline,
                               width=max(1, int(thick * s)), tags=tags)
            c.create_text((x0 + x1) / 2, y0 + pad / 2, anchor="n", font=f, fill=T["text"],
                          text=label(node), tags=tags)
            text = result(node)
            if text:
                error = node["ret"] is None
                color = COLORS["syntax_error"] if error else T["accent"]
                tx = (x0 + x1) / 2 - small.measure(text) / 2
                ty = y0 + pad / 2 + line_h
                if not error:
                    tx += (arrow_w + pad / 2) / 2
                    middle = ty + small.metrics("linespace") / 2
                    c.create_line(tx - pad / 2 - arrow_w, middle, tx - pad / 2, middle,
                                  fill=color, width=max(1.0, s), arrow="last",
                                  arrowshape=(4 * s, 5 * s, 2.5 * s), tags=tags)
                item = c.create_text(tx, ty, anchor="nw", font=small, text=text,
                                     tags=tags + ("result",), fill=color)
                if upto is not None and node["e"] == upto:
                    # Acabou de devolver: realçado.
                    rx0, ry0, rx1, ry1 = c.bbox(item)
                    c.tag_lower(c.create_rectangle(rx0 - 2, ry0, rx1 + 2, ry1,
                                                   fill=T["accent_soft"], outline="",
                                                   tags=tags), item)
        bottom = max(y1 for x0, y0, x1, y1 in self.node_boxes.values())
        if tree.get("more"):
            c.create_text(2 * pad, bottom + 2 * pad, anchor="nw", font=small, fill=T["muted"],
                          text="\u22ef  " + _n("{n} more call", "{n} more calls",
                                               tree["more"]))
        self.set_region(pad)
        # A chamada atual (passo a passo) ou, senão, o programa principal.
        self.see(self.node_boxes[current] if current in self.node_boxes else box(None))

    def see(self, rect):
        """Desloca o desenho para mostrar ``rect`` (a chamada atual)."""
        c = self.canvas
        region = [float(n) for n in str(c.cget("scrollregion")).split()] or [0, 0, 0, 0]
        total_w, total_h = region[2] - region[0], region[3] - region[1]
        view_w, view_h = c.winfo_width(), c.winfo_height()
        x0, y0, x1, y1 = rect
        left, top = c.canvasx(0), c.canvasy(0)
        if total_w > view_w and not (left <= x0 and x1 <= left + view_w):
            c.xview_moveto(max(0.0, ((x0 + x1) / 2 - view_w / 2) / total_w))
        if total_h > view_h and not (top <= y0 and y1 <= top + view_h):
            c.yview_moveto(max(0.0, ((y0 + y1) / 2 - view_h / 2) / total_h))

    def _on_click(self, event):
        item = self.canvas.find_withtag("current")
        for tag in self.canvas.gettags(item[0]) if item else ():
            if tag.startswith("n") and tag[1:].isdigit():
                filename, line = self.places.get(int(tag[1:]), ("<", 0))
                if not filename.startswith("<"):
                    self.app.show_call({"file": filename, "line": line})


class VariablesPanel(ttk.Frame):
    """Variáveis do interpretador (nome, tipo, valor), depois de cada execução.

    Os valores que mudaram desde a atualização anterior ficam realçados.
    """

    def __init__(self, master, app):
        super().__init__(master, style="Panel.TFrame")
        self.app = app
        self.previous = {}
        T = THEME
        # Passo a passo: as funções em curso (só aparece dentro de uma função).
        self.frames = []
        self.previous_frames = []
        self.shown_frame = None
        self.calls_box = ttk.Frame(self, style="Panel.TFrame")
        ttk.Label(self.calls_box, text=_("CALLS"), style="Pane.TLabel",
                  anchor="w").pack(fill="x")
        self.calls = ttk.Treeview(self.calls_box, show="tree", style="Vars.Treeview",
                                  selectmode="browse", height=2)
        self.calls.column("#0", width=int(160 * app.ui_scale), stretch=True)
        self.calls.pack(fill="x")
        self.calls.bind("<<TreeviewSelect>>", self._on_call_selected)
        self.header = ttk.Frame(self, style="Panel.TFrame")
        self.header.pack(fill="x")
        view = app.config.get("variables_view")
        self.view = view if view in ("boxes", "calls") else "table"
        self.view_buttons = {}
        for view, text, tip in (
                ("calls", _("Calls"), _("Show the tree of the function calls: who called "
                                        "whom, and what each call returned")),
                ("boxes", _("Boxes"), _("Show the variables as boxes and arrows: names "
                                        "with arrows to the same box share the same list")
                 + "\n" + with_keys(_("Show code and boxes"), "classroom")),
                ("table", _("Table"), _("Show the variables as a table"))):
            button = ttk.Button(self.header, text=text, style="Small.TButton",
                                command=lambda v=view: self.set_view(v))
            button.pack(side="right", padx=(0, 4 if view == "calls" else 0), pady=2)
            Tooltip(button, tip)
            self.view_buttons[view] = button
        # Se não couber o título, reservar a linha para os botões.
        heading = ttk.Label(self.header, text=_("VARIABLES"), style="Pane.TLabel", anchor="w")

        labels = {key: button.cget("text") for key, button in self.view_buttons.items()}
        normal_width = sum(b.winfo_reqwidth() for b in self.view_buttons.values()) + 6

        def fit_header(event):
            if event.width >= normal_width + heading.winfo_reqwidth():
                heading.pack(side="left")
            else:
                heading.pack_forget()
            compact = event.width < normal_width
            for key, button in self.view_buttons.items():
                label = labels[key]
                if event.width < normal_width - 36:
                    label = label[:2] + "…"
                button.configure(text=label, padding=(2 if compact else 8, 3))

        self.header.bind("<Configure>", fit_header)
        self.call_tree = new_call_tree()
        self.tree_step = (None, ())    # (passo à vista, chamadas em curso)
        self.has_rows = False
        self.memory = None            # o último desenho recebido (modo Caixas)
        self.previous_memory = None
        self.hidden = 0
        body = ttk.Frame(self, style="Panel.TFrame")
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, columns=("name", "type", "value"), show="headings",
                                 style="Vars.Treeview", selectmode="browse")
        # O Tk expande as colunas mas pode manter a largura inicial quando
        # falta espaço. Partir da largura de um painel estreito.
        for column, title, width in (("name", _("Name"), 50), ("type", _("Type"), 45),
                                     ("value", _("Value"), 65)):
            self.tree.heading(column, text=title, anchor="w")
            self.tree.column(column, width=int(width * app.ui_scale), anchor="w",
                             minwidth=int(36 * app.ui_scale), stretch=True)
        self.tree.tag_configure("changed", background=T["accent_soft"])
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=autohide(scroll))
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        self.boxes = MemoryView(body, app)
        self.boxes.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.calls_view = CallTreeView(body, app)
        self.calls_view.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.empty = ttk.Label(body, style="Hint.TLabel", justify="center", wraplength=220,
                               text=_("Variables appear here after running a program or "
                                      "typing in the console."))
        self.empty.place(relx=0.5, rely=0.45, anchor="center")
        self.tree.bind("<Double-Button-1>", self._insert_name)
        self._show_view()

    def zoom_drawing(self, step):
        """O zoom do desenho à vista; ``step`` 0 repõe-no. Na tabela não há desenho."""
        drawing = {"boxes": self.boxes, "calls": self.calls_view}.get(self.view)
        if drawing is None:
            return
        if step:
            drawing.zoom_by(step)
        else:
            drawing.set_zoom(1.0)

    def set_view(self, view):
        """Tabela, Caixas ou Chamadas (fica guardado)."""
        if view == self.view:
            return
        self.view = view
        self.app.config["variables_view"] = view
        self._show_view()
        if self.frames:
            self._show_calls()
            # As Caixas mostram todas as chamadas; a tabela volta à atual.
            self._show_frame(len(self.frames) - 1)
        else:
            self._draw_boxes()
        self._draw_tree()

    def _show_view(self):
        for name, view in (("boxes", self.boxes), ("calls", self.calls_view)):
            if self.view == name:
                view.grid()
            else:
                view.grid_remove()
        self._show_empty()
        for view, button in self.view_buttons.items():
            button.configure(style="SmallOn.TButton" if view == self.view
                             else "Small.TButton")

    def _show_empty(self):
        """«As variáveis aparecem aqui…», sem variáveis (a árvore tem o seu)."""
        if self.has_rows or self.view == "calls":
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.45, anchor="center")
            self.empty.lift()

    def show_call_tree(self, tree, upto=None, active=()):
        """A árvore das chamadas: toda, ou até ao passo ``upto`` (passo a passo)."""
        self.call_tree = tree
        self.tree_step = (upto, tuple(active))
        self._draw_tree()

    def _draw_tree(self):
        if self.view == "calls":
            self.calls_view.draw(self.call_tree, *self.tree_step)

    def _draw_boxes(self):
        if self.view != "boxes":
            return
        if self.frames:
            self.boxes.draw(self.memory, self.previous_memory,
                            titles=[self.app.frame_label(f) for f in self.frames],
                            hidden=self.hidden, frames=self.frames,
                            previous_frames=self.previous_frames)
        else:
            self.boxes.draw(self.memory, self.previous_memory)

    def show_memory(self, rows, memory):
        """Depois de uma execução ou de uma instrução na consola: a tabela e o
        desenho (realçando o que mudou desde o anterior)."""
        self.previous_memory = self.memory
        self.memory = memory
        self.update_rows(rows)
        self._draw_boxes()

    def reset(self):
        """Programa novo: nada a comparar com o anterior."""
        self.previous = {}
        self.memory = None

    def update_rows(self, rows, previous=None):
        """Mostra as variáveis; realça as que mudaram desde ``previous`` (por
        omissão, desde a atualização anterior)."""
        previous = self.previous if previous is None else previous
        self.tree.delete(*self.tree.get_children())
        current = {}
        for name, kind, value in sorted(rows, key=lambda r: r[0].lower()):
            changed = name in previous and previous[name] != (kind, value)
            new = previous and name not in previous
            self.tree.insert("", "end", values=(name, kind, value),
                             tags=("changed",) if changed or new else ())
            current[name] = (kind, value)
        self.previous = current
        self.has_rows = bool(rows)
        self._show_empty()

    def show_step(self, frames, previous_frames, hidden=0, memory=None, previous_memory=None):
        """Passo a passo: as variáveis da função atual e, se houver mais do que
        uma, a lista das chamadas em curso (a mais antiga primeiro). ``hidden``:
        as chamadas que o processo auxiliar não enviou (recursão funda).
        No modo Caixas, as chamadas ficam todas desenhadas, umas por baixo das
        outras, e a lista não é precisa."""
        self.frames = frames
        self.previous_frames = previous_frames or []
        self.hidden = hidden
        self.memory = memory
        self.previous_memory = previous_memory
        self.calls.delete(*self.calls.get_children())
        for n, frame in enumerate(frames):
            self.calls.insert("", "end", iid=str(n), text=self.app.frame_label(frame))
            if n == 0 and hidden:
                self.calls.insert("", "end", iid="hidden", text="\u22ef  " + _n(
                    "{n} more call", "{n} more calls", hidden))
        self.calls.configure(height=min(len(frames), 4))
        self._show_calls()
        self._show_frame(len(frames) - 1)

    def _show_calls(self):
        if len(self.frames) > 1 and self.view == "table":
            if not self.calls_box.winfo_manager():
                self.calls_box.pack(fill="x", before=self.header)
        else:
            self.calls_box.pack_forget()

    def _show_frame(self, index):
        self.shown_frame = index
        frame = self.frames[index]
        previous = {}
        if index < len(self.previous_frames):
            before = self.previous_frames[index]
            if before["name"] == frame["name"] and before["file"] == frame["file"]:
                previous = {name: (kind, value) for name, kind, value in before["rows"]}
        self.update_rows(frame["rows"], previous)
        self._draw_boxes()
        if len(self.frames) > 1 and self.calls.selection() != (str(index),):
            self.calls.selection_set(str(index))
            self.calls.see(str(index))

    def _on_call_selected(self, event=None):
        selection = self.calls.selection()
        if not selection or not self.frames:
            return
        if selection[0] == "hidden":
            self.calls.selection_set(str(self.shown_frame))
            return
        index = int(selection[0])
        if index != self.shown_frame:
            self._show_frame(index)
            self.app.show_call(self.frames[index])

    def end_step(self):
        self.frames = []
        self.previous_frames = []
        self.shown_frame = None
        self.hidden = 0
        self.calls.delete(*self.calls.get_children())
        self.calls_box.pack_forget()

    def _insert_name(self, event):
        item = self.tree.identify_row(event.y)
        if item:
            console = self.app.console
            console._move_to_input()
            console.text.insert("insert", self.tree.item(item, "values")[0])
            console.text.focus_set()


# --- src/console.py ---
import os



class Console(ttk.Frame):
    """Saída dos programas, input() e interpretador ``>>>``.

    Tudo o que está antes da marca ``iomark`` é só de leitura; depois dela
    está o que o utilizador está a escrever.
    """

    def __init__(self, master, app):
        super().__init__(master)
        self.app = app
        header = ttk.Frame(self, style="Panel.TFrame")
        header.pack(fill="x")
        self.title = ttk.Label(header, text=_("CONSOLE"), style="Pane.TLabel", anchor="w")
        self.title.pack(side="left")
        self.variables_button = ttk.Button(header, text=" " + _("Variables"),
                                           style="Small.TButton", command=self.toggle_variables)
        self.variables_button.pack(side="right", padx=(0, 8), pady=2)
        Tooltip(self.variables_button, _("Show or hide the variables panel"))
        self.clear_button = ttk.Button(header, text=_("Clear"), style="Small.TButton",
                                       command=self.clear)
        self.clear_button.pack(side="right", padx=(0, 4), pady=2)
        Tooltip(self.clear_button, with_keys(_("Clear the console"), "clear"))
        self.restart_button = ttk.Button(header, text=" " + _("Restart"), style="Small.TButton",
                                         image=app.icons["restart"], compound="left",
                                         command=app.restart_shell)
        self.restart_button.pack(side="right", padx=(0, 4), pady=2)
        Tooltip(self.restart_button, _("Restart the interpreter: clears all variables"))
        hint = ttk.Label(header, text=_("Type Python after >>> and press Enter"),
                         style="Hint.TLabel")

        def fit_hint(event):
            needed = (self.title.winfo_reqwidth() + self.variables_button.winfo_reqwidth()
                      + self.clear_button.winfo_reqwidth() + self.restart_button.winfo_reqwidth()
                      + hint.winfo_reqwidth() + 40 * app.ui_scale)
            if event.width >= needed:
                hint.pack(side="left", padx=(4, 8), pady=(8, 4))
            else:
                hint.pack_forget()

        header.bind("<Configure>", fit_hint)
        self.split = ttk.Panedwindow(self, orient="horizontal")
        self.split.pack(fill="both", expand=True)
        body = ttk.Frame(self.split, style="Panel.TFrame")
        self.split.add(body, weight=3)
        # Filho de work_pane (e não da consola): assim pode passar para a
        # direita da janela (disposição lateral) sem perder o conteúdo.
        self.variables = VariablesPanel(app.work_pane, app)
        if app.config.get("variables_panel", True) and not app.variables_side:
            self.split.add(self.variables, weight=1)
        self._split_done = False
        self.split.bind("<Configure>", self._initial_split, add=True)
        self.text = GuardedText(
            body, self._allow_edit, wrap="char", undo=False, font=app.console_font,
            bg=COLORS["console_bg"], fg=COLORS["out"], insertbackground=COLORS["fg"],
            insertwidth=2, selectbackground=COLORS["select"],
            selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"], relief="flat",
            borderwidth=0, padx=10, pady=6, highlightthickness=0)
        scroll = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        # O botão «Variáveis» acaba antes da coluna das barras de deslocamento
        # (a da consola, ou a das variáveis), sem entrar por elas.
        self.variables_button.pack_configure(
            padx=(0, scroll.winfo_reqwidth() + int(4 * app.ui_scale)))

        self.text.tag_configure("prompt", font=app.console_bold)
        for kind in BANNER_KINDS:
            self.text.tag_configure(f"banner_{kind}", font=app.console_banner,
                                    spacing1=4, spacing3=4, lmargin1=8)
        self.apply_colors()
        self.text.tag_configure("link", underline=True)
        self.text.tag_bind("link", "<Enter>",
                           lambda e: self.text.configure(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>",
                           lambda e: self.text.configure(cursor="xterm"))
        self.text.tag_bind("link", "<Button-1>", self._on_link)
        self.text.tag_raise("sel")
        self.text.mark_set("iomark", "end-1c")
        self.text.mark_gravity("iomark", "left")

        self.history = []
        self.history_pos = None
        self.buffer = []
        self._links = {}
        self._link_count = 0

        t = self.text
        t.bind("<Key>", self._on_key)
        t.bind("<Return>", self._on_return)
        t.bind("<KP_Enter>", self._on_return)
        t.bind("<BackSpace>", self._on_backspace)
        t.bind("<Up>", lambda e: self._history_move(-1))
        t.bind("<Down>", lambda e: self._history_move(+1))
        t.bind("<Home>", self._on_home)
        t.bind("<Tab>", self._on_tab)
        bind_shortcut(t, "interrupt", self._on_ctrl_c)
        bind_shortcut(t, "eof", self._on_ctrl_d)
        t.bind("<<Paste>>", self._before_paste)
        bind_caps_lock(t)
        if app.autocomplete:
            self.completer = Completer(app, t, app.console_completions,
                                       enabled=lambda: not t.compare("insert", "<", "iomark"))
        t.bind("<Button-3>", self._on_menu)
        t.bind("<Button-2>", self._on_menu)
        self.menu = themed_menu(self)
        self.menu.add_command(label=menu_label(_("Copy")), accelerator=main_key("interrupt"),
                              command=lambda: t.event_generate("<<Copy>>"))
        self.menu.add_command(label=menu_label(_("Paste")), accelerator=shortcut("Ctrl+V"),
                              command=lambda: t.event_generate("<<Paste>>"))
        self.menu.add_separator()
        self.menu.add_command(label=menu_label(_("Clear console")), accelerator=main_key("clear"),
                              command=self.clear, image=app.icons["clear"], compound="left")

    def _initial_split(self, event=None):
        """A consola fica com 60 % da largura e o painel das variáveis com o resto."""
        width = self.split.winfo_width()
        if self._split_done or width < 300 or len(self.split.panes()) < 2:
            return
        self._split_done = True
        try:
            self.split.sashpos(0, int(width * 0.6))
        except tk.TclError:
            pass

    def variables_holder(self):
        """Onde fica o painel das variáveis: ao lado da consola ou à direita
        da janela (disposição lateral)."""
        return self.app.work_pane if self.app.variables_side else self.split

    def variables_shown(self):
        return str(self.variables) in self.variables_holder().panes()

    def show_variables(self, show=True):
        holder = self.variables_holder()
        if show == self.variables_shown():
            return
        if not show:
            holder.forget(self.variables)
            self.app.worksheet_pane.arrange()
            return
        # Peso 0 ao lado: mantém a largura quando a janela muda de tamanho.
        holder.add(self.variables, weight=0 if self.app.variables_side else 1)
        # A divisória só se pode pôr depois de o Tk arrumar o painel.
        holder.update_idletasks()
        if self.app.variables_side:
            self.app.worksheet_pane.arrange()
            self.app.apply_side_width()
        else:
            self._split_done = False
            self._initial_split()

    def toggle_variables(self):
        show = not self.variables_shown()
        self.show_variables(show)
        self.app.config["variables_panel"] = show

    def apply_colors(self):
        self.text.configure(
            bg=COLORS["console_bg"], fg=COLORS["out"], insertbackground=COLORS["fg"],
            selectbackground=COLORS["select"], selectforeground=COLORS["fg"],
            inactiveselectbackground=COLORS["select"])
        for tag in ("out", "err", "stdin", "prompt", "info", "test_pass", "test_fail"):
            self.text.tag_configure(tag, foreground=COLORS[tag])
        self.text.tag_configure("hint", background=COLORS["hint_bg"],
                                foreground=COLORS["hint_fg"], lmargin1=8, lmargin2=8,
                                spacing1=2, spacing3=4)
        for kind in BANNER_KINDS:
            self.text.tag_configure(f"banner_{kind}",
                                    background=COLORS[f"banner_{kind}_bg"],
                                    foreground=COLORS[f"banner_{kind}_fg"])

    # -- edição protegida -------------------------------------------------

    def _allow_edit(self, op, args):
        try:
            return not self.text.compare(args[0], "<", "iomark")
        except (tk.TclError, IndexError):
            return True

    def _input_text(self):
        return self.text.get("iomark", "end-1c")

    def _set_input(self, value):
        self.text.delete("iomark", "end-1c")
        self.text.insert("end-1c", value)
        self.text.mark_set("insert", "end-1c")
        self.text.see("end")

    def _at_bottom(self):
        return self.text.yview()[1] >= 0.999

    def write(self, s, tag="out", link_base=None, link=None):
        """Escreve saída antes da linha que o utilizador está a escrever.

        ``link`` = (caminho, linha): o texto escrito abre esse ficheiro."""
        if not s:
            return
        s = s.replace("\r\n", "\n")
        t = self.text
        s = self._cut_long_lines(s, int(t.index("iomark").split(".")[1]))
        if not s:
            return
        follow = self._at_bottom()
        t.mark_set("outmark", "iomark")
        t.mark_gravity("outmark", "right")
        start = t.index("iomark")
        t.raw("insert", "outmark", s, (tag,))
        t.mark_set("iomark", "outmark")
        if tag == "err" or link_base:
            self._mark_links(start, t.index("iomark"), link_base)
        if link:
            self._add_link(start, t.index("iomark"), *link)
        self._trim()
        if follow:
            t.see("end")

    @staticmethod
    def _cut_long_lines(s, column):
        """Corta as linhas com mais de MAX_CONSOLE_LINE caracteres; ``column``
        é onde a linha atual da consola já vai (a saída chega aos bocados)."""
        if column + len(s) <= MAX_CONSOLE_LINE:
            return s
        parts = s.split("\n")
        for i, part in enumerate(parts):
            room = MAX_CONSOLE_LINE - column
            if len(part) > room:
                # Uma linha já cortada passa do limite com o aviso: o resto sai.
                parts[i] = part[:room] + " " + _("… (line too long: the rest is not shown)") \
                    if room > 0 else ""
            column = 0
        return "\n".join(parts)

    def _mark_links(self, start, end, base=None):
        """Ligações para ficheiro e linha: tracebacks do Python e, com ``base``
        (pasta onde o pytest correu), as linhas "ficheiro.py:23:" do pytest."""
        first = int(start.split(".")[0])
        last = int(end.split(".")[0])
        for line in range(first, last + 1):
            content = self.text.get(f"{line}.0", f"{line}.end")
            found = [(m.group(1), int(m.group(2)), m.start(), m.end())
                     for m in TRACEBACK_RE.finditer(content)]
            if base:
                m = PYTEST_LINK_RE.match(content)
                if m:
                    found.append((os.path.join(base, m.group(1)), int(m.group(2)),
                                  0, m.end() - 1))
            for path, number, a, b in found:
                if "link" not in self.text.tag_names(f"{line}.{a}"):
                    self._add_link(f"{line}.{a}", f"{line}.{b}", path, number)

    def _add_link(self, start, end, path, number):
        if not os.path.isfile(path):
            return
        self._link_count += 1
        tag = f"link{self._link_count}"
        self._links[tag] = (os.path.abspath(path), number)
        self.text.tag_add("link", start, end)
        self.text.tag_add(tag, start, end)

    def _on_link(self, event):
        index = self.text.index(f"@{event.x},{event.y}")
        for tag in self.text.tag_names(index):
            if tag in self._links:
                path, number = self._links[tag]
                self.app.open_file(path, line=number, mark_error=True)
                return "break"

    def _trim(self):
        lines = int(self.text.index("end-1c").split(".")[0])
        excess = lines - MAX_CONSOLE_LINES
        if excess > 200:
            self.text.raw("delete", "1.0", f"{excess + 1}.0")
            self._drop_dead_links()

    def _drop_dead_links(self):
        """Apaga as marcas das ligações cujo texto já saiu da consola (um
        programa que escreve muitos erros criava milhares de marcas no Text)."""
        for tag in list(self._links):
            if not self.text.tag_ranges(tag):
                self.text.tag_delete(tag)
                del self._links[tag]

    def clear(self):
        pending = self._input_text()
        self.text.raw("delete", "1.0", "iomark")
        self._drop_dead_links()
        if self.app.state == "idle":
            self.text.raw("delete", "1.0", "end")
            self.text.mark_set("iomark", "1.0")
            self.prompt(continuation=bool(self.buffer))
            self._set_input(pending)

    def _ensure_newline(self):
        if self.text.compare("iomark", ">", "1.0"):
            if self.text.get("iomark-1c", "iomark") != "\n":
                self.write("\n")

    def _drop_empty_prompt(self):
        """Retira um ``>>> `` que ficou por usar (antes de Executar)."""
        if self._input_text():
            return
        line_start = self.text.index("iomark linestart")
        if self.text.get(line_start, "iomark") in (">>> ", "... "):
            self.text.raw("delete", line_start, "iomark")

    def separator(self, label, kind="info"):
        """Faixa a toda a largura: início de uma execução ou reinício."""
        self._drop_empty_prompt()
        self._ensure_newline()
        self.write(f"{label}\n", f"banner_{kind}")

    def prompt(self, continuation=False):
        # Um interpretador novo (por exemplo, noutra pasta) não repete um >>> vazio.
        if not continuation and self.text.get("end-1c linestart", "end-1c") == ">>> " \
                and not self._input_text():
            return
        self._ensure_newline()
        self.write("... " if continuation else ">>> ", "prompt")

    # -- teclas ----------------------------------------------------------

    def _move_to_input(self):
        if self.text.compare("insert", "<", "iomark"):
            self.text.mark_set("insert", "end-1c")
        self.text.see("insert")

    def _on_key(self, event):
        if event.char and event.char.isprintable():
            try:
                if self.text.compare("sel.first", "<", "iomark"):
                    self.text.tag_remove("sel", "1.0", "end")
            except tk.TclError:
                pass
            self._move_to_input()

    def _before_paste(self, event):
        try:
            if self.text.compare("sel.first", "<", "iomark"):
                self.text.tag_remove("sel", "1.0", "end")
        except tk.TclError:
            pass
        self._move_to_input()

    def _on_backspace(self, event):
        if self.text.tag_ranges("sel"):
            if self.text.compare("sel.first", "<", "iomark"):
                return "break"
            return None
        if self.text.compare("insert", "<=", "iomark"):
            return "break"
        return None

    def _on_home(self, event):
        if self.text.compare("insert", ">=", "iomark"):
            self.text.mark_set("insert", "iomark")
            return "break"
        return None

    def _on_tab(self, event):
        self._move_to_input()
        self.text.insert("insert", " " * INDENT_WIDTH)
        return "break"

    def _on_menu(self, event):
        self.menu.tk_popup(event.x_root, event.y_root)
        return "break"

    def _on_ctrl_c(self, event):
        if self.text.tag_ranges("sel"):
            self.text.event_generate("<<Copy>>")
            return "break"
        self.app.interrupt()
        return "break"

    def _on_ctrl_d(self, event):
        if self.app.state == "busy" and self.app.waiting_input and not self._input_text():
            self.app.backend.send(cmd="eof")
            self.app.waiting_input = False
        return "break"

    def cancel_input(self):
        """Ctrl+C sem programa a correr: descartar o que estava escrito."""
        self.text.mark_set("iomark", "end-1c")
        self.buffer = []
        self.write("\nKeyboardInterrupt\n", "err")
        self.prompt()

    def _on_return(self, event):
        t = self.text
        if t.compare("insert", "<", "iomark"):
            t.mark_set("insert", "end-1c")
            return "break"
        line = self._input_text()
        start = t.index("iomark")
        t.raw("insert", "end-1c", "\n")
        t.tag_add("stdin", start, "end-1c")
        t.mark_set("iomark", "end-1c")
        t.see("end")
        self.history_pos = None
        self.app.console_line(line)
        return "break"

    def _history_move(self, step):
        if self.app.state != "idle" or not self.history:
            return None
        if self.text.compare("insert", "<", "iomark"):
            return None
        if self.history_pos is None:
            if step > 0:
                return "break"
            self.history_pos = len(self.history)
        self.history_pos = max(0, min(len(self.history), self.history_pos + step))
        value = self.history[self.history_pos] if self.history_pos < len(self.history) else ""
        self._set_input(value)
        return "break"


# --- src/help_text.py ---
# -- ajuda -------------------------------------------------------------------

# Ajuda: uma lista por língua. Tipos de entrada: h1, h2, p, li, code, try
# (código que se experimenta na consola com um clique), keys (atalhos) e
# about (informação para pedir ajuda).
HELP = {
    'en': [
        ('h1', 'Help'),
        ('p', 'tpy has three parts: the file explorer (left), the editor (top) and the console (bottom).'),
        ('h2', '1. Getting started'),
        ('li', 'Click "Open folder" and choose your course folder, for example Documents\\Python. The explorer shows the files in that folder.'),
        ('li', 'Later, "Open folder" also lists the folders you used recently.'),
        ('li', 'Each folder you open is added to the explorer, so the course folder and another project can stay side by side. To close one, right-click its name and choose "Close folder".'),
        ('li', 'Create a program with "New file" or open one with a double-click.'),
        ('li', 'Write the program and click "Run" (Ctrl+R). Files are saved automatically before running.'),
        ('li', 'At the end of each run, a banner shows whether the program finished normally (green) or with an error (red), and how long it took.'),
        ('li', 'The theme button next to "Help" shows the current theme (Light or Dark) and switches to the other one. The window reloads and your choice is remembered.'),
        ('li', 'The globe button (EN, PT, ...) changes the language of the interface.'),
        ('li', '"Clear", above the console (Ctrl+L), clears the console. Variables are kept; to clear them, use "Restart".'),
        ('li', 'Ctrl + mouse wheel changes the text size of the panel under the mouse. Ctrl+= and Ctrl+- change every panel, and Ctrl+0 goes back to normal.'),
        ('h2', '2. Worksheets'),
        ('p', 'The “Worksheets” button shows the course that comes with tpy. Click one to read it: it opens in a tab, like this help.'),
        ('li', 'The worksheet opens to the right of the code. Drag the divider to adjust the width. Press F4 to see it in a tab, and F4 again to go back. A narrow window temporarily uses a tab.'),
        ('li', 'Choose a folder for your work. Start copies missing files, closes files from other folders and opens the program of the first exercise.'),
        ('li', 'Edited tests are kept. Look for an updated copy ending in .novo beside your file. Use Ctrl+T to run the selected tests.'),
        ('li', 'The name of a file, such as hello.py, is highlighted. Click it to open the file. If you have not started the worksheet, tpy starts it first.'),
        ('li', 'In the code examples, click a line that starts with >>> to copy it to the console.'),
        ('li', 'Code blocks have a "Copy" button: paste the code in the editor with Ctrl+V.'),
        ('li', 'Some worksheets have boxes to tick (☐), fields and tables to fill in, and answer boxes. Your answers are saved automatically in the worksheet folder.'),
        ('li', 'The worksheets are kept on your computer, so you can read them without internet.'),
        ('h2', '3. The console and the interpreter'),
        ('p', 'After >>> you can type Python and see the result immediately. It is the quickest way to try out an idea. Click an example to try it:'),
        ('try', '2 ** 10'),
        ('try', 'len("Moon")'),
        ('try', 'round(384400 / 299792.458, 2)'),
        ('p', 'When a line ends with ":", the console shows "..." and indents the next line. Type the block and press Enter on an empty line to run it:'),
        ('code', 'for i in range(3):\n  print(i, i ** 2)'),
        ('p', 'After "Run", the program\'s variables and functions are available in the console. So you can test a function with other values, for example average_speed(100, 20), without changing the file.'),
        ('li', 'The Variables panel, to the right of the console, lists the variables (name, type, value) after each run; values that changed are highlighted. The "Variables" button shows or hides it. The "Layout" button at the top moves it to the right of the window, at full height, beside the code and the console.'),
        ('li', 'Boxes, in the header of the Variables panel, draws the variables as boxes with arrows to the lists, dictionaries and objects. Two names with arrows to the same box share the same list: after b = a, changing b also changes a (b = a[:] makes a copy, with its own box). Numbers and text are written inside the box. Table goes back to the table. To zoom the drawing, use Ctrl + mouse wheel over it, or the − and + buttons in its corner (the percentage goes back to 100%). Names used as list positions, such as i in v[i] or lo, mid and hi in a binary search, appear under the cell they point to.'),
        ('li', 'Calls, next to Boxes, draws the tree of the calls to your functions: who called whom, with which arguments, and what each call returned (an arrow and the value, or error). In a recursive function such as fib, you can see the same call being made several times. During Step by step, the tree grows step by step: the calls in progress are blue (the current one is filled), and Back shows the tree as it was. When running normally, or in the console, the tree is recorded only while this view is open. Click a call to see the line that made it. Only the first 500 calls are drawn.'),
        ('li', 'Each "Run" starts from scratch, with no variables from earlier runs.'),
        ('li', '"Restart" clears all the variables in the console.'),
        ('li', 'The up and down arrows bring back what you typed before.'),
        ('h2', '4. Completing names'),
        ('p', 'To complete a name, type its beginning and press Ctrl+Space (or Ctrl+J, if your system uses Ctrl+Space for something else). A list of suggestions appears; choose with the arrow keys and press Enter or Tab. Escape closes the list. If there is only one suggestion, the name is completed straight away.'),
        ('li', 'In the editor: the names in the file (variables, functions), Python keywords and built-in functions, and the contents of standard-library modules imported in the file (for example, type math. and press Ctrl+Space).'),
        ('li', 'In the console: also the attributes of objects that already exist, for example text.up followed by Ctrl+Space suggests upper.'),
        ('p', 'The list only appears when you ask for it: tpy never suggests code on its own.'),
        ('h2', '5. Programs that ask for input'),
        ('p', 'When the program calls input(), the dot in the status bar turns blue. Type the answer in the console and press Enter.'),
        ('h2', '6. Stopping a program'),
        ('p', 'If the program does not finish, for example a while loop whose condition never becomes False, click "Stop" or press Ctrl+C in the console. If the program does not respond, tpy terminates it after 1.5 seconds.'),
        ('h2', '7. Running step by step'),
        ('p', '"Step by step" (Alt+R) runs the open file one line at a time. It is the best way to see what a loop or a function really does.'),
        ('li', 'The marked line is the next one to run. The line that has just run has a lighter mark.'),
        ('li', '"Next step" (Alt+→) runs the marked line. If it calls a function you wrote, the next step is already inside that function. Python\'s own functions (print, len, ...) run in one go.'),
        ('li', '"To the end of the function" (Alt+↑) runs the rest of the current function in one go and stops at the line that called it.'),
        ('li', 'The Variables panel is updated at each step and highlights what changed. Inside a function, it also lists the calls in progress: click one to see its variables.'),
        ('li', 'Click a line number to add a breakpoint (click again to remove it). Right-click the line numbers to remove them all. Breakpoints are remembered for next time. If there are breakpoints, "Step by step" runs straight to the first one, and "Continue" (Alt+R) runs to the next one or to the end. To jump straight into a function, put a breakpoint on one of its lines.'),
        ('li', '"Back" (Alt+←) shows the previous steps again, so you can check what has just happened. The program itself does not go back: "Forward" (Alt+→) returns to where it is paused.'),
        ('li', 'To stop, click "Stop".'),
        ('p', '"Count" runs the open file as usual and then shows, next to each line number, how many times that line ran, with a bar that grows with the number. A 0 marks a line that could have run but never did (a function nobody called, an else that was never taken). In two nested loops, the inner line runs many more times: count to see how the work grows. A for or while line counts once more than its body, for the last check. The numbers disappear as soon as you change the file. Counting makes the program slower.'),
        ('h2', '8. Reading an error message'),
        ('p', 'Start with the last line: it gives the type of error and the cause. The lines above show where it happened. Click File "...", line N to go straight to that line, which is marked in red.'),
        ('code', 'Traceback (most recent call last):\n  File "mission.py", line 4, in <module>\n    print(distance / time)\nZeroDivisionError: division by zero'),
        ('li', 'Below the error, a Tip explains the most likely cause in plain language.'),
        ('li', 'Syntax errors are underlined in red while you type, with a red dot in the margin; the status bar explains them.'),
        ('li', 'With the cursor next to a bracket, its partner is highlighted (in red if it has none).'),
        ('li', 'NameError: the name is spelled differently or the variable has not been defined yet.'),
        ('li', 'SyntaxError: a missing parenthesis, quote or colon (:).'),
        ('li', 'IndentationError: the indentation is inconsistent. Always use 2 spaces; the Tab key already inserts 2 spaces.'),
        ('li', 'Tabs in opened files or in pasted code are converted to 2 spaces.'),
        ('li', 'TypeError: an operation between incompatible types, for example "3" + 4.'),
        ('li', 'ValueError: an unsuitable value, for example int("abc").'),
        ('h2', '9. Tests'),
        ('p', 'Tests check automatically that functions do what they should. Click "Tests" (Ctrl+T):'),
        ('li', 'if the open file is a test file (test_*.py), the tests in that file run;'),
        ('li', "otherwise, all the tests in the open file's folder run."),
        ('p', 'Tests run with pytest, separately from the console, so the console\'s variables do not interfere. At the end a summary appears, for example "Tests: 18 passed, 2 failed". In each failure, click file.py:23 to go to the line. If pytest is not installed, tpy offers to install it.'),
        ('code', 'from mission import average_speed\n\ndef test_average_speed():\n  assert average_speed(100, 20) == 5'),
        ('p', 'At the end, "Test results" lists each test with ✔ or ✘. For a failed test it shows the value obtained and the value expected; click the test name to go to the line that failed.'),
        ('h2', '10. Installing packages'),
        ('p', 'To use libraries that do not come with Python, such as numpy or matplotlib, click "Install package" and type the name. The installation uses pip and the editor\'s Python; at the end, the interpreter restarts so the package is available.'),
        ('h2', '11. Plots (matplotlib)'),
        ('p', 'Install matplotlib with "Install package". In a program, plt.show() opens the plot window and the program only ends when you close it (or click "Stop").'),
        ('code', 'import matplotlib.pyplot as plt\n\nt = [0, 1, 2, 3, 4]\nh = [0, 25, 40, 45, 40]\nplt.plot(t, h)\nplt.xlabel("t (s)")\nplt.ylabel("h (m)")\nplt.show()'),
        ('li', 'In the console, plots appear right away and the console stays available: you can keep adding lines to the same plot.'),
        ('li', 'If a program creates a plot but never calls plt.show(), a Tip in the console says so.'),
        ('h2', '12. The Python environment'),
        ('p', 'Use F7 to check packages or copy the test command. If pytest is already available, you can get started offline. Installing missing packages may require internet access.'),
        ('li', 'If the open folder (or a folder above it) has a .venv environment, tpy uses that one.'),
        ('li', 'The status bar, bottom right, shows the environment in use.'),
        ('h2', '13. Data files'),
        ('p', 'The program runs in the folder where it is saved. If data.csv is in the same folder as the program, its name is enough:'),
        ('code', 'with open("data.csv") as f:\n  for line in f:\n    print(line.strip())'),
        ('p', 'Files are read and written in UTF-8, so accented characters work.'),
        ('h2', '14. Previous versions'),
        ('p', 'tpy keeps a copy of each file whenever you open or save it (the last 50, in a folder of its own, outside Documents). To go back, right-click the file\'s tab and choose "Previous versions…"; lines that differ from the current text are highlighted. "Restore this version" replaces the text in the editor (Ctrl+Z undoes it); the file only changes when you save it.'),
        ('p', 'If the computer shuts down before you save, the changes are not lost: tpy keeps a copy of unsaved changes every few seconds and, the next time it starts, "Recover" reopens the files with those changes.'),
        ('h2', '15. Keyboard shortcuts'),
        ("keys", [
            ('run', 'Run the open file'),
            ('tests', 'Run the tests (pytest)'),
            ('stop', 'Stop the program, anywhere in the window'),
            ('step', 'Step by step; while paused: continue'),
            ('step_first', 'Start at the first line'),
            ('next back', 'Step by step: next step  /  back'),
            ('out', 'Step by step: to the end of the function'),
            ('side', 'Worksheet beside the code, or in a tab'),
            ('classroom', 'Show code and boxes'),
            ('packages', 'Check Python packages'),
            ('help', 'This help'),
            ('save', 'Save'),
            ('new', 'New file'),
            ('open', 'Open folder'),
            ('find_open', 'Find an open file'),
            ('close', 'Close the tab'),
            ('tab_left', 'Move the tab left'),
            ('tab_right', 'Move the tab right'),
            ('quit', 'Quit tpy'),
            ('find', 'Find in the file'),
            ('replace', 'Find and replace'),
            ('goto', 'Go to a line'),
            ('select_all', 'Select the whole file'),
            ('duplicate', 'Duplicate the line or the selection'),
            ('undo', 'Undo'),
            ('redo', 'Redo'),
            ('complete', 'Complete the name'),
            ('indent unindent', 'Indent  /  unindent the selected lines'),
            ('comment', 'Comment or uncomment lines'),
            ('zoom_in zoom_out', 'Larger  /  smaller text in every panel'),
            ('zoom_reset', 'Normal text size'),
            ('clear', 'Clear the console'),
            ('interrupt', 'In the console: copy the selection or stop the program'),
            ('eof', 'In the console: end the input of a program that is asking'),
        ]),
        ('h2', '16. Asking for help'),
        ('p', 'When asking for help, send the full error message and the information below.'),
        ('about', None),
    ],
    'pt': [
        ('h1', 'Ajuda'),
        ('p', 'O tpy tem três partes: o explorador de ficheiros (à esquerda), o editor (em cima) e a consola (em baixo).'),
        ('h2', '1. Primeiros passos'),
        ('li', 'Clica em «Abrir pasta» e escolhe a pasta do curso, por exemplo Documentos\\Python. O explorador mostra os ficheiros dessa pasta.'),
        ('li', 'Depois, «Abrir pasta» mostra também as pastas usadas recentemente.'),
        ('li', 'Cada pasta aberta junta-se às outras no explorador: a pasta do curso e outro projeto podem ficar lado a lado. Para fechar uma, clica com o botão direito no nome e escolhe «Fechar pasta».'),
        ('li', 'Cria um programa com «Novo ficheiro» ou abre um com duplo clique.'),
        ('li', 'Escreve o programa e carrega em «Executar» (Ctrl+R). Os ficheiros são guardados automaticamente antes de executar.'),
        ('li', 'No fim de cada execução, uma faixa indica se o programa terminou bem (verde) ou com erro (vermelho), e quanto tempo demorou.'),
        ('li', 'O botão do tema, ao lado de «Ajuda», mostra o tema atual (Claro ou Escuro) e muda para o outro. A janela é recarregada e a escolha fica guardada.'),
        ('li', 'O botão do globo (PT, EN, ...) muda a língua da interface.'),
        ('li', '«Limpar», por cima da consola (Ctrl+L), apaga o que está na consola. As variáveis continuam disponíveis; para as apagar, usa «Reiniciar».'),
        ('li', 'Ctrl + roda do rato muda o tamanho da letra do painel debaixo do rato. Ctrl+= e Ctrl+- mudam todos os painéis, e Ctrl+0 volta ao normal.'),
        ('h2', '2. Fichas'),
        ('p', 'O botão «Fichas» mostra o curso que vem com o tpy. Clica numa ficha para a ler: abre num separador, como esta ajuda.'),
        ('li', 'A ficha abre à direita do código. Arrasta a divisória para ajustar a largura. Carrega em F4 para a veres num separador, e outra vez para voltar. Se a janela ficar estreita, a ficha passa temporariamente para um separador.'),
        ('li', 'Escolhe uma pasta para o teu trabalho. «Começar» copia os ficheiros em falta, fecha os de outras pastas e abre o programa do primeiro exercício.'),
        ('li', 'Se já alteraste os testes e houver uma versão nova, procura a cópia com a extensão .novo junto do teu ficheiro. Usa Ctrl+T para executar os testes que escolheste.'),
        ('li', 'O nome de um ficheiro, como ola.py, aparece realçado. Clica nele para o abrires. Se ainda não começaste a ficha, o tpy começa-a primeiro.'),
        ('li', 'Nos exemplos de código, clica numa linha que começa por >>> para a copiar para a consola.'),
        ('li', 'Os blocos de código têm o botão «Copiar»: cola o código no editor com Ctrl+V.'),
        ('li', 'Algumas fichas têm caixas para marcar (☐), campos e tabelas para preencher e caixas de resposta. As respostas ficam guardadas automaticamente na pasta da ficha.'),
        ('li', 'As fichas ficam guardadas no computador e podem ser lidas sem internet.'),
        ('h2', '3. A consola e o interpretador'),
        ('p', 'Depois de >>> podes escrever Python e ver o resultado de imediato. É a forma mais rápida de testar uma ideia. Clica num exemplo para o experimentar:'),
        ('try', '2 ** 10'),
        ('try', 'len("Lua")'),
        ('try', 'round(384400 / 299792.458, 2)'),
        ('p', 'Quando uma linha termina com «:», a consola mostra «...» e indenta a linha seguinte. Escreve o bloco e carrega em Enter numa linha vazia para o executar:'),
        ('code', 'for i in range(3):\n  print(i, i ** 2)'),
        ('p', 'Depois de «Executar», as variáveis e funções do programa ficam disponíveis na consola. Assim podes testar uma função com outros valores, por exemplo velocidade_media(100, 20), sem alterar o ficheiro.'),
        ('li', 'O painel Variáveis, à direita da consola, mostra as variáveis (nome, tipo, valor) depois de cada execução; os valores que mudaram ficam realçados. O botão «Variáveis» mostra ou esconde o painel. O botão «Disposição», em cima, passa-o para a direita da janela, com a altura toda, ao lado do código e da consola.'),
        ('li', 'Caixas, no cabeçalho do painel Variáveis, desenha as variáveis em caixas, com setas para as listas, os dicionários e os objetos. Dois nomes com setas para a mesma caixa partilham a mesma lista: depois de b = a, alterar b também altera a (b = a[:] faz uma cópia, com a sua própria caixa). Números e textos ficam escritos dentro da caixa. Tabela volta à tabela. Para aumentar ou diminuir o desenho, usa Ctrl + roda do rato sobre ele, ou os botões − e + no canto (a percentagem volta a 100%). Os nomes usados como posições de uma lista, como o i em v[i] ou lo, mid e hi numa pesquisa binária, aparecem por baixo da célula para onde apontam.'),
        ('li', 'Chamadas, ao lado de Caixas, desenha a árvore das chamadas às tuas funções: quem chamou quem, com que argumentos, e o que cada chamada devolveu (uma seta e o valor, ou erro). Numa função recursiva, como fib, vês a mesma chamada a ser feita várias vezes. No Passo a passo, a árvore cresce a cada passo: as chamadas em curso ficam a azul (a atual preenchida), e Recuar mostra a árvore como estava. Ao executar normalmente, ou na consola, a árvore só é registada com esta vista aberta. Clica numa chamada para veres a linha que a fez. Só se desenham as primeiras 500 chamadas.'),
        ('li', 'Cada «Executar» começa do zero, sem variáveis de execuções anteriores.'),
        ('li', '«Reiniciar» limpa todas as variáveis da consola.'),
        ('li', 'As setas para cima e para baixo recuperam o que escreveste antes.'),
        ('h2', '4. Completar nomes'),
        ('p', 'Para completar um nome, escreve o início e carrega em Ctrl+Espaço (ou Ctrl+J, se o sistema usar o Ctrl+Espaço para outra coisa). Aparece uma lista de sugestões; escolhe com as setas e carrega em Enter ou Tab. Escape fecha a lista. Se só houver uma sugestão, o nome é completado logo.'),
        ('li', 'No editor: os nomes do ficheiro (variáveis, funções), as palavras-chave e funções do Python e o conteúdo dos módulos da biblioteca padrão importados no ficheiro (por exemplo, escreve math. e carrega em Ctrl+Espaço).'),
        ('li', 'Na consola: também os atributos dos objetos que já existem; por exemplo, texto.up seguido de Ctrl+Espaço sugere upper.'),
        ('p', 'A lista só aparece quando a pedes: o tpy nunca sugere código sozinho.'),
        ('h2', '5. Programas que pedem dados'),
        ('p', 'Quando o programa chama input(), a bolinha da barra de estado fica azul. Escreve a resposta na consola e carrega em Enter.'),
        ('h2', '6. Parar um programa'),
        ('p', 'Se o programa não termina, por exemplo num ciclo while cuja condição nunca passa a False, clica em «Parar» ou carrega em Ctrl+C na consola. Se o programa não responder, o tpy termina-o ao fim de 1,5 segundos.'),
        ('h2', '7. Executar passo a passo'),
        ('p', '«Passo a passo» (Alt+R) executa o ficheiro aberto uma linha de cada vez. É a melhor forma de ver o que um ciclo ou uma função fazem de facto.'),
        ('li', 'A linha marcada é a próxima a executar. A linha que acabou de ser executada tem uma marca mais clara.'),
        ('li', '«Passo seguinte» (Alt+→) executa a linha marcada. Se ela chamar uma função escrita por ti, o passo seguinte já é dentro dessa função. As funções do próprio Python (print, len, …) correm de uma vez.'),
        ('li', '«Até ao fim da função» (Alt+↑) corre o resto da função atual de uma vez e para na linha que a chamou.'),
        ('li', 'O painel de variáveis é atualizado a cada passo e realça o que mudou. Dentro de uma função, mostra também as chamadas em curso: clica numa para ver as variáveis dela.'),
        ('li', 'Clica no número de uma linha para pôr um ponto de paragem (outro clique tira-o). O botão direito nos números das linhas tira-os todos. Os pontos de paragem ficam guardados para a próxima vez. Se houver pontos de paragem, «Passo a passo» corre logo até ao primeiro, e «Continuar» (Alt+R) corre até ao seguinte ou até ao fim. Para saltar diretamente para dentro de uma função, põe um ponto de paragem numa linha dela.'),
        ('li', '«Recuar» (Alt+←) volta a mostrar os passos anteriores, para confirmares o que acabou de acontecer. O programa não volta atrás: «Avançar» (Alt+→) regressa ao ponto onde está parado.'),
        ('li', 'Para terminar, clica em «Parar».'),
        ('p', '«Contar» executa o ficheiro aberto como de costume e depois mostra, ao lado do número de cada linha, quantas vezes essa linha correu, com uma barra que cresce com o número. Um 0 marca uma linha que podia ter corrido e nunca correu (uma função que ninguém chamou, um else por onde nunca se passou). Em dois ciclos encaixados, a linha de dentro corre muitas mais vezes: conta para veres como o trabalho cresce. A linha de um for ou de um while conta mais uma vez do que o corpo, pela última verificação. Os números desaparecem logo que alteras o ficheiro. Contar torna o programa mais lento.'),
        ('h2', '8. Ler uma mensagem de erro'),
        ('p', 'Começa pela última linha: indica o tipo de erro e a causa. As linhas acima mostram onde aconteceu. Clica em File "...", line N para ir diretamente a essa linha, que fica assinalada a vermelho.'),
        ('code', 'Traceback (most recent call last):\n  File "missao.py", line 4, in <module>\n    print(distancia / tempo)\nZeroDivisionError: division by zero'),
        ('li', 'Por baixo do erro aparece uma Dica, em linguagem simples, com a causa mais provável.'),
        ('li', 'Os erros de sintaxe ficam sublinhados a vermelho enquanto escreves, com uma bolinha vermelha na margem; a barra de estado explica-os.'),
        ('li', 'Com o cursor junto a um parêntese, o par fica realçado (a vermelho se não tiver par).'),
        ('li', 'NameError: o nome está escrito de outra forma ou a variável ainda não foi definida.'),
        ('li', 'SyntaxError: falta um parêntese, umas aspas ou os dois pontos (:).'),
        ('li', 'IndentationError: a indentação não é consistente. Usa sempre 2 espaços; a tecla Tab já insere 2 espaços.'),
        ('li', 'As tabulações em ficheiros abertos ou em código colado são convertidas em 2 espaços.'),
        ('li', 'TypeError: operação entre tipos incompatíveis, por exemplo "3" + 4.'),
        ('li', 'ValueError: valor inadequado, por exemplo int("abc").'),
        ('h2', '9. Testes'),
        ('p', 'Os testes verificam automaticamente se as funções fazem o que devem. Clica em «Testes» (Ctrl+T):'),
        ('li', 'se o ficheiro aberto for um ficheiro de testes (test_*.py), são executados os testes desse ficheiro;'),
        ('li', 'caso contrário, são executados todos os testes da pasta do ficheiro aberto.'),
        ('p', 'Os testes são executados com o pytest, num processo separado da consola, por isso as variáveis da consola não interferem. No fim aparece um resumo, por exemplo «Testes: 18 passaram, 2 falharam». Em cada falha, clica em ficheiro.py:23 para ir à linha. Se o pytest não estiver instalado, o tpy propõe instalá-lo.'),
        ('code', 'from missao import velocidade_media\n\ndef test_velocidade_media():\n  assert velocidade_media(100, 20) == 5'),
        ('p', 'No fim, «Resultados dos testes» mostra cada teste com ✔ ou ✘. Num teste que falhou, mostra o valor obtido e o valor esperado; clica no nome do teste para ir à linha que falhou.'),
        ('h2', '10. Instalar pacotes'),
        ('p', 'Para usar bibliotecas que não vêm com o Python, como numpy ou matplotlib, clica em «Instalar pacote» e escreve o nome. A instalação usa o pip e o mesmo Python do editor; no fim, o interpretador é reiniciado para o pacote ficar disponível.'),
        ('h2', '11. Gráficos (matplotlib)'),
        ('p', 'Instala o matplotlib com «Instalar pacote». Num programa, plt.show() abre a janela do gráfico e o programa só termina quando a fechares (ou clicares em «Parar»).'),
        ('code', 'import matplotlib.pyplot as plt\n\nt = [0, 1, 2, 3, 4]\nh = [0, 25, 40, 45, 40]\nplt.plot(t, h)\nplt.xlabel("t (s)")\nplt.ylabel("h (m)")\nplt.show()'),
        ('li', 'Na consola, os gráficos aparecem logo e a consola continua disponível: podes continuar a acrescentar linhas ao mesmo gráfico.'),
        ('li', 'Se um programa criar um gráfico sem chamar plt.show(), uma Dica na consola avisa.'),
        ('h2', '12. O ambiente Python'),
        ('p', 'Carrega em F7 para verificar os pacotes ou copiar o comando de testes. Se o pytest já estiver disponível, podes começar sem rede. Para instalar pacotes em falta, podes precisar de internet.'),
        ('li', 'Se a pasta aberta (ou uma pasta acima dela) tiver um ambiente .venv, o tpy usa esse.'),
        ('li', 'A barra de estado, em baixo à direita, mostra o ambiente em uso.'),
        ('h2', '13. Ficheiros de dados'),
        ('p', 'O programa é executado na pasta onde está guardado. Se dados.csv estiver na mesma pasta que o programa, basta o nome:'),
        ('code', 'with open("dados.csv") as f:\n  for linha in f:\n    print(linha.strip())'),
        ('p', 'Os ficheiros são lidos e escritos em UTF-8, por isso os acentos funcionam.'),
        ('h2', '14. Versões anteriores'),
        ('p', 'O tpy guarda uma cópia de cada ficheiro sempre que o abres ou guardas (as últimas 50, numa pasta própria, fora dos Documentos). Para voltar atrás, clica com o botão direito no separador do ficheiro e escolhe «Versões anteriores…»; as linhas diferentes do texto atual aparecem realçadas. «Restaurar esta versão» substitui o texto no editor (Ctrl+Z desfaz); o ficheiro só muda quando o guardares.'),
        ('p', 'Se o computador desligar antes de guardares, as alterações não se perdem: o tpy guarda uma cópia das alterações por guardar a cada poucos segundos e, quando voltares a abrir o tpy, «Recuperar» reabre os ficheiros com essas alterações.'),
        ('h2', '15. Atalhos de teclado'),
        ("keys", [
            ('run', 'Executar o ficheiro aberto'),
            ('tests', 'Executar os testes (pytest)'),
            ('stop', 'Parar o programa, em qualquer sítio da janela'),
            ('step', 'Passo a passo; com o programa parado: continuar'),
            ('step_first', 'Parar na primeira linha'),
            ('next back', 'Passo a passo: passo seguinte  /  recuar'),
            ('out', 'Passo a passo: até ao fim da função'),
            ('side', 'Ficha ao lado do código ou num separador'),
            ('classroom', 'Ver o código e as Caixas'),
            ('packages', 'Verificar os pacotes de Python'),
            ('help', 'Esta ajuda'),
            ('save', 'Guardar'),
            ('new', 'Novo ficheiro'),
            ('open', 'Abrir pasta'),
            ('find_open', 'Procurar um ficheiro aberto'),
            ('close', 'Fechar o separador'),
            ('tab_left', 'Mover o separador para a esquerda'),
            ('tab_right', 'Mover o separador para a direita'),
            ('quit', 'Sair do tpy'),
            ('find', 'Procurar no ficheiro'),
            ('replace', 'Procurar e substituir'),
            ('goto', 'Ir para uma linha'),
            ('select_all', 'Selecionar o ficheiro todo'),
            ('duplicate', 'Duplicar a linha ou a seleção'),
            ('undo', 'Desfazer'),
            ('redo', 'Refazer'),
            ('complete', 'Completar o nome'),
            ('indent unindent', 'Indentar  /  desindentar as linhas selecionadas'),
            ('comment', 'Comentar ou descomentar linhas'),
            ('zoom_in zoom_out', 'Aumentar  /  diminuir o texto em todos os painéis'),
            ('zoom_reset', 'Tamanho do texto normal'),
            ('clear', 'Limpar a consola'),
            ('interrupt', 'Na consola: copiar a seleção ou parar o programa'),
            ('eof', 'Na consola: acabar a entrada de um programa que está a perguntar'),
        ]),
        ('h2', '16. Pedir ajuda'),
        ('p', 'Ao pedir ajuda, envia a mensagem de erro completa e a informação abaixo.'),
        ('about', None),
    ],
    'es': [
        ('h1', 'Ayuda'),
        ('p', 'tpy tiene tres partes: el explorador de archivos (a la izquierda), el editor (arriba) y la consola (abajo).'),
        ('h2', '1. Primeros pasos'),
        ('li', 'Haga clic en «Abrir carpeta» y elija la carpeta del curso, por ejemplo Documentos\\Python. El explorador muestra los archivos de esa carpeta.'),
        ('li', 'Después, «Abrir carpeta» muestra también las carpetas usadas recientemente.'),
        ('li', 'Cada carpeta abierta se añade al explorador: la carpeta de la asignatura y otro proyecto pueden estar uno al lado del otro. Para cerrar una, haga clic derecho en su nombre y elija «Cerrar carpeta».'),
        ('li', 'Cree un programa con «Nuevo archivo» o abra uno con doble clic.'),
        ('li', 'Escriba el programa y haga clic en «Ejecutar» (Ctrl+R). Los archivos se guardan automáticamente antes de ejecutar.'),
        ('li', 'Al final de cada ejecución, una franja indica si el programa terminó bien (verde) o con error (rojo), y cuánto tardó.'),
        ('li', 'El botón del tema, junto a «Ayuda», muestra el tema actual (Claro u Oscuro) y cambia al otro. La ventana se recarga y la elección se recuerda.'),
        ('li', 'El botón del globo (ES, EN, ...) cambia el idioma de la interfaz.'),
        ('li', '«Limpiar», encima de la consola (Ctrl+L), borra la consola. Las variables se mantienen; para borrarlas, use «Reiniciar».'),
        ('li', 'Ctrl + rueda del ratón cambia el tamaño de la letra del panel que está bajo el ratón. Ctrl+= y Ctrl+- cambian todos los paneles, y Ctrl+0 vuelve al tamaño normal.'),
        ('h2', '2. Fichas'),
        ('p', 'El botón «Fichas» muestra el curso que viene con tpy. Haga clic en una para leerla: se abre en una pestaña, como esta ayuda.'),
        ('li', 'La ficha se abre a la derecha del código. Arrastra la división para ajustar el ancho. Pulsa F4 para verla en una pestaña, y otra vez para volver. Si la ventana es estrecha, la ficha pasa temporalmente a una pestaña.'),
        ('li', 'Elija una carpeta para su trabajo. Empezar copia lo que falta, cierra los archivos de otras carpetas y abre el programa del primer ejercicio.'),
        ('li', 'Si has editado las pruebas, la actualización queda en un archivo .novo. Use Ctrl+T para ejecutar las pruebas elegidas.'),
        ('li', 'El nombre de un archivo, como hola.py, aparece resaltado. Haga clic en él para abrirlo. Si todavía no ha empezado la ficha, tpy la empieza primero.'),
        ('li', 'En los ejemplos de código, haga clic en una línea que empiece por >>> para copiarla a la consola.'),
        ('li', 'Los bloques de código tienen el botón «Copiar»: pegue el código en el editor con Ctrl+V.'),
        ('li', 'Algunas fichas tienen casillas para marcar (☐), campos y tablas para rellenar y cuadros de respuesta. Las respuestas se guardan automáticamente en la carpeta de la ficha.'),
        ('li', 'Las fichas se guardan en el ordenador y se pueden leer sin internet.'),
        ('h2', '3. La consola y el intérprete'),
        ('p', 'Después de >>> puede escribir Python y ver el resultado al instante. Es la forma más rápida de probar una idea. Haga clic en un ejemplo para probarlo:'),
        ('try', '2 ** 10'),
        ('try', 'len("Luna")'),
        ('try', 'round(384400 / 299792.458, 2)'),
        ('p', 'Cuando una línea termina en «:», la consola muestra «...» e indenta la línea siguiente. Escriba el bloque y pulse Intro en una línea vacía para ejecutarlo:'),
        ('code', 'for i in range(3):\n  print(i, i ** 2)'),
        ('p', 'Después de «Ejecutar», las variables y funciones del programa están disponibles en la consola. Así puede probar una función con otros valores, por ejemplo velocidad_media(100, 20), sin cambiar el archivo.'),
        ('li', 'El panel Variables, a la derecha de la consola, muestra las variables (nombre, tipo, valor) después de cada ejecución; los valores que cambiaron se resaltan. El botón «Variables» lo muestra u oculta. El botón «Disposición», arriba, lo pasa a la derecha de la ventana, a toda la altura, junto al código y la consola.'),
        ('li', 'Cajas, en la cabecera del panel Variables, dibuja las variables como cajas con flechas hacia las listas, los diccionarios y los objetos. Dos nombres con flechas hacia la misma caja comparten la misma lista: después de b = a, cambiar b también cambia a (b = a[:] hace una copia, con su propia caja). Los números y los textos se escriben dentro de la caja. Tabla vuelve a la tabla. Para ampliar o reducir el dibujo, usa Ctrl + rueda del ratón sobre él, o los botones − y + de su esquina (el porcentaje vuelve al 100%). Los nombres usados como posiciones de una lista, como i en v[i] o lo, mid y hi en una búsqueda binaria, aparecen debajo de la celda a la que apuntan.'),
        ('li', 'Llamadas, junto a Cajas, dibuja el árbol de las llamadas a sus funciones: quién llamó a quién, con qué argumentos y qué devolvió cada llamada (una flecha y el valor, o error). En una función recursiva, como fib, se ve la misma llamada hecha varias veces. En el Paso a paso, el árbol crece en cada paso: las llamadas en curso aparecen en azul (la actual rellena), y Atrás muestra el árbol como estaba. Al ejecutar normalmente, o en la consola, el árbol solo se registra con esta vista abierta. Haga clic en una llamada para ver la línea que la hizo. Solo se dibujan las primeras 500 llamadas.'),
        ('li', 'Cada «Ejecutar» empieza de cero, sin variables de ejecuciones anteriores.'),
        ('li', '«Reiniciar» borra todas las variables de la consola.'),
        ('li', 'Las flechas arriba y abajo recuperan lo que escribió antes.'),
        ('h2', '4. Completar nombres'),
        ('p', 'Para completar un nombre, escriba el principio y pulse Ctrl+Espacio (o Ctrl+J, si el sistema usa Ctrl+Espacio para otra cosa). Aparece una lista de sugerencias; elija con las flechas y pulse Intro o Tab. Escape cierra la lista. Si solo hay una sugerencia, el nombre se completa directamente.'),
        ('li', 'En el editor: los nombres del archivo (variables, funciones), las palabras clave y funciones de Python y el contenido de los módulos de la biblioteca estándar importados en el archivo (por ejemplo, escriba math. y pulse Ctrl+Espacio).'),
        ('li', 'En la consola: también los atributos de los objetos que ya existen; por ejemplo, texto.up seguido de Ctrl+Espacio sugiere upper.'),
        ('p', 'La lista solo aparece cuando la pide: tpy nunca sugiere código por su cuenta.'),
        ('h2', '5. Programas que piden datos'),
        ('p', 'Cuando el programa llama a input(), el punto de la barra de estado se vuelve azul. Escriba la respuesta en la consola y pulse Intro.'),
        ('h2', '6. Detener un programa'),
        ('p', 'Si el programa no termina, por ejemplo en un bucle while cuya condición nunca pasa a False, haga clic en «Detener» o pulse Ctrl+C en la consola. Si el programa no responde, tpy lo termina al cabo de 1,5 segundos.'),
        ('h2', '7. Ejecutar paso a paso'),
        ('p', '«Paso a paso» (Alt+R) ejecuta el archivo abierto una línea cada vez. Es la mejor forma de ver lo que hace realmente un bucle o una función.'),
        ('li', 'La línea marcada es la próxima que se ejecuta. La línea que se acaba de ejecutar tiene una marca más clara.'),
        ('li', '«Paso siguiente» (Alt+→) ejecuta la línea marcada. Si llama a una función escrita por usted, el paso siguiente ya está dentro de esa función. Las funciones del propio Python (print, len, …) se ejecutan de una vez.'),
        ('li', '«Hasta el final de la función» (Alt+↑) ejecuta el resto de la función actual de una vez y se detiene en la línea que la llamó.'),
        ('li', 'El panel de variables se actualiza en cada paso y resalta lo que ha cambiado. Dentro de una función, muestra también las llamadas en curso: haga clic en una para ver sus variables.'),
        ('li', 'Haga clic en el número de una línea para poner un punto de parada (otro clic lo quita). El botón derecho en los números de línea los quita todos. Los puntos de parada se guardan para la próxima vez. Si hay puntos de parada, «Paso a paso» ejecuta directamente hasta el primero, y «Continuar» (Alt+R) hasta el siguiente o hasta el final. Para saltar directamente dentro de una función, ponga un punto de parada en una de sus líneas.'),
        ('li', '«Atrás» (Alt+←) vuelve a mostrar los pasos anteriores, para comprobar lo que acaba de pasar. El programa no vuelve atrás: «Adelante» (Alt+→) regresa al punto donde está detenido.'),
        ('li', 'Para terminar, haga clic en «Detener».'),
        ('p', '«Contar» ejecuta el archivo abierto como de costumbre y después muestra, junto al número de cada línea, cuántas veces se ejecutó esa línea, con una barra que crece con el número. Un 0 marca una línea que podía ejecutarse y nunca se ejecutó (una función a la que nadie llamó, un else por el que nunca se pasó). En dos bucles anidados, la línea de dentro se ejecuta muchas más veces: cuente para ver cómo crece el trabajo. La línea de un for o de un while cuenta una vez más que su cuerpo, por la última comprobación. Los números desaparecen en cuanto modifica el archivo. Contar hace el programa más lento.'),
        ('h2', '8. Leer un mensaje de error'),
        ('p', 'Empiece por la última línea: indica el tipo de error y la causa. Las líneas de arriba muestran dónde ocurrió. Haga clic en File "...", line N para ir directamente a esa línea, que queda marcada en rojo.'),
        ('code', 'Traceback (most recent call last):\n  File "mision.py", line 4, in <module>\n    print(distancia / tiempo)\nZeroDivisionError: division by zero'),
        ('li', 'Debajo del error aparece un Consejo, en lenguaje sencillo, con la causa más probable.'),
        ('li', 'Los errores de sintaxis se subrayan en rojo mientras escribe, con un punto rojo en el margen; la barra de estado los explica.'),
        ('li', 'Con el cursor junto a un paréntesis, su pareja se resalta (en rojo si no tiene).'),
        ('li', 'NameError: el nombre está escrito de otra forma o la variable aún no se ha definido.'),
        ('li', 'SyntaxError: falta un paréntesis, unas comillas o los dos puntos (:).'),
        ('li', 'IndentationError: la indentación no es coherente. Use siempre 2 espacios; la tecla Tab ya inserta 2 espacios.'),
        ('li', 'Las tabulaciones de los archivos abiertos o del código pegado se convierten en 2 espacios.'),
        ('li', 'TypeError: operación entre tipos incompatibles, por ejemplo "3" + 4.'),
        ('li', 'ValueError: valor inadecuado, por ejemplo int("abc").'),
        ('h2', '9. Pruebas'),
        ('p', 'Las pruebas comprueban automáticamente que las funciones hacen lo que deben. Haga clic en «Pruebas» (Ctrl+T):'),
        ('li', 'si el archivo abierto es un archivo de pruebas (test_*.py), se ejecutan las pruebas de ese archivo;'),
        ('li', 'si no, se ejecutan todas las pruebas de la carpeta del archivo abierto.'),
        ('p', 'Las pruebas se ejecutan con pytest, aparte de la consola, así que las variables de la consola no interfieren. Al final aparece un resumen, por ejemplo «Pruebas: 18 superadas, 2 fallidas». En cada fallo, haga clic en archivo.py:23 para ir a la línea. Si pytest no está instalado, tpy propone instalarlo.'),
        ('code', 'from mision import velocidad_media\n\ndef test_velocidad_media():\n  assert velocidad_media(100, 20) == 5'),
        ('p', 'Al final, «Resultados de las pruebas» muestra cada prueba con ✔ o ✘. En una prueba que falló, muestra el valor obtenido y el esperado; haga clic en el nombre de la prueba para ir a la línea que falló.'),
        ('h2', '10. Instalar paquetes'),
        ('p', 'Para usar bibliotecas que no vienen con Python, como numpy o matplotlib, haga clic en «Instalar paquete» y escriba el nombre. La instalación usa pip y el mismo Python del editor; al final, el intérprete se reinicia para que el paquete esté disponible.'),
        ('h2', '11. Gráficos (matplotlib)'),
        ('p', 'Instale matplotlib con «Instalar paquete». En un programa, plt.show() abre la ventana del gráfico y el programa solo termina cuando la cierra (o hace clic en «Detener»).'),
        ('code', 'import matplotlib.pyplot as plt\n\nt = [0, 1, 2, 3, 4]\nh = [0, 25, 40, 45, 40]\nplt.plot(t, h)\nplt.xlabel("t (s)")\nplt.ylabel("h (m)")\nplt.show()'),
        ('li', 'En la consola, los gráficos aparecen enseguida y la consola sigue disponible: puede seguir añadiendo líneas al mismo gráfico.'),
        ('li', 'Si un programa crea un gráfico sin llamar a plt.show(), un Consejo en la consola lo indica.'),
        ('h2', '12. El entorno de Python'),
        ('p', 'Usa F7 para verificar los paquetes o copiar el comando de pruebas. Si ya tienes pytest, puedes empezar sin red. La instalación puede requerir internet.'),
        ('li', 'Si la carpeta abierta (o una carpeta superior) tiene un entorno .venv, tpy usa ese.'),
        ('li', 'La barra de estado, abajo a la derecha, muestra el entorno en uso.'),
        ('h2', '13. Archivos de datos'),
        ('p', 'El programa se ejecuta en la carpeta donde está guardado. Si datos.csv está en la misma carpeta que el programa, basta con el nombre:'),
        ('code', 'with open("datos.csv") as f:\n  for linea in f:\n    print(linea.strip())'),
        ('p', 'Los archivos se leen y escriben en UTF-8, así que los acentos funcionan.'),
        ('h2', '14. Versiones anteriores'),
        ('p', 'tpy guarda una copia de cada archivo cada vez que lo abre o guarda (las últimas 50, en una carpeta propia, fuera de Documentos). Para volver atrás, haga clic con el botón derecho en la pestaña del archivo y elija «Versiones anteriores…»; las líneas que difieren del texto actual aparecen resaltadas. «Restaurar esta versión» sustituye el texto en el editor (Ctrl+Z lo deshace); el archivo solo cambia cuando lo guarda.'),
        ('p', 'Si el ordenador se apaga antes de guardar, los cambios no se pierden: tpy guarda una copia de los cambios sin guardar cada pocos segundos y, la próxima vez que se abra, «Recuperar» reabre los archivos con esos cambios.'),
        ('h2', '15. Atajos de teclado'),
        ("keys", [
            ('run', 'Ejecutar el archivo abierto'),
            ('tests', 'Ejecutar las pruebas (pytest)'),
            ('stop', 'Detener el programa, en cualquier parte de la ventana'),
            ('step', 'Paso a paso; con el programa detenido: continuar'),
            ('step_first', 'Parar en la primera línea'),
            ('next back', 'Paso a paso: paso siguiente  /  atrás'),
            ('out', 'Paso a paso: hasta el final de la función'),
            ('side', 'Ficha al lado del código o en una pestaña'),
            ('classroom', 'Ver código y cajas'),
            ('packages', 'Verificar paquetes'),
            ('help', 'Esta ayuda'),
            ('save', 'Guardar'),
            ('new', 'Nuevo archivo'),
            ('open', 'Abrir carpeta'),
            ('find_open', 'Buscar un archivo abierto'),
            ('close', 'Cerrar la pestaña'),
            ('tab_left', 'Mover la pestaña a la izquierda'),
            ('tab_right', 'Mover la pestaña a la derecha'),
            ('quit', 'Salir de tpy'),
            ('find', 'Buscar en el archivo'),
            ('replace', 'Buscar y reemplazar'),
            ('goto', 'Ir a una línea'),
            ('select_all', 'Seleccionar todo el archivo'),
            ('duplicate', 'Duplicar la línea o la selección'),
            ('undo', 'Deshacer'),
            ('redo', 'Rehacer'),
            ('complete', 'Completar el nombre'),
            ('indent unindent', 'Indentar  /  quitar indentación de las líneas seleccionadas'),
            ('comment', 'Comentar o descomentar líneas'),
            ('zoom_in zoom_out', 'Texto más grande  /  más pequeño en todos los paneles'),
            ('zoom_reset', 'Tamaño de texto normal'),
            ('clear', 'Limpiar la consola'),
            ('interrupt', 'En la consola: copiar la selección o detener el programa'),
            ('eof', 'En la consola: terminar la entrada de un programa que está preguntando'),
        ]),
        ('h2', '16. Pedir ayuda'),
        ('p', 'Al pedir ayuda, envíe el mensaje de error completo y la información de abajo.'),
        ('about', None),
    ],
    'fr': [
        ('h1', 'Aide'),
        ('p', 'tpy comporte trois parties : l’explorateur de fichiers (à gauche), l’éditeur (en haut) et la console (en bas).'),
        ('h2', '1. Premiers pas'),
        ('li', 'Cliquez sur « Ouvrir un dossier » et choisissez le dossier du cours, par exemple Documents\\Python. L’explorateur affiche les fichiers de ce dossier.'),
        ('li', 'Ensuite, « Ouvrir un dossier » propose aussi les dossiers utilisés récemment.'),
        ('li', 'Chaque dossier ouvert s’ajoute à l’explorateur : le dossier du cours et un autre projet peuvent rester côte à côte. Pour en fermer un, faites un clic droit sur son nom et choisissez « Fermer le dossier ».'),
        ('li', 'Créez un programme avec « Nouveau fichier » ou ouvrez-en un par double-clic.'),
        ('li', 'Écrivez le programme et cliquez sur « Exécuter » (Ctrl+R). Les fichiers sont enregistrés automatiquement avant l’exécution.'),
        ('li', 'À la fin de chaque exécution, un bandeau indique si le programme s’est bien terminé (vert) ou avec une erreur (rouge), et combien de temps il a duré.'),
        ('li', 'Le bouton du thème, à côté de « Aide », indique le thème actuel (Clair ou Sombre) et passe à l’autre. La fenêtre est rechargée et le choix est mémorisé.'),
        ('li', 'Le bouton globe (FR, EN, ...) change la langue de l’interface.'),
        ('li', '« Effacer », au-dessus de la console (Ctrl+L), efface la console. Les variables sont conservées ; pour les effacer, utilisez « Redémarrer ».'),
        ('li', 'Ctrl + molette de la souris change la taille du texte du panneau sous la souris. Ctrl+= et Ctrl+- changent tous les panneaux, et Ctrl+0 revient à la taille normale.'),
        ('h2', '2. Fiches'),
        ('p', "Le bouton « Fiches » affiche le cours fourni avec tpy. Cliquez sur une fiche pour la lire : elle s'ouvre dans un onglet, comme cette aide."),
        ('li', 'La fiche s’ouvre à droite du code. Faites glisser la séparation pour régler la largeur. Appuyez sur F4 pour l’afficher dans un onglet, et à nouveau pour revenir. Une fenêtre étroite affiche temporairement la fiche dans un onglet.'),
        ('li', 'Choisissez un dossier pour votre travail. Commencer copie les fichiers manquants, ferme ceux des autres dossiers et ouvre le programme du premier exercice.'),
        ('li', 'Si vous avez modifié les tests, la mise à jour est enregistrée dans un fichier .novo. Ctrl+T lance les tests choisis.'),
        ('li', 'Le nom d\'un fichier, comme bonjour.py, est mis en évidence. Cliquez dessus pour l\'ouvrir. Si la fiche n\'est pas encore commencée, tpy la commence d\'abord.'),
        ('li', 'Dans les exemples de code, cliquez sur une ligne qui commence par >>> pour la copier dans la console.'),
        ('li', 'Les blocs de code ont un bouton « Copier » : collez le code dans l’éditeur avec Ctrl+V.'),
        ('li', 'Certaines fiches ont des cases à cocher (☐), des champs et des tableaux à remplir et des zones de réponse. Les réponses sont enregistrées automatiquement dans le dossier de la fiche.'),
        ('li', "Les fiches sont gardées sur l'ordinateur et peuvent être lues sans internet."),
        ('h2', '3. La console et l’interpréteur'),
        ('p', 'Après >>>, vous pouvez taper du Python et voir le résultat immédiatement. C’est le moyen le plus rapide d’essayer une idée. Cliquez sur un exemple pour l’essayer :'),
        ('try', '2 ** 10'),
        ('try', 'len("Lune")'),
        ('try', 'round(384400 / 299792.458, 2)'),
        ('p', 'Quand une ligne se termine par « : », la console affiche « ... » et indente la ligne suivante. Tapez le bloc puis appuyez sur Entrée sur une ligne vide pour l’exécuter :'),
        ('code', 'for i in range(3):\n  print(i, i ** 2)'),
        ('p', 'Après « Exécuter », les variables et les fonctions du programme sont disponibles dans la console. Vous pouvez ainsi tester une fonction avec d’autres valeurs, par exemple vitesse_moyenne(100, 20), sans modifier le fichier.'),
        ('li', 'Le panneau Variables, à droite de la console, affiche les variables (nom, type, valeur) après chaque exécution ; les valeurs modifiées sont surlignées. Le bouton « Variables » l’affiche ou le masque. Le bouton « Disposition », en haut, le place à droite de la fenêtre, sur toute la hauteur, à côté du code et de la console.'),
        ('li', 'Boîtes, dans l’en-tête du panneau Variables, dessine les variables en boîtes avec des flèches vers les listes, les dictionnaires et les objets. Deux noms avec des flèches vers la même boîte partagent la même liste : après b = a, modifier b modifie aussi a (b = a[:] fait une copie, avec sa propre boîte). Les nombres et les textes sont écrits dans la boîte. Tableau revient au tableau. Pour agrandir ou réduire le dessin, utilisez Ctrl + molette de la souris dessus, ou les boutons − et + dans son coin (le pourcentage revient à 100 %). Les noms utilisés comme positions d’une liste, comme i dans v[i] ou lo, mid et hi dans une recherche dichotomique, apparaissent sous la case qu’ils désignent.'),
        ('li', 'Appels, à côté de Boîtes, dessine l’arbre des appels à vos fonctions : qui a appelé qui, avec quels arguments, et ce que chaque appel a renvoyé (une flèche et la valeur, ou erreur). Dans une fonction récursive comme fib, on voit le même appel fait plusieurs fois. En Pas à pas, l’arbre grandit à chaque pas : les appels en cours sont en bleu (l’actuel est rempli), et Reculer montre l’arbre tel qu’il était. En exécution normale, ou dans la console, l’arbre n’est enregistré que si cette vue est ouverte. Cliquez sur un appel pour voir la ligne qui l’a fait. Seuls les 500 premiers appels sont dessinés.'),
        ('li', 'Chaque « Exécuter » repart de zéro, sans les variables des exécutions précédentes.'),
        ('li', '« Redémarrer » efface toutes les variables de la console.'),
        ('li', 'Les flèches haut et bas rappellent ce que vous avez tapé avant.'),
        ('h2', '4. Compléter les noms'),
        ('p', 'Pour compléter un nom, tapez son début et appuyez sur Ctrl+Espace (ou Ctrl+J, si le système utilise Ctrl+Espace pour autre chose). Une liste de suggestions apparaît ; choisissez avec les flèches et appuyez sur Entrée ou Tab. Échap ferme la liste. S’il n’y a qu’une suggestion, le nom est complété directement.'),
        ('li', 'Dans l’éditeur : les noms du fichier (variables, fonctions), les mots-clés et fonctions de Python et le contenu des modules de la bibliothèque standard importés dans le fichier (par exemple, tapez math. puis Ctrl+Espace).'),
        ('li', 'Dans la console : aussi les attributs des objets qui existent déjà ; par exemple, texte.up suivi de Ctrl+Espace propose upper.'),
        ('p', 'La liste n’apparaît que si vous la demandez : tpy ne suggère jamais de code de lui-même.'),
        ('h2', '5. Programmes qui demandent des données'),
        ('p', 'Quand le programme appelle input(), le point de la barre d’état devient bleu. Tapez la réponse dans la console et appuyez sur Entrée.'),
        ('h2', '6. Arrêter un programme'),
        ('p', 'Si le programme ne se termine pas, par exemple une boucle while dont la condition ne devient jamais False, cliquez sur « Arrêter » ou appuyez sur Ctrl+C dans la console. Si le programme ne répond pas, tpy l’arrête au bout de 1,5 seconde.'),
        ('h2', '7. Exécuter pas à pas'),
        ('p', '« Pas à pas » (Alt+R) exécute le fichier ouvert une ligne à la fois. C’est la meilleure façon de voir ce que fait vraiment une boucle ou une fonction.'),
        ('li', 'La ligne marquée est la prochaine à exécuter. La ligne qui vient d’être exécutée a une marque plus claire.'),
        ('li', '« Pas suivant » (Alt+→) exécute la ligne marquée. Si elle appelle une fonction que vous avez écrite, le pas suivant est déjà dans cette fonction. Les fonctions de Python lui-même (print, len, …) s’exécutent d’un coup.'),
        ('li', '« Jusqu’à la fin de la fonction » (Alt+↑) exécute le reste de la fonction actuelle d’un coup et s’arrête à la ligne qui l’a appelée.'),
        ('li', 'Le panneau des variables est mis à jour à chaque pas et met en évidence ce qui a changé. Dans une fonction, il montre aussi les appels en cours : cliquez sur l’un d’eux pour voir ses variables.'),
        ('li', 'Cliquez sur le numéro d’une ligne pour ajouter un point d’arrêt (un autre clic l’enlève). Le clic droit sur les numéros de ligne les enlève tous. Les points d’arrêt sont gardés pour la prochaine fois. S’il y a des points d’arrêt, « Pas à pas » va directement au premier, et « Continuer » (Alt+R) va au suivant ou jusqu’à la fin. Pour aller directement dans une fonction, mettez un point d’arrêt sur l’une de ses lignes.'),
        ('li', '« Reculer » (Alt+←) montre à nouveau les pas précédents, pour vérifier ce qui vient de se passer. Le programme ne revient pas en arrière : « Avancer » (Alt+→) revient à l’endroit où il est arrêté.'),
        ('li', 'Pour terminer, cliquez sur « Arrêter ».'),
        ('p', '« Compter » exécute le fichier ouvert comme d’habitude, puis affiche, à côté du numéro de chaque ligne, combien de fois cette ligne a été exécutée, avec une barre qui grandit avec le nombre. Un 0 marque une ligne qui aurait pu être exécutée mais ne l’a jamais été (une fonction que personne n’a appelée, un else jamais emprunté). Dans deux boucles imbriquées, la ligne intérieure est exécutée bien plus souvent : comptez pour voir comment le travail augmente. La ligne d’un for ou d’un while compte une fois de plus que son corps, pour le dernier test. Les nombres disparaissent dès que vous modifiez le fichier. Compter rend le programme plus lent.'),
        ('h2', '8. Lire un message d’erreur'),
        ('p', 'Commencez par la dernière ligne : elle indique le type d’erreur et la cause. Les lignes au-dessus montrent où elle s’est produite. Cliquez sur File "...", line N pour aller directement à cette ligne, qui est marquée en rouge.'),
        ('code', 'Traceback (most recent call last):\n  File "mission.py", line 4, in <module>\n    print(distance / temps)\nZeroDivisionError: division by zero'),
        ('li', 'Sous l’erreur, une Astuce explique la cause la plus probable en termes simples.'),
        ('li', 'Les erreurs de syntaxe sont soulignées en rouge pendant la saisie, avec un point rouge dans la marge ; la barre d’état les explique.'),
        ('li', 'Avec le curseur à côté d’une parenthèse, sa partenaire est surlignée (en rouge s’il n’y en a pas).'),
        ('li', 'NameError : le nom est écrit autrement ou la variable n’a pas encore été définie.'),
        ('li', 'SyntaxError : il manque une parenthèse, des guillemets ou les deux-points (:).'),
        ('li', 'IndentationError : l’indentation n’est pas cohérente. Utilisez toujours 2 espaces ; la touche Tab insère déjà 2 espaces.'),
        ('li', 'Les tabulations des fichiers ouverts ou du code collé sont converties en 2 espaces.'),
        ('li', 'TypeError : opération entre types incompatibles, par exemple "3" + 4.'),
        ('li', 'ValueError : valeur inadaptée, par exemple int("abc").'),
        ('h2', '9. Tests'),
        ('p', 'Les tests vérifient automatiquement que les fonctions font ce qu’elles doivent. Cliquez sur « Tests » (Ctrl+T) :'),
        ('li', 'si le fichier ouvert est un fichier de tests (test_*.py), ce sont les tests de ce fichier qui sont exécutés ;'),
        ('li', 'sinon, tous les tests du dossier du fichier ouvert sont exécutés.'),
        ('p', 'Les tests s’exécutent avec pytest, à part de la console, donc les variables de la console n’interfèrent pas. À la fin, un résumé s’affiche, par exemple « Tests : 18 réussis, 2 échoués ». Pour chaque échec, cliquez sur fichier.py:23 pour aller à la ligne. Si pytest n’est pas installé, tpy propose de l’installer.'),
        ('code', 'from mission import vitesse_moyenne\n\ndef test_vitesse_moyenne():\n  assert vitesse_moyenne(100, 20) == 5'),
        ('p', 'À la fin, « Résultats des tests » affiche chaque test avec ✔ ou ✘. Pour un test échoué, il indique la valeur obtenue et la valeur attendue ; cliquez sur le nom du test pour aller à la ligne qui a échoué.'),
        ('h2', '10. Installer des paquets'),
        ('p', 'Pour utiliser des bibliothèques qui ne sont pas fournies avec Python, comme numpy ou matplotlib, cliquez sur « Installer un paquet » et tapez son nom. L’installation utilise pip et le Python de l’éditeur ; à la fin, l’interpréteur redémarre pour que le paquet soit disponible.'),
        ('h2', '11. Graphiques (matplotlib)'),
        ('p', 'Installez matplotlib avec « Installer un paquet ». Dans un programme, plt.show() ouvre la fenêtre du graphique et le programme ne se termine que lorsque vous la fermez (ou cliquez sur « Arrêter »).'),
        ('code', 'import matplotlib.pyplot as plt\n\nt = [0, 1, 2, 3, 4]\nh = [0, 25, 40, 45, 40]\nplt.plot(t, h)\nplt.xlabel("t (s)")\nplt.ylabel("h (m)")\nplt.show()'),
        ('li', 'Dans la console, les graphiques apparaissent tout de suite et la console reste disponible : vous pouvez continuer à ajouter des courbes au même graphique.'),
        ('li', 'Si un programme crée un graphique sans appeler plt.show(), une Astuce dans la console le signale.'),
        ('h2', '12. L’environnement Python'),
        ('p', 'F7 vérifie les paquets ou copie la commande des tests. Avec pytest déjà installé, vous pouvez commencer hors ligne. Une installation peut nécessiter Internet.'),
        ('li', 'Si le dossier ouvert (ou un dossier au-dessus) contient un environnement .venv, tpy utilise celui-ci.'),
        ('li', 'La barre d’état, en bas à droite, indique l’environnement utilisé.'),
        ('h2', '13. Fichiers de données'),
        ('p', 'Le programme s’exécute dans le dossier où il est enregistré. Si donnees.csv se trouve dans le même dossier que le programme, son nom suffit :'),
        ('code', 'with open("donnees.csv") as f:\n  for ligne in f:\n    print(ligne.strip())'),
        ('p', 'Les fichiers sont lus et écrits en UTF-8 : les accents fonctionnent.'),
        ('h2', '14. Versions précédentes'),
        ('p', 'tpy conserve une copie de chaque fichier à chaque ouverture et à chaque enregistrement (les 50 dernières, dans un dossier à part, hors des Documents). Pour revenir en arrière, faites un clic droit sur l’onglet du fichier et choisissez « Versions précédentes… » ; les lignes qui diffèrent du texte actuel sont surlignées. « Restaurer cette version » remplace le texte dans l’éditeur (Ctrl+Z annule) ; le fichier ne change que lorsque vous l’enregistrez.'),
        ('p', 'Si l’ordinateur s’éteint avant l’enregistrement, les modifications ne sont pas perdues : tpy garde une copie des modifications non enregistrées toutes les quelques secondes et, au prochain démarrage, « Récupérer » rouvre les fichiers avec ces modifications.'),
        ('h2', '15. Raccourcis clavier'),
        ("keys", [
            ('run', 'Exécuter le fichier ouvert'),
            ('tests', 'Exécuter les tests (pytest)'),
            ('stop', 'Arrêter le programme, partout dans la fenêtre'),
            ('step', 'Pas à pas ; programme arrêté : continuer'),
            ('step_first', 'Arrêter à la première ligne'),
            ('next back', 'Pas à pas : pas suivant  /  reculer'),
            ('out', 'Pas à pas : jusqu’à la fin de la fonction'),
            ('side', 'Fiche à côté du code ou dans un onglet'),
            ('classroom', 'Afficher le code et les boîtes'),
            ('packages', 'Vérifier les paquets'),
            ('help', 'Cette aide'),
            ('save', 'Enregistrer'),
            ('new', 'Nouveau fichier'),
            ('open', 'Ouvrir un dossier'),
            ('find_open', 'Rechercher un fichier ouvert'),
            ('close', 'Fermer l’onglet'),
            ('tab_left', 'Déplacer l’onglet vers la gauche'),
            ('tab_right', 'Déplacer l’onglet vers la droite'),
            ('quit', 'Quitter tpy'),
            ('find', 'Rechercher dans le fichier'),
            ('replace', 'Rechercher et remplacer'),
            ('goto', 'Aller à une ligne'),
            ('select_all', 'Sélectionner tout le fichier'),
            ('duplicate', 'Dupliquer la ligne ou la sélection'),
            ('undo', 'Annuler'),
            ('redo', 'Rétablir'),
            ('complete', 'Compléter le nom'),
            ('indent unindent', 'Indenter  /  désindenter les lignes sélectionnées'),
            ('comment', 'Commenter ou décommenter des lignes'),
            ('zoom_in zoom_out', 'Texte plus grand  /  plus petit dans tous les panneaux'),
            ('zoom_reset', 'Taille de texte normale'),
            ('clear', 'Effacer la console'),
            ('interrupt', 'Dans la console : copier la sélection ou arrêter le programme'),
            ('eof', 'Dans la console : terminer l’entrée d’un programme qui pose une question'),
        ]),
        ('h2', '16. Demander de l’aide'),
        ('p', 'Pour demander de l’aide, envoyez le message d’erreur complet et les informations ci-dessous.'),
        ('about', None),
    ],
    'de': [
        ('h1', 'Hilfe'),
        ('p', 'tpy besteht aus drei Teilen: dem Datei-Explorer (links), dem Editor (oben) und der Konsole (unten).'),
        ('h2', '1. Erste Schritte'),
        ('li', 'Klicken Sie auf „Ordner öffnen“ und wählen Sie den Ordner des Kurses, zum Beispiel Dokumente\\Python. Der Explorer zeigt die Dateien dieses Ordners.'),
        ('li', 'Später zeigt „Ordner öffnen“ auch die zuletzt verwendeten Ordner.'),
        ('li', 'Jeder geöffnete Ordner kommt zum Explorer hinzu: Kursordner und ein anderes Projekt können nebeneinander bleiben. Zum Schließen mit der rechten Maustaste auf den Namen klicken und „Ordner schließen“ wählen.'),
        ('li', 'Legen Sie ein Programm mit „Neue Datei“ an oder öffnen Sie eines per Doppelklick.'),
        ('li', 'Schreiben Sie das Programm und klicken Sie auf „Ausführen“ (Ctrl+R). Dateien werden vor dem Ausführen automatisch gespeichert.'),
        ('li', 'Nach jedem Lauf zeigt ein Balken, ob das Programm normal (grün) oder mit Fehler (rot) beendet wurde und wie lange es gedauert hat.'),
        ('li', 'Die Design-Schaltfläche neben „Hilfe“ zeigt das aktuelle Design (Hell oder Dunkel) und wechselt zum anderen. Das Fenster wird neu geladen und die Wahl gespeichert.'),
        ('li', 'Die Schaltfläche mit dem Globus (DE, EN, ...) ändert die Sprache der Oberfläche.'),
        ('li', '„Leeren“ über der Konsole (Ctrl+L) leert die Konsole. Die Variablen bleiben erhalten; um sie zu löschen, verwenden Sie „Neustart“.'),
        ('li', 'Strg + Mausrad ändert die Textgröße des Bereichs unter der Maus. Strg+= und Strg+- ändern alle Bereiche, Strg+0 stellt die normale Größe wieder her.'),
        ('h2', '2. Arbeitsblätter'),
        ('p', 'Die Schaltfläche „Arbeitsblätter“ zeigt den Kurs, der mit tpy geliefert wird. Klicken Sie auf eines, um es zu lesen: Es öffnet sich in einem Tab, wie diese Hilfe.'),
        ('li', 'Das Arbeitsblatt öffnet sich rechts neben dem Code. Ziehe die Trennlinie, um die Breite anzupassen. Mit F4 erscheint es in einem Tab, mit einem weiteren F4 wieder daneben. Bei schmalem Fenster erscheint das Blatt vorübergehend als Tab.'),
        ('li', 'Wählen Sie einen Ordner für Ihre Arbeit. Beginnen kopiert fehlende Dateien, schließt Dateien aus anderen Ordnern und öffnet das Programm der ersten Aufgabe.'),
        ('li', 'Nach eigenen Änderungen an Tests finden Sie die neue Version in einer .novo-Datei. Ctrl+T startet die gewählten Tests.'),
        ('li', 'Der Name einer Datei, etwa hallo.py, ist hervorgehoben. Klicken Sie darauf, um sie zu öffnen. Ist das Arbeitsblatt noch nicht begonnen, beginnt tpy es zuerst.'),
        ('li', 'Klicken Sie in den Codebeispielen auf eine Zeile, die mit >>> beginnt, um sie in die Konsole zu kopieren.'),
        ('li', 'Codeblöcke haben die Schaltfläche „Kopieren“: Fügen Sie den Code mit Strg+V im Editor ein.'),
        ('li', 'Manche Arbeitsblätter haben Kästchen zum Abhaken (☐), Felder und Tabellen zum Ausfüllen und Antwortfelder. Die Antworten werden automatisch im Ordner des Arbeitsblatts gespeichert.'),
        ('li', 'Die Arbeitsblätter werden auf dem Computer gespeichert und können ohne Internet gelesen werden.'),
        ('h2', '3. Die Konsole und der Interpreter'),
        ('p', 'Nach >>> können Sie Python eingeben und sehen sofort das Ergebnis. So probieren Sie eine Idee am schnellsten aus. Klicken Sie auf ein Beispiel, um es auszuprobieren:'),
        ('try', '2 ** 10'),
        ('try', 'len("Mond")'),
        ('try', 'round(384400 / 299792.458, 2)'),
        ('p', 'Endet eine Zeile mit „:“, zeigt die Konsole „...“ und rückt die nächste Zeile ein. Geben Sie den Block ein und drücken Sie in einer leeren Zeile Enter, um ihn auszuführen:'),
        ('code', 'for i in range(3):\n  print(i, i ** 2)'),
        ('p', 'Nach „Ausführen“ stehen die Variablen und Funktionen des Programms in der Konsole zur Verfügung. So können Sie eine Funktion mit anderen Werten testen, zum Beispiel mittlere_geschwindigkeit(100, 20), ohne die Datei zu ändern.'),
        ('li', 'Der Bereich Variablen rechts neben der Konsole zeigt nach jedem Lauf die Variablen (Name, Typ, Wert); geänderte Werte werden hervorgehoben. Die Schaltfläche „Variablen“ blendet ihn ein oder aus. Die Schaltfläche „Anordnung“ oben verschiebt ihn an den rechten Fensterrand, über die ganze Höhe, neben Code und Konsole.'),
        ('li', 'Kästen, im Kopf des Bereichs Variablen, zeichnet die Variablen als Kästen mit Pfeilen zu den Listen, Dictionaries und Objekten. Zwei Namen mit Pfeilen auf denselben Kasten teilen dieselbe Liste: Nach b = a ändert eine Änderung an b auch a (b = a[:] macht eine Kopie mit eigenem Kasten). Zahlen und Texte stehen im Kasten. Tabelle kehrt zur Tabelle zurück. Zum Vergrößern oder Verkleinern der Zeichnung Strg + Mausrad darüber verwenden, oder die Knöpfe − und + in der Ecke (die Prozentzahl setzt auf 100 % zurück). Namen, die als Positionen einer Liste dienen, etwa i in v[i] oder lo, mid und hi bei der binären Suche, stehen unter der Zelle, auf die sie zeigen.'),
        ('li', 'Aufrufe, neben Kästen, zeichnet den Baum der Aufrufe Ihrer Funktionen: wer wen aufgerufen hat, mit welchen Argumenten, und was jeder Aufruf zurückgab (ein Pfeil und der Wert, oder Fehler). Bei einer rekursiven Funktion wie fib sieht man denselben Aufruf mehrmals. Bei Schrittweise wächst der Baum mit jedem Schritt: laufende Aufrufe sind blau (der aktuelle gefüllt), und Zurück zeigt den Baum wie er war. Beim normalen Ausführen oder in der Konsole wird der Baum nur aufgezeichnet, wenn diese Ansicht offen ist. Klicken Sie auf einen Aufruf, um die Zeile zu sehen, die ihn gemacht hat. Nur die ersten 500 Aufrufe werden gezeichnet.'),
        ('li', 'Jedes „Ausführen“ beginnt von vorn, ohne Variablen aus früheren Läufen.'),
        ('li', '„Neustart“ löscht alle Variablen der Konsole.'),
        ('li', 'Mit den Pfeiltasten nach oben und unten holen Sie frühere Eingaben zurück.'),
        ('h2', '4. Namen vervollständigen'),
        ('p', 'Um einen Namen zu vervollständigen, geben Sie den Anfang ein und drücken Ctrl+Leertaste (oder Ctrl+J, falls das System Ctrl+Leertaste anderweitig verwendet). Eine Liste mit Vorschlägen erscheint; wählen Sie mit den Pfeiltasten und drücken Sie Enter oder Tab. Escape schließt die Liste. Gibt es nur einen Vorschlag, wird der Name sofort vervollständigt.'),
        ('li', 'Im Editor: die Namen der Datei (Variablen, Funktionen), die Schlüsselwörter und eingebauten Funktionen von Python und der Inhalt der in der Datei importierten Module der Standardbibliothek (zum Beispiel math. eingeben und Ctrl+Leertaste drücken).'),
        ('li', 'In der Konsole: auch die Attribute bereits vorhandener Objekte; zum Beispiel schlägt text.up gefolgt von Ctrl+Leertaste upper vor.'),
        ('p', 'Die Liste erscheint nur, wenn Sie sie anfordern: tpy schlägt nie von sich aus Code vor.'),
        ('h2', '5. Programme, die Eingaben verlangen'),
        ('p', 'Wenn das Programm input() aufruft, wird der Punkt in der Statusleiste blau. Geben Sie die Antwort in der Konsole ein und drücken Sie Enter.'),
        ('h2', '6. Ein Programm stoppen'),
        ('p', 'Endet das Programm nicht, zum Beispiel in einer while-Schleife, deren Bedingung nie False wird, klicken Sie auf „Stopp“ oder drücken Sie Ctrl+C in der Konsole. Reagiert das Programm nicht, beendet tpy es nach 1,5 Sekunden.'),
        ('h2', '7. Schrittweise ausführen'),
        ('p', '„Schrittweise“ (Alt+R) führt die geöffnete Datei Zeile für Zeile aus. So sieht man am besten, was eine Schleife oder eine Funktion wirklich tut.'),
        ('li', 'Die markierte Zeile wird als Nächstes ausgeführt. Die gerade ausgeführte Zeile hat eine hellere Markierung.'),
        ('li', '„Nächster Schritt“ (Alt+→) führt die markierte Zeile aus. Ruft sie eine selbst geschriebene Funktion auf, ist der nächste Schritt schon in dieser Funktion. Die Funktionen von Python selbst (print, len, …) laufen in einem Zug.'),
        ('li', '„Bis zum Ende der Funktion“ (Alt+↑) führt den Rest der aktuellen Funktion in einem Zug aus und hält in der Zeile an, die sie aufgerufen hat.'),
        ('li', 'Der Variablenbereich wird bei jedem Schritt aktualisiert und hebt Änderungen hervor. In einer Funktion zeigt er auch die laufenden Aufrufe: Klicken Sie auf einen, um seine Variablen zu sehen.'),
        ('li', 'Klicken Sie auf eine Zeilennummer, um einen Haltepunkt zu setzen (ein weiterer Klick entfernt ihn). Ein Rechtsklick auf die Zeilennummern entfernt alle. Haltepunkte bleiben für das nächste Mal gespeichert. Gibt es Haltepunkte, läuft „Schrittweise“ direkt bis zum ersten, und „Fortsetzen“ (Alt+R) bis zum nächsten oder bis zum Ende. Um direkt in eine Funktion zu springen, setzen Sie einen Haltepunkt in eine ihrer Zeilen.'),
        ('li', '„Zurück“ (Alt+←) zeigt die vorherigen Schritte noch einmal, um zu prüfen, was gerade passiert ist. Das Programm selbst geht nicht zurück: „Vor“ (Alt+→) kehrt zur Stelle zurück, an der es angehalten ist.'),
        ('li', 'Zum Beenden klicken Sie auf „Stopp“.'),
        ('p', '„Zählen“ führt die offene Datei wie gewohnt aus und zeigt danach neben jeder Zeilennummer, wie oft diese Zeile lief, mit einem Balken, der mit der Zahl wächst. Eine 0 markiert eine Zeile, die hätte laufen können, aber nie lief (eine Funktion, die niemand aufgerufen hat, ein else, das nie erreicht wurde). Bei zwei verschachtelten Schleifen läuft die innere Zeile viel öfter: Zählen zeigt, wie die Arbeit wächst. Die Zeile eines for oder while zählt einmal mehr als ihr Rumpf, für die letzte Prüfung. Die Zahlen verschwinden, sobald Sie die Datei ändern. Zählen macht das Programm langsamer.'),
        ('h2', '8. Eine Fehlermeldung lesen'),
        ('p', 'Beginnen Sie mit der letzten Zeile: Sie nennt die Art des Fehlers und die Ursache. Die Zeilen darüber zeigen, wo er auftrat. Klicken Sie auf File "...", line N, um direkt zu dieser Zeile zu springen; sie wird rot markiert.'),
        ('code', 'Traceback (most recent call last):\n  File "mission.py", line 4, in <module>\n    print(strecke / zeit)\nZeroDivisionError: division by zero'),
        ('li', 'Unter dem Fehler erklärt ein Tipp in einfachen Worten die wahrscheinlichste Ursache.'),
        ('li', 'Syntaxfehler werden beim Tippen rot unterstrichen, mit einem roten Punkt am Rand; die Statusleiste erklärt sie.'),
        ('li', 'Steht der Cursor neben einer Klammer, wird ihr Gegenstück hervorgehoben (rot, wenn es keines gibt).'),
        ('li', 'NameError: Der Name ist anders geschrieben oder die Variable wurde noch nicht definiert.'),
        ('li', 'SyntaxError: Es fehlt eine Klammer, ein Anführungszeichen oder der Doppelpunkt (:).'),
        ('li', 'IndentationError: Die Einrückung ist uneinheitlich. Verwenden Sie immer 2 Leerzeichen; die Tab-Taste fügt bereits 2 Leerzeichen ein.'),
        ('li', 'Tabulatoren in geöffneten Dateien oder eingefügtem Code werden in 2 Leerzeichen umgewandelt.'),
        ('li', 'TypeError: Operation zwischen unverträglichen Typen, zum Beispiel "3" + 4.'),
        ('li', 'ValueError: ungeeigneter Wert, zum Beispiel int("abc").'),
        ('h2', '9. Tests'),
        ('p', 'Tests prüfen automatisch, ob die Funktionen tun, was sie sollen. Klicken Sie auf „Tests“ (Ctrl+T):'),
        ('li', 'ist die geöffnete Datei eine Testdatei (test_*.py), laufen die Tests dieser Datei;'),
        ('li', 'sonst laufen alle Tests im Ordner der geöffneten Datei.'),
        ('p', 'Die Tests laufen mit pytest, getrennt von der Konsole, daher stören die Variablen der Konsole nicht. Am Ende erscheint eine Zusammenfassung, zum Beispiel „Tests: 18 bestanden, 2 fehlgeschlagen“. Klicken Sie bei jedem Fehlschlag auf datei.py:23, um zur Zeile zu springen. Ist pytest nicht installiert, bietet tpy an, es zu installieren.'),
        ('code', 'from mission import mittlere_geschwindigkeit\n\ndef test_mittlere_geschwindigkeit():\n  assert mittlere_geschwindigkeit(100, 20) == 5'),
        ('p', 'Am Ende zeigt „Testergebnisse“ jeden Test mit ✔ oder ✘. Bei einem fehlgeschlagenen Test stehen dort der erhaltene und der erwartete Wert; ein Klick auf den Testnamen springt zur fehlgeschlagenen Zeile.'),
        ('h2', '10. Pakete installieren'),
        ('p', 'Um Bibliotheken zu verwenden, die nicht mit Python geliefert werden, etwa numpy oder matplotlib, klicken Sie auf „Paket installieren“ und geben den Namen ein. Die Installation verwendet pip und das Python des Editors; danach wird der Interpreter neu gestartet, damit das Paket verfügbar ist.'),
        ('h2', '11. Diagramme (matplotlib)'),
        ('p', 'Installieren Sie matplotlib mit „Paket installieren“. In einem Programm öffnet plt.show() das Diagrammfenster, und das Programm endet erst, wenn Sie es schließen (oder auf „Stopp“ klicken).'),
        ('code', 'import matplotlib.pyplot as plt\n\nt = [0, 1, 2, 3, 4]\nh = [0, 25, 40, 45, 40]\nplt.plot(t, h)\nplt.xlabel("t (s)")\nplt.ylabel("h (m)")\nplt.show()'),
        ('li', 'In der Konsole erscheinen Diagramme sofort und die Konsole bleibt verfügbar: Sie können demselben Diagramm weitere Linien hinzufügen.'),
        ('li', 'Erstellt ein Programm ein Diagramm, ohne plt.show() aufzurufen, weist ein Tipp in der Konsole darauf hin.'),
        ('h2', '12. Die Python-Umgebung'),
        ('p', 'Mit F7 können Sie Pakete prüfen oder den Testbefehl kopieren. Ist pytest installiert, können Sie offline beginnen. Die Installation benötigt eventuell Internet.'),
        ('li', 'Hat der geöffnete Ordner (oder ein Ordner darüber) eine .venv-Umgebung, verwendet tpy diese.'),
        ('li', 'Die Statusleiste unten rechts zeigt die verwendete Umgebung.'),
        ('h2', '13. Datendateien'),
        ('p', 'Das Programm läuft in dem Ordner, in dem es gespeichert ist. Liegt daten.csv im selben Ordner wie das Programm, genügt der Name:'),
        ('code', 'with open("daten.csv") as f:\n  for zeile in f:\n    print(zeile.strip())'),
        ('p', 'Dateien werden in UTF-8 gelesen und geschrieben, daher funktionieren Umlaute.'),
        ('h2', '14. Frühere Versionen'),
        ('p', 'tpy speichert bei jedem Öffnen und Speichern eine Kopie jeder Datei (die letzten 50, in einem eigenen Ordner außerhalb der Dokumente). Um zurückzugehen, klicken Sie mit der rechten Maustaste auf den Tab der Datei und wählen „Frühere Versionen…“; Zeilen, die vom aktuellen Text abweichen, sind hervorgehoben. „Diese Version wiederherstellen“ ersetzt den Text im Editor (Ctrl+Z macht es rückgängig); die Datei ändert sich erst beim Speichern.'),
        ('p', 'Schaltet sich der Computer vor dem Speichern ab, gehen die Änderungen nicht verloren: tpy sichert ungespeicherte Änderungen alle paar Sekunden, und beim nächsten Start öffnet „Wiederherstellen“ die Dateien mit diesen Änderungen.'),
        ('h2', '15. Tastenkürzel'),
        ("keys", [
            ('run', 'Die geöffnete Datei ausführen'),
            ('tests', 'Die Tests ausführen (pytest)'),
            ('stop', 'Das Programm überall im Fenster stoppen'),
            ('step', 'Schrittweise; wenn angehalten: fortsetzen'),
            ('step_first', 'In der ersten Zeile anhalten'),
            ('next back', 'Schrittweise: nächster Schritt  /  zurück'),
            ('out', 'Schrittweise: bis zum Ende der Funktion'),
            ('side', 'Arbeitsblatt neben dem Code oder in einem Tab'),
            ('classroom', 'Code und Boxen zeigen'),
            ('packages', 'Pakete prüfen'),
            ('help', 'Diese Hilfe'),
            ('save', 'Speichern'),
            ('new', 'Neue Datei'),
            ('open', 'Ordner öffnen'),
            ('find_open', 'Offene Datei suchen'),
            ('close', 'Tab schließen'),
            ('tab_left', 'Tab nach links verschieben'),
            ('tab_right', 'Tab nach rechts verschieben'),
            ('quit', 'tpy beenden'),
            ('find', 'In der Datei suchen'),
            ('replace', 'Suchen und ersetzen'),
            ('goto', 'Zu einer Zeile springen'),
            ('select_all', 'Die ganze Datei auswählen'),
            ('duplicate', 'Zeile oder Auswahl duplizieren'),
            ('undo', 'Rückgängig'),
            ('redo', 'Wiederholen'),
            ('complete', 'Namen vervollständigen'),
            ('indent unindent', 'Markierte Zeilen einrücken  /  ausrücken'),
            ('comment', 'Zeilen aus- oder einkommentieren'),
            ('zoom_in zoom_out', 'Text größer  /  kleiner in allen Bereichen'),
            ('zoom_reset', 'Normale Textgröße'),
            ('clear', 'Konsole leeren'),
            ('interrupt', 'In der Konsole: Auswahl kopieren oder Programm stoppen'),
            ('eof', 'In der Konsole: die Eingabe eines wartenden Programms beenden'),
        ]),
        ('h2', '16. Um Hilfe bitten'),
        ('p', 'Wenn Sie um Hilfe bitten, senden Sie die vollständige Fehlermeldung und die folgenden Informationen.'),
        ('about', None),
    ],
}


# --- src/documents.py ---
def diagnostic_info(app):
    import platform
    return "\n".join([
        f"{APP_NAME} {VERSION}",
        f"Python {app.python_version} ({platform.architecture()[0]})",
        _("Executable: {path}").format(path=app.env.python),
        _("Environment: {env}").format(
            env=app.env.label() + (f" ({app.env.path})" if app.env.path else "")),
        _("System: {system}").format(system=platform.platform()),
        _("Folder: {folder}").format(folder=app.folder),
    ])


def document_text(master, app):
    """Texto só de leitura, com os estilos da ajuda e das fichas."""
    T = THEME
    scale = app.ui_scale
    text = tk.Text(
        master, wrap="word", relief="flat", borderwidth=0, highlightthickness=0,
        background=T["panel"], foreground=T["text"], cursor="arrow",
        padx=int(36 * scale), pady=int(20 * scale), font=app.help_fonts["body"])
    scroll = ttk.Scrollbar(master, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)

    t = text
    # Só de leitura, mas o texto pode ser selecionado e copiado (Ctrl+C).
    t.bind("<Button-1>", lambda e: t.focus_set(), add=True)
    smooth_wheel(t, scale)
    fonts = app.help_fonts
    for name in ("h1", "h2", "h3", "b", "i", "code", "icode", "file", "kbd", "task_box",
                 "table_head"):
        t.tag_configure(name, font=fonts[{"b": "bold", "i": "italic", "code": "mono",
                                          "icode": "mono", "file": "mono", "kbd": "mono",
                                          "task_box": "body",
                                          "table_head": "mono_bold"}.get(name, name)])
    t.tag_configure("link", underline=True)
    t.tag_configure("code_tools", justify="right", spacing1=0, spacing3=0)
    t.tag_configure("math_block", justify="center")
    document_layout(t, app)
    t.bind("<Configure>", lambda e: document_measure(t, app), add=True)
    app.documents.append(t)
    document_colors(t)
    return t


# Legibilidade (WCAG 1.4.8 e 1.4.12; Bringhurst, «The Elements of Typographic
# Style»): linhas de 45 a 75 carateres, entrelinha de cerca de 1,5 vezes a letra,
# mais espaço entre parágrafos do que entre linhas e títulos mais perto do texto
# que introduzem do que do anterior. Os espaços são medidos em «em» (o tamanho
# da letra), para acompanharem o zoom.
READING_CHARS = 72
READING_SAMPLE = "Lê o enunciado com atenção e escreve a função pedida, testando-a."


def document_em(t, font):
    """Tamanho da letra ``font`` em píxeis."""
    size = font.actual("size")
    return -size if size < 0 else t.winfo_fpixels(f"{size}p")


def document_layout(t, app):
    """Espaçamentos, margens e largura da coluna de ``t`` (document_text)."""
    body = app.help_fonts["body"]
    em = document_em(t, body)

    def e(x):
        return max(0, round(x * em))

    # Entrelinha 1,5 nas linhas que dão a volta (spacing2); entre parágrafos,
    # perto de mais uma linha.
    t.configure(spacing1=0, spacing2=max(0, e(1.5) - body.metrics("linespace")),
                spacing3=0)
    paragraph = e(0.9)
    gap = app.gap_font.metrics("linespace")
    t.tag_configure("h1", spacing1=0, spacing3=e(0.6))
    t.tag_configure("h2", spacing1=e(1.6), spacing3=e(0.5))
    t.tag_configure("h3", spacing1=e(1.1), spacing3=e(0.35))
    t.tag_configure("p", spacing3=paragraph)
    t.tag_configure("meta", font=app.help_fonts["small"], spacing3=e(0.25))
    # Listas: o marcador e uma tabulação; o texto (e as linhas seguintes do
    # mesmo item) começam sempre na mesma coluna.
    for level, tag in enumerate(("li", "li1", "li2")):
        left, text = e(0.4 + 1.6 * level), e(2.0 + 1.6 * level)
        t.tag_configure(tag, lmargin1=left, lmargin2=text, tabs=(text,))
    t.tag_configure("li", spacing3=e(0.35))
    t.tag_configure("li_end", spacing3=paragraph)
    t.tag_configure("code", lmargin1=0, lmargin2=0, rmargin=0, spacing1=e(0.12),
                    spacing2=e(0.12), spacing3=e(0.12))
    # Espaço depois de um bloco (código, nota): uma linha de letra minúscula.
    t.tag_configure("code_gap", font=app.gap_font, spacing1=0, spacing2=0,
                    spacing3=max(0, paragraph - gap))
    # Uma descrição que não cabe continua na coluna das descrições.
    t.tag_configure("keys", lmargin1=e(0.4), lmargin2=e(14), spacing3=e(0.35), tabs=(e(14),))
    t.tag_configure("about", font=app.help_fonts["mono"], lmargin1=e(0.4),
                    lmargin2=e(0.4), spacing3=e(0.1))
    t.tag_configure("note", lmargin1=e(0.8), lmargin2=e(0.8), rmargin=e(0.8),
                    spacing1=e(0.35), spacing3=e(0.35))
    t.tag_configure("table", lmargin1=0, lmargin2=0, spacing1=e(0.2), spacing3=paragraph)
    t.tag_configure("math_block", spacing1=e(0.3), spacing3=paragraph)
    t.tag_configure("answer", lmargin1=0, lmargin2=0, spacing1=e(0.1), spacing3=paragraph)
    t.tag_configure("image", lmargin1=0, spacing1=e(0.2), spacing3=paragraph)
    t.tag_configure("entry", lmargin1=e(0.4), lmargin2=e(2.0), tabs=(e(2.0),),
                    spacing1=e(0.1), spacing3=e(0.45))
    document_measure(t, app)


def document_column(t, app):
    """Largura da coluna de texto: READING_CHARS carateres da letra do texto."""
    body = app.help_fonts["body"]
    return round(READING_CHARS * body.measure(READING_SAMPLE) / len(READING_SAMPLE))


def document_measure(t, app):
    """Centra a coluna de texto: as margens laterais crescem com a janela."""
    width = t.winfo_width()
    least = int((14 if width < 540 * app.ui_scale else 36) * app.ui_scale)
    if width <= 1:
        return
    side = max(least, (width - document_column(t, app)) // 2)
    if int(t.cget("padx")) != side:
        t.configure(padx=side)


def document_colors(t):
    T = THEME
    t.configure(background=T["panel"], foreground=T["text"])
    t.tag_configure("code", background=T["code_bg"])
    t.tag_configure("try", foreground=T["accent"])
    t.tag_configure("try_hint", foreground=T["muted"])
    t.tag_configure("muted", foreground=T["muted"])
    t.tag_configure("kbd", background=T["kbd"])
    t.tag_configure("icode", background=T["code_bg"])
    t.tag_configure("file", foreground=T["accent"], background=T["accent_soft"])
    t.tag_configure("file_link", foreground=T["accent"])
    t.tag_configure("link", foreground=T["accent"])
    # O Tk estende o fundo do primeiro pedaço de uma linha até à margem esquerda:
    # nas linhas recuadas, a margem tem a cor do papel (e, nas notas, a da nota).
    for tag in ("li", "li1", "li2", "entry", "keys", "about"):
        t.tag_configure(tag, lmargincolor=T["panel"])
    t.tag_configure("note", background=T["accent_soft"], lmargincolor=T["accent_soft"],
                    rmargincolor=T["accent_soft"])
    t.tag_configure("done", foreground=COLORS["test_pass"])
    t.tag_configure("warn", foreground=COLORS["err"])
    t.tag_configure("task_box", foreground=T["accent"])
    t.tag_configure("task_done", foreground=COLORS["test_pass"])


def smooth_wheel(text, scale, widget=None):
    """A roda do rato desloca ``text`` por píxeis (por omissão, por linhas).

    Uma tabela, uma fórmula ou uma caixa de resposta ocupa uma só «linha» do
    texto, às vezes muito alta: por linhas, a roda saltava-a de uma vez.
    ``widget`` (um campo embutido) passa a deslocar o texto também."""
    step = int(40 * scale)

    def wheel(event):
        if event.state & CONTROL_MASK:
            return None                           # zoom, na janela
        num = getattr(event, "num", None)
        if num == 4:
            notches = -1
        elif num == 5:
            notches = 1
        elif abs(event.delta) >= 120:
            notches = -event.delta / 120          # Windows (e Tk 9 no Linux)
        else:
            notches = -event.delta / 3            # macOS: deltas pequenos
        text.yview_scroll(int(round(notches * step)) or (1 if notches > 0 else -1), "pixels")
        return "break"

    for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        (widget or text).bind(sequence, wheel)


def try_in_console(app, code):
    """Copia um exemplo para a consola (o aluno carrega em Enter)."""
    if app.state != "idle":
        app.set_status(_("Wait for the program to finish before trying this."))
        return
    app.console._set_input(code)
    app.console.text.focus_set()
    app.set_status(_("Example copied to the console: press Enter."))


def hand_cursor(t, tag):
    t.tag_bind(tag, "<Enter>", lambda e: t.configure(cursor="hand2"))
    t.tag_bind(tag, "<Leave>", lambda e: t.configure(cursor="arrow"))


class HelpTab(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, style="Panel.TFrame")
        self.app = app
        self.text = document_text(self, app)
        self._build()
        self.text.configure(state="disabled")

    def _build(self):
        t = self.text
        for n, (kind, content) in enumerate(HELP.get(current_language(), HELP["en"])):
            if kind == "h1":
                t.insert("end", shortcut(content) + "\n", "h1")
            elif kind == "h2":
                t.insert("end", shortcut(content) + "\n", "h2")
            elif kind == "p":
                t.insert("end", shortcut(content) + "\n", "p")
            elif kind == "li":
                t.insert("end", "•\t" + shortcut(content) + "\n", "li")
            elif kind == "code":
                for line in content.split("\n"):
                    t.insert("end", "  " + line + "  \n", "code")
                t.insert("end", "\n", "code_gap")
            elif kind == "try":
                tag = f"try{n}"
                t.insert("end", "  " + content + "  ", ("code", "try", tag))
                t.insert("end", "   " + _("try it in the console") + "\n", ("try_hint",))
                t.tag_bind(tag, "<Button-1>", lambda e, c=content: try_in_console(self.app, c))
                hand_cursor(t, tag)
            elif kind == "keys":
                for key, what in content:
                    t.insert("end", " ", "keys")
                    t.insert("end", " " + table_keys(key) + " ", ("keys", "kbd"))
                    t.insert("end", "\t" + what + "\n", "keys")
            elif kind == "about":
                t.insert("end", diagnostic_info(self.app) + "\n", "about")
                button = ttk.Button(t, text=_("Copy information"), style="Link.TButton",
                                    command=self._copy_info)
                t.insert("end", "\n")
                t.window_create("end", window=button, padx=int(18 * self.app.ui_scale))
                about = ttk.Button(t, text=_("About") + " " + APP_NAME, style="Link.TButton",
                                   command=self.app.show_about)
                t.window_create("end", window=about)
                t.insert("end", "\n")

    def _copy_info(self):
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(diagnostic_info(self.app))
        self.app.set_status(_("Information copied. Paste it into your message when you ask for help."))


# --- src/worksheet_view.py ---
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import webbrowser



# Um programa no enunciado, como `ola.py`.
PROGRAM_NAME = re.compile(r"[\w-]+(?:/[\w-]+)*\.py")


class FichasTab(ttk.Frame):
    """As fichas do curso: a lista e, ao abrir uma, o enunciado
    com o botão «Começar» (cria a pasta e copia os ficheiros iniciais)."""

    def __init__(self, master, app):
        super().__init__(master, style="Panel.TFrame")
        self.app = app
        scale = app.ui_scale
        self.current = None          # caminho relativo da ficha aberta («semana04/t»)
        self.root_dir = None         # pasta com as fichas (local ou cópia descarregada)
        self._listing = None
        self.loading = False
        self.note = None             # aviso sobre a origem (sem rede, erro)
        self.images = []
        self._files = frozenset()    # os ficheiros iniciais da ficha aberta
        self._fetch = None
        self.answers = None          # FichaAnswers da ficha aberta
        self._save_id = None
        self._section = 0
        self._counts = {}
        self._tables = []            # (grelha, larguras naturais), para acompanhar a largura
        self._answers_boxes = []     # caixas de resposta, idem
        self._refit_id = None
        self._fitted_width = None
        bar = self.bar = ttk.Frame(self, style="Panel.TFrame",
                                   padding=(int(30 * scale), int(10 * scale), int(30 * scale), 0))
        bar.pack(side="top", fill="x")
        self.back_button = ttk.Button(bar, text="← " + _("All worksheets"),
                                      style="Link.TButton", command=lambda: self.show_list(reuse=True))
        self.start_button = ttk.Button(bar, text=" " + _("Start"), style="Run.TButton",
                                       image=app.icons["run_white"], compound="left",
                                       command=self.start)
        Tooltip(self.start_button, _("Create the folder of this worksheet in your course "
                                     "folder, with the initial files, and open it"))
        self.refresh_button = ttk.Button(bar, text=" " + _("Update"), style="Link.TButton",
                                         image=app.icons["restart"], compound="left",
                                         command=self.refresh)
        Tooltip(self.refresh_button, _("Look for new worksheets"))
        self.view_button = ttk.Button(bar, style="Link.TButton", compound="left",
                                      command=app.worksheet_pane.toggle)
        Tooltip(self.view_button, lambda: with_keys(self._view_label(), "side"))
        self.close_button = ttk.Button(bar, style="Tool.TButton", image=app.icons["close"],
                                       command=lambda: app.close_tab(self))
        Tooltip(self.close_button, with_keys(_("Close"), "close"))
        Tooltip(self.back_button, _("All worksheets"))
        self.text = document_text(self, app)
        # Sem margem interior em cima: o Tk não esconde lá os widgets embutidos
        # (o «Copiar» de um bloco que já saiu ficava a flutuar). O espaço fica na barra.
        self.text.configure(pady=int(2 * scale))
        self.text.bind("<Configure>", self._refit_tables, add=True)
        self._actions = {}
        self.text.tag_bind("action", "<Button-1>", self._activate)
        hand_cursor(self.text, "action")
        self.refresh()

    # -- origem das fichas ------------------------------------------------

    def refresh(self):
        """Lê as fichas da pasta local, ou descarrega o repositório (em fundo)."""
        self._listing = None
        source = fichas_source(self.app.config)
        url = fichas_zip_url(source) if source else None
        self.note = None
        if source and url is None:
            self.root_dir = os.path.abspath(os.path.expanduser(source))
            if not os.path.isdir(self.root_dir):
                self.note = _("The worksheets folder was not found: {path}").format(
                    path=self.root_dir)
            self.redraw()
            return
        cache = fichas_cache_dir()
        self.root_dir = cache if os.path.isdir(cache) else None
        if url and self._fetch is None:
            self.loading = True
            result = {}

            def work():
                try:
                    download_fichas(url)
                except Exception as exc:          # sem rede, URL errado, ZIP estragado
                    result["error"] = exc

            self._fetch = threading.Thread(target=work, daemon=True)
            self._fetch.start()
            self.after(150, self._wait_fetch, result)
        self.redraw()

    def _wait_fetch(self, result):
        if self._fetch is not None and self._fetch.is_alive():
            self.after(150, self._wait_fetch, result)
            return
        self._fetch = None
        self.loading = False
        self._listing = None
        cache = fichas_cache_dir()
        self.root_dir = cache if os.path.isdir(cache) else None
        if "error" in result:
            when = fichas_cache_time(cache) if self.root_dir else None
            if when:
                self.note = _("No connection: showing the worksheets saved on {date}.").format(
                    date=time.strftime("%d/%m/%Y %H:%M", time.localtime(when)))
            else:
                self.note = _("The worksheets could not be downloaded: {error}").format(
                    error=result["error"])
        if self.current is None:
            self.redraw()

    def redraw(self):
        if self.current is not None and self.root_dir and \
                os.path.isfile(self.ficha_path(self.current)):
            self.show_ficha(self.current)
        else:
            self.show_list()

    def ficha_folder(self, rel):
        return os.path.join(self.root_dir, *rel.split("/"))

    def ficha_path(self, rel):
        return ficha_markdown(self.ficha_folder(rel))

    def answers_path(self, rel):
        """Onde ficam as respostas: na pasta da ficha, dentro da pasta do curso
        (ou, sem pasta do curso, na pasta de dados do tpy)."""
        course = self.app.course_folder()
        if course:
            return os.path.join(course, *rel.split("/"), ANSWERS_FILE)
        return self._answers_fallback(rel)

    @staticmethod
    def _answers_fallback(rel):
        return os.path.join(data_dir(), "respostas", rel.replace("/", "__") + ".json")

    # -- desenho ------------------------------------------------------------

    def _activate(self, event):
        # Um só conjunto de eventos do Tk para todas as páginas.
        for tag in self.text.tag_names("current"):
            if tag in self._actions:
                return self._actions[tag](event)

    def _begin(self):
        t = self.text
        self._actions.clear()
        # Antes de apagar o texto, libertar também os comandos Python dos
        # campos embutidos. Depois de delete, o Tk já não os enumera.
        for child in t.winfo_children():
            child.destroy()
        t.configure(state="normal")
        t.delete("1.0", "end")
        for tag in t.tag_names():
            if tag.startswith(("try", "go", "url", "open:", "task", "copy", "details_")) and \
                    tag not in ("try", "try_hint", "task_box", "task_done"):
                t.tag_delete(tag)
        self.images = []
        self.answers = None
        self._tables = []
        self._answers_boxes = []
        self._fitted_width = None
        return t

    def _end(self):
        self.text.configure(state="disabled")
        self.text.yview_moveto(0)
        self.arrange_buttons()

    def _view_label(self):
        return _("Show in a tab") if self.app.worksheet_pane.split else _("Side by side")

    def arrange_buttons(self):
        side = self.app.worksheet_pane.split
        for button in self.bar.pack_slaves():
            button.pack_forget()
        if side:
            self.close_button.pack(side="right")
        if self.current is not None:
            self.start_button.pack(side="right", padx=2)
            self.back_button.pack(side="left")
        else:
            self.refresh_button.pack(side="right")
        self.view_button.pack(side="left", padx=2)
        self._align_bar()

    def _align_bar(self):
        """Os botões de cima ficam alinhados com a coluna de texto."""
        scale = self.app.ui_scale
        side = max(0, int(self.text.cget("padx")) - int(6 * scale))
        self.bar.configure(padding=(side, int(8 * scale), side, int(8 * scale)))
        width = (self.text.winfo_width() - 2 * side) / scale
        icon = "tab_book" if self.app.worksheet_pane.split else "layout_side"
        self.view_button.configure(image=self.app.icons[icon],
                                   text=" " + self._view_label() if width >= 365 else "")
        self.back_button.configure(text="← " + _("All worksheets") if width >= 485 else "←")
        self.start_button.configure(text=" " + _("Start") if width >= 245 else "")
        self.refresh_button.configure(text=" " + _("Update") if width >= 245 else "")

    def _embed(self, text, command):
        t = self.text
        button = ttk.Button(t, text=text, style="Link.TButton", command=command)
        t.window_create("end", window=button, padx=int(4 * self.app.ui_scale))
        return button

    def _started(self, course, rel):
        """As respostas contam mesmo quando o exercício é apenas de leitura."""
        target = os.path.join(course, *rel.split("/"))
        if FichaAnswers(os.path.join(target, ANSWERS_FILE)).values:
            return True
        source = self.ficha_folder(rel)
        for folder, dirs, names in os.walk(target):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in FICHA_IGNORED]
            for name in names:
                if name.startswith(".") or name.endswith((".novo", ".pyc")):
                    continue
                path = os.path.join(folder, name)
                if not _same_content(path, os.path.join(source, os.path.relpath(path, target))):
                    return True
        return False

    def _source_line(self):
        """Com as fichas numa pasta local: de onde vêm, com «Mudar…»
        (a «Pasta do curso» é outra coisa: onde fica o trabalho do aluno)."""
        source = fichas_source(self.app.config)
        if not source or fichas_zip_url(source) is not None:
            return
        t = self.text
        t.insert("end", _("Worksheets from:") + "  "
                 + folder_label(os.path.abspath(os.path.expanduser(source))), ("meta", "muted"))
        if os.environ.get("TPY_FICHAS"):
            t.insert("end", "  " + _("(set by the TPY_FICHAS variable)"), ("meta", "muted"))
        else:
            self._embed(_("Change…"), self.choose_local_source)
        t.insert("end", "\n", "meta")

    def _course_line(self, rel=None):
        """Onde fica o trabalho do aluno, com o botão para mudar a pasta do curso."""
        t = self.text
        course = self.app.course_folder()
        saved = self.app.config.get("course_folder")
        if course:
            if rel:
                target = os.path.join(course, *rel.split("/"))
                home = os.path.expanduser("~")
                if is_inside(target, home):
                    # Mais curto: «Documents/Python/semana04/t» em vez do caminho completo.
                    target = os.path.relpath(target, home)
                text = _("Your work for this worksheet goes to {folder}").format(folder=target)
            else:
                text = _("Course folder:") + "  " + folder_label(course)
            t.insert("end", text, ("meta", "muted"))
            self._embed(_("Change…"), self.change_course_folder)
        elif isinstance(saved, str) and os.path.isdir(saved) and self.app.inside_fichas(saved):
            t.insert("end", _("The course folder ({folder}) is inside the worksheets folder: "
                              "choose another one.").format(folder=saved), ("meta", "warn"))
            self._embed(_("Choose…"), self.change_course_folder)
        else:
            t.insert("end", _("You have not chosen the folder for your course work yet."),
                     "meta")
            self._embed(_("Choose…"), self.change_course_folder)
        t.insert("end", "\n", "meta")

    def show_list(self, reuse=False):
        if not self.leave_answers():
            return
        previous = self.current
        self.current = None
        t = self._begin()
        t.insert("end", _("Worksheets") + "\n", "h1")
        self._course_line()
        self._source_line()
        course = self.app.course_folder()
        if self.note:
            t.insert("end", self.note + "\n", ("p", "muted"))
        # Ao voltar, só a ficha aberta precisa de nova verificação. «Atualizar»
        # volta a ler os títulos e o estado de todas as pastas de trabalho.
        if reuse and self._listing and self._listing[0] == course:
            course, fichas, started = self._listing
            if course and previous:
                started[previous] = self._started(course, previous)
        else:
            fichas = list_fichas(self.root_dir)
            started = {rel: self._started(course, rel) for rel, title in fichas} if course else {}
            self._listing = (course, fichas, started)
        if not fichas:
            if self.loading:
                t.insert("end", _("Loading the worksheets…") + "\n", ("p", "muted"))
            elif not fichas_source(self.app.config):
                t.insert("end", _("Extract the ZIP. Choose the folder with the weeks, separate from your work.")
                         + "\n", "p")
                self._embed(_("Open worksheets folder…"), self.choose_local_source)
                t.insert("end", "\n", "p")
            elif not self.note:
                t.insert("end", _("No worksheets have been published yet.") + "\n", "p")
            self._end()
            return
        group = None
        for n, (rel, title) in enumerate(fichas):
            top = rel.split("/", 1)[0] if "/" in rel else ""
            if top != group:
                group = top
                if top:
                    t.insert("end", top + "\n", "h3")
            tag = f"go{n}"
            t.insert("end", "•\t", "entry")
            t.insert("end", title, ("entry", "link", "action", tag))
            t.insert("end", "   " + rel, ("entry", "muted"))
            if started.get(rel):
                t.insert("end", "   ✔ " + _("started"), ("entry", "done"))
            t.insert("end", "\n", "entry")
            self._actions[tag] = lambda e, r=rel: self.show_ficha(r)
        self._end()

    def show_ficha(self, rel):
        if not self.leave_answers():
            return
        path = self.ficha_path(rel)
        try:
            source = read_worksheet(path)
        except OSError as exc:
            self.note = str(exc)
            self.show_list()
            return
        self.current = rel
        t = self._begin()
        self.answers = FichaAnswers(self.answers_path(rel), self._answers_fallback(rel), source)
        if self.answers.dirty:
            self.save_answers()
        folder = self.ficha_folder(rel)
        files = ficha_files(folder)
        self._files = frozenset(files)
        self._course_line(rel)
        if files:
            before, after = _("Files: {files}").split("{files}")
            t.insert("end", before, ("meta", "muted"))
            for k, name in enumerate(files):
                t.insert("end", ", " if k else "", ("meta", "muted"))
                t.insert("end", name, ("meta", "muted") + (
                    ("file_link",) + self._file_tags(name) if self._is_file(name) else ()))
            t.insert("end", after + "\n", ("meta", "muted"))
        t.insert("end", "\n", "code_gap")
        self.render(parse_markdown(source), folder)
        self._end()

    def rerender(self):
        """Volta a desenhar a ficha aberta (por exemplo, depois do zoom)."""
        self._align_bar()
        if self.current is None:
            return
        position = self.text.yview()[0]
        self.show_ficha(self.current)
        self.text.yview_moveto(position)

    # Respostas do aluno: a chave de cada campo é «tipo:secção:número» (a secção é
    # o número do título ## onde está). answer_fields calcula as mesmas chaves a
    # partir do enunciado, para as respostas acompanharem as perguntas quando o
    # autor o altera.

    def _key(self, kind):
        self._counts[kind] = self._counts.get(kind, 0) + 1
        return f"{kind}:{self._section}:{self._counts[kind]}"

    def save_answers(self):
        if self.answers is None or self.answers.save():
            return True
        self.app.set_status(_("The answers could not be saved.") + " " + self.answers.path)
        return False

    def leave_answers(self):
        """Só destruir a ficha após gravar ou descartar explicitamente."""
        if self._save_id is not None:
            self.after_cancel(self._save_id)
            self._save_id = None
        while not self.save_answers():
            if self.answers.conflicts:
                choice = show_dialog(
                    self.app.root, _("Worksheets"),
                    _("Another window changed the same answers. Replace those changes?"),
                    detail=self.answers.path,
                    buttons=((_("Cancel"), None, "Tool.TButton"),
                             (_("Discard"), False, "Tool.TButton"),
                             (_("Replace"), True, "Danger.TButton")), default=0)
                if choice is None:
                    return False
                if not choice:
                    self.answers.dirty = False
                    break
                self.answers.accept_local_edits()
                continue
            choice = dialogs.askyesnocancel(
                _("Worksheets"), _("The answers could not be saved.") + "\n\n" + self.answers.path,
                parent=self.app.root, no=_("Discard"))
            if choice is None:
                return False
            if not choice:
                self.answers.dirty = False
                break
        return True

    def _changed(self):
        """Guarda as respostas pouco depois da última alteração."""
        if self._save_id is not None:
            self.after_cancel(self._save_id)
        self._save_id = self.after(600, self._save_now)

    def _save_now(self):
        self._save_id = None
        self.save_answers()

    def _scroll_with(self, widget):
        """A roda do rato sobre um campo continua a deslocar a ficha."""
        smooth_wheel(self.text, self.app.ui_scale, widget)

    def _entry(self, master, key, width, font):
        """Campo de uma linha para o aluno preencher (guardado em ``key``)."""
        T = THEME
        var = tk.StringVar(master, value=self.answers.get(key, ""))
        entry = tk.Entry(master, textvariable=var, width=width, font=font,
                         background=COLORS["hint_bg"], foreground=T["text"],
                         insertbackground=T["text"], relief="flat", highlightthickness=1,
                         highlightbackground=T["border"], highlightcolor=T["accent"],
                         selectbackground=COLORS["select"], selectforeground=T["text"])
        entry._var = var

        def changed(*_args):
            self.answers.set(key, var.get())
            self._changed()

        trace = var.trace_add("write", changed)
        entry.bind("<Destroy>", lambda e: var.trace_remove("write", trace))
        self._scroll_with(entry)
        return entry

    def _math_tags(self):
        """Estilos das fórmulas no meio do texto (com índices)."""
        t = self.text
        fonts = self.app.help_fonts
        size = abs(int(fonts["math"].cget("size")))
        t.tag_configure("math_mr", font=fonts["math"])
        t.tag_configure("math_mi", font=fonts["math_italic"])
        for pos, offset in (("_sub", -0.25), ("_sup", 0.4)):
            t.tag_configure("math_mr" + pos, font=fonts["math_small"],
                            offset=f"{offset * size:.1f}p")
            t.tag_configure("math_mi" + pos, font=fonts["math_small_italic"],
                            offset=f"{offset * size:.1f}p")

    def _is_file(self, text):
        """``text`` é um ficheiro da ficha, ou um programa que o aluno vai criar? Um nome
        como random.py não conta: esconderia o módulo do Python."""
        if text in self._files:
            return os.path.splitext(text)[1].lower() in TEXT_EXTENSIONS
        return bool(PROGRAM_NAME.fullmatch(text)) and \
            text[:-3] not in sys.stdlib_module_names

    def _file_tags(self, name):
        """As etiquetas que abrem o ficheiro ``name`` com um clique."""
        tag = "open:" + name
        self._actions[tag] = lambda e: self.open_worksheet_file(name)
        return "action", tag

    def _inline(self, content, tags, *, fields=True):
        t = self.text
        for piece, style in parse_inline(content):
            extra = ()
            if style in ("b", "i"):
                extra = (style,)
            elif style == "code":
                extra = ("file",) + self._file_tags(piece) if self._is_file(piece) else ("icode",)
            elif isinstance(style, tuple) and style[0] == "math":
                for text, math_style in tex_spans(style[1]):
                    t.insert("end", text, tags + ("math_" + math_style,))
                continue
            elif isinstance(style, tuple) and style[0] == "blank":
                if self.answers is None or not fields:
                    t.insert("end", piece, tags)
                    continue
                entry = self._entry(t, self._key("blank"), min(40, max(6, style[1])),
                                    self.app.help_fonts["body"])
                t.window_create("end", window=entry, align="center")
                continue
            elif isinstance(style, tuple):
                url = style[1]
                tag = f"url{len(t.tag_names())}"
                extra = ("link", tag)
                if re.match(r"https?://", url):
                    extra += ("action",)
                    self._actions[tag] = lambda e, u=url: webbrowser.open(u)
            t.insert("end", piece, tags + extra)

    def render(self, blocks, folder):
        t = self.text
        width = self._table_width()
        self._section = 0
        self._counts = {}
        self._math_tags()
        tables = 0
        for n, block in enumerate(blocks):
            kind = block[0]
            if kind in ("h1", "h2", "h3"):
                if kind == "h2":
                    self._section += 1
                    self._counts = {}
                code = self._line_start(block[1], (kind,))
                self._inline(block[1], (kind,))
                self._line_end((kind,), code)
            elif kind == "p":
                code = self._line_start(block[1], ("p",))
                self._inline(block[1], ("p",))
                self._line_end(("p",), code)
            elif kind == "li":
                _kind, content, level, marker = block
                tags = self._item_tags(level, blocks, n)
                code = self._line_start(content, tags)
                t.insert("end", (marker or ("•" if level == 0 else "◦")) + "\t", tags)
                self._inline(content, tags)
                self._line_end(tags, code)
            elif kind == "task":
                self._task(block, self._item_tags(block[2], blocks, n))
            elif kind == "code":
                self._code(block, n)
            elif kind == "details":
                self._details(block, str(n))
            elif kind == "note":
                for part in block[1]:
                    self._inline(part, ("note",))
                    t.insert("end", "\n", "note")
                t.insert("end", "\n", "code_gap")
            elif kind == "table":
                tables += 1
                self._table(block[1], tables)
            elif kind == "math":
                self._display_math(block[1])
            elif kind == "answer":
                self._answer_box(block[1])
            elif kind == "image":
                self._image(os.path.join(folder, *block[1].split("/")), block[2], width)
            elif kind == "hr":
                t.insert("end", "\n", "code_gap")

    # O fundo do `código` ocupa a altura toda da linha, incluindo o espaço
    # antes e depois do parágrafo (spacing1/spacing3): numa linha com código,
    # esse espaço passa para linhas vazias finas, sem fundo.

    @staticmethod
    def _item_tags(level, blocks, n):
        """Etiquetas de um item de lista; o último leva o espaço de um parágrafo."""
        tags = ("li", f"li{min(level, 2)}") if level else ("li",)
        last = n + 1 >= len(blocks) or blocks[n + 1][0] not in ("li", "task")
        return tags + (("li_end",) if last else ())

    def _space(self, tags, option):
        """Valor de ``option`` (spacing1, spacing3) na etiqueta que manda."""
        for tag in reversed(tags):
            value = self.text.tag_cget(tag, option)
            if value not in ("", None):
                return value
        return 0

    def _line_start(self, content, tags):
        """Prepara uma linha de texto: devolve se tem `código` e, nesse caso,
        põe antes o espaço que ``tags`` deixa acima da linha."""
        if not any(style == "code" for _piece, style in parse_inline(content)):
            return False
        self._gap(self._space(tags, "spacing1"))
        return True

    def _line_end(self, tags, code):
        """Termina a linha começada com ``_line_start``."""
        t = self.text
        if not code:
            t.insert("end", "\n", tags)
            return
        start = t.index("end-1c linestart")
        t.insert("end", "\n", tags)
        t.tag_add("flush", start, "end-1c")
        self._gap(self._space(tags, "spacing3"))

    def _gap(self, pixels):
        """Linha vazia com ``pixels`` de altura."""
        t = self.text
        pixels = int(t.winfo_fpixels(pixels or 0))
        if pixels <= 0:
            return
        font = self.app.gap_font
        tag = f"gap{pixels}"
        if tag not in t.tag_names():
            t.tag_configure(tag, font=font, spacing1=0, spacing2=0, spacing3=max(
                0, pixels - font.metrics("linespace")))
        t.tag_configure("flush", spacing1=0, spacing3=0)
        t.tag_raise("flush")
        t.insert("end", "\n", tag)

    def _window(self, widget, tags):
        """Põe ``widget`` numa linha própria, com o estilo ``tags`` (margens,
        alinhamento): a etiqueta tem de estar no próprio widget embutido."""
        t = self.text
        start = t.index("end-1c")
        t.window_create("end", window=widget)
        t.insert("end", "\n", tags)
        t.tag_add(tags if isinstance(tags, str) else tags[0], start, "end-1c")
        if not isinstance(tags, str):
            for tag in tags[1:]:
                t.tag_add(tag, start, "end-1c")

    def _details(self, block, ident):
        """Ajuda de leitura opcional. Abrir ou fechar não recria os campos."""
        t = self.text
        _, label, body = block
        tag = "details_" + ident
        button = ttk.Button(t, text="+ " + label, style="Link.TButton")
        self._scroll_with(button)
        self._window(button, "li")
        start = t.index("end-1c")
        for i, part in enumerate(body):
            child = f"{ident}_{i}"
            if part[0] == "details":
                self._details(part, child)
            elif part[0] == "code":
                self._code(part, child)
            else:
                self._inline(part[1], ("note",), fields=False)
                t.insert("end", "\n", "note")
        t.insert("end", "\n", "code_gap")
        # A etiqueta exterior tem prioridade sobre as interiores quando
        # fechada. Aberta, deixa cada bloco interior decidir a visibilidade.
        t.tag_configure(tag, elide=True)
        t.tag_add(tag, start, "end-1c")

        def toggle():
            opening = bool(t.tag_cget(tag, "elide"))
            t.tag_configure(tag, elide="" if opening else True)
            button.configure(text=("− " if opening else "+ ") + label)

        button.configure(command=toggle)

    def _task(self, block, tags):
        """Caixa que o aluno marca com um clique (☐ / ☑)."""
        t = self.text
        _kind, content, _level, default = block
        key = self._key("task")
        checked = bool(self.answers.get(key, default))
        tag = f"task{len(self._counts)}_{key}"
        code = self._line_start(content, tags)
        t.insert("end", ("☑" if checked else "☐"),
                 tags + ("task_box", "action", tag) + (("task_done",) if checked else ()))
        t.insert("end", "\t", tags)
        self._inline(content, tags)
        self._line_end(tags, code)

        def toggle(event=None):
            value = not bool(self.answers.get(key, default))
            self.answers.set(key, value)
            self._changed()
            start, end = t.tag_ranges(tag)[:2]
            all_tags = [x for x in t.tag_names(start) if x != "task_done"]
            t.configure(state="normal")
            t.delete(start, end)
            t.insert(start, "☑" if value else "☐",
                     tuple(all_tags) + (("task_done",) if value else ()))
            t.configure(state="disabled")
            return "break"

        self._actions[tag] = toggle

    def _code(self, block, n):
        t = self.text
        code = block[1]
        # Botão «Copiar», à direita, na primeira linha do bloco.
        T = THEME
        copy = tk.Label(t, text=_("Copy"), cursor="hand2", background=T["code_bg"],
                        foreground=T["accent"], font=self.app.help_fonts["small"],
                        padx=int(6 * self.app.ui_scale))

        def do_copy(event=None):
            t.clipboard_clear()
            t.clipboard_append(code)
            copy.configure(text="✓ " + _("Copied"))
            self.app.set_status(_("Code copied: paste it in the editor with Ctrl+V."))
            self.after(1500, lambda: copy.winfo_exists() and copy.configure(text=_("Copy")))

        copy.bind("<Button-1>", do_copy)
        Tooltip(copy, _("Copy the code"))
        self._scroll_with(copy)
        self._window(copy, ("code", "code_tools"))
        for k, line in enumerate(code.split("\n")):
            if line.startswith(">>> "):
                tag = f"try{n}_{k}"
                t.insert("end", "  " + line + "  ", ("code", "try", "action", tag))
                t.insert("end", "\n", "code")
                self._actions[tag] = lambda e, c=line[4:]: try_in_console(self.app, c)
            else:
                t.insert("end", "  " + line + "  \n", "code")
        t.insert("end", "\n", "code_gap")

    def _display_math(self, source):
        t = self.text
        T = THEME
        size = abs(int(self.app.help_fonts["math"].cget("size"))) * 1.12
        canvas = math_canvas(t, source, size, T["text"], T["panel"])
        if canvas is None:
            for text, math_style in tex_spans(source):
                t.insert("end", text, ("math_block", "math_" + math_style))
            t.insert("end", "\n", "math_block")
            return
        self._scroll_with(canvas)
        self._window(canvas, "math_block")

    def _answer_box(self, rows):
        """Caixa de resposta (uma linha só com «___» no enunciado)."""
        t = self.text
        T = THEME
        key = self._key("answer")
        font = self.app.help_fonts["body"]
        box = tk.Text(t, height=max(2, rows + 1), width=self._answer_chars(), wrap="word",
                      font=font, undo=True, background=COLORS["hint_bg"],
                      foreground=T["text"], insertbackground=T["text"], relief="flat",
                      highlightthickness=1, highlightbackground=T["border"],
                      highlightcolor=T["accent"], padx=6, pady=4,
                      selectbackground=COLORS["select"], selectforeground=T["text"])
        box.insert("1.0", self.answers.get(key, ""))
        box.edit_modified(False)

        def changed(event=None):
            if box.edit_modified():
                self.answers.set(key, box.get("1.0", "end-1c"))
                box.edit_modified(False)
                self._changed()

        box.bind("<<Modified>>", changed)
        self._answers_boxes.append(box)
        self._scroll_with(box)
        self._window(box, "answer")

    def _answer_chars(self):
        """Largura de uma caixa de resposta (em carateres): a da coluna."""
        font = self.app.help_fonts["body"]
        return max(20, (self._table_width() - 16) // max(1, font.measure("0")))

    def _table(self, rows, number):
        """Tabela com grelha, da largura da ficha; as células vazias do corpo são
        campos para preencher e as outras têm texto que se pode selecionar."""
        t = self.text
        T = THEME
        fonts = self.app.help_fonts
        scale = self.app.ui_scale
        columns = max(len(row) for row in rows)
        rows = [row + [""] * (columns - len(row)) for row in rows]
        grid = tk.Frame(t, background=T["border"], padx=1, pady=1)
        self._scroll_with(grid)
        natural = [0] * columns
        pad = int(8 * scale)
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                head = r == 0
                stripped = cell.strip()
                place = {"row": r, "column": c, "sticky": "nsew",
                         "padx": (0 if c == 0 else 1, 0), "pady": (0 if r == 0 else 1, 0)}
                if not head and (not stripped or re.fullmatch(r"_{3,}", stripped)):
                    key = f"cell:{self._section}:{number}:{r}:{c}"
                    widget = self._entry(grid, key, 4, fonts["body"])
                    widget.configure(highlightthickness=0)
                    widget.grid(ipady=int(3 * scale), **place)
                    header = fonts["bold"].measure(strip_markdown(rows[0][c]))
                    natural[c] = max(natural[c], header + 2 * pad,
                                     fonts["body"].measure("0" * 12))
                    continue
                widget, width = self._cell_text(grid, cell, head)
                widget.grid(**place)
                natural[c] = max(natural[c], width + 2 * pad + 4)
        self._tables.append((grid, natural))
        self._fit_table(grid, natural)
        self._window(grid, "table")

    def _cell_text(self, master, content, head):
        """Uma célula: texto só de leitura (selecionável), com `código`, negrito e
        fórmulas. Devolve o widget e a largura do texto numa só linha."""
        T = THEME
        fonts = self.app.help_fonts
        scale = self.app.ui_scale
        base = fonts["bold"] if head else fonts["body"]
        cell = tk.Text(master, wrap="word", width=1, height=1, font=base,
                       background=T["panel_alt"] if head else T["panel"],
                       foreground=T["text"], relief="flat", borderwidth=0,
                       highlightthickness=0, padx=int(8 * scale), pady=int(3 * scale),
                       cursor="xterm", insertwidth=0, takefocus=0, spacing1=0, spacing3=0,
                       selectbackground=COLORS["select"], selectforeground=T["text"],
                       inactiveselectbackground=COLORS["select"])
        cell.tag_configure("b", font=fonts["bold"])
        cell.tag_configure("i", font=fonts["italic"])
        cell.tag_configure("code", font=fonts["mono_bold" if head else "mono"])
        cell.tag_configure("file", font=fonts["mono_bold" if head else "mono"],
                           foreground=T["accent"], background=T["accent_soft"])
        size = abs(int(fonts["math"].cget("size")))
        for name, font in (("mr", "math"), ("mi", "math_italic")):
            cell.tag_configure("math_" + name, font=fonts[font])
            for pos, offset in (("_sub", -0.25), ("_sup", 0.4)):
                small = "math_small_italic" if name == "mi" else "math_small"
                cell.tag_configure("math_" + name + pos, font=fonts[small],
                                   offset=f"{offset * size:.1f}p")
        width = 0
        for piece, style in parse_inline(content.strip()):
            if isinstance(style, tuple) and style[0] == "math":
                for text, math_style in tex_spans(style[1]):
                    tag = "math_" + math_style
                    cell.insert("end", text, tag)
                    width += fonts["math_small" if "_s" in math_style else "math"].measure(text)
                continue
            tag = {"b": "b", "i": "i", "code": "code"}.get(style, "") if isinstance(
                style, str) else ""
            font = {"b": fonts["bold"], "i": fonts["italic"],
                    "code": fonts["mono_bold" if head else "mono"]}.get(tag, base)
            cell.insert("end", piece, "file" if tag == "code" and self._is_file(piece)
                        else tag or ())
            width += font.measure(piece)
        cell.configure(state="disabled")
        if cell.tag_ranges("file"):
            cell.tag_bind("file", "<Enter>", lambda e: cell.configure(cursor="hand2"))
            cell.tag_bind("file", "<Leave>", lambda e: cell.configure(cursor="xterm"))

            def open_cell(event):
                span = cell.tag_prevrange("file", "current + 1c")
                if span and not cell.tag_ranges("sel"):
                    self.open_worksheet_file(cell.get(*span))

            cell.tag_bind("file", "<ButtonRelease-1>", open_cell)
        # Um clique simples prepara a expressão na consola. Arrastar continua
        # a selecionar texto, sem substituir o que está a ser escrito.
        if not head and cell.tag_ranges("code"):
            cell.tag_configure("code", foreground=T["accent"])
            cell.tag_bind("code", "<Enter>", lambda e: cell.configure(cursor="hand2"))
            cell.tag_bind("code", "<Leave>", lambda e: cell.configure(cursor="xterm"))

            def try_cell(event):
                if cell.tag_ranges("sel"):
                    return
                span = cell.tag_prevrange("code", "current + 1c")
                if span:
                    try_in_console(self.app, cell.get(*span))

            cell.tag_bind("code", "<ButtonRelease-1>", try_cell)
        # Selecionar com o rato e copiar com Ctrl+C.
        cell.bind("<Button-1>", lambda e: cell.focus_set(), add=True)
        cell.bind("<Configure>", lambda e: self._fit_cell_height(cell))
        self._scroll_with(cell)
        return cell, width

    @staticmethod
    def _fit_cell_height(cell):
        """A altura da célula acompanha o número de linhas do texto (com quebras)."""
        try:
            lines = int(cell.tk.call(cell._w, "count", "-displaylines", "1.0", "end-1c")) + 1
        except (tk.TclError, ValueError):
            return
        if int(cell.cget("height")) != max(1, lines):
            cell.configure(height=max(1, lines))

    def _table_width(self):
        """Largura disponível para uma tabela (a do texto, sem margens)."""
        t = self.text
        width = t.winfo_width() - 2 * int(t.cget("padx"))
        if t.winfo_width() <= 1:
            width = document_column(t, self.app)
        return max(120, width - 8)

    def _fit_table(self, grid, natural):
        """Reparte a largura da ficha pelas colunas, na proporção do conteúdo."""
        available = self._table_width() - (len(natural) + 1)
        total = sum(natural) or 1
        # Reservar o mínimo antes de repartir o resto. Impor o mínimo no
        # fim empurrava as últimas colunas para fora de uma ficha estreita.
        minimum = min(int(60 * self.app.ui_scale), available // len(natural))
        extra = available - minimum * len(natural)
        for c, size in enumerate(natural):
            grid.columnconfigure(c, minsize=minimum + int(extra * size / total), weight=0)

    def _refit_tables(self, event=None):
        self._align_bar()
        if self._refit_id is not None:
            self.after_cancel(self._refit_id)
        self._refit_id = self.after(80, self._refit_now)

    def _refit_now(self):
        self._refit_id = None
        width = self._table_width()
        if width == self._fitted_width:
            return
        self._fitted_width = width
        for grid, natural in self._tables:
            if grid.winfo_exists():
                self._fit_table(grid, natural)
        for i, (name, original, shown, factor) in enumerate(self.images):
            new_factor = -(-original.width() // width)
            if new_factor != factor:
                resized = original if new_factor == 1 else original.subsample(new_factor)
                self.text.image_configure(name, image=resized)
                self.images[i] = (name, original, resized, new_factor)
        chars = self._answer_chars()
        for box in self._answers_boxes:
            if box.winfo_exists():
                box.configure(width=chars)

    def _image(self, path, alt, width):
        t = self.text
        try:
            image = tk.PhotoImage(master=t, file=path)
        except (tk.TclError, OSError):
            t.insert("end", "[" + (alt or os.path.basename(path)) + "]\n", ("p", "muted"))
            return
        factor = -(-image.width() // width) if image.width() > width else 1
        shown = image.subsample(factor) if factor > 1 else image
        name = t.image_create("end", image=shown)
        self.images.append((name, image, shown, factor))
        t.insert("end", "\n", "image")

    # -- ações -------------------------------------------------------------

    def change_course_folder(self):
        if not self.leave_answers():
            return
        if self.app.choose_course_folder(force=True):
            self.redraw()
            self.save_answers()

    def choose_local_source(self):
        if not self.leave_answers():
            return
        source = fichas_source(self.app.config)
        local = source and fichas_zip_url(source) is None
        path = ask_directory(self.app.root, _("Folder with the worksheets"),
                             initialdir=os.path.expanduser(source) if local else self.app.folder)
        if path:
            self.app.config["fichas_source"] = os.path.abspath(path)
            self.app.save_settings()
            self.current = None             # a lista das fichas da pasta nova
            self.refresh()

    def open_worksheet_file(self, name, ask=None):
        """Um clique no nome de um ficheiro abre-o. Se for preciso, começa a ficha."""
        rel, app = self.current, self.app
        if rel is None:
            return
        given = os.path.isfile(os.path.join(self.ficha_folder(rel), *name.split("/")))

        def path():
            course = app.course_folder()
            return course and os.path.join(course, *rel.split("/"), *name.split("/"))

        if not path() or not os.path.isfile(path()) and (
                given or not os.path.isdir(os.path.dirname(path()))):
            self.start()
            if not path() or not os.path.isdir(os.path.dirname(path())):
                return                             # o aluno cancelou
        target = path()
        if not os.path.isfile(target):
            if given:
                return
            ask = ask or (lambda: show_dialog(
                app.root, _("Worksheets"), _("{name} does not exist yet. Create it?").format(
                    name=name), icon="question",
                buttons=((_("Cancel"), False, "Tool.TButton"),
                         (_("Create file"), True, "Run.TButton")), default=1, cancel=False))
            if not ask():
                return
            try:
                with open(target, "x", encoding="utf-8"):
                    pass
            except OSError as exc:
                dialogs.showerror(_("New file"), str(exc), parent=app.root)
                return
            app.file_tree.refresh()
        tab = app.open_file(target)
        if tab is not None:
            app.file_tree.reveal(target)
            tab.text.focus_set()

    def start(self, ask=None):
        """Cria <pasta do curso>/<ficha>, copia os ficheiros iniciais que faltam, fecha
        os ficheiros de outras pastas e abre o programa do primeiro exercício.

        Nunca escreve por cima do trabalho do aluno. A exceção são os testes
        que o autor corrigiu depois: pergunta antes, e a versão antiga fica
        nas versões anteriores do ficheiro."""
        app = self.app
        if self.current is None:
            return
        rel = self.current
        folder = self.ficha_folder(rel)
        saved = app.config.get("course_folder")
        if app.course_folder() is None and isinstance(saved, str) and app.inside_fichas(saved):
            app.warn_course_inside_fichas(saved)
            course = app.choose_course_folder(force=True)
        else:
            course = app.course_folder() or app.choose_course_folder()
        if not course:
            return
        # A ficha pode ter sido aberta antes de escolher a pasta do curso.
        if self.answers.path != self.answers_path(rel):
            if not self.leave_answers():
                return
            self.show_ficha(rel)
            if not self.save_answers():
                return
        target = os.path.join(course, *rel.split("/"))
        # Os ficheiros de outras fichas saem do caminho. Pergunta por todos
        # antes de mexer em alguma coisa: ao cancelar, fica tudo como estava.
        previous = [tab for path, tab in app.tabs.items() if not is_inside(path, target)]
        if not all(app._confirm_close(tab) for tab in previous):
            return
        new, same, changed = plan_ficha(folder, target)
        # Quem estuda altera os próprios testes. Só uma nova distribuição
        # justifica propor a atualização. Sem base conhecida, preservar ambos.
        versions = app.config.setdefault("worksheet_tests", {}).setdefault(target, {})
        tests, separate, stamps = [], [], {}
        try:
            for name in new + same + changed:
                if not is_test_file(name):
                    continue
                stamp = stamps[name] = file_stamp(os.path.join(folder, name))
                if name not in changed or stamp == versions.get(name):
                    continue
                mine = os.path.join(target, name)
                tab = app.tabs.get(mine)
                if tab:
                    tab.refresh_now()
                if (not app.keep_history or (tab and tab.dirty)
                        or file_stamp(mine) != versions.get(name)):
                    separate.append(name)
                else:
                    tests.append(name)
        except OSError as exc:
            dialogs.showerror(_("Worksheets"), str(exc), parent=app.root)
            return
        replace = []
        if tests:
            ask = ask or (lambda title, message, detail: ask_choice(
                app.root, title, message, detail,
                yes=_("Replace"), no=_("Keep mine")))
            if ask(_("Updated tests"),
                   _n("There is a new version of the test file {names}. Replace yours?",
                      "There are new versions of the test files {names}. Replace yours?",
                      len(tests), names=", ".join(tests)),
                   _("Your current version stays in \"Previous versions…\" "
                     "(right-click the tab).")):
                replace = tests
        try:
            os.makedirs(target, exist_ok=True)
            for f in replace:
                mine = os.path.join(target, *f.split("/"))
                tab = app.tabs.get(mine)
                if tab is not None:
                    tab.refresh_now()
                    if tab.dirty:
                        return
                if file_stamp(mine) != versions[f]:
                    return
                with open(mine, "rb") as old:
                    text, _encoding = decode_source(old.read())
                if app.keep_history:
                    save_version(mine, text.replace("\r\n", "\n"))
            copy_ficha_files(folder, target, new)
            for name in replace:
                with open(os.path.join(folder, name), "rb") as source:
                    atomic_write(os.path.join(target, name), source.read())
            for name in separate:
                mine = os.path.join(target, name)
                with tempfile.NamedTemporaryFile(dir=os.path.dirname(mine),
                        prefix=os.path.basename(mine) + ".", suffix=".novo", delete=False) as copy:
                    with open(os.path.join(folder, name), "rb") as source:
                        shutil.copyfileobj(source, copy)
                app.console.separator(_("New tests saved separately in {path}. Your file was kept.")
                                      .format(path=copy.name), kind="info")
            for name in new + same + replace + separate:
                if name in stamps:
                    versions[name] = stamps[name]
            if stamps:
                app.save_settings()
        except OSError as exc:
            dialogs.showerror(_("Worksheets"),
                              _("The files could not be copied:\n{error}").format(error=exc),
                              parent=app.root)
            return
        files = [f for f in new + same + changed if f.endswith(".py")]
        work = worksheet_folders(files)[0]
        working_dir = os.path.normpath(os.path.join(target, work))
        if os.path.normcase(working_dir) != os.path.normcase(app.folder or ""):
            app.set_folder(working_dir, show=course)
        else:
            app.file_tree.refresh()
            app.file_tree.reveal(working_dir)
        files.sort(key=lambda f: (os.path.dirname(f) != work, is_test_file(f),
                                  exercise_number(os.path.join(folder, f)), f))
        for name in replace:
            tab = app.tabs.get(os.path.join(target, name))
            if tab:
                tab.reload_if_changed()
        for tab in previous:
            app.close_tab(tab, ask=False)          # já perguntou
        primary = next((name for name in files if os.path.dirname(name) == work
                        and not is_test_file(name)), None)
        if primary:
            app.open_file(os.path.join(target, primary))
        app.file_tree.open_folder(working_dir, primary and os.path.join(target, primary))
        app.console.separator(_n("Worksheet ready in {folder}: {n} new file.",
                                 "Worksheet ready in {folder}: {n} new files.",
                                 len(new), folder=target), kind="info")
        # Se não mudámos de pasta, não chega outro evento «ready» depois da faixa.
        if app.state == "idle":
            app.console.prompt(continuation=bool(app.console.buffer))


# --- src/worksheet_pane.py ---
class WorksheetPane(ttk.Panedwindow):
    """O mesmo formulário pode estar no separador ou ao lado do editor.

    A ficha é filha deste painel, antepassado comum aos dois gestores de
    geometria. Mudá-la de sítio não recria campos, imagens nem temporizadores.
    """

    def __init__(self, master, app):
        super().__init__(master, orient="horizontal")
        self.app = app
        self.bind("<Configure>", self.arrange)
        self.bind("<ButtonRelease-1>", self._remember_width)

    @property
    def split(self):
        return len(self.panes()) == 2

    def active(self):
        page = self.app.fichas_tab
        if page is None:
            return False
        if not self.split:
            return self.app.notebook.select() == str(page)
        focus = self.focus_get()
        return focus is page or str(focus).startswith(str(page) + ".")

    def toggle(self):
        self.app.config["worksheet_side"] = not self.split
        self.app.show_fichas()
        if self.app.config["worksheet_side"] and not self.split:
            self.app.set_status(_("Widen the window to see worksheets beside the editor."))

    def _limits(self):
        # Deixar espaço para o programa, mesmo com as variáveis à direita.
        scale = self.app.ui_scale
        minimum = int(280 * scale)
        left = EDITOR_MIN_WIDTH
        if len(self.app.work_pane.panes()) > 1:
            left += EXPLORER_MIN_WIDTH
        return minimum, self.winfo_width() - int(left * scale) - 12

    def _remember_width(self, event):
        if self.split:
            minimum, maximum = self._limits()
            width = self.winfo_width() - self.sashpos(0)
            self.app.config["worksheet_width"] = max(minimum, min(width, maximum))
            self.arrange()

    def arrange(self, event=None):
        app = self.app
        page = app.fichas_tab
        if page is None:
            return
        nb = app.notebook
        minimum, maximum = self._limits()
        side = app.config.get("worksheet_side", True) and maximum >= minimum
        if side and not self.split:
            if str(page) in nb.tabs():
                # O ttk escolheria o vizinho da ficha, que pode ser outro programa.
                if nb.select() == str(page) and app.last_editor is not None:
                    nb.select(app.last_editor)
                nb.forget(page)
            self.add(page, weight=0)
            page.lift()
            page.arrange_buttons()
            app._update_welcome()
        elif not side and str(page) not in nb.tabs():
            selected = self.active()
            if self.split:
                self.forget(page)
            nb.add(page, text=" " + _("Worksheets") + " ",
                   image=app.icons["tab_book"], compound="left")
            if selected:
                nb.select(page)
            page.arrange_buttons()
            app._update_welcome()
        if side:
            width = app.config.get("worksheet_width")
            if not isinstance(width, int):
                width = round(self.winfo_width() * 0.45)
            self.sashpos(0, self.winfo_width() - max(minimum, min(width, maximum)))


# --- src/app.py ---
import builtins
import contextlib
import difflib
import gc
import keyword
import os
import queue
import re
import shutil
import sys
import tempfile
import time
import webbrowser



# -- aplicação --------------------------------------------------------------

# Os painéis com zoom próprio. "text" são as fichas e a ajuda. Os desenhos das variáveis
# (ZoomCanvas) têm o seu. Em pontos acima e abaixo do tamanho normal.
ZOOM_PANELS = ("editor", "console", "text", "explorer", "variables")
ZOOM_MIN, ZOOM_MAX = -4, 20


class App:
    def __init__(self, root, folder=None):
        self.root = root
        self.config = load_config()
        self._config_base = copy_json(self.config)
        self.backend = Backend()
        # Objetos Tk (fontes, imagens) só podem ser libertados na thread
        # principal: se o recolector de ciclos corresse numa thread de leitura,
        # o __del__ ficaria à espera do Tcl e a leitura do processo auxiliar
        # parava. A recolha de ciclos passa a ser feita em _poll().
        self._gc_was_enabled = gc.isenabled()
        gc.disable()
        self._next_gc = time.monotonic() + GC_INTERVAL_S
        self.state = "starting"       # starting | idle | busy
        self._stop_id = None
        self.waiting_input = False
        self.typeahead = []
        self.job = None              # pytest, pip ou venv a correr (Job)
        self.keep_history = self.config.get("history", True) is not False
        self.autocomplete = self.config.get("autocomplete", True) is not False
        self._completion_id = 0
        self._completion_show = None
        self._idle_callbacks = []
        self.env = PythonEnv("base", python_executable())
        self.job_kind = None
        self.job_output = []
        self.job_on_done = None
        self.exec_id = 0
        self.quick_deaths = 0
        self.expected_restart = False
        self.tabs = {}
        self.python_version = sys.version.split()[0]

        self.ui_scale = max(1.0, root.winfo_fpixels("1i") / 96)
        family = monospace_family(root)
        try:
            size = max(8, min(32, int(self.config.get("font_size", 12))))
        except (TypeError, ValueError):      # configuração mudada à mão
            size = 12
        self.font = tkfont.Font(root, family=family, size=size)
        self.bold_font = tkfont.Font(root, family=family, size=size, weight="bold")
        saved = self.config.get("zoom")
        # Quantos pontos cada painel está acima ou abaixo da letra normal.
        self.zooms = {panel: max(ZOOM_MIN, min(ZOOM_MAX, value)) if isinstance(value, int) else 0
                      for panel in ZOOM_PANELS
                      for value in [saved.get(panel) if isinstance(saved, dict) else 0]}
        self.zooms["editor"] = size - 12


        self.restart_requested = False
        language = self.config.get("language") or os.environ.get("TPY_LANG")
        set_language(language if language in LANGUAGES else detect_language())
        self.theme_mode = "dark" if self.config.get("theme") == "dark" else "light"
        set_palette(self.theme_mode)
        self._setup_fonts()
        self._load_icons()
        self._setup_style()
        self._build_ui()
        self._bind_shortcuts()

        first_run = folder is None and "folder" not in self.config
        self.folders = []
        if folder is None:
            self._restore_folders()
        else:
            self.set_folder(os.path.abspath(folder), restart=False)
        if folder is None:
            self._reopen_files()
        geometry = self._saved_geometry()
        if not geometry:
            # Tamanho inicial adaptado ao ecrã e à escala (ex.: portáteis a 150 %).
            width = min(int(root.winfo_screenwidth() * 0.9), int(1200 * self.ui_scale))
            height = min(int(root.winfo_screenheight() * 0.85), int(780 * self.ui_scale))
            geometry = f"{width}x{height}"
        root.geometry(geometry)
        if self.theme_mode == "dark":
            set_title_bar_dark(root, True)
        root.protocol("WM_DELETE_WINDOW", self.request_quit)
        self._app_focused = True
        root.bind("<FocusIn>", self._on_focus_in)
        root.bind("<FocusOut>", self._on_focus_out)
        self.start_shell()
        self._poll_id = self.root.after(20, self._poll)
        self.root.after(RECOVERY_BEAT_S * 1000, self._renew_recoveries)
        if first_run:
            self.root.after(400, self.offer_course_folder)
        else:
            self.root.after(300, self.offer_recovery)

    def _saved_geometry(self):
        """O tamanho e o sítio da última vez, se ainda se virem: a janela pode ter
        ficado num ecrã que já não está ligado. None se não servirem."""
        match = re.fullmatch(r"(\d+)x(\d+)(?:\+(-?\d+)\+(-?\d+))?",
                             str(self.config.get("geometry") or ""))
        if not match:
            return None
        root = self.root
        # A área de todos os ecrãs (no Windows, pode começar antes do zero).
        left, top = root.winfo_vrootx(), root.winfo_vrooty()
        right, bottom = left + root.winfo_vrootwidth(), top + root.winfo_vrootheight()
        width, height = min(int(match[1]), right - left), min(int(match[2]), bottom - top)
        if min(width, height) < 200:
            return None
        if match[3] is None:
            return f"{width}x{height}"
        x, y = int(match[3]), int(match[4])
        if min(x + width, right) - max(x, left) < 100 or not top - 40 <= y <= bottom - 60:
            return f"{width}x{height}"          # o sistema escolhe o sítio
        return f"{width}x{height}+{x}+{y}"

    def _renew_recoveries(self):
        for tab in self.tabs.values():
            if tab.has_recovery:
                touch_recovery(tab.path)
        self.root.after(RECOVERY_BEAT_S * 1000, self._renew_recoveries)

    # -- construção ------------------------------------------------------

    def _setup_fonts(self):
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont",
                     "TkTooltipFont"):
            try:
                font = tkfont.nametofont(name)
            except tk.TclError:
                continue
            if 0 < font.actual("size") < 10:
                font.configure(size=10)
        base = tkfont.nametofont("TkDefaultFont")
        self.ui_bold = base.copy()
        self.ui_bold.configure(weight="bold")
        self.header_font = base.copy()
        self.header_font.configure(size=max(8, base.actual("size") - 1), weight="bold")
        self.title_font = base.copy()
        self.title_font.configure(size=24, weight="bold")
        self.subtitle_font = base.copy()
        self.subtitle_font.configure(size=base.actual("size") + 1)
        self.h2_font = base.copy()
        self.h2_font.configure(size=base.actual("size") + 3, weight="bold")
        self.console_font = self.font.copy()
        self.console_bold = self.bold_font.copy()
        self.console_banner = self.ui_bold.copy()
        self.explorer_font = base.copy()
        self.explorer_bold = self.ui_bold.copy()
        self.small_mono = tkfont.Font(self.root, family=self.font.actual("family"),
                                      size=max(9, base.actual("size")))
        self.vars_font = self.small_mono.copy()
        # As fontes de cada painel e o tamanho normal delas.
        self.panel_fonts = {
            "editor": ((self.font, 12), (self.bold_font, 12)),
            "console": ((self.console_font, 12), (self.console_bold, 12),
                        (self.console_banner, base.actual("size"))),
            "explorer": ((self.explorer_font, base.actual("size")),
                         (self.explorer_bold, base.actual("size"))),
            "variables": ((self.vars_font, self.small_mono.actual("size")),)}
        # Fontes das fichas e da ajuda, que têm o mesmo zoom.
        # O texto para ler é maior do que o da interface (12 pt ≈ 16 px no ecrã).
        body = max(12, base.actual("size") + 2)
        self.help_base = {"body": body, "h1": body + 9, "h2": body + 4, "h3": body + 1,
                          "mono": body - 1}
        self.help_base.update(bold=body, italic=body, mono_bold=body - 1,
                              small=max(8, body - 2), math=body + 1, math_italic=body + 1,
                              math_small=max(7, round((body + 1) * 0.72)),
                              math_small_italic=max(7, round((body + 1) * 0.72)))
        mono = self.font.actual("family")
        self.help_fonts = {
            "body": base.copy(), "h1": base.copy(), "h2": base.copy(), "h3": base.copy(),
            "bold": base.copy(), "italic": base.copy(),
            "mono": tkfont.Font(self.root, family=mono),
            "mono_bold": tkfont.Font(self.root, family=mono, weight="bold"),
            "small": base.copy()}
        serif = math_family(self.root)
        for name in ("math", "math_italic", "math_small", "math_small_italic"):
            self.help_fonts[name] = tkfont.Font(
                self.root, family=serif, slant="italic" if name.endswith("italic") else "roman")
        for name in ("h1", "h2", "h3", "bold"):
            self.help_fonts[name].configure(weight="bold")
        # Letra minúscula das linhas que só servem de espaço (tamanho fixo).
        self.gap_font = tkfont.Font(self.root, family=base.actual("family"), size=-1)
        self.documents = []          # textos com document_text (refeitos no zoom)
        self.help_fonts["italic"].configure(slant="italic")
        self.panel_fonts["text"] = tuple(
            (font, self.help_base[name]) for name, font in self.help_fonts.items())
        for panel in ZOOM_PANELS:
            self._size_fonts(panel)
        # Cada widget começa com a letra por omissão do Tk, mesmo quando recebe
        # outra logo a seguir. Sem ninguém a usá-la, o Tk procurava-a de novo
        # entre todas as letras instaladas para cada campo, célula e botão das
        # fichas. Este texto, que nunca aparece, mantém-nas carregadas.
        self._default_fonts = tk.Text(self.root)
        for name in ("TkDefaultFont", "TkTextFont", "TkFixedFont"):
            self._default_fonts.tag_configure(name, font=name)

    def _load_icons(self):
        px = max(16, round(16 * self.ui_scale))
        names = ("run_white", "stop", "restart", "open", "new", "save", "help",
                 "dot_idle", "dot_busy", "dot_input", "dot_dead", "clear", "test",
                 "package", "book", "step", "layout_below", "layout_side", "zoom_in",
                 "zoom_out", "count")
        self.icons = {name: load_icon(self.root, name, px) for name in names}
        self.icons["stop_off"] = grey_icon(self.icons["stop"], THEME["border"])
        self.icons["tab_py"] = load_icon(self.root, "pyfile", px)
        self.icons["tab_file"] = load_icon(self.root, "file", px)
        self.icons["tab_help"] = load_icon(self.root, "help", px)
        self.icons["tab_book"] = load_icon(self.root, "book", px)
        self.icons["close"] = load_icon(self.root, "close", px)
        self.icons["close_active"] = load_icon(self.root, "close_active", px)
        self.icons["folder"] = load_icon(self.root, "folder", px)
        self.icons["rename"] = load_icon(self.root, "rename", px)
        self.icons["globe"] = load_icon(self.root, "globe", px)
        self.icons["about"] = load_icon(self.root, "about", px)
        self.icon_px = px
        # O botão mostra o tema atual (como o das línguas): sol = claro, lua = escuro.
        self.icons["theme"] = load_icon(self.root,
                                        "moon" if self.theme_mode == "dark" else "sun", px)
        self.app_icons = [load_icon(self.root, "app", 64), load_icon(self.root, "app", 32)]
        try:
            self.root.iconphoto(True, *self.app_icons)
        except tk.TclError:
            pass

    def switch_theme(self, ask=None):
        """Troca entre o tema claro e o escuro: guarda e recarrega a janela."""
        new = "light" if self.theme_mode == "dark" else "dark"
        ask = ask or (lambda: dialogs.askyesno(
            _("Theme"),
            (_("Switch to the light theme?") if new == "light"
             else _("Switch to the dark theme?"))
            + "\n\n" + _("The window will reload. Open files stay open, but the "
                          "variables in the console are lost."),
            parent=self.root, yes=_("Switch"), no=_("Cancel")))
        if ask():
            self._reload(theme=new)

    def _reload(self, **settings):
        """Guarda as definições e recarrega a janela (ver main())."""
        self.config.update(settings)
        self.restart_requested = True
        self.quit()      # pergunta pelos ficheiros por guardar; pode ser cancelado

    def choose_language(self):
        """Menu com as línguas disponíveis, debaixo do botão."""
        menu = themed_menu(self.root)
        for code, name in LANGUAGES.items():
            mark = "✓ " if code == current_language() else "   "
            menu.add_command(label=menu_label(mark + name),
                             command=lambda c=code: self.switch_language(c))
        button = self.language_button
        menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() + button.winfo_height())

    def switch_language(self, code, ask=None):
        """Muda a língua da interface: guarda e recarrega a janela."""
        if code == current_language() or code not in LANGUAGES:
            return
        ask = ask or (lambda: dialogs.askyesno(
            _("Language"),
            _("Switch the interface to {language}?").format(language=LANGUAGES[code])
            + "\n\n" + _("The window will reload. Open files stay open, but the "
                          "variables in the console are lost."),
            parent=self.root, yes=_("Switch"), no=_("Cancel")))
        if ask():
            self._reload(language=code)

    def _theme_tip(self):
        return _("Switch to the light theme") if self.theme_mode == "dark" \
            else _("Switch to the dark theme")

    # Ordem pela qual os botões perdem o texto quando falta espaço
    # (primeiro os menos usados).
    COMPACT_ORDER = ("layout", "package", "theme", "save", "help", "new", "open", "count",
                     "step", "stop", "book", "tests", "about")

    def _fit_toolbar(self, event=None):
        """Quando falta espaço (janela estreita ou escala grande), os botões
        perdem o texto um a um, pela ordem de COMPACT_ORDER."""
        if self._toolbar_full_width is None:
            self._toolbar_full_width = self.toolbar.winfo_reqwidth()
            font = tkfont.nametofont("TkDefaultFont")
            self._toolbar_savings = {b: font.measure(str(b.cget("text")))
                                     for b in self._tool_buttons}
        available = self.toolbar.winfo_width()
        needed = self._toolbar_full_width
        by_key = {b.tpy_key: b for b in self._tool_buttons}
        compact = set()
        for key in self.COMPACT_ORDER:
            if needed <= available:
                break
            button = by_key.get(key)
            if button is not None:
                compact.add(button)
                needed -= self._toolbar_savings[button]
        self._toolbar_compact = bool(compact)
        for b in self._tool_buttons:
            wanted = "image" if b in compact else "left"
            if str(b.cget("compound")) != wanted:
                b.configure(compound=wanted)

    def _setup_style(self):
        T = THEME
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        self.root.configure(background=T["window"])
        flat = dict(lightcolor=T["window"], darkcolor=T["window"])
        style.configure(".", background=T["window"], foreground=T["text"],
                        bordercolor=T["border"], troughcolor=T["panel"],
                        focuscolor=T["accent"], selectbackground=T["accent_soft"],
                        selectforeground=T["text"], insertcolor=T["text"], **flat)
        style.configure("TFrame", background=T["window"])
        style.configure("Panel.TFrame", background=T["panel"])
        style.configure("Toolbar.TFrame", background=T["panel"])
        style.configure("Status.TFrame", background=T["panel_alt"])
        style.configure("Status.TLabel", background=T["panel_alt"], foreground=T["muted"],
                        padding=(4, 3))
        style.configure("Pane.TLabel", background=T["panel"], foreground=T["muted"],
                        font=self.header_font, padding=(12, 8, 12, 4))
        style.configure("Hint.TLabel", background=T["panel"], foreground=T["muted"])
        style.configure("TLabel", background=T["window"])

        def button_style(name, bg, fg, hover, pressed, font=None, padding=(10, 6)):
            options = dict(background=bg, foreground=fg, bordercolor=bg,
                           lightcolor=bg, darkcolor=bg, focuscolor=bg,
                           focusthickness=0, relief="flat", padding=padding, width=0)
            if font is not None:
                options["font"] = font
            style.configure(name, **options)
            states = [("pressed", pressed), ("active", hover)]
            style.map(name, background=states, lightcolor=states, darkcolor=states,
                      bordercolor=states, focuscolor=states,
                      foreground=[("disabled", T["muted"])])

        button_style("Tool.TButton", T["panel"], T["text"], T["hover"], T["pressed"])
        button_style("Small.TButton", T["panel"], T["text"], T["hover"], T["pressed"],
                     padding=(8, 3))
        button_style("SmallOn.TButton", T["accent_soft"], T["accent"], T["accent_soft"],
                     T["pressed"], padding=(8, 3))
        button_style("Run.TButton", T["run"], "white", T["run_hover"], T["run_pressed"],
                     font=self.ui_bold, padding=(14, 6))
        button_style("Link.TButton", T["panel"], T["accent"], T["hover"], T["pressed"],
                     padding=(10, 5))
        button_style("Danger.TButton", "#dc2626", "white", "#b91c1c", "#991b1b",
                     font=self.ui_bold, padding=(14, 6))
        style.configure("TButton", padding=(10, 4))

        style.configure("Files.Treeview", background=T["panel"], fieldbackground=T["panel"],
                        foreground=T["text"], borderwidth=0, relief="flat",
                        lightcolor=T["panel"], darkcolor=T["panel"], bordercolor=T["panel"])
        style.map("Files.Treeview", background=[("selected", T["accent_soft"])],
                  foreground=[("selected", T["text"])])
        style.layout("Files.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        style.configure("Vars.Treeview", background=T["panel"], fieldbackground=T["panel"],
                        foreground=T["text"], borderwidth=0, relief="flat",
                        lightcolor=T["panel"], darkcolor=T["panel"], bordercolor=T["panel"],
                        font=self.vars_font, rowheight=self._vars_row_height())
        style.map("Vars.Treeview", background=[("selected", T["hover"])],
                  foreground=[("selected", T["text"])])
        style.configure("Vars.Treeview.Heading", background=T["panel_alt"], foreground=T["muted"],
                        relief="flat", borderwidth=0, lightcolor=T["panel_alt"],
                        darkcolor=T["panel_alt"], bordercolor=T["border"], font=self.header_font,
                        padding=(6, 3))
        style.map("Vars.Treeview.Heading", background=[("active", T["hover"])])

        for orient, sticky in (("Vertical", "ns"), ("Horizontal", "ew")):
            name = f"{orient}.TScrollbar"
            style.layout(name, [(f"{orient}.Scrollbar.trough", {"sticky": sticky, "children": [
                (f"{orient}.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
            style.configure(name, background=T["thumb"], troughcolor=T["panel"],
                            bordercolor=T["panel"], lightcolor=T["thumb"],
                            darkcolor=T["thumb"], gripcount=0,
                            arrowsize=max(10, int(10 * self.ui_scale)))
            hover = [("active", T["thumb_hover"])]
            style.map(name, background=hover, lightcolor=hover, darkcolor=hover)

        style.configure("TPanedwindow", background=T["window"])
        style.configure("Sash", sashthickness=max(5, int(5 * self.ui_scale)),
                        gripcount=0, background=T["window"], **flat)

        style.configure("Editor.TNotebook", background=T["window"], borderwidth=0,
                        tabmargins=(0, 0, 0, 0), **flat)
        style.configure("Editor.TNotebook.Tab", background=T["window"],
                        foreground=T["muted"], padding=(10, 6), borderwidth=0,
                        bordercolor=T["window"], **flat)
        style.map("Editor.TNotebook.Tab",
                  background=[("selected", T["panel"]), ("active", T["hover"])],
                  foreground=[("selected", T["text"])],
                  lightcolor=[("selected", T["panel"])],
                  darkcolor=[("selected", T["panel"])],
                  bordercolor=[("selected", T["panel"])],
                  expand=[("selected", (0, 0, 0, 0))])
        if getattr(self, "closable_tabs", None) is not None:
            return  # o elemento e o layout dos separadores só se criam uma vez
        try:
            style.element_create("tab_close", "image", self.icons["close"],
                                 ("active", self.icons["close_active"]),
                                 border=6, sticky="")
            style.layout("Editor.TNotebook", style.layout("TNotebook"))
            style.layout("Editor.TNotebook.Tab", [
                ("Notebook.tab", {"sticky": "nswe", "children": [
                    ("Notebook.padding", {"side": "top", "sticky": "nswe", "children": [
                        ("Notebook.label", {"side": "left", "sticky": ""}),
                        ("tab_close", {"side": "left", "sticky": ""}),
                    ]})]})])
            self.closable_tabs = True
        except tk.TclError:
            self.closable_tabs = False

    def _build_ui(self):
        root = self.root
        T = THEME
        def border(master, **kw):
            return tk.Frame(master, background=T["border"], **kw)

        # Variáveis ao lado da consola ou à direita da janela (toggle_layout).
        self.variables_side = bool(self.config.get("variables_side", False))
        saved = self.config.get("side_width")
        self.side_width = saved if isinstance(saved, int) and saved >= 120 \
            else int(SIDE_WIDTH * self.ui_scale)
        self._side_pending = False
        toolbar = ttk.Frame(root, style="Toolbar.TFrame", padding=(8, 6))
        toolbar.pack(side="top", fill="x")
        border(root, height=1).pack(side="top", fill="x")

        self.toolbar = toolbar
        self._tool_buttons = []      # (botão, texto): perdem o texto se faltar espaço

        def button(text, command, icon, tip, style="Tool.TButton", side="left",
                   compactable=True, key=None):
            b = ttk.Button(toolbar, text=text, command=command, style=style,
                           image=self.icons[icon], compound="left")
            b.tpy_key = key or icon
            b.pack(side=side, padx=2)
            Tooltip(b, tip)
            if compactable:
                self._tool_buttons.append(b)
            return b

        button(" " + _("Worksheets"), self.show_fichas, "book",
               _("The course worksheets"))
        self.open_button = button(" " + _("Open folder"), self.choose_folder, "open",
                                  with_keys(_("Open folder"), "open"))
        button(" " + _("New file"), self.new_file, "new",
               with_keys(_("New file"), "new"))
        button(" " + _("Save"), self.save_current, "save",
               with_keys(_("Save"), "save"))
        border(toolbar, width=1).pack(side="left", fill="y", padx=10, pady=4)
        # A ordem do trabalho: preparar, executar e testar, investigar.
        self.run_button = button(" " + _("Run") + "  " + main_key("run"), self.run_current,
                                 "run_white",
                                 with_keys(_("Save and run the open file"), "run"),
                                 style="Run.TButton", compactable=False)
        self.stop_button = button(" " + _("Stop"), self.stop_running, "stop",
                                  with_keys(_("Stop the program"), "stop") + "\n"
                                  + with_keys(_("In the console"), "interrupt"))
        self.stop_button.configure(image=(self.icons["stop"], "disabled",
                                          self.icons["stop_off"]))
        self.stop_button.state(["disabled"])
        self.tests_button = button(
            " " + _("Tests") + "  " + main_key("tests"), self.run_tests, "test",
            with_keys(_("Run the tests with pytest: the open test file or the tests "
                        "in its folder"), "tests"), key="tests")
        border(toolbar, width=1).pack(side="left", fill="y", padx=10, pady=4)
        self.step_button = button(" " + _("Step by step"), self.step_current, "step",
                                  with_keys(_("Run the open file one line at a time, watching "
                                              "the variables"), "step") + "\n"
                                  + with_keys(_("Start at the first line"), "step_first"))
        button(" " + _("Count"), self.count_current, "count",
               _("Run the open file and show, next to each line, how many times it ran"),
               key="count")
        # À direita, o que se escolhe uma vez. «Reiniciar» e «Limpar» estão por cima
        # da consola, onde atuam.
        self.about_button = button(" " + _("About"), self.show_about, "about",
                                   _("Version, and the tpy page on GitHub"), side="right")
        button(" " + _("Help"), self.show_help, "help", with_keys(_("Help"), "help"), side="right")
        self.theme_button = button(" " + (_("Dark") if self.theme_mode == "dark"
                                          else _("Light")), self.switch_theme, "theme",
                                   lambda: self._theme_tip(), side="right")
        self.language_button = button(" " + current_language().upper(), self.choose_language,
                                      "globe", _("Language"), side="right",
                                      compactable=False)
        self.layout_button = button(" " + _("Layout"), self.toggle_layout,
                                    "layout_side" if self.variables_side else "layout_below",
                                    lambda: self._layout_tip(), side="right", key="layout")
        button(" " + _("Install package"), self.install_package, "package",
               _("Install a package (for example, numpy) with pip"), side="right")
        self._toolbar_compact = False
        self._toolbar_full_width = None
        toolbar.bind("<Configure>", self._fit_toolbar)

        status = ttk.Frame(root, style="Status.TFrame", padding=(8, 1))
        status.pack(side="bottom", fill="x")
        border(root, height=1).pack(side="bottom", fill="x")
        self.status_dot = ttk.Label(status, style="Status.TLabel",
                                    image=self.icons["dot_busy"])
        self.status_dot.pack(side="left")
        self.status_left = ttk.Label(status, text="", style="Status.TLabel")
        self.status_left.pack(side="left")
        self.status_python = ttk.Label(status, text="", style="Status.TLabel")
        self.status_python.pack(side="right")
        self.status_python.configure(cursor="hand2", takefocus=True)
        for event in ("<Button-1>", "<Return>", "<space>"):
            self.status_python.bind(event, lambda e: self.python_tools())
        bind_shortcut(self.root, "packages", lambda e: self.python_tools())
        Tooltip(self.status_python, lambda: self.env.python + "\n"
                + with_keys(_("Check packages"), "packages"))
        self.status_right = ttk.Label(status, text="", style="Status.TLabel")
        self.status_right.pack(side="right", padx=12)

        main = ttk.Panedwindow(root, orient="horizontal")
        main.pack(fill="both", expand=True)
        self.file_tree = FileTree(main, self)
        # Peso 0: o explorador mantém a largura quando a janela muda de tamanho.
        main.add(self.file_tree, weight=0)
        # Código e consola, e (na disposição lateral) as variáveis à direita.
        self.worksheet_pane = WorksheetPane(main, self)
        main.add(self.worksheet_pane, weight=1)
        work = ttk.Panedwindow(self.worksheet_pane, orient="horizontal")
        self.worksheet_pane.add(work, weight=1)
        self.work_pane = work
        work.bind("<Configure>", self._on_work_configure, add=True)
        work.bind("<ButtonRelease-1>", self._on_side_sash_release, add=True)
        right = ttk.Panedwindow(work, orient="vertical")
        work.add(right, weight=1)

        editor_area = ttk.Frame(right, style="Panel.TFrame")
        self.editor_area = editor_area
        style = "Editor.TNotebook" if self.closable_tabs else "TNotebook"
        self.notebook = ttk.Notebook(editor_area, style=style)
        self.notebook.pack(fill="both", expand=True)
        self.step_bar = StepBar(editor_area, self)
        self.step_program = None      # passo a passo: o ficheiro em execução
        self.steps = []               # as paragens recebidas (para Recuar)
        self.call_tree = new_call_tree()
        self.step_index = -1
        self.steps_dropped = 0
        self.step_waiting = False
        self.step_mode = None
        self.step_files = set()       # os ficheiros por onde o programa passou
        self.step_edited = False      # o aluno mudou um deles?
        self.welcome = self._build_welcome(editor_area)
        self.help_tab = None
        self.fichas_tab = None
        self.last_editor = None
        self._fichas_zoom_id = None
        self.notebook.bind("<<NotebookTabChanged>>", lambda e: self._on_tab_changed())
        self.notebook.bind("<ButtonPress-1>", self._on_tab_press, add=True)
        self.notebook.bind("<ButtonRelease-1>", self._on_tab_release, add=True)
        self.notebook.bind("<B1-Motion>", self._on_tab_drag, add=True)
        self.notebook.bind("<Button-2>", self._on_tab_middle, add=True)
        self.tab_menu = themed_menu(root)
        self.tab_menu.add_command(label=menu_label(_("Previous versions…")),
                                  command=self.show_versions,
                                  image=self.icons["restart"], compound="left")
        self.tab_menu.add_separator()
        self.tab_menu.add_command(label=menu_label(_("Move left")),
                                  accelerator=main_key("tab_left"),
                                  command=lambda: self.move_current_tab(-1))
        self._move_left_entry = self.tab_menu.index("end")
        self.tab_menu.add_command(label=menu_label(_("Move right")),
                                  accelerator=main_key("tab_right"),
                                  command=lambda: self.move_current_tab(1))
        self.tab_menu.add_separator()
        self.tab_menu.add_command(label=menu_label(_("Close")), accelerator=main_key("close"),
                                  command=self.close_current,
                                  image=self.icons["close"], compound="left")
        self.tab_menu.add_command(label=menu_label(_("Open files")), accelerator=main_key("find_open"),
                                  command=self.find_open_file)
        self.notebook.bind("<Button-3>", self._on_tab_menu, add=True)
        right.add(editor_area, weight=3)

        self.console = Console(right, self)
        right.add(self.console, weight=2)
        if self.variables_side and self.config.get("variables_panel", True):
            self.console.show_variables()
        self.right_pane = right
        self.main_pane = main
        self._sash_done = False
        saved = self.config.get("chosen_explorer_width")
        # A largura escolhida ao arrastar; None: acompanha a janela.
        self.explorer_width = saved if isinstance(saved, int) and saved >= 120 else None
        self._explorer_applied = 0
        self.explorer_narrow = False  # F8: só até fechar o tpy
        main.bind("<Configure>", self._on_main_configure, add=True)
        main.bind("<B1-Motion>", self._on_sash_drag, add=True)
        main.bind("<ButtonRelease-1>", self._on_sash_release, add=True)
        self._update_welcome()

    def _build_welcome(self, master):
        """Painel mostrado quando não há ficheiros abertos."""
        def themed(widget, **options):
            widget.configure(**{k: THEME[v] for k, v in options.items()})
            return widget

        outer = themed(tk.Frame(master), background="panel")
        frame = themed(tk.Frame(outer), background="panel")
        frame.place(relx=0.5, rely=0.47, anchor="center")
        themed(tk.Label(frame, image=self.app_icons[0]), background="panel").pack()
        themed(tk.Label(frame, text=APP_NAME, font=self.title_font),
               foreground="text", background="panel").pack(pady=(6, 0))
        themed(tk.Label(frame, text=_("A Python editor for learners"),
                        font=self.subtitle_font),
               foreground="muted", background="panel").pack(pady=(0, 16))
        themed(tk.Label(frame, justify="center",
                        text=_("Double-click a file in the explorer to open it, create a "
                               "new one,\nor type Python directly in the console after >>>")),
               foreground="muted", background="panel").pack()
        keys = themed(tk.Frame(frame), background="panel")
        keys.pack(pady=14)
        shortcuts = ((main_key("run"), _("Run")), (main_key("tests"), _("Tests")),
                     (main_key("save"), _("Save")),
                     (main_key("new"), _("New file")),
                     (main_key("clear"), _("Clear the console")), (main_key("help"), _("Help")))
        for i, (key, what) in enumerate(shortcuts):
            row, col = i % 3, (i // 3) * 2
            themed(tk.Label(keys, text=key, font=self.small_mono, padx=8, pady=1),
                   background="kbd", foreground="text").grid(
                       row=row, column=col, sticky="e", padx=(24 if col else 0, 8), pady=2)
            themed(tk.Label(keys, text=what), background="panel", foreground="text").grid(
                row=row, column=col + 1, sticky="w", pady=2)
        buttons = themed(tk.Frame(frame), background="panel")
        buttons.pack()
        ttk.Button(buttons, text=" " + _("New file"), image=self.icons["new"],
                   compound="left", style="Link.TButton",
                   command=self.new_file).pack(side="left", padx=4)
        ttk.Button(buttons, text=" " + _("Worksheets"), image=self.icons["book"],
                   compound="left", style="Link.TButton",
                   command=self.show_fichas).pack(side="left", padx=4)
        ttk.Button(buttons, text=" " + _("Help"), image=self.icons["help"], compound="left",
                   style="Link.TButton", command=self.show_help).pack(side="left", padx=4)
        ttk.Button(buttons, text=" " + _("About"), image=self.icons["about"], compound="left",
                   style="Link.TButton", command=self.show_about).pack(side="left", padx=4)
        return outer

    def _update_welcome(self):
        if self.notebook.tabs():
            self.welcome.place_forget()
        else:
            self.welcome.place(x=0, y=0, relwidth=1, relheight=1)

    def show_versions(self, tab=None):
        """Versões anteriores do ficheiro aberto: ver e restaurar."""
        tab = tab or self.current_tab()
        if tab is None:
            return
        versions = list_versions(tab.path)
        if not versions:
            dialogs.showinfo(_("Previous versions…").rstrip("…"),
                             _("No previous versions of this file yet."), parent=self.root)
            return
        T = THEME
        scale = self.ui_scale
        win = tk.Toplevel(self.root, background=T["panel"])
        win.title(_("Previous versions of {name}").format(name=os.path.basename(tab.path)))
        win.transient(self.root)
        win.geometry(f"{int(920 * scale)}x{int(540 * scale)}")
        footer = tk.Frame(win, background=T["panel_alt"])
        footer.pack(side="bottom", fill="x")
        tk.Frame(win, height=1, background=T["border"]).pack(side="bottom", fill="x",
                                                             pady=(10, 0))
        tk.Label(win, text=_("Lines that differ from the current text are highlighted."),
                 background=T["panel"], foreground=T["muted"], anchor="w").pack(
                     fill="x", padx=14, pady=(12, 6))
        body = tk.Frame(win, background=T["panel"])
        body.pack(fill="both", expand=True, padx=14)
        listbox = tk.Listbox(body, width=30, activestyle="none", exportselection=False,
                             background=T["panel_alt"], foreground=T["text"],
                             selectbackground=T["accent_soft"], selectforeground=T["text"],
                             relief="flat", highlightthickness=1,
                             highlightbackground=T["border"], highlightcolor=T["border"])
        listbox.pack(side="left", fill="y")
        preview = tk.Text(body, wrap="none", font=self.font, background=COLORS["bg"],
                          foreground=COLORS["fg"], relief="flat", highlightthickness=1,
                          highlightbackground=T["border"], highlightcolor=T["border"],
                          padx=8, pady=6)
        scroll = ttk.Scrollbar(body, orient="vertical", command=preview.yview)
        preview.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        preview.pack(side="left", fill="both", expand=True, padx=(10, 0))
        preview.tag_configure("changed", background=COLORS["found"])
        contents = []
        for moment, version_path in versions:
            try:
                text = read_version(version_path)
            except OSError:
                text = ""
            contents.append(text)
            lines = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
            listbox.insert("end", f" {format_moment(moment)}  ·  "
                           + _n("{n} line", "{n} lines", lines))

        def show(event=None):
            selection = listbox.curselection()
            if not selection:
                return
            text = contents[selection[0]]
            preview.configure(state="normal")
            preview.delete("1.0", "end")
            preview.insert("1.0", text)
            current = tab.content().splitlines()
            old = text.splitlines()
            for op, a1, a2, _b1, _b2 in difflib.SequenceMatcher(None, old, current).get_opcodes():
                if op != "equal":
                    for line in range(a1, a2):
                        preview.tag_add("changed", f"{line + 1}.0", f"{line + 2}.0")
            preview.configure(state="disabled")

        def restore():
            selection = listbox.curselection()
            if not selection:
                return
            moment = versions[selection[0]][0]
            with tab._undo_group():
                tab.text.delete("1.0", "end")
                tab.text.insert("1.0", contents[selection[0]])
            tab.refresh_now()
            win.destroy()
            self.set_status(_("Version from {date} restored (Ctrl+Z undoes it).").format(
                date=format_moment(moment)))

        listbox.bind("<<ListboxSelect>>", show)
        buttons = tk.Frame(footer, background=T["panel_alt"])
        buttons.pack(side="right", padx=14, pady=10)
        ttk.Button(buttons, text=_("Close"), style="Tool.TButton",
                   command=win.destroy).pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text=_("Restore this version"), style="Run.TButton",
                   command=restore).pack(side="left", padx=(8, 0))
        win.bind("<Escape>", lambda e: win.destroy())
        listbox.selection_set(0)
        show()
        listbox.focus_set()
        self.versions_window = win
        return win

    def show_about(self):
        """Janela «Sobre»: versão, descrição e página do projeto."""
        T = THEME
        dialog, body, footer = _dialog_window(self.root, _("About") + " " + APP_NAME)
        tk.Label(body, image=self.app_icons[0], background=T["panel"]).grid(
            row=0, column=0, rowspan=6, sticky="n", padx=(0, 18))

        def line(row, text, pady=0, **options):
            label = tk.Label(body, text=text, justify="left", background=T["panel"],
                             foreground=options.pop("fg", T["text"]), **options)
            label.grid(row=row, column=1, sticky="w", pady=pady)
            return label

        line(0, APP_NAME, font=self.h2_font)
        line(1, _("Version {version}").format(version=VERSION), fg=T["muted"])
        line(2, _("A Python editor for learners"), pady=8)
        link_font = tkfont.nametofont("TkDefaultFont").copy()
        link_font.configure(underline=True)
        dialog._link_font = link_font
        line(3, _("tpy on GitHub: the code, new versions and where to report problems"))
        link = line(4, PROJECT_URL.replace("https://", ""), fg=T["accent"],
                    font=link_font, cursor="hand2")
        link.bind("<Button-1>", lambda e: webbrowser.open(PROJECT_URL))
        Tooltip(link, _("Open in the browser"))
        line(5, f"Python {self.python_version}  ·  {self.env.label()}", fg=T["muted"],
             pady=(8, 0))
        close = ttk.Button(footer, text=_("Close"), style="Run.TButton", command=dialog.destroy)
        dialog_button_pack(close, self.ui_scale)
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        dialog.bind("<Return>", lambda e: dialog.destroy())
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        _run_dialog(self.root, dialog, close)

    def show_help(self):
        if self.help_tab is None:
            self.help_tab = HelpTab(self.notebook, self)
            self.notebook.add(self.help_tab, text=" " + _("Help") + " ", image=self.icons["tab_help"],
                              compound="left")
            self._update_welcome()
        self.notebook.select(self.help_tab)

    def show_fichas(self):
        if self.current_tab() is not None:
            self.last_editor = self.current_tab()
        if self.fichas_tab is None:
            self.fichas_tab = FichasTab(self.worksheet_pane, self)
        self.worksheet_pane.arrange()
        if not self.worksheet_pane.split:
            self.notebook.select(self.fichas_tab)
        self.fichas_tab.text.focus_set()

    def _initial_sash(self, event=None):
        """Posições iniciais das divisórias, quando a janela já tem tamanho."""
        if self._sash_done or self.right_pane.winfo_height() < 100:
            return
        self._sash_done = True
        self._apply_explorer_width()
        try:
            ratio = 0.47 if self.right_pane.winfo_height() < 530 * self.ui_scale else 0.57
            self.right_pane.sashpos(0, int(self.right_pane.winfo_height() * ratio))
        except tk.TclError:
            pass

    def _explorer_limits(self):
        """Largura mínima do explorador e máxima permitida pela janela."""
        minimum = int(EXPLORER_MIN_WIDTH * self.ui_scale)
        maximum = self.main_pane.winfo_width() - int(EDITOR_MIN_WIDTH * self.ui_scale)
        if len(self.work_pane.panes()) > 1:
            maximum -= self.side_width
        return minimum, max(minimum, maximum)

    def _apply_explorer_width(self):
        """Repõe a largura escolhida, dentro do que a janela permite.

        A largura escolhida (explorer_width) não muda quando a janela encolhe:
        se for preciso encolher o explorador, volta ao tamanho escolhido quando
        a janela voltar a alargar.
        """
        minimum, maximum = self._explorer_limits()
        part, high = EXPLORER_SHARE
        automatic = min(self.main_pane.winfo_width() * part, high * self.ui_scale)
        wanted = minimum if self.explorer_narrow else self.explorer_width or int(automatic)
        width = self._explorer_applied = max(minimum, min(wanted, maximum))
        try:
            if self.main_pane.sashpos(0) != width:
                self.main_pane.sashpos(0, width)
        except tk.TclError:
            pass

    def _on_main_configure(self, event=None):
        if not self._sash_done:
            self._initial_sash()
        else:
            self._apply_explorer_width()

    def _on_sash_drag(self, event=None):
        # Depois de o ttk mover a divisória: nunca abaixo do mínimo.
        self.root.after_idle(self._clamp_sash)

    def _clamp_sash(self):
        if not self._sash_done:
            return
        minimum, maximum = self._explorer_limits()
        try:
            position = self.main_pane.sashpos(0)
            if position < minimum or position > maximum:
                self.main_pane.sashpos(0, max(minimum, min(position, maximum)))
        except tk.TclError:
            pass

    def _on_sash_release(self, event=None):
        """O utilizador arrastou a divisória: esta passa a ser a largura escolhida."""
        if not self._sash_done:
            return
        self._clamp_sash()
        try:
            width = int(self.main_pane.sashpos(0))
            if abs(width - self._explorer_applied) > 2:      # um clique não é uma escolha
                self.explorer_width = width
                self.explorer_narrow = False
        except tk.TclError:
            pass

    def classroom_layout(self):
        """Aumentar o espaço para o código e a chamada em curso."""
        if self.variables_side:
            self.toggle_layout()
        self.console.show_variables()
        self.console.variables.set_view("boxes")
        self.explorer_narrow = True
        self._apply_explorer_width()
        self.right_pane.sashpos(0, int(self.right_pane.winfo_height() * 0.45))
        self.console.split.sashpos(0, self.console.split.winfo_width() // 2)

    def toggle_layout(self):
        """Passa as variáveis para a direita da janela (com a altura toda) ou
        de volta para o lado da consola."""
        console = self.console
        shown = console.variables_shown()
        console.show_variables(False)
        self.variables_side = not self.variables_side
        self.config["variables_side"] = self.variables_side
        # Escolher a disposição lateral é querer ver as variáveis.
        show = shown or self.variables_side
        console.show_variables(show)
        self.config["variables_panel"] = show
        self.layout_button.configure(
            image=self.icons["layout_side" if self.variables_side else "layout_below"])

    def _layout_tip(self):
        return _("Show the variables next to the console") if self.variables_side \
            else _("Show the variables on the right, at full height")

    def _side_limits(self):
        """Largura mínima das variáveis ao lado e máxima permitida pela janela."""
        minimum = int(EXPLORER_MIN_WIDTH * self.ui_scale)
        maximum = self.work_pane.winfo_width() - int(EDITOR_MIN_WIDTH * self.ui_scale)
        return minimum, max(minimum, maximum)

    def apply_side_width(self):
        """Repõe a largura escolhida para as variáveis ao lado, dentro do que a
        janela permite (se ainda não tem tamanho, fica para quando tiver).

        Como no explorador, a largura escolhida (side_width) não muda quando a
        janela encolhe: volta a ela quando a janela voltar a alargar.
        """
        if len(self.work_pane.panes()) < 2:
            return
        width = self.work_pane.winfo_width()
        if width < 300:
            self._side_pending = True
            return
        self._side_pending = False
        minimum, maximum = self._side_limits()
        side = max(minimum, min(self.side_width, maximum))
        try:
            self.work_pane.sashpos(0, width - side)
        except tk.TclError:
            pass

    def _on_side_sash_release(self, event=None):
        """O utilizador arrastou a divisória: esta passa a ser a largura escolhida."""
        if len(self.work_pane.panes()) < 2 or self._side_pending:
            return
        try:
            self.side_width = int(self.work_pane.winfo_width() - self.work_pane.sashpos(0))
        except tk.TclError:
            pass

    def _on_work_configure(self, event=None):
        self.apply_side_width()

    def _bind_shortcuts(self):
        r = self.root
        # Em Linux/macOS, o Text do Tk tem atalhos do Emacs que colidem.
        for sequence in ("<Control-o>", "<Control-n>", "<Control-w>", "<Control-t>"):
            r.unbind_class("Text", sequence)
        for widget_class in ("Entry", "TEntry"):
            r.unbind_class(widget_class, "<Control-t>")   # trocar letras (Emacs)
        # As teclas estão em SHORTCUTS (shortcuts.py), com as alternativas.
        def bind(action, command):
            bind_shortcut(r, action, lambda e: command() or "break")
        bind("run", self.run_current)
        bind("tests", self.run_tests)
        for sequence, command in (("<Control-R>", self.run_current),
                                  ("<Control-T>", self.run_tests)):
            r.bind(sequence, lambda e, command=command: command() or "break")
        bind("stop", self.stop_running)
        for sequence in ("<Alt-r>", "<Alt-R>"):
            r.bind(sequence, lambda e: self.step_key("continue"))
        bind("step_first", lambda: self.run_current(step=True, first_line=True))
        for action, key in (("next", "right"), ("back", "back"), ("out", "out")):
            bind_shortcut(r, action, lambda e, key=key: self.step_key(key))
        bind("help", self.show_help)
        bind("side", self.worksheet_pane.toggle)
        bind("classroom", self.classroom_layout)
        bind("clear", self.console.clear)
        bind("save", self.save_current)
        bind("new", self.new_file)
        r.unbind_class("Text", "<Control-p>")
        bind("find_open", self.find_open_file)
        bind("open", self.choose_folder)
        bind("close", self.close_current)
        # Mover o separador (como no Firefox e no VS Code). Também na classe Text,
        # senão o Text estendia a seleção uma página (Shift+PgUp) antes.
        for action, delta in (("tab_left", -1), ("tab_right", 1)):
            def move(event, delta=delta):
                self.move_current_tab(delta)
                return "break"
            bind_shortcut(r, action, move)
            r.bind_class("Text", key_sequence(SHORTCUTS[action][0]), move)
        bind("quit", self.request_quit)
        r.bind("<Control-Q>", lambda e: self.request_quit() or "break")
        bind("goto", lambda: self.current_tab() and self.current_tab().go_to_line())
        bind_shortcut(r, "zoom_in", lambda e: self.zoom(+1))
        r.bind("<Control-plus>", lambda e: self.zoom(+1))
        r.bind("<Control-KP_Add>", lambda e: self.zoom(+1))
        bind_shortcut(r, "zoom_out", lambda e: self.zoom(-1))
        r.bind("<Control-KP_Subtract>", lambda e: self.zoom(-1))
        bind_shortcut(r, "zoom_reset", lambda e: self.zoom(0))
        # Com a roda, só o painel debaixo do rato. Sem a linha da classe, o Tk também
        # deslocava o texto.
        # O número do botão não serve para decidir: o Tk 9 dá outros números.
        for sequence, step in (("<Control-MouseWheel>", 0), ("<Control-Button-4>", 1),
                               ("<Control-Button-5>", -1)):
            for widget_class in ("Text", "Treeview", "Listbox"):
                r.bind_class(widget_class, sequence, lambda e: None)
            r.bind(sequence, lambda e, step=step: self.zoom(
                step or (1 if e.delta > 0 else -1), self.zoom_panel(e.widget)))
        bind_caps_lock(r)

    # -- pasta e ficheiros -----------------------------------------------

    def set_folder(self, path, restart=True, show=None, replace=False):
        """Passa a trabalhar em ``path`` (a consola começa lá) e mostra-a no explorador.

        Se ``path`` já está dentro de uma pasta aberta, só a revela; senão abre
        ``show`` (por omissão, ``path``) ao lado das outras. ``replace`` fecha as
        outras pastas.
        """
        self.folder = path
        self.config["recent_folders"] = update_recent(self.config.get("recent_folders"), path)
        if replace:
            self.folders = []
        if not any(is_inside(path, root) for root in self.folders):
            new = os.path.abspath(show or path)
            # Uma pasta que contém outras já abertas fica no lugar delas.
            self.folders = [root for root in self.folders if not is_inside(root, new)]
            self.folders.append(new)
        self.file_tree.set_roots(self.folders)
        if path not in self.folders:
            self.file_tree.reveal(path)
        self._set_work_folder(path, restart)

    def _set_work_folder(self, path, restart=True):
        self.folder = path
        self.root.title(f"{os.path.basename(path) or path} — {APP_NAME}" if self.folders
                        else APP_NAME)
        self.env = select_environment(path)
        if self.env.problem:
            self.console.separator(self.env.problem, kind="info")
        self.update_position()
        if restart and self.state != "busy":
            self.start_shell()

    def close_folder(self, root):
        """Fecha uma pasta no explorador (e os ficheiros dela que estão abertos)."""
        for path, tab in list(self.tabs.items()):
            if is_inside(path, root):
                self.notebook.select(tab)
                if not self.close_tab(tab):
                    return False
        self.folders = [p for p in self.folders if p != root]
        self.file_tree.set_roots(self.folders)
        if is_inside(self.folder, root):
            # A consola fica onde está até ao próximo Executar ou Reiniciar.
            others = self.folders[-1:] or [default_folder()]
            self._set_work_folder(others[0], restart=False)
        self.config.update(folder=self.folder, folders=self.folders)
        self.save_settings()
        return True

    def _restore_folders(self):
        """As pastas abertas da última vez (ou a pasta Documentos)."""
        saved = self.config.get("folders")
        active = self.config.get("folder")
        if not isinstance(saved, list):
            saved = [active] if isinstance(active, str) else []
        roots = [os.path.abspath(p) for p in saved if isinstance(p, str) and os.path.isdir(p)]
        if not roots and not isinstance(self.config.get("folders"), list):
            roots = [default_folder()]
        if not isinstance(active, str) or not os.path.isdir(active) or \
                not any(is_inside(active, root) for root in roots):
            active = roots[-1] if roots else default_folder()
        for root in roots:
            if not any(is_inside(root, other) for other in self.folders):
                self.folders.append(root)
        self.file_tree.set_roots(self.folders)
        if active not in self.folders:
            self.file_tree.reveal(active)
        self._set_work_folder(os.path.abspath(active), restart=False)

    def display_path(self, path):
        """Nome curto para a consola: relativo à pasta aberta onde fica."""
        root = self.file_tree.root_of(path)
        if root is None:
            return os.path.basename(path) or path
        return os.path.relpath(path, os.path.dirname(root))

    def _reopen_files(self):
        """Reabre os separadores que estavam abertos da última vez."""
        files = self.config.get("open_files")
        if not isinstance(files, list):
            return
        for path in files:
            if isinstance(path, str) and os.path.isfile(path):
                self.open_file(path)
        active = self.config.get("active_file")
        if isinstance(active, str) and active in self.tabs:
            self.notebook.select(self.tabs[active])

    def offer_recovery(self, ask=None):
        """Depois de o tpy terminar sem fechar a janela (falha de energia,
        computador desligado): reabrir as alterações que não foram guardadas."""
        found = pending_recoveries(with_records=True)
        if not found:
            return
        names = "\n".join("\u2022 " + os.path.basename(path) for path, _text, _record in found[:10])
        ask = ask or (lambda: show_dialog(
            self.root, _("Recover files"),
            _n("tpy was not closed properly. There are unsaved changes in {n} file:",
               "tpy was not closed properly. There are unsaved changes in {n} files:",
               len(found)) + "\n\n" + names,
            detail=_("Recover opens the files with those changes, still unsaved. "
                     "Discard deletes them for good."),
            icon="question",
            buttons=((_("Discard"), False, "Tool.TButton"), (_("Recover"), True, "Run.TButton")),
            default=1, cancel=None))
        answer = ask()
        if answer is None:
            return           # fica para a próxima vez
        for path, text, record in found:
            if not answer:
                remove_record(record)
                continue
            if path in self.tabs and self.tabs[path].dirty:
                # Outra recuperação do mesmo ficheiro já está aberta.
                stem, ext = os.path.splitext(path)
                try:
                    with tempfile.NamedTemporaryFile(dir=os.path.dirname(path),
                            prefix=os.path.basename(stem) + "-", suffix=ext, delete=False) as copy:
                        path = copy.name
                except OSError:
                    continue
            if not os.path.exists(path):
                try:
                    with open(path, "w", encoding="utf-8"):
                        pass
                except OSError:
                    continue
            self.open_file(path)
            tab = self.tabs.get(path)
            if tab is None:
                continue
            with tab._undo_group():
                tab.text.delete("1.0", "end-1c")
                tab.text.insert("1.0", text)
            tab.refresh_now()
            tab._write_recovery()
            if tab.has_recovery and record != _recovery_file(path):
                remove_record(record)

    def offer_course_folder(self, ask=None, prepare=True, browse=None):
        """Primeira utilização: escolher a pasta do curso (propõe Documentos\\Python).

        Se a pasta já existe, abre-a sem perguntar. A escolha fica guardada,
        para a pergunta não se repetir; as fichas são criadas dentro dela.
        """
        documents = default_folder()
        course = self.course_folder() or os.path.join(documents, COURSE_FOLDER)
        if not os.path.isdir(course):
            ask = ask or (lambda title, message: show_dialog(
                self.root, title, message,
                detail=_("The folder will be created at {path}").format(path=course)
                + "\n\n" + _("You can change it later in \"Worksheets\" → \"Change…\"."),
                icon="question",
                buttons=((_("Not now"), False, "Tool.TButton"),
                         (_("Choose another folder…"), "choose", "Tool.TButton"),
                         (_("Create folder"), True, "Run.TButton")),
                default=2, cancel=False))
            answer = ask(
                _("Work folder"),
                _("Create the folder \"{name}\" in your Documents to keep your course "
                  "programs?").format(name=COURSE_FOLDER))
            if answer == "choose":
                course = self.choose_course_folder(force=True, browse=browse)
            elif answer:
                try:
                    os.makedirs(course, exist_ok=True)
                except OSError as exc:
                    dialogs.showerror(_("Work folder"),
                                      _("The folder could not be created:\n{error}").format(error=exc),
                                         parent=self.root)
                    course = None
            else:
                course = None
        if course:
            self.set_course_folder(course)
        target = course or documents
        if os.path.abspath(target) != self.folder or self.folders != [self.folder]:
            # Primeira utilização: a pasta do curso fica no lugar dos Documentos.
            self.set_folder(os.path.abspath(target), replace=True)
        self.config.update(folder=self.folder, folders=self.folders)
        self.save_settings()
        if self.env.kind == "base" and prepare and not launcher_has("pytest"):
            # Primeira utilização: o ambiente do tpy, já com o pytest.
            self._when_idle(self._prepare_environment)

    def course_folder(self):
        """A pasta do curso escolhida pelo aluno (as fichas ficam em subpastas).

        None se ainda não foi escolhida, se já não existe ou se está dentro da
        pasta das fichas (o «Começar» copiaria as fichas para dentro delas mesmas)."""
        path = self.config.get("course_folder")
        if not isinstance(path, str) or not os.path.isdir(path) or self.inside_fichas(path):
            return None
        return path

    def inside_fichas(self, path):
        """``path`` fica dentro da pasta de onde vêm as fichas (local ou descarregada)."""
        source = fichas_source(self.config)
        folders = [fichas_cache_dir()]
        if source and fichas_zip_url(source) is None:
            folders.append(os.path.abspath(os.path.expanduser(source)))
        return any(is_inside(path, folder) for folder in folders)

    def set_course_folder(self, path):
        self.config["course_folder"] = os.path.abspath(path)
        self.save_settings()

    def choose_course_folder(self, force=False, ask=None, browse=None):
        """Pergunta qual é a pasta do curso; devolve-a (None se cancelar)."""
        if not force:
            ask = ask or (lambda: show_dialog(
                self.root, _("Course folder"),
                _("Choose the folder where you keep your course work."),
                detail=_("Each worksheet gets its own folder inside it, for example "
                         "{example}.").format(example=os.path.join("semana04", "a")),
                icon="question",
                buttons=((_("Cancel"), False, "Tool.TButton"),
                         (_("Choose folder…"), True, "Run.TButton")),
                default=1, cancel=False))
            if not ask():
                return None
        browse = browse or (lambda: ask_directory(
            self.root, _("Choose the course folder"),
            initialdir=self.course_folder() or default_folder()))
        while True:
            path = browse()
            if not path:
                return None
            if not self.inside_fichas(path):
                break
            self.warn_course_inside_fichas(path)
        self.set_course_folder(path)
        return self.course_folder()

    def warn_course_inside_fichas(self, path):
        dialogs.showerror(
            _("Course folder"),
            _("The course folder cannot be inside the worksheets folder.") + "\n\n"
            + _("{path} is inside the folder the worksheets come from. Choose a folder of "
                "your own, for example {example}: \"Start\" copies each worksheet into "
                "it.").format(path=path, example=os.path.join(default_folder(), COURSE_FOLDER)),
            parent=self.root)

    def choose_folder(self, anchor=None):
        """Abrir pasta: menu com as pastas recentes (se houver) e «Escolher
        outra pasta…», debaixo de ``anchor`` (o botão «Abrir pasta») ou do rato."""
        recent = [path for path in self.config.get("recent_folders", [])
                  if os.path.isdir(path) and path not in self.folders]
        if not recent:
            self.browse_folder()
            return
        menu = self.folder_menu = themed_menu(self.root)
        for path in recent:
            menu.add_command(label=menu_label(folder_label(path)),
                             command=lambda p=path: self.set_folder(p))
        menu.add_separator()
        menu.add_command(label=menu_label(_("Choose another folder…")),
                         command=self.browse_folder)
        if anchor == "pointer":
            menu.tk_popup(*self.root.winfo_pointerxy())
            return
        b = anchor or self.open_button
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def browse_folder(self):
        path = ask_directory(self.root, _("Choose the folder to open"), initialdir=self.folder)
        if path:
            self.set_folder(os.path.abspath(path))

    def new_file(self):
        folder = self.file_tree.target_folder() or self.folder
        name = ask_string(self.root, _("New file"),
                          self.display_path(folder) + "\n" + _("Name of the new file:"),
                          _("program.py"))
        if not name:
            return
        if "." not in name:
            name += ".py"
        if not valid_name(name):
            dialogs.showerror(_("Invalid name"), _("\"{name}\" is not a valid name.").format(name=name),
                                 parent=self.root)
            return
        path = os.path.join(folder, name)
        if self.file_tree.root_of(folder) is None:
            self.set_folder(folder, restart=False)
        if os.path.exists(path):
            dialogs.showerror(_("New file"),
                              _("\"{name}\" already exists in this folder.").format(name=name),
                                 parent=self.root)
            return
        try:
            with open(path, "w", encoding="utf-8"):
                pass
        except OSError as exc:
            dialogs.showerror(_("New file"), str(exc), parent=self.root)
            return
        self.file_tree.refresh()
        self.file_tree.reveal(path)
        self.open_file(path)

    def open_file(self, path, line=None, mark_error=False):
        path = os.path.abspath(path)
        tab = self.tabs.get(path)
        if tab is None:
            ext = os.path.splitext(path)[1].lower()
            try:
                size = os.path.getsize(path)
                with open(path, "rb") as f:
                    head = f.read(4096)
            except OSError as exc:
                dialogs.showerror(_("Open"), str(exc), parent=self.root)
                return None
            if size > MAX_OPEN_BYTES or (b"\0" in head and ext not in TEXT_EXTENSIONS):
                dialogs.showinfo(
                    _("Open"), _("\"{name}\" does not look like a text file and cannot "
                                 "be opened in the editor.").format(name=os.path.basename(path)),
                    parent=self.root)
                return None
            try:
                tab = EditorTab(self.notebook, self, path)
            except OSError as exc:
                dialogs.showerror(_("Open"), str(exc), parent=self.root)
                return None
            self.tabs[path] = tab
            icon = self.icons["tab_py" if tab.is_python else "tab_file"]
            self.notebook.add(tab, text=self._tab_title(tab), image=icon,
                              compound="left")
            self._update_welcome()
            if tab.converted_from:
                self.set_status(_("{name} was not in UTF-8; it will be saved as UTF-8.")
                                .format(name=os.path.basename(path)))
            if tab.tabs_converted:
                self.set_status(_("Tabs were converted to spaces (2 per tab). Save the file "
                                  "to keep the change."))
        self.notebook.select(tab)
        if line is not None:
            tab.goto_line(line, mark_error=mark_error)
        else:
            tab.text.focus_set()
        return tab

    def current_tab(self):
        try:
            widget = self.notebook.nametowidget(self.notebook.select())
        except (KeyError, tk.TclError):
            return None
        return widget if isinstance(widget, EditorTab) else None

    def _tab_title(self, tab):
        name = os.path.basename(tab.path)
        return f" {name}{'  ●' if tab.dirty else ''} "

    def update_tab_title(self, tab):
        try:
            self.notebook.tab(tab, text=self._tab_title(tab))
        except tk.TclError:
            pass

    def _on_tab_changed(self):
        self.update_position()
        tab = self.current_tab()
        if tab:
            self.last_editor = tab
            tab.reload_if_changed()
            if tab.syntax_error:
                self.set_status(tab.syntax_error[1])

    def _on_tab_press(self, event):
        # Arrastar um separador muda a sua posição (ver _on_tab_drag).
        try:
            self._dragged_tab = self.notebook.tabs()[self.notebook.index(f"@{event.x},{event.y}")]
            self._drag_x = event.x
        except (tk.TclError, IndexError):
            self._dragged_tab = None
        if not self.closable_tabs:
            return None
        if "close" in self.notebook.identify(event.x, event.y):
            self._dragged_tab = None
            try:
                index = self.notebook.index(f"@{event.x},{event.y}")
            except tk.TclError:
                return None
            self.notebook.state(["pressed"])
            self._pressed_tab = index
            return "break"
        return None

    def _on_tab_drag(self, event):
        tab = getattr(self, "_dragged_tab", None)
        if tab is None or event.x == self._drag_x:
            return
        try:
            target = self.notebook.index(f"@{event.x},{event.y}")
            current = self.notebook.index(tab)
        except tk.TclError:
            return
        # Só na direção do movimento: com separadores de larguras diferentes,
        # depois de trocar, o rato pode ficar por cima do vizinho e trocá-los
        # outra vez.
        if (target > current) == (event.x > self._drag_x) and target != current:
            self.notebook.insert(target, tab)
        self._drag_x = event.x

    def move_current_tab(self, delta):
        """Muda o separador atual de posição (delta -1: para a esquerda)."""
        tab = self.notebook.select()
        if not tab:
            return
        target = self.notebook.index(tab) + delta
        if 0 <= target < self.notebook.index("end"):
            self.notebook.insert(target, tab)

    def _on_tab_release(self, event):
        self._dragged_tab = None
        index = getattr(self, "_pressed_tab", None)
        self._pressed_tab = None
        if index is None:
            return None
        self.notebook.state(["!pressed"])
        if "close" in self.notebook.identify(event.x, event.y):
            try:
                if self.notebook.index(f"@{event.x},{event.y}") == index:
                    self.close_tab(self.notebook.nametowidget(self.notebook.tabs()[index]))
            except (tk.TclError, IndexError):
                pass
        return None

    def _on_tab_middle(self, event):
        try:
            index = self.notebook.index(f"@{event.x},{event.y}")
            self.close_tab(self.notebook.nametowidget(self.notebook.tabs()[index]))
        except (tk.TclError, IndexError):
            pass

    def find_open_file(self):
        if not self.tabs:
            return
        dialog, body, buttons = _dialog_window(self.root, _("Open files"))
        query = tk.StringVar(dialog)
        field = ttk.Entry(body, textvariable=query)
        field.pack(fill="x", pady=(0, 8))
        choices = tk.Listbox(body, width=74, height=10, exportselection=False,
                             font=self.small_mono, background=THEME["panel"], foreground=THEME["text"])
        choices.pack(fill="both", expand=True)
        matches = []

        def search(*args):
            choices.delete(0, "end")
            matches.clear()
            for path, tab in self.tabs.items():
                label = self.display_path(path)
                if query.get().casefold() in label.casefold():
                    matches.append(path)
                    choices.insert("end", ("● " if tab.dirty else "  ") + label)
            if matches:
                choices.selection_set(0)

        def activate(event=None):
            selection = choices.curselection()
            if selection:
                path = matches[selection[0]]
                dialog.destroy()
                self.open_file(path)

        def move(event):
            if matches:
                old = (choices.curselection() or (0,))[0]
                pos = (old + (1 if event.keysym == "Down" else -1)) % len(matches)
                choices.selection_clear(0, "end")
                choices.selection_set(pos)
                choices.see(pos)
            return "break"

        query.trace_add("write", search)
        search()
        for key in ("<Up>", "<Down>"):
            field.bind(key, move)
        choices.bind("<Double-1>", activate)
        dialog.bind("<Return>", activate)
        dialog.bind("<Escape>", lambda e: dialog.destroy())
        for label, fn in ((_("Cancel"), dialog.destroy), (_("Open"), activate)):
            dialog_button_pack(ttk.Button(buttons, text=label, command=fn), self.ui_scale)
        _run_dialog(self.root, dialog, field)

    def _on_tab_menu(self, event):
        try:
            index = self.notebook.index(f"@{event.x},{event.y}")
        except tk.TclError:
            return
        self.notebook.select(index)
        self.notebook.focus_set()
        last = self.notebook.index("end") - 1
        self.tab_menu.entryconfigure(self._move_left_entry,
                                     state="normal" if index > 0 else "disabled")
        self.tab_menu.entryconfigure(self._move_left_entry + 1,
                                     state="normal" if index < last else "disabled")
        self.tab_menu.tk_popup(event.x_root, event.y_root)

    def close_current(self):
        if self.worksheet_pane.active():
            self.close_tab(self.fichas_tab)
            return
        tab = self.current_tab()
        if tab:
            self.close_tab(tab)

    def close_tab(self, tab, ask=True):
        if isinstance(tab, (HelpTab, FichasTab)):
            if isinstance(tab, FichasTab) and not tab.leave_answers():
                return False
            if tab is self.fichas_tab and self.worksheet_pane.split:
                self.worksheet_pane.forget(tab)
            else:
                self.notebook.forget(tab)
            tab.destroy()
            if tab is self.help_tab:
                self.help_tab = None
            else:
                self.fichas_tab = None
            self._update_welcome()
            return True
        if ask and not self._confirm_close(tab):
            return False
        if tab.is_python:
            self.remember_breakpoints(tab)
        self.notebook.forget(tab)
        self.tabs.pop(tab.path, None)
        if self.last_editor is tab:
            self.last_editor = None
        tab.discard_recovery()
        tab.destroy()
        self._update_welcome()
        return True

    def _confirm_close(self, tab):
        """Pergunta o que fazer às alterações por guardar; False se cancelar."""
        tab.refresh_now()
        if not tab.dirty:
            return True
        answer = dialogs.askyesnocancel(
            _("Save changes"),
            _("Save the changes to \"{name}\"?").format(name=os.path.basename(tab.path)),
            parent=self.root)
        return answer is not None and (not answer or self._save_tab(tab))

    def _save_tab(self, tab):
        try:
            tab.save()
            return True
        except OSError as exc:
            dialogs.showerror(_("Save"), _("\"{name}\" could not be saved:\n{error}").format(
                name=os.path.basename(tab.path), error=exc),
                                 parent=self.root)
            return False

    def save_current(self):
        tab = self.current_tab()
        if self.worksheet_pane.active():
            if self.fichas_tab.save_answers():
                self.set_status(_("Saved: {name}").format(name=ANSWERS_FILE))
            return
        if tab and self._save_tab(tab):
            if tab.kept_disk_version:
                self.set_status(_("{name} had changed outside tpy; that version is in "
                                  "\"Previous versions…\".").format(name=os.path.basename(tab.path)))
            else:
                self.set_status(_("Saved: {name}").format(name=os.path.basename(tab.path)))

    def save_settings(self):
        """Grava a configuração. Outra janela do tpy pode tê-la gravado
        entretanto: o que esta janela não mudou fica com o valor do disco (senão
        a última a fechar apagava as pastas ou os pontos de paragem da outra)."""
        missing = object()
        for key, value in load_config().items():
            if self.config.get(key, missing) == self._config_base.get(key, missing):
                self.config[key] = value
        save_config(self.config)
        self._config_base = copy_json(self.config)

    def save_all(self):
        for tab in list(self.tabs.values()):
            tab.refresh_now()
            if tab.dirty and not self._save_tab(tab):
                return False
        return True

    @contextlib.contextmanager
    def folder_released(self, path):
        """Fecha a consola enquanto se muda o nome de ``path`` ou se apaga: o Windows
        não deixa mexer na pasta de trabalho de um processo."""
        cwd = self.backend.cwd
        release = (CWD_IS_LOCKED and self.state != "busy" and self.job is None
                   and cwd and is_inside(cwd, path))
        if release:
            self.backend.kill()
        try:
            yield
        finally:
            if release and self.backend.proc is None:
                self.console.separator(_("Interpreter restarted"))
                self.start_shell(cwd=self.backend.cwd)

    def paths_renamed(self, old, new):
        saved = self.config.get("breakpoints", {})
        for path in list(saved):
            if path == old or path.startswith(old + os.sep):
                saved[new + path[len(old):]] = saved.pop(path)
        for path, tab in list(self.tabs.items()):
            if path == old or path.startswith(old + os.sep):
                updated = new + path[len(old):]
                del self.tabs[path]
                tab.path = updated
                if tab.has_recovery:
                    try:
                        write_recovery(updated, tab.content())
                        drop_recovery(path)
                    except OSError:
                        pass
                self.tabs[updated] = tab
                self.update_tab_title(tab)
                if updated.lower().endswith((".py", ".pyw")) != tab.is_python:
                    self._reopen_as_new_type(tab)
        move_history(old, new)
        self._move_folders(old, new)

    def _move_folders(self, old, new):
        """As pastas guardadas na configuração acompanham a mudança de nome."""
        course = self.config.get("course_folder")
        if isinstance(course, str):
            self.config["course_folder"] = moved_path(course, old, new)
        tests = self.config.get("worksheet_tests")
        if isinstance(tests, dict):
            self.config["worksheet_tests"] = {moved_path(path, old, new): stamps
                                              for path, stamps in tests.items()}
        if self.backend.cwd:
            self.backend.cwd = moved_path(self.backend.cwd, old, new)
        if is_inside(self.folder, old):
            self._set_work_folder(moved_path(self.folder, old, new), restart=False)
        self.save_settings()
        ficha = self.fichas_tab
        if ficha is not None and ficha.answers is not None:
            ficha.answers.path = moved_path(ficha.answers.path, old, new)
        if ficha is not None and course != self.config.get("course_folder"):
            ficha.redraw()

    def _reopen_as_new_type(self, tab):
        """prog.txt passou a prog.py (ou o contrário): as cores, a margem e o
        Executar dependem do tipo. Abrir outra vez, com o que estava por guardar."""
        place, selected = self.notebook.index(tab), self.notebook.select()
        del self.tabs[tab.path]
        new = self.open_file(tab.path)
        if new is None:
            self.tabs[tab.path] = tab
            return
        if tab.dirty:
            text = tab.content()
            with new._undo_group():
                new.text.delete("1.0", "end-1c")
                new.text.insert("1.0", expand_leading_tabs(text) if new.is_python else text)
            new.refresh_now()
        new._write_recovery()
        self.notebook.forget(tab)
        tab.destroy()
        self.notebook.insert(place, new)
        self.notebook.select(new if selected == str(tab) else selected)

    def paths_deleted(self, removed):
        for path, tab in list(self.tabs.items()):
            if path == removed or path.startswith(removed + os.sep):
                self.close_tab(tab, ask=False)
        saved = self.config.get("breakpoints", {})
        for path in list(saved):
            if path == removed or path.startswith(removed + os.sep):
                del saved[path]
        if is_inside(self.folder, removed):
            # A consola estava na pasta apagada: passa para a de cima.
            self._set_work_folder(nearest_folder(self.folder))

    def zoom_panel(self, widget):
        """O painel do zoom a que ``widget`` pertence."""
        path = str(widget)
        for panel, owner in (("explorer", self.file_tree), ("console", self.console),
                             ("variables", self.console.variables), ("text", self.fichas_tab),
                             ("text", self.help_tab)):
            if owner is not None and (path == str(owner) or path.startswith(str(owner) + ".")):
                return panel
        return "editor"

    def zoom(self, step, panel=None):
        """Aumenta ou diminui a letra de um painel, ou de todos. ``step`` 0: a normal."""
        for name in ZOOM_PANELS if panel is None else (panel,):
            if name == "variables":
                self.console.variables.zoom_drawing(step)
                if panel and self.console.variables.view != "table":
                    continue
            value = max(ZOOM_MIN, min(ZOOM_MAX, self.zooms[name] + step)) if step else 0
            if value != self.zooms[name]:
                self.zooms[name] = value
                self._size_fonts(name)
                self._panel_zoomed(name)
        return "break"

    def _size_fonts(self, panel):
        for font, normal in self.panel_fonts[panel]:
            font.configure(size=max(7, normal + self.zooms[panel]))

    def _vars_row_height(self):
        return self.vars_font.metrics("linespace") + int(6 * self.ui_scale)

    def _panel_zoomed(self, panel):
        """O que não acompanha sozinho o tamanho da letra."""
        if panel == "editor":
            for tab in self.tabs.values():
                tab.update_tabs()
        elif panel == "explorer":
            self.file_tree.font_changed()
        elif panel == "variables":
            ttk.Style(self.root).configure("Vars.Treeview", rowheight=self._vars_row_height())
        elif panel == "text":
            self._documents_zoomed()

    def _documents_zoomed(self):
        self.documents = [t for t in self.documents if t.winfo_exists()]
        for text in self.documents:
            document_layout(text, self)
        if self.fichas_tab is not None:
            # As fórmulas e os campos têm tamanhos fixos: desenhar outra vez.
            if self._fichas_zoom_id is not None:
                self.root.after_cancel(self._fichas_zoom_id)
            self._fichas_zoom_id = self.root.after(250, self._fichas_zoomed)

    def _fichas_zoomed(self):
        self._fichas_zoom_id = None
        if self.fichas_tab is not None:
            self.fichas_tab.rerender()

    # -- estado e mensagens ----------------------------------------------

    def set_status(self, text):
        self.status_left.configure(text=text)

    def set_dot(self, name):
        self.status_dot.configure(image=self.icons[name])

    def update_position(self):
        self.status_python.configure(
            text=f"Python {self.python_version}  ·  {self.env.label()}")
        tab = self.current_tab()
        if tab is None:
            self.status_right.configure(text="")
            return
        line, col = tab.text.index("insert").split(".")
        self.status_right.configure(text=_("Line {line}, column {col}").format(
            line=line, col=int(col) + 1))

    STOP_DELAY_MS = 150

    def _refresh_stop(self):
        """«Parar» só fica ativo com um programa a correr. A espera evita que o
        botão pisque com cada instrução escrita na consola."""
        if self._stop_id is not None:
            self.root.after_cancel(self._stop_id)
            self._stop_id = None
        if self.state != "busy":
            self.stop_button.state(["disabled"])
        else:
            self._stop_id = self.root.after(self.STOP_DELAY_MS, self._enable_stop)

    def _enable_stop(self):
        self._stop_id = None
        if self.state == "busy":
            self.stop_button.state(["!disabled"])

    def _set_state(self, state):
        self.state = state
        self._refresh_stop()
        if state == "busy":
            self.set_dot("dot_busy")
            self.set_status(_("Running…  To interrupt: \"Stop\" or Ctrl+C in the console"))
        elif state == "idle":
            self.set_dot("dot_idle")
            self.set_status(_("Ready"))
        else:
            self.set_dot("dot_busy")
            self.set_status(_("Starting Python…"))

    def _on_focus_in(self, event):
        """Ao voltar ao editor, mostrar ficheiros criados ou alterados fora."""
        if self._app_focused:
            return
        self._app_focused = True
        self.file_tree.refresh()
        tab = self.current_tab()
        if tab:
            tab.reload_if_changed()

    def _on_focus_out(self, event):
        def check():
            try:
                focused = self.root.focus_get()
            except (KeyError, tk.TclError):
                focused = True
            if focused is None:
                self._app_focused = False
        self.root.after(50, check)

    # -- processo auxiliar ----------------------------------------------

    def start_shell(self, cwd=None, run_path=None, step=False, count=False, first_line=False):
        self._end_stepping()
        cwd = nearest_folder(cwd or self.folder)
        self.env = select_environment(cwd)
        self.update_position()
        if run_path is not None:
            for tab in self.tabs.values():
                tab.set_counts(None)
            self.call_tree = new_call_tree()
            self.console.variables.show_call_tree(self.call_tree)
        self.console.variables.reset()
        self.waiting_input = False
        self.typeahead = []
        self.console.buffer = []
        self._set_state("starting" if run_path is None else "busy")
        self.exec_id += 1
        try:
            breakpoints = self.program_breakpoints(run_path) if step and not first_line else None
            # A árvore das chamadas: sempre no passo a passo; numa execução, só
            # com a vista «Chamadas» aberta (seguir as chamadas abranda).
            calls = self.console.variables.view == "calls"
            self.backend.start(cwd, run_path=run_path,
                               python=self.env.python, step=step, breakpoints=breakpoints,
                               count=count, calls=calls)
            if step:
                self._begin_stepping(run_path)
                if breakpoints:
                    self.step_mode = "continue"   # corre logo até ao primeiro
        except OSError as exc:
            self.console.write(_("Python could not be started: {error}").format(error=exc) + "\n",
                               "err")
            self._set_state("idle")

    def restart_shell(self, message=None):
        message = message or _("Interpreter restarted")
        if self.job is not None:
            self.set_status(_("Wait for the tests or the installation to finish."))
            return
        self.console.separator(message)
        self.start_shell(cwd=self.active_folder())

    def active_folder(self):
        tab = self.current_tab()
        return os.path.dirname(tab.path) if tab else self.folder

    def run_current(self, step=False, count=False, first_line=False):
        if self.job is not None:
            self.set_status(_("Wait for the tests or the installation to finish."))
            return
        tab = self.current_tab()
        if tab is None:
            dialogs.showinfo(_("Run"), _("First open the .py file you want to run."),
                                parent=self.root)
            return
        if not tab.is_python:
            dialogs.showinfo(_("Run"), _("\"{name}\" is not a Python program (.py).").format(
                name=os.path.basename(tab.path)), parent=self.root)
            return
        if not self.save_all():
            return
        for other in self.tabs.values():
            other.clear_error_mark()
        label = self.display_path(tab.path)
        title = _("Step by step") if step else _("Count") if count else _("Run")
        self.console.separator(title + "  " + label, kind="run")
        self.start_shell(cwd=os.path.dirname(tab.path), run_path=tab.path, step=step,
                         count=count, first_line=first_line)
        if not step:
            self.console.text.focus_set()

    def _on_call_tree(self, message):
        if message.get("console"):
            # Uma instrução da consola: a sua árvore (se chamou alguma função).
            if not message.get("calls"):
                return
            self.call_tree = new_call_tree(console=True)
        step = self.steps_dropped + len(self.steps) + 1 if self.step_program else 0
        add_calls(self.call_tree, message, step)
        self.console.variables.show_call_tree(self.call_tree)

    def count_current(self):
        """Contar: executar e mostrar, na margem, quantas vezes correu cada linha."""
        self.run_current(count=True)

    def _show_counts(self, files):
        busiest = None
        for path, info in files.items():
            tab = self.tabs.get(path)
            if tab is None:
                continue
            counts = dict.fromkeys(info.get("lines", []), 0)
            counts.update({line: n for line, n in info.get("counts", [])})
            tab.set_counts(counts)
            for line, n in counts.items():
                if busiest is None or n > busiest[0]:
                    busiest = (n, line, tab)
        if busiest is None or not busiest[0]:
            return
        n, line, tab = busiest
        where = str(line) if len(files) == 1 else f"{os.path.basename(tab.path)}:{line}"
        self.console.write(_n("Next to each line: how many times it ran. Line {line} ran "
                              "the most: {n} time.",
                              "Next to each line: how many times it ran. Line {line} ran "
                              "the most: {n} times.", n, line=where) + "\n", "hint")

    # -- passo a passo -----------------------------------------------------
    #
    # O processo auxiliar pára antes de cada linha (_Stepper) e envia "paused".
    # Cada paragem fica guardada: «Recuar» e «Avançar» mostram as anteriores
    # sem mexer no programa, que continua parado na última.

    MAX_STEPS = 2000

    def step_current(self):
        self.run_current(step=True)

    def _begin_stepping(self, path):
        self.step_program = os.path.abspath(path)
        self.steps = []
        self.steps_dropped = 0
        self.step_index = -1
        self.step_waiting = True
        self.step_mode = None
        self.step_files = {os.path.normcase(self.step_program)}
        self.step_edited = False
        self.step_bar.pack(side="top", fill="x", before=self.notebook)
        self._refresh_step_bar()
        self.console.show_variables()

    def _end_stepping(self):
        if self.step_program is None:
            return
        self.step_program = None
        self.steps = []
        self.step_index = -1
        self.step_waiting = False
        self.step_mode = None
        self.step_bar.pack_forget()
        for tab in self.tabs.values():
            tab.clear_step()
        self.console.variables.end_step()

    def _on_paused(self, message):
        if self.step_program is None:
            return
        message["via"] = self.step_mode
        self.step_files.update(os.path.normcase(frame["file"]) for frame in message["frames"])
        self.steps.append(message)
        if message.get("tree"):
            add_calls(self.call_tree, message["tree"], self.steps_dropped + len(self.steps))
        if len(self.steps) > self.MAX_STEPS:
            del self.steps[0]
            self.steps_dropped += 1
        self.step_index = len(self.steps) - 1
        self.step_waiting = False
        self._show_step()

    def _refresh_step_bar(self):
        total = self.steps_dropped + len(self.steps)
        frames = self.steps[self.step_index]["frames"] if self.steps else []
        self.step_bar.refresh(self.steps_dropped + self.step_index + 1, total,
                              self.step_index == len(self.steps) - 1, self.step_waiting,
                              in_function=bool(frames and frames[-1]["name"]))

    def _show_step(self):
        step = self.steps[self.step_index]
        previous = self.steps[self.step_index - 1] if self.step_index > 0 else None
        for tab in self.tabs.values():
            tab.clear_step()
        tab = self.tabs.get(step["file"]) or self.open_file(step["file"])
        if tab is not None:
            self.notebook.select(tab)
            done = None
            # Depois de um passo simples, a linha que acabou de correr fica
            # marcada (depois de «Continuar» ou «Até ao fim da função» correram muitas).
            if (previous is not None and step.get("via") in ("into", "over")
                    and previous["file"] == step["file"]):
                done = previous["line"]
            tab.show_step(step["line"], done)
        self.console.variables.show_step(step["frames"],
                                         previous["frames"] if previous else None,
                                         step.get("hidden", 0), step.get("memory"),
                                         previous.get("memory") if previous else None)
        self.console.variables.show_call_tree(
            self.call_tree, self.steps_dropped + self.step_index + 1,
            (step.get("tree") or {}).get("active", ()))
        self._refresh_step_bar()
        number = self.steps_dropped + self.step_index + 1
        total = self.steps_dropped + len(self.steps)
        if self.step_index == len(self.steps) - 1:
            text = _("Step {n}: the marked line runs next.").format(n=number)
            if number == 1 and not self.program_breakpoints(self.step_program):
                text += " " + _("Click a line number to add a breakpoint.")
        else:
            text = _("Reviewing step {n} of {total}: the program is still paused at "
                     "step {total}.").format(n=number, total=total)
        if step.get("returned"):
            name, value = step["returned"]
            text += "  " + _("{name}() returned {value}.").format(name=name, value=value)
        if self.step_edited:
            text += "  " + step_edited_text()
        self.set_status(text)

    def step_file_edited(self, tab):
        """O aluno mudou um ficheiro do programa parado: avisar uma vez."""
        if (self.step_program is not None and not self.step_edited
                and os.path.normcase(tab.path) in self.step_files):
            self.step_edited = True
            self.set_status(step_edited_text())

    def step_command(self, command):
        """Botões da barra: into, out, continue, back, forward."""
        if self.step_program is None or not self.steps:
            return
        if command == "back":
            if self.step_index > 0:
                self.step_index -= 1
                self._show_step()
            return
        if command == "forward":
            if self.step_index < len(self.steps) - 1:
                self.step_index += 1
                self._show_step()
            return
        if self.step_waiting or self.step_index != len(self.steps) - 1:
            return
        breakpoints = self.program_breakpoints(self.step_program)
        self.step_waiting = True
        self.step_mode = command
        self.backend.send(cmd="step", mode=command, breakpoints=breakpoints)
        self._refresh_step_bar()
        self.set_status(_("Running…  To interrupt: \"Stop\" or Ctrl+C in the console"))
        count = len(self.steps) + self.steps_dropped
        # Se a próxima paragem demorar (Continuar, input()), a marca sai do editor.
        self.root.after(300, lambda: self._step_running(count))

    def step_key(self, key):
        """Atalhos: Alt+R começa (ou continua), Alt+→ passo seguinte (ao rever
        passos antigos, avança), Alt+← recua e Alt+↑ vai até ao fim da função."""
        if self.step_program is None:
            if key == "continue":
                self.step_current()
                return "break"
            return None
        if key == "right":
            key = "into" if self.step_index == len(self.steps) - 1 else "forward"
        if key == "out":
            frames = self.steps[self.step_index]["frames"] if self.steps else []
            if not (frames and frames[-1]["name"]):
                return "break"
        self.step_command(key)
        return "break"

    # -- pontos de paragem ---------------------------------------------------
    #
    # Ficam na configuração ({ficheiro: [linhas]}), para voltarem quando o
    # ficheiro abrir. Nos separadores abertos são marcas do Text.

    MAX_BREAKPOINT_FILES = 100

    def saved_breakpoints(self, path):
        lines = self.config.get("breakpoints", {}).get(path, [])
        return [n for n in lines if isinstance(n, int)] if isinstance(lines, list) else []

    def remember_breakpoints(self, tab):
        saved = self.config.get("breakpoints")
        if not isinstance(saved, dict):
            saved = self.config["breakpoints"] = {}
        saved.pop(tab.path, None)
        lines = tab.breakpoint_lines()
        if lines:
            saved[tab.path] = lines
            while len(saved) > self.MAX_BREAKPOINT_FILES:
                del saved[next(iter(saved))]

    def all_breakpoints(self):
        """Os pontos de paragem de todos os ficheiros, abertos ou não."""
        breakpoints = {path: lines for path, lines in self.config.get("breakpoints", {}).items()
                       if path not in self.tabs and isinstance(lines, list)}
        for tab in self.tabs.values():
            if tab.is_python and tab.breakpoint_lines():
                breakpoints[tab.path] = tab.breakpoint_lines()
        return breakpoints

    def program_breakpoints(self, path):
        tracer = _Tracer(os.path.dirname(path))
        return {file: lines for file, lines in self.all_breakpoints().items()
                if lines and tracer.is_user_file(file) and os.path.isfile(file)}

    def has_breakpoints(self):
        return bool(self.all_breakpoints())

    def clear_breakpoints(self):
        for tab in self.tabs.values():
            if tab.is_python:
                tab.set_breakpoints([], remember=False)
        self.config["breakpoints"] = {}

    def _step_running(self, count):
        if self.step_waiting and count == len(self.steps) + self.steps_dropped:
            for tab in self.tabs.values():
                tab.clear_step()

    def frame_label(self, frame):
        if frame["name"]:
            name = frame["name"] + "()"
        elif os.path.normcase(frame["file"]) == os.path.normcase(self.step_program or ""):
            name = _("main program")
        else:
            name = os.path.basename(frame["file"])
        return name + "  ·  " + _("line {line}").format(line=frame["line"])

    def show_call(self, frame):
        """Clique numa chamada em curso: mostrar a linha onde ela está."""
        tab = self.tabs.get(frame["file"]) or self.open_file(frame["file"])
        if tab is not None:
            self.notebook.select(tab)
            tab.text.see(f"{frame['line']}.0")
            tab.text.mark_set("insert", f"{frame['line']}.0")
            tab.mark_current_line()

    def interrupt(self):
        if self.job is not None:
            self.job.kill()
            return
        if self.state == "busy":
            self.backend.send(cmd="interrupt")
            exec_id = self.exec_id
            self.root.after(INTERRUPT_GRACE_MS, lambda: self._force_stop(exec_id))
        elif self.state == "idle":
            self.console.cancel_input()

    def stop_running(self):
        """Shift+F5 em qualquer sítio: sem nada a correr, não faz nada."""
        if self.job is not None or self.state == "busy":
            self.interrupt()

    def _force_stop(self, exec_id):
        if self.state == "busy" and self.exec_id == exec_id:
            cwd = self.backend.cwd
            self.console.write("\n", "out")
            self.console.separator(_("The program did not respond and was terminated"))
            self.start_shell(cwd=cwd)

    def console_line(self, line):
        """Uma linha terminada com Enter na consola."""
        if self.state == "busy":
            # Várias linhas coladas são as respostas a vários input().
            lines = line.split("\n")
            if len(lines) > 1 and not lines[-1]:
                lines.pop()
            self.typeahead.extend(lines)
            if self.waiting_input:
                self.waiting_input = False
                self.backend.send(cmd="input", text=self.typeahead.pop(0))
            return
        if self.state != "idle":
            return
        console = self.console
        if not line.strip():
            line = ""  # só a indentação automática: termina o bloco
        console.buffer.append(line)
        src = "\n".join(console.buffer)
        if not src.strip():
            console.buffer = []
            console.prompt()
            return
        if needs_more(src):
            console.prompt(continuation=True)
            last = console.buffer[-1].split("\n")[-1]
            indent = last[:len(last) - len(last.lstrip(" "))]
            if last.rstrip().endswith(":"):
                indent += " " * INDENT_WIDTH
            console._set_input(indent)
            return
        console.buffer = []
        if not console.history or console.history[-1] != src.rstrip("\n"):
            console.history.append(src.rstrip("\n"))
        self.exec_id += 1
        self._set_state("busy")
        self.backend.send(cmd="exec", src=src,
                          calls=self.console.variables.view == "calls")

    # -- testes (pytest) e pacotes (pip) ----------------------------------

    def python_tools(self):
        """Diagnóstico no Python do ficheiro ativo, sem bloquear a interface."""
        if self.state != "idle" or self.job is not None:
            self.set_status(_("Wait for the program to finish before installing packages."))
            return
        folder = self.active_folder()
        python = select_environment(folder).python
        action = show_dialog(self.root, "Python", python,
                             detail=folder + "\n\n" + ", ".join(COURSE_PACKAGES),
                             buttons=((_("Cancel"), None, "Tool.TButton"),
                                      (_("Copy test command"), "copy", "Tool.TButton"),
                                      (_("Install package"), "install", "Tool.TButton"),
                                      (_("Check packages"), "check", "Run.TButton")))
        if action == "copy":
            import shlex
            command = ("& '" + python.replace("'", "''") + "'" if os.name == "nt"
                       else shlex.quote(python))
            self.root.clipboard_clear()
            self.root.clipboard_append(command + " -m pytest -q")
            self.set_status(_("Copied"))
        elif action == "install":
            self.install_package(folder=folder)
        elif action == "check":
            self._start_job(package_check_command(python), folder, _("Check packages"), "check")

    def test_target(self):
        tab = self.current_tab()
        ficha = self.fichas_tab
        active = self.worksheet_pane.active()
        if tab is not None and not active:
            return os.path.dirname(tab.path), tab.path if is_test_file(tab.path) else None
        if ficha and ficha.current and (active or self.worksheet_pane.split):
            course = self.course_folder()
            base = os.path.join(course, ficha.current) if course else None
            roots = worksheet_folders(ficha_files(ficha.ficha_folder(ficha.current)))
            if not base or any(not os.path.isdir(os.path.join(base, d)) for d in roots):
                self.set_status(_("Start the worksheet first."))
                return None
            choice = roots[0]
            if len(roots) > 1:
                choice = show_dialog(self.root, _("Tests"), _("Which tests do you want to run?"),
                                     buttons=[(_("Cancel"), None, "Tool.TButton")] +
                                     [(d or ficha.current, d, "Tool.TButton") for d in roots],
                                     default=1)
                if choice is None:
                    return None
            return os.path.normpath(os.path.join(base, choice)), None
        return self.file_tree.target_folder() or self.folder, None

    def run_tests(self, scope=None):
        """Testes com o pytest: o ficheiro de testes aberto ou os da pasta."""
        if self.job is not None or self.state != "idle":
            self.set_status(_("Wait for the program to finish before running the tests."))
            return
        scope = scope or self.test_target()
        if not scope:
            return
        folder, target = scope
        self.test_scope = scope
        if not self.save_all():
            return
        for other in self.tabs.values():
            other.clear_error_mark()
        label = self.display_path(target or folder)
        interpreter = select_environment(folder)
        if interpreter.kind == "base" and not launcher_has("pytest"):
            # Primeira vez: preparar o ambiente do tpy (com o pytest) e depois testar.
            self._prepare_environment(then=lambda: self.run_tests(scope), folder=folder)
            return
        report_dir = tempfile.mkdtemp(prefix="tpy-pytest-")
        try:
            env = pytest_report_env(report_dir)
        except OSError:
            env = None
        self._start_job(pytest_command(target, interpreter.python, report=env is not None),
                        folder, _("Tests") + "  " + label, "tests", env=env,
                        report_dir=report_dir)

    def install_package(self, name=None, on_success=None, folder=None):
        if self.job is not None or self.state != "idle":
            self.set_status(_("Wait for the program to finish before installing packages."))
            return
        folder = folder or self.active_folder()
        interpreter = select_environment(folder)
        if name is None:
            destination = (managed_venv_dir() if interpreter.kind == "base" else interpreter.python)
            name = ask_string(self.root, _("Install package"),
                              destination + "\n" + _("Package name (for example, numpy or matplotlib):"), "")
            if not name:
                return
        if not PACKAGE_RE.match(name):
            dialogs.showerror(_("Install package"),
                              _("\"{name}\" is not a valid package name.").format(name=name),
                                 parent=self.root)
            return
        if interpreter.kind == "base":
            # Nunca instalar no Python do sistema: primeiro o ambiente do tpy.
            self._prepare_environment(
                then=lambda: self.install_package(name, on_success, folder), packages=(), folder=folder)
            return
        self._start_job(pip_command(name, interpreter.python), folder,
                        _("Install") + "  " + name, "pip",
                        on_done=lambda code, output: self._package_installed(
                            name, code, on_success))

    def _package_installed(self, name, code, on_success):
        if code != 0:
            return
        if on_success is not None:
            on_success()
        elif self.state == "idle":
            # Um pacote acabado de instalar pode precisar de um interpretador novo.
            self.restart_shell(_("Interpreter restarted to use the installed package"))

    def _prepare_environment(self, then=None, packages=("pytest",), folder=None):
        """Cria o ambiente do tpy (python -m venv) e instala ``packages``.

        No fim reinicia o interpretador com o Python do ambiente e chama
        ``then`` quando estiver pronto.
        """
        folder = folder or self.folder
        venv = managed_venv_dir()
        try:
            os.makedirs(os.path.dirname(venv), exist_ok=True)
        except OSError as exc:
            self.console.write(_("{path} could not be created: {error}").format(
                path=venv, error=exc) + "\n", "err")
            return

        def after_venv(code, output):
            if code != 0:
                if "ensurepip" in output:
                    self.console.write(
                        _("This Python cannot create virtual environments. On Linux, install "
                          "support with: sudo apt install python3-venv") + "\n", "err")
                    self.console.prompt()
                return
            share_launcher_packages(venv)
            interpreter = select_environment(folder)
            if interpreter.kind == "base":
                self.set_status(_("Python is not working"))
                return
            if packages:
                self._start_job(pip_command(list(packages), interpreter.python),
                                folder, _("Install") + "  " + " ".join(packages), "pip",
                                on_done=lambda c, o: finish(c == 0))
            else:
                finish()

        def finish(installed=True):
            self.restart_shell(_("Interpreter restarted with the tpy environment"))
            if not installed:
                self.console.separator(_("Check packages again with F7."), kind="info")
            elif then is not None:
                self._when_idle(then)

        self._start_job(venv_create_command(venv), folder,
                        _("Setting up the Python environment  (first time only)"), "venv",
                        on_done=after_venv)

    def _when_idle(self, callback):
        """Chama ``callback`` quando o interpretador estiver pronto (já, ou
        no próximo >>>)."""
        if self.state == "idle" and self.job is None:
            self.root.after(50, callback)
        else:
            self._idle_callbacks.append(callback)

    def _start_job(self, args, cwd, banner, kind, on_done=None, env=None, report_dir=None):
        self.console.separator(banner, kind="run")
        self.job_report_dir = report_dir
        try:
            self.job = Job(args, cwd, env)
        except OSError as exc:
            if report_dir:
                shutil.rmtree(report_dir, ignore_errors=True)
            self.console.write(_("Could not start: {error}").format(error=exc) + "\n", "err")
            self.console.prompt()
            return
        self.job_kind = kind
        self.job_output = []
        self.job_on_done = on_done
        self.state = "busy"
        self._refresh_stop()
        self.set_dot("dot_busy")
        self.set_status({
            "check": _("Check packages"),
            "tests": _("Running the tests…  To interrupt: \"Stop\""),
            "pip": _("Installing…  To interrupt: \"Stop\""),
            "venv": _("Setting up the environment…  To interrupt: \"Stop\""),
        }.get(kind, _("Ready")))

    def _poll_job(self):
        job = self.job
        while job is not None:
            try:
                kind, data = job.events.get_nowait()
            except queue.Empty:
                return
            if kind == "out":
                self.job_output.append(data)
                self.console.write(data, "out", link_base=job.cwd)
            else:
                self._job_finished(job, data)
                return

    def _job_finished(self, job, code):
        self.job = None
        output = "".join(self.job_output)
        self.job_output = []
        kind, on_done = self.job_kind, self.job_on_done
        if kind == "tests":
            results = []
            if self.job_report_dir and not job.killed:
                results = read_pytest_report(os.path.join(self.job_report_dir, "report.json"))
            if code != 0 and PYTEST_MISSING in output and not job.killed:
                banner = ("info", _("pytest is not installed"))
            else:
                banner = summarize_pytest(output, code, job.killed,
                                          collection=any(r.get("collection") for r in results))
            if self.job_report_dir:
                folder, target = self.test_scope
                self.console.write("\n" + _("Tests") + "  " + self.display_path(target or folder)
                                   + "\n", "info")
                self._show_test_results(results)
                shutil.rmtree(self.job_report_dir, ignore_errors=True)
                self.job_report_dir = None
        elif kind == "check":
            banner = ("info", _("Check packages again with F7.")) if code or job.killed else (
                "ok", ", ".join(COURSE_PACKAGES) + "  ✓")
        elif kind == "venv":
            if job.killed:
                banner = ("fail", _("Environment setup interrupted"))
            elif code == 0:
                banner = ("ok", _("Python environment ready at {path}").format(
                    path=managed_venv_dir()))
            else:
                banner = ("fail", _("The environment could not be set up: see the message above"))
        elif job.killed:
            banner = ("fail", _("Installation interrupted"))
        elif code == 0:
            banner = ("ok", _("Installation complete"))
        else:
            banner = ("fail", _("The installation failed: see the message above"))
        self.console.separator(banner[1], kind=banner[0])
        self._set_state("idle")
        self.typeahead = []
        self.console.prompt()
        self.file_tree.refresh()
        for tab in self.tabs.values():
            tab.reload_if_changed()
        if on_done is not None:
            on_done(code, output)
        if kind == "tests" and PYTEST_MISSING in output and not job.killed:
            self._offer_pytest()

    MAX_LISTED_PASSES = 25

    def _show_test_results(self, results):
        """Lista dos testes depois da saída do pytest: ✔ ou ✘ por teste, com
        ligações para a linha que falhou e o obtido/esperado."""
        if not results:
            return
        write = self.console.write
        files = {r["id"].split("::")[0] for r in results}
        passed = [r for r in results if r.get("outcome") == "passed"]
        compact = len(passed) > self.MAX_LISTED_PASSES
        self.console._ensure_newline()
        write("\n" + _("Test results") + "\n", "info")
        if compact:
            write("  \u2714 " + _n("{n} passed", "{n} passed", len(passed)) + "\n", "test_pass")
        labels = (_("Obtained:"), _("Expected:"))
        width = max(len(label) for label in labels)
        for result in results:
            outcome = result.get("outcome")
            name = result["id"]
            if len(files) == 1 and "::" in name:
                name = name.split("::", 1)[1]
            if outcome == "passed":
                if not compact:
                    write(f"  \u2714 {name}\n", "test_pass")
                continue
            if outcome == "skipped":
                reason = re.sub(r"^Skipped:\s*", "", result.get("message") or "")
                note = (_("(skipped: {reason})").format(reason=reason) if reason
                        else _("(skipped)"))
                write(f"  - {name}  {note}\n", "info")
                continue
            place, crash = result.get("place"), result.get("crash")
            write("  \u2718 ", "test_fail")
            write(name, "test_fail", link=self._result_link(place))
            for where in (place, crash):
                if where and where[0]:
                    shown = os.path.basename(where[0])
                    if where[1]:
                        shown += f":{where[1]}"
                    write("  ", "info")
                    write(shown, "info", link=self._result_link(where))
            write("\n", "out")
            for line in describe_failure(result.get("message") or ""):
                if line.startswith(_("Tip:")):
                    write(line + "\n", "hint")
                    continue
                for label in labels:
                    if line.startswith(label):
                        line = label.ljust(width) + line[len(label):]
                write(f"      {line}\n", "out")

    @staticmethod
    def _result_link(where):
        if where and where[0] and where[1]:
            return (where[0], where[1])
        return None

    def _offer_pytest(self, ask=None):
        ask = ask or (lambda: ask_choice(
            self.root, _("Tests"),
            _("pytest is not installed. Install it now?"),
            detail=_("pytest is the testing tool used in the course. It is installed with "
                     "pip, in the editor’s Python, and then the tests run."),
            yes=_("Install pytest"), no=_("Not now")))
        if ask():
            scope = getattr(self, "test_scope", (self.active_folder(), None))
            self.install_package("pytest", folder=scope[0], on_success=lambda: self.root.after(
                100, lambda: self.run_tests(scope)))

    def console_completions(self, base, show):
        """Na consola: pedir os nomes ao processo auxiliar, que tem os objetos."""
        if self.state != "idle":
            # Um programa está a correr: só palavras-chave e funções do Python.
            show([] if base else dir(builtins) + keyword.kwlist)
            return
        self._completion_id += 1
        self._completion_show = (self._completion_id, show)
        self.backend.send(cmd="complete", base=base, id=self._completion_id)

    def _poll(self):
        deadline = time.monotonic() + 0.03
        if deadline > self._next_gc:
            self._next_gc = deadline + GC_INTERVAL_S
            gc.collect()
        self._poll_job()
        try:
            while time.monotonic() < deadline:
                try:
                    gen, message = self.backend.events.get_nowait()
                except queue.Empty:
                    break
                if gen == self.backend.gen:
                    self._handle_event(message)
        finally:
            self._poll_id = self.root.after(15, self._poll)

    def _handle_event(self, message):
        ev = message.get("ev")
        if ev == "out":
            self.console.write(message["s"], "out")
        elif ev == "err":
            self.console.write(message["s"], "err")
        elif ev == "raw":
            self.console.write(message["s"], "out")
        elif ev == "hello":
            self.python_version = message.get("version", self.python_version)
            self.update_position()
        elif ev == "exception":
            tip = explain_exception(message)
            if tip:
                self.console.write(_("Tip:") + " " + tip + "\n", "hint")
        elif ev == "hint":
            if message.get("key") == "figures":
                n = message.get("n", 1)
                tip = _n("The program created {n} plot but never showed it: add plt.show() "
                         "at the end to see it.",
                         "The program created {n} plots but never showed them: add plt.show() "
                         "at the end to see them.", n)
                self.console.write(_("Tip:") + " " + tip + "\n", "hint")
        elif ev == "paused":
            self._on_paused(message)
        elif ev == "counts":
            self._show_counts(message.get("files", {}))
        elif ev == "calltree":
            self._on_call_tree(message)
        elif ev == "finished":
            self._end_stepping()
            duration = format_duration(message.get("seconds", 0))
            status = message.get("status")
            if status == "ok":
                banner = ("ok", _("Program finished in {time}").format(time=duration))
            elif status == "stopped":
                banner = ("info", _("Program stopped after {time}").format(time=duration))
            else:
                banner = ("fail", _("Program finished with an error after {time}").format(
                    time=duration))
            self.console.separator(banner[1], kind=banner[0])
        elif ev == "variables":
            self.console.variables.show_memory(message.get("rows", []), message.get("memory"))
        elif ev == "completions":
            request, show = self._completion_show or (None, None)
            if show is not None and message.get("id") == request:
                self._completion_show = None
                show(message.get("items", []))
        elif ev == "need_input":
            if self.typeahead:
                self.backend.send(cmd="input", text=self.typeahead.pop(0))
            else:
                self.waiting_input = True
                self.set_dot("dot_input")
                self.set_status(_("The program is waiting for input: type in the console "
                                  "and press Enter"))
                self.console.text.focus_set()
                self.console._move_to_input()
        elif ev == "ready":
            self.quick_deaths = 0
            self.waiting_input = False
            self.typeahead = []
            was_running = self.state == "busy"
            self._set_state("idle")
            self.console.prompt()
            callbacks, self._idle_callbacks = self._idle_callbacks, []
            for callback in callbacks:
                self.root.after(50, callback)
            if was_running:
                self.file_tree.refresh()
                for tab in self.tabs.values():
                    tab.reload_if_changed()
        elif ev == "died":
            self._on_helper_died(message.get("code"))

    def _on_helper_died(self, code):
        quick = time.monotonic() - self.backend.started_at < 2
        self.quick_deaths = self.quick_deaths + 1 if quick else 0
        self.backend.kill()  # fecha os pipes do processo que terminou
        if self.quick_deaths >= 3:
            self.console.write(
                "\n" + _("Python stopped repeatedly while starting. Use \"Restart\" to "
                          "try again.") + "\n", "err")
            self._set_state("idle")
            self.state = "dead"
            self.set_dot("dot_dead")
            self.set_status(_("Python is not working"))
            return
        if code not in (0, None):
            label = _("Python stopped unexpectedly (code {code}); interpreter "
                      "restarted").format(code=code)
        else:
            label = _("Interpreter restarted")
        self.console.write("\n", "out")
        self.console.separator(label)
        self.start_shell(cwd=self.backend.cwd)

    # -- sair --------------------------------------------------------------

    def request_quit(self, ask=None):
        """Ctrl+Q ou fechar a janela: confirmar a saída e depois os ficheiros
        por guardar (quit pergunta por cada um e pode ser cancelado)."""
        ask = ask or (lambda: dialogs.askyesno(
            _("Quit"), _("Quit tpy?") + "\n\n" + _("The variables in the console are lost."),
            parent=self.root, yes=_("Quit"), no=_("Cancel")))
        if ask():
            self.quit()

    def quit(self):
        if self.fichas_tab is not None and not self.fichas_tab.leave_answers():
            self.restart_requested = False
            return
        # Guardar a lista de separadores antes de os fechar (para os reabrir).
        open_files = [self.notebook.nametowidget(name).path for name in self.notebook.tabs()
                      if isinstance(self.notebook.nametowidget(name), EditorTab)]
        current = self.current_tab()
        active = current.path if current else None
        # Primeiro as perguntas todas: se cancelar numa, nenhum separador fecha.
        for tab in list(self.tabs.values()):
            self.notebook.select(tab)
            if not self._confirm_close(tab):
                self.restart_requested = False
                return
        for tab in list(self.tabs.values()):
            self.close_tab(tab, ask=False)
        self.config.update(open_files=open_files, active_file=active)
        self.config.update(folder=self.folder, folders=self.folders,
                           font_size=12 + self.zooms["editor"],
                           zoom={k: v for k, v in self.zooms.items() if k != "editor"},
                           geometry=self.root.geometry())
        if self.explorer_width:
            self.config["chosen_explorer_width"] = self.explorer_width
        self.config["side_width"] = int(self.side_width)
        self.save_settings()
        self.shutdown()

    def shutdown(self):
        """Termina o processo auxiliar e os temporizadores e fecha a janela."""
        # Cancelar todos os temporizadores pendentes (evita erros "invalid
        # command name" do Tcl depois de a janela ser destruída).
        # Só "after cancel": os comandos Python associados são apagados pelo
        # próprio tkinter quando cada widget é destruído.
        for after_id in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            self.root.tk.call("after", "cancel", after_id)
        if self.job is not None:
            self.job.kill()
        self.backend.kill()
        self.root.destroy()
        gc.collect()  # na thread principal, antes de voltar a ligar o recolector
        if self._gc_was_enabled:
            gc.enable()


def enable_windows_dpi_awareness():
    if os.name != "nt":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def avoid_slow_input_method():
    """Em Linux, o Tk regista no IBus cada widget que aparece e apaga o registo
    quando ele é destruído. Cada pedido pode demorar 30 ms e uma ficha tem mais
    de cem. Sem o IBus, os acentos são compostos pela própria biblioteca X11."""
    if os.environ.get("XMODIFIERS") == "@im=ibus":
        os.environ["XMODIFIERS"] = "@im=none"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    folder = argv[0] if argv and os.path.isdir(argv[0]) else None
    enable_windows_dpi_awareness()
    avoid_slow_input_method()           # antes de criar a janela
    config = load_config()
    if config.get("language") not in LANGUAGES and not os.environ.get("TPY_LANG"):
        # A primeira pergunta de todas: as seguintes já vêm na língua do aluno.
        language = choose_first_language(config.get("theme"))
        if language is None:
            return
        save_config(dict(config, language=language))
    while True:
        root = tk.Tk(className=APP_NAME)
        app = App(root, folder=folder)
        root.mainloop()
        if not app.restart_requested:
            break
        folder = None  # recarregar: pasta e separadores vêm da configuração


# --- src/__main__.py ---
if __name__ == "__main__":
    main()
