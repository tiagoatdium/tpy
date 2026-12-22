# 6. Quanto se espera por uma erupção?
import csv
from pathlib import Path

import matplotlib.pyplot as plt


def ler(caminho):
  """Devolve a lista dos minutos entre erupções."""
  with caminho.open(encoding="utf-8", newline="") as f:
    return [int(linha["minutos"]) for linha in csv.DictReader(f)]


def desenhar(valores):
  """Devolve um histograma dos valores."""
  fig, ax = plt.subplots()
  ax.hist(valores, bins=[30, 60, 90, 120], edgecolor="white")
  ax.set_xlabel("Espera (minutos)")
  ax.set_ylabel("Número de erupções")
  return fig


if __name__ == "__main__":
  figura = desenhar(ler(Path("geiser.csv")))
  figura.savefig("geiser.png")
  plt.show()
