from .formulas import parse_tex
from .ui import monospace_family, tk, tkfont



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
