"""Gera os ícones PNG do tpy e embute-os em src/icons.py (base64).

Só é necessário para quem mantém o editor; os estudantes não precisam do Pillow.

    python -m pip install pillow
    python tools/make_icons.py
    python tools/build.py

Os ícones são desenhados a 8x e reduzidos, para ficarem suaves (anti-aliasing).
"""

import base64
import io
import math
import os
import re

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "src", "icons.py")
BEGIN = "# --- ícones: gerado por tools/make_icons.py; não editar à mão ---"
END = "# --- fim dos ícones ---"

SIZES = (16, 20, 24, 32)
APP_SIZES = (32, 64)
DIALOG_SIZES = (32, 48)
DIALOG_NAMES = ("dlg_info", "dlg_question", "dlg_warning", "dlg_error")
SUPER = 8

GREEN = "#16a34a"
RED = "#dc2626"
AMBER = "#f59e0b"
BLUE = "#2563eb"
SLATE = "#475569"
MUTED = "#94a3b8"
FOLDER = "#f2b33d"
FOLDER_DARK = "#d99a1e"

# Cores que mudam no tema escuro (os restantes ícones servem para os dois).
LIGHT = {"ink": SLATE, "page": "white", "page_line": MUTED, "close": "#6b7280",
         "inner": "#e2e8f0", "label": "white"}
DARK = {"ink": "#cbd5e1", "page": "#2a2f38", "page_line": "#7b8494",
        "close": "#9aa3b0", "inner": "#3a404b", "label": "#1e2127"}
DARK_VARIANTS = ("restart", "new", "save", "pyfile", "file", "close", "moon",
                 "clear", "rename", "layout_below", "layout_side", "zoom_in", "zoom_out")


