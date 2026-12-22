# 5. Entrega uma lista de aves a outro programa
import csv
from pathlib import Path


def exportar(aves, caminho):
  """Grava as aves num CSV com cabeçalho."""
  with caminho.open("w", encoding="utf-8", newline="") as f:
    f.write("nome,rara,nota\n")
    for ave in aves:
      f.write(",".join([ave["nome"], str(ave["rara"]), ave["nota"]]) + "\n")


def importar(caminho):
  """Devolve as aves de um CSV, com todos os valores em texto."""
  with caminho.open(encoding="utf-8", newline="") as f:
    return list(csv.DictReader(f))


if __name__ == "__main__":
  aves = [
    {"nome": "Melro", "rara": False, "nota": "Canta cedo"},
    {"nome": "Grifo", "rara": True, "nota": "Voa alto"},
  ]
  exportar(aves, Path("aves.csv"))
