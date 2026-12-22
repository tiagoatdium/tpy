# 1. Dois geradores com a mesma semente.
from random import Random


def nove(gerador):
  """Devolve uma lista com nove inteiros de 0 a 99."""
  return [gerador.randrange(100) for i in range(9)]


a = Random(5)
b = Random(5)
