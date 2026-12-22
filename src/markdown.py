import re

from .formulas import tex_plain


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
