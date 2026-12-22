# 5. Quanto demora procurar o mesmo número 100 vezes?
from timeit import timeit

ALVO = -1


def na_lista():
  return ALVO in lista


def no_conjunto():
  return ALVO in conjunto


def com_conversao():
  return ALVO in set(lista)


def medir(funcao):
  """Devolve o menor de cinco tempos de 100 chamadas, em milissegundos."""
  return min([timeit(funcao, number=100) for vez in range(5)]) * 1000


for n in [100000, 1000]:
  lista = list(range(n))
  conjunto = set(lista)
  print(f"{n} números")
  print(f"  x in lista       {medir(na_lista):.3f} ms")
  print(f"  x in conjunto    {medir(no_conjunto):.3f} ms")
  print(f"  x in set(lista)  {medir(com_conversao):.3f} ms")
