# 1. Uma placa com uma seta. O 0 é preto e o 255 é branco.
import matplotlib.pyplot as plt
import numpy as np

SETA = np.array([
  [0, 0, 255, 0, 0],
  [0, 255, 255, 255, 0],
  [255, 0, 255, 0, 255],
  [0, 0, 255, 0, 0],
  [0, 0, 255, 0, 0],
], dtype=np.uint8)

if __name__ == "__main__":
  fig, ax = plt.subplots()
  ax.imshow(SETA)
  plt.show()
