# 8. Quantos nós esperam ao mesmo tempo?
from collections import deque


def maximo(raiz, com_fila):
  """Devolve o maior número de nós à espera durante uma visita completa."""
  espera = deque([raiz])
  maior = 1
  while espera:
    if com_fila:
      no = espera.popleft()
    else:
      no = espera.pop()
    if not isinstance(no, str):
      espera.extend(no)
    if len(espera) > maior:
      maior = len(espera)
  return maior


larga = "a"
for i in range(4):
  larga = [larga] * 10

funda = "a"
for i in range(1000):
  funda = ["a", funda]

print("larga, com fila ", maximo(larga, True))
print("larga, com pilha", maximo(larga, False))
print("funda, com fila ", maximo(funda, True))
print("funda, com pilha", maximo(funda, False))
