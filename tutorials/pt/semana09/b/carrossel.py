# 2. Quanto custa retirar o primeiro?
from collections import deque
from timeit import timeit


def com_lista():
  lista.append(lista.pop(0))


def com_deque():
  fila.append(fila.popleft())


def medir(funcao):
  """Devolve o menor de cinco tempos de 1000 chamadas, em milissegundos."""
  return min([timeit(funcao, number=1000) for vez in range(5)]) * 1000


for n in [1000, 100000]:
  lista = list(range(n))
  fila = deque(lista)
  print(f"{n} nós à espera")
  print(f"  pop(0)     {medir(com_lista):.3f} ms")
  print(f"  popleft()  {medir(com_deque):.3f} ms")
