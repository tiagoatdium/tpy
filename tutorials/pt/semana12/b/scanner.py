# 5. Um scanner com a lâmpada a falhar. As quatro linhas da folha são iguais.
import numpy as np


def nivelar(a):
  """Tira a cada píxel a média da sua linha."""
  return a - a.mean(axis=1)


if __name__ == "__main__":
  folha = np.array([
    [200, 160, 160, 200],
    [120, 80, 80, 120],
    [180, 140, 140, 180],
    [90, 50, 50, 90],
  ], dtype=np.uint8)
  print(nivelar(folha))
