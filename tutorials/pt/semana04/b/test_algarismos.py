# 6. Testes dos algarismos pares.
from algarismos import pares


def test_um_algarismo():
  assert pares(8) == 1


def test_quatro_algarismos():
  assert pares(2468) == 4


def test_zeros_no_fim():
  assert pares(600) == 3
