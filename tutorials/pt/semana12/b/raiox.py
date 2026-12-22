# 4. Duas radiografias inventadas do mesmo osso.
import matplotlib.pyplot as plt
import numpy as np

ESCURA = np.full((20, 30), 10, dtype=np.uint8)
ESCURA[7:13, 2:28] = 60
ESCURA[7:13, 17] = 25
CLARA = ESCURA + 150


def desenhar(esquerda, direita):
  """Devolve uma figura com as duas imagens lado a lado."""
  fig, eixos = plt.subplots(1, 2)
  for ax, a in zip(eixos, [esquerda, direita]):
    ax.imshow(a, cmap="gray")
  return fig


if __name__ == "__main__":
  figura = desenhar(ESCURA, CLARA)
  plt.show()
