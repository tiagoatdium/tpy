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
