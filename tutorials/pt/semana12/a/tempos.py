# 9. Quanto demora duplicar todos os números?
from timeit import timeit

import numpy as np


def ciclo_na_lista():
  return [2 * x for x in lista]


def array_inteiro():
  return 2 * a


def ciclo_no_array():
  return [2 * x for x in a]


def medir(funcao):
  """Devolve o menor de cinco tempos de 20 chamadas, em milissegundos."""
  return min([timeit(funcao, number=20) for vez in range(5)]) * 1000


for n in [5, 100000]:
  lista = list(range(n))
  a = np.arange(n)
  print(f"{n} números")
  print(f"  ciclo na lista  {medir(ciclo_na_lista):.4f} ms")
  print(f"  array inteiro   {medir(array_inteiro):.4f} ms")
  print(f"  ciclo no array  {medir(ciclo_no_array):.4f} ms")
