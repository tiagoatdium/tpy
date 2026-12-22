# 1 e 3. Testes das duas pesquisas.
from pesquisa import binaria, linear


def test_linear_no_meio():
  assert linear([3, 8, 12], 8) == 1


def test_linear_ausente():
  assert linear([3, 8, 12], 9) == -1


def test_binaria_no_meio():
  assert binaria([3, 8, 12], 8) == 1


def test_binaria_ausente():
  assert binaria([3, 8, 12], 9) == -1