class Canvas:
    def __init__(self, size):
        self.n = size * SUPER
        self.size = size
        self.img = Image.new("RGBA", (self.n, self.n), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def p(self, x, y):
        return (x * self.n, y * self.n)

    def box(self, x0, y0, x1, y1):
        return [x0 * self.n, y0 * self.n, x1 * self.n, y1 * self.n]

    def w(self, value):
        return max(1, int(value * self.n))

    def result(self):
        return self.img.resize((self.size, self.size), Image.LANCZOS)


def font(px):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "C:/Windows/Fonts/segoeuib.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, px)
    return ImageFont.load_default()


def page(c, outline, fill):
    c.d.polygon([c.p(.22, .08), c.p(.62, .08), c.p(.80, .26), c.p(.80, .92),
                 c.p(.22, .92)], fill=fill, outline=outline, width=c.w(.06))
    c.d.line([c.p(.60, .08), c.p(.60, .28), c.p(.80, .28)], fill=outline,
             width=c.w(.06))


def draw(name, c, pal=LIGHT):
    d = c.d
    ink = pal["ink"]
    if name in ("run", "run_white"):
        color = "white" if name == "run_white" else GREEN
        points = [c.p(.30, .18), c.p(.82, .50), c.p(.30, .82)]
        d.polygon(points, fill=color)
        d.line(points + [points[0]], fill=color, width=c.w(.08), joint="curve")
    elif name == "stop":
        d.rounded_rectangle(c.box(.22, .22, .78, .78), radius=c.w(.10), fill=RED)
    elif name == "restart":
        width = c.w(.11)
        d.arc(c.box(.18, .18, .82, .82), start=330, end=290, fill=ink, width=width)
        theta = math.radians(290)
        cx = cy = .5
        r = .32 - .055
        px, py = cx + r * math.cos(theta), cy + r * math.sin(theta)
        tx, ty = -math.sin(theta), math.cos(theta)    # sentido do arco
        nx, ny = math.cos(theta), math.sin(theta)
        d.polygon([c.p(px + tx * .20, py + ty * .20),
                   c.p(px + nx * .15, py + ny * .15),
                   c.p(px - nx * .15, py - ny * .15)], fill=ink)
    elif name == "open":
        d.rounded_rectangle(c.box(.08, .20, .46, .40), radius=c.w(.05), fill=FOLDER_DARK)
        d.rounded_rectangle(c.box(.08, .28, .88, .84), radius=c.w(.06), fill=FOLDER_DARK)
        d.polygon([c.p(.20, .44), c.p(.96, .44), c.p(.84, .84), c.p(.08, .84)],
                  fill=FOLDER)
    elif name == "new":
        page(c, ink, pal["page"])
        d.ellipse(c.box(.50, .52, .98, 1.0), fill=GREEN)
        d.line([c.p(.74, .62), c.p(.74, .90)], fill="white", width=c.w(.08))
        d.line([c.p(.60, .76), c.p(.88, .76)], fill="white", width=c.w(.08))
    elif name == "save":
        d.rounded_rectangle(c.box(.12, .12, .88, .88), radius=c.w(.08), fill=ink)
        d.rectangle(c.box(.28, .12, .72, .38), fill=pal["label"])
        d.rectangle(c.box(.56, .17, .66, .33), fill=ink)
        d.rounded_rectangle(c.box(.24, .54, .76, .88), radius=c.w(.04), fill=pal["inner"])
    elif name == "help":
        d.ellipse(c.box(.06, .06, .94, .94), fill=BLUE)
        f = font(int(c.n * .66))
        d.text(c.p(.5, .53), "?", fill="white", font=f, anchor="mm")
    elif name == "folder":
        d.rounded_rectangle(c.box(.06, .18, .48, .40), radius=c.w(.06), fill=FOLDER_DARK)
        d.rounded_rectangle(c.box(.06, .28, .94, .84), radius=c.w(.07), fill=FOLDER)
    elif name == "pyfile":
        page(c, pal["page_line"], pal["page"])
        d.rounded_rectangle(c.box(.32, .40, .56, .64), radius=c.w(.05), fill="#3572a5")
        d.rounded_rectangle(c.box(.46, .56, .70, .80), radius=c.w(.05), fill="#f7c948")
    elif name == "file":
        page(c, pal["page_line"], pal["page"])
        for y in (.42, .56, .70):
            d.line([c.p(.34, y), c.p(.68, y)], fill=pal["page_line"], width=c.w(.06))
    elif name == "close":
        d.line([c.p(.30, .30), c.p(.70, .70)], fill=pal["close"], width=c.w(.10))
        d.line([c.p(.70, .30), c.p(.30, .70)], fill=pal["close"], width=c.w(.10))
    elif name == "moon":
        d.ellipse(c.box(.14, .14, .86, .86), fill=ink)
        d.ellipse(c.box(.36, .02, 1.08, .74), fill=(0, 0, 0, 0))
    elif name == "sun":
        d.ellipse(c.box(.30, .30, .70, .70), fill=AMBER)
        for k in range(8):
            a = math.radians(k * 45)
            d.line([c.p(.5 + .29 * math.cos(a), .5 + .29 * math.sin(a)),
                    c.p(.5 + .44 * math.cos(a), .5 + .44 * math.sin(a))],
                   fill=AMBER, width=c.w(.08))
    elif name == "globe":
        # Globo: mudar de língua.
        w = c.w(.075)
        d.ellipse(c.box(.10, .10, .90, .90), outline=BLUE, width=w)
        d.ellipse(c.box(.32, .10, .68, .90), outline=BLUE, width=w)
        d.line([c.p(.50, .10), c.p(.50, .90)], fill=BLUE, width=w)
        d.line([c.p(.12, .50), c.p(.88, .50)], fill=BLUE, width=w)
        d.line([c.p(.20, .30), c.p(.80, .30)], fill=BLUE, width=w)
        d.line([c.p(.20, .70), c.p(.80, .70)], fill=BLUE, width=w)
    elif name == "rename":
        # Lápis na diagonal: mudar o nome.
        d.polygon([c.p(.66, .12), c.p(.88, .34), c.p(.38, .84), c.p(.16, .62)], fill=AMBER)
        d.polygon([c.p(.16, .62), c.p(.38, .84), c.p(.10, .92)], fill=ink)
        d.polygon([c.p(.66, .12), c.p(.88, .34), c.p(.80, .42), c.p(.58, .20)],
                  fill="#f87171")
    elif name == "test":
        # Visto dentro de um círculo: testes.
        d.ellipse(c.box(.08, .08, .92, .92), outline=GREEN, width=c.w(.10))
        d.line([c.p(.30, .52), c.p(.45, .67), c.p(.72, .36)], fill=GREEN,
               width=c.w(.11), joint="curve")
    elif name == "package":
        # Caixa de cartão: instalar pacotes.
        d.polygon([c.p(.10, .30), c.p(.50, .14), c.p(.90, .30), c.p(.50, .46)],
                  fill="#e8b46a")
        d.polygon([c.p(.10, .30), c.p(.50, .46), c.p(.50, .92), c.p(.10, .74)],
                  fill="#c98a3c")
        d.polygon([c.p(.90, .30), c.p(.50, .46), c.p(.50, .92), c.p(.90, .74)],
                  fill="#b07630")
        d.polygon([c.p(.28, .23), c.p(.68, .39), c.p(.68, .52), c.p(.60, .49),
                   c.p(.60, .42), c.p(.22, .26)], fill="#f6d9a8")
    elif name == "clear":
        # Caixote do lixo: limpar a consola.
        d.line([c.p(.16, .26), c.p(.84, .26)], fill=ink, width=c.w(.08))
        d.line([c.p(.40, .16), c.p(.60, .16)], fill=ink, width=c.w(.08))
        d.polygon([c.p(.24, .32), c.p(.76, .32), c.p(.70, .88), c.p(.30, .88)], fill=ink)
        for x in (.42, .58):
            d.line([c.p(x, .42), c.p(x, .78)], fill=pal["label"], width=c.w(.05))
    elif name == "book":
        # Livro aberto: fichas.
        d.polygon([c.p(.06, .22), c.p(.30, .16), c.p(.50, .24), c.p(.50, .88),
                   c.p(.30, .80), c.p(.06, .86)], fill=BLUE)
        d.polygon([c.p(.94, .22), c.p(.70, .16), c.p(.50, .24), c.p(.50, .88),
                   c.p(.70, .80), c.p(.94, .86)], fill="#3b82f6")
        for y in (.38, .52, .66):
            d.line([c.p(.16, y - .04), c.p(.40, y)], fill="white", width=c.w(.05))
            d.line([c.p(.60, y), c.p(.84, y - .04)], fill="white", width=c.w(.05))
    elif name == "step":
        # Escada: executar passo a passo.
        d.polygon([c.p(.08, .88), c.p(.08, .66), c.p(.34, .66), c.p(.34, .44),
                   c.p(.60, .44), c.p(.60, .22), c.p(.92, .22), c.p(.92, .88)], fill=BLUE)
    elif name in ("layout_below", "layout_side"):
        # Janela com o painel das variáveis (azul) por baixo ou ao lado.
        d.rectangle(c.box(.08, .14, .92, .86), outline=ink, width=c.w(.07))
        if name == "layout_side":
            d.rectangle(c.box(.62, .14, .92, .86), fill=BLUE)
        else:
            d.line([c.p(.08, .56), c.p(.92, .56)], fill=ink, width=c.w(.06))
            d.rectangle(c.box(.60, .56, .92, .86), fill=BLUE)
    elif name == "count":
        # Contar: barras de comprimentos diferentes, como na margem do editor.
        for y, length in ((.20, .50), (.50, .84), (.80, .30)):
            d.rounded_rectangle(c.box(.08, y - .11, .08 + length, y + .11),
                                radius=c.w(.05), fill=BLUE)
    elif name in ("zoom_in", "zoom_out"):
        # Lupa com + ou −: zoom do desenho das variáveis.
        d.ellipse(c.box(.08, .08, .66, .66), outline=ink, width=c.w(.09))
        d.line([c.p(.60, .60), c.p(.90, .90)], fill=ink, width=c.w(.14))
        d.line([c.p(.22, .37), c.p(.52, .37)], fill=ink, width=c.w(.08))
        if name == "zoom_in":
            d.line([c.p(.37, .22), c.p(.37, .52)], fill=ink, width=c.w(.08))
    elif name == "close_active":
        d.ellipse(c.box(.08, .08, .92, .92), fill="#ef4444")
        d.line([c.p(.33, .33), c.p(.67, .67)], fill="white", width=c.w(.10))
        d.line([c.p(.67, .33), c.p(.33, .67)], fill="white", width=c.w(.10))
    elif name.startswith("dot_"):
        color = {"dot_idle": GREEN, "dot_busy": AMBER, "dot_input": BLUE,
                 "dot_dead": MUTED}[name]
        d.ellipse(c.box(.25, .25, .75, .75), fill=color)
    elif name in ("dlg_info", "dlg_question", "dlg_error", "about"):
        color = {"dlg_info": BLUE, "dlg_question": BLUE, "dlg_error": RED, "about": BLUE}[name]
        glyph = {"dlg_info": "i", "dlg_question": "?", "dlg_error": "!", "about": "i"}[name]
        d.ellipse(c.box(.04, .04, .96, .96), fill=color)
        d.text(c.p(.5, .52), glyph, fill="white", font=font(int(c.n * .62)), anchor="mm")
    elif name == "dlg_warning":
        points = [c.p(.50, .06), c.p(.96, .88), c.p(.04, .88)]
        d.polygon(points, fill=AMBER)
        d.line(points + [points[0]], fill=AMBER, width=c.w(.08), joint="curve")
        d.text(c.p(.5, .60), "!", fill="white", font=font(int(c.n * .52)), anchor="mm")
    elif name == "app":
        d.rounded_rectangle(c.box(.04, .04, .96, .96), radius=c.w(.20), fill=BLUE)
        width = c.w(.09)
        d.line([c.p(.24, .30), c.p(.44, .50), c.p(.24, .70)], fill="white",
               width=width, joint="curve")
        d.line([c.p(.52, .70), c.p(.78, .70)], fill="white", width=width)
    else:
        raise ValueError(name)


NAMES = ("run", "run_white", "stop", "restart", "open", "new", "save", "help",
         "folder", "pyfile", "file", "close", "close_active", "dot_idle",
         "dot_busy", "dot_input", "dot_dead", "moon", "sun", "clear", "test",
         "package", "rename", "globe", "about", "book", "step", "layout_below",
         "layout_side", "zoom_in", "zoom_out", "count")


def encode(img):
    buffer = io.BytesIO()
    img.save(buffer, format="PNG", optimize=True)
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def build():
    data = {}
    for name in NAMES:
        data[name] = {}
        for size in SIZES:
            c = Canvas(size)
            draw(name, c)
            data[name][size] = encode(c.result())
        if name in DARK_VARIANTS:
            data[name + "@dark"] = {}
            for size in SIZES:
                c = Canvas(size)
                draw(name, c, DARK)
                data[name + "@dark"][size] = encode(c.result())
    for name in DIALOG_NAMES:
        data[name] = {}
        for size in DIALOG_SIZES:
            c = Canvas(size)
            draw(name, c)
            data[name][size] = encode(c.result())
    data["app"] = {}
    for size in APP_SIZES:
        c = Canvas(size)
        draw("app", c)
        data["app"][size] = encode(c.result())
    return data


def render_block(data):
    lines = [BEGIN, "ICON_DATA = {"]
    for name, sizes in data.items():
        lines.append(f"    {name!r}: {{")
        for size, b64 in sizes.items():
            lines.append(f"        {size}: (")
            for i in range(0, len(b64), 72):
                lines.append(f"            {b64[i:i + 72]!r}")
            lines.append("        ),")
        lines.append("    },")
    lines += ["}", END]
    return "\n".join(lines)


def main():
    with open(TARGET, encoding="utf-8") as f:
        source = f.read()
    block = render_block(build())
    pattern = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
    if not pattern.search(source):
        raise SystemExit(f"Marcadores não encontrados em {TARGET}")
    source = pattern.sub(lambda m: block, source)
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"{len(NAMES) + 1} ícones (+{len(DARK_VARIANTS)} escuros) escritos em {TARGET}")


if __name__ == "__main__":
    main()
