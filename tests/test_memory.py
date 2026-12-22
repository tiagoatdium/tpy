"""Modo Caixas do painel de variáveis: o desenho da memória que o processo
auxiliar envia (memory_graph) e o que o editor desenha com ele."""

import textwrap
import unittest

from support import BackendDriver, GuiTestCase, HelperTestCase, tk, tpy, write


def scope(memory, index=0):
    """{nome: referência} das variáveis de um âmbito."""
    return dict(memory["frames"][index])


def objects(memory):
    return dict(memory["objects"])


class MemoryGraphTests(HelperTestCase):
    def memory(self, source):
        path = write(self.folder, "prog.py", source)
        events = self.start(run_path=path)
        return next(m for m in events if m["ev"] == "variables")["memory"]

    def test_two_names_for_the_same_list(self):
        memory = self.memory("""\
            a = [1, 2, 3]
            b = a
            b.append(4)
            c = a[:]
            n = 3
            nome = 'Ana'
            """)
        names = scope(memory)
        self.assertEqual(list(names), ["a", "b", "c", "n", "nome"])    # pela ordem do programa
        self.assertEqual(names["a"], names["b"])                     # a mesma lista
        self.assertNotEqual(names["a"], names["c"])                  # uma cópia
        self.assertEqual(names["n"], {"v": "3"})                     # números e textos no sítio
        self.assertEqual(names["nome"], {"v": "'Ana'"})
        lists = objects(memory)
        self.assertEqual(len(lists), 2)
        self.assertEqual(lists[names["a"]["id"]],
                         {"type": "list", "kind": "list",
                          "items": [{"v": "1"}, {"v": "2"}, {"v": "3"}, {"v": "4"}]})

    def test_nested_shared_cyclic_and_big(self):
        memory = self.memory("""\
            class Ponto:
                def __init__(self, x, y):
                    self.x = x
                    self.y = y

            def f(x):
                return x

            m = [[0] * 3] * 3
            d = {"ana": [12, 15], "rui": m}
            p = Ponto(1, "dois")
            ciclo = [1]
            ciclo.append(ciclo)
            grande = list(range(100))
            s = {7}
            t = (m, 5)
            """)
        names = scope(memory)
        found = objects(memory)
        inner = found[names["m"]["id"]]["items"]
        self.assertEqual(len({ref["id"] for ref in inner}), 1)       # três setas, uma lista
        d = found[names["d"]["id"]]
        self.assertEqual(d["kind"], "dict")
        self.assertEqual(d["items"][0][0], {"v": "'ana'"})
        self.assertEqual(d["items"][1][1], names["m"])               # a mesma lista m
        p = found[names["p"]["id"]]
        self.assertEqual((p["type"], p["kind"]), ("Ponto", "object"))
        self.assertEqual(p["items"], [["x", {"v": "1"}], ["y", {"v": "'dois'"}]])
        ciclo = found[names["ciclo"]["id"]]
        self.assertEqual(ciclo["items"][1], names["ciclo"])          # contém-se a si própria
        grande = found[names["grande"]["id"]]
        self.assertEqual(len(grande["items"]), tpy._Helper.MAX_ITEMS)
        self.assertEqual(grande["more"], 100 - tpy._Helper.MAX_ITEMS)
        self.assertEqual(found[names["s"]["id"]]["kind"], "set")
        self.assertEqual(found[names["t"]["id"]]["type"], "tuple")
        self.assertEqual(names["f"], {"v": "f(x)", "k": "def"})
        self.assertEqual(names["Ponto"], {"v": "class Ponto", "k": "class"})

    def test_too_many_objects_are_written_in_place(self):
        memory = self.memory("tabela = [[[i] for i in range(20)] for j in range(20)]\n")
        found = objects(memory)
        self.assertEqual(len(found), tpy._Helper.MAX_OBJECTS)
        outer = found[scope(memory)["tabela"]["id"]]
        self.assertEqual(outer["more"], 20 - tpy._Helper.MAX_ITEMS)   # «+8»
        # As listas que já não cabem no desenho ficam escritas no sítio.
        inline = [ref["v"] for entry in found.values() for ref in entry["items"]
                  if "v" in ref]
        self.assertIn("[0]", inline)

    def test_a_broken_class_does_not_break_the_panel(self):
        memory = self.memory("""\
            class Estranha:
                def __getattribute__(self, name):
                    raise ValueError("não")

            e = Estranha()
            n = 1
            """)
        names = scope(memory)
        self.assertIn("v", names["e"])
        self.assertEqual(names["n"], {"v": "1"})

    def test_console_and_step_send_memory(self):
        self.start()
        events = self.driver.exec("x = [1]\ny = x")
        memory = next(m for m in events if m["ev"] == "variables")["memory"]
        self.assertEqual(scope(memory)["x"], scope(memory)["y"])
        self.driver.close()
        path = write(self.folder, "f.py", """\
            def junta(lista, valor):
                lista.append(valor)

            notas = [12, 15]
            junta(notas, 18)
            """)
        self.driver = BackendDriver(self.folder, run_path=path, step=True)
        pause = self.driver.events_until("paused")[-1]
        while [f["name"] for f in pause["frames"]] != ["", "junta"]:
            pause = self.driver.step("into")
        memory = pause["memory"]
        self.assertEqual(len(memory["frames"]), 2)                   # um por chamada
        self.assertEqual(scope(memory, 0)["notas"], scope(memory, 1)["lista"])
        self.assertEqual(scope(memory, 1)["valor"], {"v": "18"})


