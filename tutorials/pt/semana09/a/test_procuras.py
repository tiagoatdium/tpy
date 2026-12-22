# 5. O mesmo teste para as duas versões.
from procuras import tem_a, tem_b


def confirmar(procura):
  """Experimenta uma das versões com quatro pastas."""
  assert procura(["a", "b"], "b")
  assert procura(["a", ["b", "c"]], "c")
  assert not procura([["a"], "b"], "x")
  assert not procura([], "a")


def test_a():
  confirmar(tem_a)


def test_b():
  confirmar(tem_b)
