# 3. Qual é o ficheiro mais próximo da raiz?
from collections import deque


def primeiro(raiz):
  """Devolve o ficheiro mais próximo da raiz ou None. Num empate, o da esquerda."""
  fila = deque([raiz])
  # Falta o ciclo.
  return None


if __name__ == "__main__":
  print(primeiro([["fundo"], "perto", ["outro"]]))
