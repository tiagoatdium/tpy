# 8. Testes de consultas e medianas, em experiencia.py.
from experiencia import consultas, medianas


def test_medianas():
  assert medianas(4, [0, 2, 3]) == (3, 2)


def test_consultas():
  alvos = consultas(8, 50, 42)
  assert len(alvos) == 50
  assert alvos == consultas(8, 50, 42)
