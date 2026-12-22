# 2. Como é o caminho desta etapa?
import csv
from pathlib import Path

import matplotlib.pyplot as plt


def ler(caminho):
  """Devolve duas listas, com os quilómetros e com as altitudes."""
  kms = []
  altitudes = []
  with caminho.open(encoding="utf-8", newline="") as f:
    for linha in csv.DictReader(f):
      kms.append(int(linha["km"]))
      altitudes.append(linha["altitude"])
  return kms, altitudes


def desenhar(kms, altitudes):
  """Devolve uma figura com a altitude ao longo da etapa."""
  fig, ax = plt.subplots()
  ax.plot(kms, altitudes, marker="o")
  ax.set_xlabel("Distância (km)")
  ax.set_ylabel("Altitude (m)")
  return fig


if __name__ == "__main__":
  kms, altitudes = ler(Path("etapa.csv"))
  figura = desenhar(kms, altitudes)
  figura.savefig("etapa.png")
  plt.show()
