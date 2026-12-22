# 7. Quanto cresce o trabalho das duas pesquisas?
import csv
from pathlib import Path

import matplotlib.pyplot as plt


def series(caminho):
  """Devolve três listas, com os tamanhos, a linear e a binária."""
  return [], [], []


def desenhar(tamanhos, linear, binaria):
  """Devolve uma figura com uma linha para cada pesquisa."""
  fig, ax = plt.subplots()
  return fig


if __name__ == "__main__":
  tamanhos, linear, binaria = series(Path("medidas.csv"))
  figura = desenhar(tamanhos, linear, binaria)
  figura.savefig("pesquisas.png")
  plt.show()
