# 5. Em que nível está um ficheiro?
from collections import deque


def nivel(raiz, nome):
  """Devolve o nível do ficheiro mais próximo da raiz com esse nome ou None."""
  fila = deque([raiz])
  n = 0
  while fila:
    no = fila.popleft()
    if no == nome:
      return n
    if not isinstance(no, str):
      n += 1
      fila.extend(no)
  return None


if __name__ == "__main__":
  print(nivel(["a", ["b", ["c"]]], "c"))
