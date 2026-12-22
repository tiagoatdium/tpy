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
