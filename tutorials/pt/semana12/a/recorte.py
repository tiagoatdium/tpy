# 4. Uma região de um painel de azulejos.
import numpy as np


def recortar(a, linha, coluna, altura, largura):
  """Devolve uma matriz independente com essa região."""
  return a[linha:linha + altura][coluna:coluna + largura]


if __name__ == "__main__":
  painel = np.array([
    [11, 12, 13, 14],
    [21, 22, 23, 24],
    [31, 32, 33, 34],
  ], dtype=np.uint8)
  print(recortar(painel, 0, 1, 3, 2))
