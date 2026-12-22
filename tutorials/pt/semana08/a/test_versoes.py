# 3. O mesmo teste para as quatro versões.
from versoes import ordenar_a, ordenar_b, ordenar_c, ordenar_d


def em_ordem(lista):
  """Diz se nenhum número é menor do que o anterior."""
  return all(x <= y for x, y in zip(lista, lista[1:]))


def confirmar(ordenar):
  """Experimenta uma das versões com 27 listas."""
  for x in range(3):
    for y in range(3):
      for z in range(3):
        lista = [x, y, z]
        assert em_ordem(ordenar(lista))


def test_a():
  confirmar(ordenar_a)


def test_b():
  confirmar(ordenar_b)


def test_c():
  confirmar(ordenar_c)


def test_d():
  confirmar(ordenar_d)
