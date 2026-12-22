# 8. Testes das rendas.
from rendas import quantas


def test_limites_contam():
  assert quantas([450, 500, 500, 620, 700], 500, 620) == 3


def test_nenhuma():
  assert quantas([450, 700], 500, 600) == 0


def test_todas():
  assert quantas([450, 500, 700], 0, 1000) == 3
