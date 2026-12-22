import builtins
import io
import keyword
import re
import sys

from .i18n import _, _LANG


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
