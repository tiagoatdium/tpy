import itertools
import json

from .debugger import new_call_tree
from .i18n import _, _n
from .shortcuts import with_keys
from .ui import COLORS, THEME, Tooltip, autohide, tk, tkfont, ttk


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
