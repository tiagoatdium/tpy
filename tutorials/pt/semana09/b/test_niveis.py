# 5. Testes de nivel, em niveis.py.
from niveis import nivel


def test_na_raiz():
  assert nivel(["a", "b"], "b") == 1


def test_tres_niveis():
  raiz = ["a", ["b", ["c"]]]
  assert nivel(raiz, "a") == 1
  assert nivel(raiz, "b") == 2
  assert nivel(raiz, "c") == 3


def test_ausente():
  assert nivel(["a", ["b"]], "x") is None
