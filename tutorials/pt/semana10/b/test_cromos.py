# 8. Testes de Caderneta, em cromos.py.
from cromos import Caderneta


def test_colar():
  c = Caderneta()
  assert c.colar(7)
  assert c.colar(3)
  assert 7 in c
  assert 4 not in c
  assert len(c) == 2


def test_repetido():
  c = Caderneta()
  c.colar(7)
  assert not c.colar(7)
  assert len(c) == 1
