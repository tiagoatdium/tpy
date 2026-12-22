"""Vista «Chamadas»: a árvore das chamadas das funções (processo auxiliar e desenho)."""

import unittest

from support import BackendDriver, GuiTestCase, HelperTestCase, tpy, write

FIB = """\
    def fib(n):
        if n < 2:
            return n
        return fib(n - 1) + fib(n - 2)

    print(fib(4))
    """


class CallTreeHelperTests(HelperTestCase):
    def tree(self, events):
        found = [m for m in events if m["ev"] == "calltree"]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_recursion_arguments_and_returns(self):
        path = write(self.folder, "fib.py", FIB)
        events = self.start(run_path=path, calls=True)
        tree = self.tree(events)
        calls = tree["calls"]
        self.assertEqual(len(calls), 9)                                # fib(4) faz 9 chamadas
        self.assertEqual([c["args"] for c in calls], ["4", "3", "2", "1", "0", "1", "2", "1", "0"])
        self.assertEqual([c["parent"] for c in calls], [None, 0, 1, 2, 2, 1, 0, 6, 6])
        self.assertEqual((calls[0]["line"], calls[1]["line"]), (6, 4))  # onde foi chamada
        self.assertEqual(dict(tree["returns"])[0], "3")
        self.assertEqual(tree["more"], 0)
        # Chega antes do fim do programa (o editor junta-a antes de fechar o passo a passo).
        kinds = [m["ev"] for m in events]
        self.assertLess(kinds.index("calltree"), kinds.index("finished"))
        self.driver.close()
        events = self.start(run_path=path)                            # sem a vista: nada
        self.assertNotIn("calltree", [m["ev"] for m in events])

    def test_errors_objects_and_the_limit(self):
        path = write(self.folder, "prog.py", """\
            class Conta:
                def __init__(self, saldo):
                    self.saldo = saldo

                def levanta(self, valor):
                    try:
                        int("a")
                    except ValueError:
                        pass                       # apanhada: não é um erro da chamada
                    if valor > self.saldo:
                        raise ValueError("sem saldo")
                    return self.saldo - valor

            c = Conta(10)
            c.levanta(3)
            try:
                c.levanta(50)
            except ValueError:
                pass
            for i in range(600):
                abs(c.levanta(1))
            lista = [x * 2 for x in range(3)]
            """)
        tree = self.tree(self.start(run_path=path, calls=True))
        calls, returns = tree["calls"], dict(tree["returns"])
        self.assertEqual([(c["name"], c["args"]) for c in calls[:3]],
                         [("Conta", "10"), ("levanta", "3"), ("levanta", "50")])
        self.assertEqual([returns[0], returns[1], returns[2]], ["", "7", None])
        self.assertEqual(len(calls), tpy._CallTree.MAX_CALLS)          # sem a compreensão
        self.assertEqual(tree["more"], 603 - tpy._CallTree.MAX_CALLS)

    def test_step_by_step_and_console(self):
        path = write(self.folder, "fib.py", FIB)
        self.driver = BackendDriver(self.folder, run_path=path, step=True)
        pause = self.driver.events_until("paused")[-1]
        seen = []
        while len(pause["frames"]) < 4:
            pause = self.driver.step("into")
            seen += pause["tree"]["calls"]
        self.assertEqual([c["args"] for c in seen], ["4", "3", "2"])
        self.assertEqual(pause["tree"]["active"], [0, 1, 2])
        self.driver.backend.send(cmd="step", mode="continue", breakpoints={})
        events = self.driver.events_until("ready")
        rest = self.tree(events)
        self.assertEqual(len(rest["calls"]), 6)                         # as que faltavam
        self.driver.close()
        self.start()
        self.driver.exec("def g(x):\n    return x * 2\n")
        self.driver.backend.send(cmd="exec", src="g(g(1))", calls=True)
        tree = self.tree(self.driver.events_until("ready"))
        self.assertTrue(tree["console"])
        self.assertEqual([(c["args"], c["parent"]) for c in tree["calls"]],
                         [("1", None), ("2", None)])
        self.assertEqual(tree["returns"], [[0, "2"], [1, "4"]])


