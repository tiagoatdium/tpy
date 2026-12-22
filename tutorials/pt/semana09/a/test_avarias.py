# 3. Um teste para cada função de avarias.py.
from avarias import par, positivos, soma_algarismos, vogais


def test_par():
  assert par(0)
  assert par(8)


def test_soma_algarismos():
  assert soma_algarismos(7) == 7


def test_vogais():
  assert vogais("") == 0
  assert vogais("aia") == 3


def test_positivos():
  assert positivos([3, -1, 4]) == [3, 4]
