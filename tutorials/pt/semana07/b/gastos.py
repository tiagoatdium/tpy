# 3. Quanto custou o passeio?
import csv
from pathlib import Path


def ler(caminho):
  """Devolve os gastos, um dicionário por linha."""
  with caminho.open(encoding="utf-8", newline="") as f:
    return list(csv.DictReader(f))


if __name__ == "__main__":
  gastos = ler(Path("gastos.csv"))
  print(gastos[0])
