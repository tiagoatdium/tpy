# 6. Gelo no mar, visto de um satélite. Cada píxel cobre 1 km².
import matplotlib.pyplot as plt
import numpy as np


def criar():
  """Devolve a imagem, com 30 linhas e 40 colunas."""
  y = np.array([[i] for i in range(30)])
  x = np.arange(40)
  mar = 5 + (7 * y + 11 * x) % 30 + (5 * y + 3 * x) % 30
  gelo = 84 + (13 * y + 5 * x) % 45 + (3 * y + 17 * x) % 45
  distancia = (y - 13) ** 2 + (x - 22) ** 2
  return np.where(distancia < 120, gelo, mar).astype(np.uint8)


if __name__ == "__main__":
  fig, ax = plt.subplots()
  ax.imshow(criar(), cmap="gray", vmin=0, vmax=255)
  plt.show()