class IndexTests(HelperTestCase):
    """Os nomes usados como índices (v[i]) ficam com uma seta por baixo da célula."""

    def pairs(self, source):
        import ast
        tree = ast.parse(textwrap.dedent(source))
        return {node.name: tpy._index_pairs(node.body) for node in tree.body
                if isinstance(node, ast.FunctionDef)}

    def test_which_names_are_indices(self):
        found = self.pairs("""\
            def pesquisa(v, x):
                lo, hi = 0, len(v) - 1
                while lo <= hi:
                    mid = (lo + hi) // 2
                    if v[mid] < x:
                        lo = mid + 1
                    else:
                        hi = mid - 1

            def bolha(v):
                n = len(v)
                for i in range(n - 1):
                    for j in range(n - 1 - i):
                        if v[j] > v[j + 1]:
                            v[j], v[j + 1] = v[j + 1], v[j]

            def soma(v, m):
                total = 0
                for i, x in enumerate(v):
                    total = total + x
                k = 0
                while k < len(v):
                    total += v[k] + m[w[k]]
                    k += 1
                return total
            """)
        self.assertEqual(found["pesquisa"], {("lo", "v"), ("hi", "v"), ("mid", "v")})
        self.assertEqual(found["bolha"], {("n", "v"), ("i", "v"), ("j", "v")})
        # total não é um índice; m[w[k]] não faz de k um índice de m.
        self.assertEqual(found["soma"], {("i", "v"), ("k", "v"), ("k", "w")})

    def test_program_step_and_console_send_the_indices(self):
        path = write(self.folder, "prog.py", """\
            def troca(lista, a, b):
                lista[a], lista[b] = lista[b], lista[a]

            v = [5, 1, 4]
            i = 1
            longe = 10
            troca(v, i, i + 1)
            print(v[i], v[longe % 3])
            """)
        events = self.start(run_path=path)
        memory = next(m for m in events if m["ev"] == "variables")["memory"]
        names = scope(memory)
        # longe = 10 não cabe na lista: fica sem seta.
        self.assertEqual(memory["indices"], [[[names["v"]["id"], "i", 1]]])
        self.driver.close()
        self.driver = BackendDriver(self.folder, run_path=path, step=True)
        pause = self.driver.events_until("paused")[-1]
        while [f["name"] for f in pause["frames"]] != ["", "troca"]:
            pause = self.driver.step("into")
        memory = pause["memory"]
        lista = scope(memory, 1)["lista"]["id"]
        self.assertEqual(memory["indices"][1], [[lista, "a", 1], [lista, "b", 2]])
        self.driver.step("continue", until="ready")
        self.driver.close()
        self.start()
        self.driver.exec("w = [1, 2]")
        events = self.driver.exec("j = 2\nprint(w[j - 1])")
        memory = next(m for m in events if m["ev"] == "variables")["memory"]
        self.assertEqual(memory["indices"], [[[scope(memory)["w"]["id"], "j", 2]]])


class BoxesTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.panel = self.app.console.variables
        self.panel.set_view("boxes")
        self.view = self.panel.boxes

    def texts(self):
        canvas = self.view.canvas
        return [canvas.itemcget(i, "text") for i in canvas.find_all()
                if canvas.type(i) == "text"]

    def changed_cells(self):
        canvas = self.view.canvas
        return [i for i in canvas.find_all() if canvas.type(i) == "rectangle"
                and canvas.itemcget(i, "fill") == tpy.THEME["accent_soft"]]

    def test_choice_is_remembered_and_the_table_comes_back(self):
        self.assertTrue(self.view.winfo_ismapped() or self.view.winfo_manager())
        self.assertEqual(self.app.config["variables_view"], "boxes")
        self.assertEqual(str(self.panel.view_buttons["boxes"].cget("style")), "SmallOn.TButton")
        self.panel.set_view("table")
        self.assertEqual(self.view.winfo_manager(), "")
        self.assertEqual(self.app.config["variables_view"], "table")
        self.panel.set_view("boxes")
        self.app.quit()
        self.root = tk.Tk()
        self.app = tpy.App(self.root)
        self.wait(lambda: self.app.state == "idle")
        self.assertEqual(self.app.console.variables.view, "boxes")

    def test_shared_list_and_layout(self):
        self.write("a.py", "a = [1, 2, 3]\nb = a\nc = a[:]\nm = [[0] * 2] * 3\n"
                           "d = {'k': [5], 'm': m}\nn = 7\n")
        self.run_file("a.py")
        self.wait(lambda: self.view.object_boxes)
        self.root.update()
        names = scope(self.panel.memory)
        boxes = self.view.object_boxes
        self.assertEqual(len(boxes), 6)        # a, c, m, a lista de m, d e a lista de d
        self.assertEqual(names["a"], names["b"])
        # As setas de a e b chegam à mesma caixa; a de c, a outra.
        targets = [key for x, y, key, below in self.view.arrows]
        self.assertEqual(targets.count(names["a"]["id"]), 2)
        self.assertEqual(targets.count(names["m"]["id"]), 2)        # m e d['m']
        inner = objects(self.panel.memory)[names["m"]["id"]]["items"][0]["id"]
        self.assertEqual(targets.count(inner), 3)
        # Nenhuma caixa por cima de outra, e todas à direita das variáveis.
        rects = list(boxes.values())
        for i, (ax0, ay0, ax1, ay1) in enumerate(rects):
            for bx0, by0, bx1, by1 in rects[i + 1:]:
                self.assertFalse(ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1)
        self.assertIn("7", self.texts())                             # n escrito no sítio
        self.assertEqual(self.changed_cells(), [])                   # primeira vez: nada realçado

    def test_each_variable_has_its_band(self):
        # O que está dentro do dicionário de c fica junto dele, antes da lista
        # de l (e não por baixo dela, por ter sido posta depois).
        self.write("a.py", "a = {1: [1, 2, 3], 2: [3, 4, 5]}\nc = dict(a)\nc[1] = [7, 8, 9]\n"
                           "l = list(range(10))\n")
        self.run_file("a.py")
        self.wait(lambda: len(self.view.object_boxes) == 6)
        names, found = scope(self.panel.memory), objects(self.panel.memory)
        boxes = self.view.object_boxes
        c_dict = boxes[names["c"]["id"]]
        seven = boxes[found[names["c"]["id"]]["items"][0][1]["id"]]
        l_list = boxes[names["l"]["id"]]
        self.assertGreater(seven[0], c_dict[2])                       # à direita do dicionário
        self.assertAlmostEqual(seven[1], c_dict[1], delta=1)         # na mesma linha
        self.assertLess(seven[3], l_list[1])                          # antes da faixa de l

    def test_changes_are_highlighted(self):
        self.type_in_console("x = [1, 2]")
        self.wait(lambda: self.app.state == "idle" and self.view.object_boxes)
        self.type_in_console("y = x")
        self.wait(lambda: self.app.state == "idle" and len(self.view.arrows) == 2)
        self.assertEqual(len(self.changed_cells()), 1)               # a variável nova y
        self.type_in_console("y.append(3)")
        self.wait(lambda: self.app.state == "idle" and "3" in self.texts())
        self.assertEqual(len(self.changed_cells()), 1)               # só o 3, na lista
        # Um programa novo não compara com o anterior.
        self.run_file("prog.py")
        self.wait(lambda: "x" not in scope(self.panel.memory))
        self.assertEqual(self.changed_cells(), [])

    def test_stepping_draws_every_call(self):
        app = self.app
        path = self.write("f.py", "def junta(lista, valor):\n    lista.append(valor)\n\n"
                                  "notas = [12, 15]\njunta(notas, 18)\nprint(notas)\n")
        app.open_file(path)
        app.step_current()
        for count in range(1, 8):
            self.wait(lambda: len(app.steps) == count and not app.step_waiting)
            if app.steps[-1]["frames"][-1]["name"] == "junta":
                break
            app.step_key("right")
        self.root.update()
        texts = self.texts()
        self.assertIn(app.frame_label(app.steps[-1]["frames"][0]), texts)
        self.assertIn(app.frame_label(app.steps[-1]["frames"][1]), texts)
        self.assertEqual(self.panel.calls_box.winfo_manager(), "")   # a lista não é precisa
        targets = [key for x, y, key, below in self.view.arrows]
        self.assertEqual(len(targets), 2)
        self.assertEqual(len(set(targets)), 1)                       # notas e lista: a mesma
        # Clicar no título do programa principal mostra a sua linha.
        canvas = self.view.canvas
        title = canvas.find_withtag("frame0")[0]
        x0, y0, x1, y1 = canvas.bbox(title)
        canvas.event_generate("<Motion>", x=x0 + 3, y=y0 + 3)
        canvas.event_generate("<Button-1>", x=x0 + 3, y=y0 + 3)
        self.root.update()
        self.assertEqual(app.current_tab().text.index("insert"), "5.0")
        # Na tabela, a lista das chamadas volta.
        self.panel.set_view("table")
        self.assertEqual(self.panel.calls_box.winfo_manager(), "pack")
        self.panel.set_view("boxes")
        steps = len(app.steps)
        app.step_key("right")
        self.wait(lambda: len(app.steps) > steps and not app.step_waiting)
        self.assertIn("18", self.texts())
        self.assertEqual(len(self.changed_cells()), 1)              # o 18, acabado de juntar
        app.step_key("continue")
        self.wait(lambda: app.state == "idle")

    def test_zoom(self):
        self.write("z.py", "a = [1, 2, 3]\nb = a\n")
        self.run_file("z.py")
        self.wait(lambda: self.view.object_boxes)
        self.root.update()
        view, canvas = self.view, self.view.canvas
        self.assertTrue(view.zoom_bar.winfo_manager())
        self.assertEqual(view.zoom_label.cget("text"), "100%")

        def width():
            (key, (x0, y0, x1, y1)), = view.object_boxes.items()
            return x1 - x0

        before = width()
        # Ctrl + roda do rato por cima do desenho, ou os botões do canto.
        def wheel(delta, times):
            for _ in range(times):
                canvas.event_generate("<Control-MouseWheel>", delta=delta, x=5, y=5)
            self.root.update()

        wheel(120, 3)
        self.assertEqual(view.zoom, 1.5)
        self.assertGreater(width(), before)
        wheel(-120, 6)
        self.assertEqual(view.zoom, 0.7)
        self.assertLess(width(), before)
        for _ in range(30):                           # sem passar dos limites
            view.zoom_by(+1)
        self.assertEqual(view.zoom, view.ZOOM_LEVELS[-1])
        self.assertEqual(view.zoom_label.cget("text"), "300%")
        # Os botões ficam fora do desenho.
        self.root.update()
        self.assertGreaterEqual(view.zoom_bar.winfo_rooty(),
                                canvas.winfo_rooty() + canvas.winfo_height())
        view.zoom_label.invoke()                      # a percentagem volta a 100%
        self.assertEqual((view.zoom, width()), (1.0, before))
        view.zoom_by(+1)
        self.app.quit()
        self.root = tk.Tk()
        self.app = tpy.App(self.root)
        self.wait(lambda: self.app.state == "idle")
        self.assertEqual(self.app.console.variables.boxes.zoom, 1.1)   # fica guardado

    def test_indices_point_at_the_cells(self):
        self.write("b.py", "v = [5, 1, 4, 2]\ni = j = 1\nfim = len(v)\n"
                           "print(v[i], v[j], v[fim - 1])\n")
        self.run_file("b.py")
        self.wait(lambda: self.view.object_boxes)
        self.root.update()
        canvas = self.view.canvas
        labels = {canvas.itemcget(i, "text"): canvas.coords(i)
                  for i in canvas.find_withtag("index")}
        self.assertEqual(set(labels), {"i, j", "fim"})               # na mesma célula: juntos
        (x0, y0, x1, y1), = self.view.object_boxes.values()
        cell = (x1 - x0) / 4
        self.assertAlmostEqual(labels["i, j"][0], x0 + 1.5 * cell, delta=2)
        self.assertGreater(labels["fim"][0], x1)                       # depois do fim
        dashed = [i for i in canvas.find_all() if canvas.type(i) == "rectangle"
                  and canvas.itemcget(i, "dash")]
        self.assertEqual(len(dashed), 1)
        self.assertLess(labels["fim"][1], y1)                          # dentro da caixa

    def test_double_click_writes_the_name(self):
        self.write("v.py", "idade = 20\n")
        self.run_file("v.py")
        self.wait(lambda: "idade" in self.texts())
        self.root.update()
        canvas = self.view.canvas
        item = next(i for i in canvas.find_withtag("name")
                    if canvas.itemcget(i, "text") == "idade")
        x0, y0, x1, y1 = canvas.bbox(item)
        for event in ("<ButtonPress-1>", "<ButtonRelease-1>", "<ButtonPress-1>"):
            canvas.event_generate(event, x=(x0 + x1) // 2, y=(y0 + y1) // 2)
        self.assertEqual(self.app.console._input_text(), "idade")


if __name__ == "__main__":
    unittest.main()
