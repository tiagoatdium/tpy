# 8. Quantas posições lê uma pesquisa típica?
import csv
from pathlib import Path
from random import Random
from statistics import median

from visitas import binaria, linear


def consultas(n, quantidade, semente):
  """Devolve uma lista de alvos ao acaso, de 0 a n - 1."""
  return [0] * quantidade


def medianas(n, alvos):
  """Devolve as medianas das visitas da linear e da binária."""
  return 0, 0


if __name__ == "__main__":
  with Path("medidas.csv").open("w", encoding="utf-8", newline="") as f:
    tabela = csv.writer(f)
    tabela.writerow(["n", "linear", "binaria"])
    for n in [8, 16, 32, 64, 128, 256]:
      a, b = medianas(n, consultas(n, 101, 42))
      print(n, a, b)
      tabela.writerow([n, a, b])
