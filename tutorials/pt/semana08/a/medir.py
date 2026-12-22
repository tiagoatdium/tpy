# Reserva C. Quanto demora cada ordenação?
from timeit import timeit
from insercao import por_insercao
from ordenacao import ordenar


def com_selecao():
  return ordenar(dados)


def com_insercao():
  return por_insercao(dados)


def com_sorted():
  return sorted(dados)


def medir(funcao):
  """Devolve o menor de cinco tempos de uma chamada, em milissegundos."""
  return min([timeit(funcao, number=1) for vez in range(5)]) * 1000


for n in [500, 1000, 2000]:
  dados = [i * 6185 % 10007 for i in range(n)]
  print(f"{n} números")
  print(f"  seleção   {medir(com_selecao):.3f} ms")
  print(f"  inserção  {medir(com_insercao):.3f} ms")
  print(f"  sorted    {medir(com_sorted):.3f} ms")
