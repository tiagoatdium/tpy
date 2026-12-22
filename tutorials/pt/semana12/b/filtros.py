# 2. Uma imagem com todos os tons de cinzento, do preto ao branco.
import matplotlib.pyplot as plt
import numpy as np


def inverter(a):
  """Devolve o negativo da imagem."""
  return a.copy()


def aplicar_limiar(a, limite):
  """Devolve a imagem só com preto e branco."""
  return a.copy()


if __name__ == "__main__":
  tons = np.zeros((128, 256), dtype=np.uint8)
  tons[:] = np.arange(256)
  imagens = [tons, inverter(tons), aplicar_limiar(tons, 128)]
  fig, eixos = plt.subplots(1, 3)
  for ax, a, titulo in zip(eixos, imagens, ["Original", "Inversão", "Limiar"]):
    ax.imshow(a, cmap="gray", vmin=0, vmax=255)
    ax.set_title(titulo)
  plt.show()
