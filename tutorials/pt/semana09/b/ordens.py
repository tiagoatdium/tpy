# 4. A mesma árvore, por ordens diferentes.
from collections import deque


def listar(no):
  """Devolve a lista dos ficheiros, pela ordem da recursão."""
  if isinstance(no, str):
    return [no]
  ficheiros = []
  for filho in no:
    ficheiros += listar(filho)
  return ficheiros


if __name__ == "__main__":
  raiz = ["a", [["b"], "c"], [], "d"]
  print(listar(raiz))
