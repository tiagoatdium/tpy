# 7. Quantas pessoas há no ginásio de escalada, em cada dia e a cada hora?
import numpy as np

SEMANA = np.array([
  [10, 30, 40, 20],
  [8, 22, 50, 40],
  [16, 44, 38, 10],
])


def hora_cheia(a):
  """Devolve a posição da hora com mais pessoas, somando todos os dias."""
  return a.sum(axis=1).argmax()


if __name__ == "__main__":
  print("Hora mais cheia", hora_cheia(SEMANA))