class CallTreeViewTests(GuiTestCase):
    def setUp(self):
        super().setUp()
        self.panel = self.app.console.variables
        self.panel.set_view("calls")
        self.view = self.panel.calls_view

    def texts(self, tag="all"):
        canvas = self.view.canvas
        return [canvas.itemcget(i, "text") for i in canvas.find_withtag(tag)
                if canvas.type(i) == "text"]

    def test_initial_message_follows_panel_width(self):
        canvas = self.view.canvas
        self.root.update()
        message, = canvas.find_all()
        margin = canvas.coords(message)[0]
        for sash in (None, 200, 600):
            if sash is not None:
                self.app.console.split.sashpos(0, sash)
                self.root.update()
            width = float(canvas.itemcget(message, "width"))
            self.assertEqual(width, canvas.winfo_width() - 2 * margin)

    def test_the_tree_of_a_run(self):
        self.assertTrue(self.view.winfo_manager())
        self.assertEqual(self.panel.empty.winfo_manager(), "")         # a árvore tem o seu aviso
        self.assertIn(tpy._("The tree of the function calls appears here: run a program "
                            "(or Step by step) with this view open, or call a function "
                            "in the console."), self.texts())
        self.write("fib.py", FIB.replace("    ", "", 1).replace("\n    ", "\n"))
        self.run_file("fib.py")
        self.wait(lambda: len(self.view.node_boxes) == 9)
        texts = self.texts()
        self.assertIn("programa principal", texts)
        self.assertEqual(texts.count("fib(1)"), 3)
        self.assertEqual(sorted(self.texts("result")), ["0", "0", "1", "1", "1", "1", "1", "2", "3"])
        # Nenhuma caixa por cima de outra; os filhos por baixo do pai.
        boxes = self.view.node_boxes
        rects = list(boxes.values())
        for i, (ax0, ay0, ax1, ay1) in enumerate(rects):
            for bx0, by0, bx1, by1 in rects[i + 1:]:
                self.assertFalse(ax0 < bx1 and bx0 < ax1 and ay0 < by1 and by0 < ay1)
        self.assertGreater(boxes[1][1], boxes[0][3])
        # Clicar numa chamada mostra a linha que a fez.
        canvas = self.view.canvas
        x0, y0, x1, y1 = boxes[1]
        canvas.xview_moveto(0)
        canvas.yview_moveto(0)
        self.root.update()
        x, y = x0 - canvas.canvasx(0) + 3, y0 - canvas.canvasy(0) + 3
        canvas.event_generate("<Motion>", x=x, y=y)
        canvas.event_generate("<Button-1>", x=x, y=y)
        self.root.update()
        self.assertEqual(self.app.current_tab().text.index("insert"), "4.0")
        self.assertEqual(self.app.config["variables_view"], "calls")

    def test_step_by_step_shows_the_tree_so_far(self):
        app = self.app
        path = self.write("fib.py", "def fib(n):\n    if n < 2:\n        return n\n"
                                    "    return fib(n - 1) + fib(n - 2)\n\nprint(fib(3))\n")
        app.open_file(path)
        app.step_current()
        self.wait(lambda: app.steps and not app.step_waiting)
        while len(app.steps[-1]["frames"]) < 3:                         # dentro de fib(2)
            count = len(app.steps)
            app.step_key("right")
            self.wait(lambda: len(app.steps) > count and not app.step_waiting)
        self.root.update()
        self.assertEqual(sorted(self.view.node_boxes), [0, 1])
        canvas = self.view.canvas
        filled = [i for i in canvas.find_withtag("node") if canvas.type(i) == "rectangle"
                  and canvas.itemcget(i, "fill") == tpy.THEME["accent_soft"]]
        self.assertEqual(len(filled), 1)                                # a chamada atual
        self.assertIn("n1", canvas.gettags(filled[0]))
        # Recuar: a árvore volta a esse passo.
        app.step_key("back")
        self.root.update()
        self.assertEqual(sorted(self.view.node_boxes), [0])
        app.step_key("right")                                          # volta ao último passo
        app.step_key("continue")
        self.wait(lambda: app.state == "idle" and len(self.view.node_boxes) == 5)
        self.assertEqual(sorted(self.texts("result")), ["0", "1", "1", "1", "2"])

    def test_console_calls(self):
        self.type_in_console("def g(x): return x + 1")
        self.wait(lambda: self.app.state == "idle")
        self.type_in_console("g(g(1))")
        self.wait(lambda: self.app.state == "idle" and len(self.view.node_boxes) == 2)
        self.assertIn(">>>", self.texts())
        self.type_in_console("y = 5")                                   # sem chamadas: fica
        self.wait(lambda: self.app.state == "idle")
        self.assertEqual(len(self.view.node_boxes), 2)


if __name__ == "__main__":
    unittest.main()
