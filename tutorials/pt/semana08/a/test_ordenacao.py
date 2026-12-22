# 2. Testes da ordenação por seleção.
from ordenacao import ordenar


def test_ordem():
  assert ordenar([(9, "Bia"), (7, "Rui")]) == [(7, "Rui"), (9, "Bia")]


def test_preserva_entrada():
  a = [(9, "Bia"), (7, "Rui")]
  copia = a[:]
  ordenar(a)
  assert a == copia
