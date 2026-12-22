# 3. Um prédio à noite, com algumas janelas acesas.
import matplotlib.pyplot as plt
import numpy as np


def clarear(a, valor):
  """Devolve a imagem com esse valor somado a cada píxel."""
  return np.clip(a + valor, 0, 255)


if __name__ == "__main__":
  foto = np.full((9, 13), 30, dtype=np.uint8)
  foto[1::2, 1::2] = 90
  foto[3::4, 3::4] = 230
  fig, eixos = plt.subplots(1, 2)
  for ax, a, titulo in zip(eixos, [foto, clarear(foto, 40)], ["Antes", "Depois"]):
    ax.imshow(a, cmap="gray", vmin=0, vmax=255)
    ax.set_title(titulo)
  plt.show()
