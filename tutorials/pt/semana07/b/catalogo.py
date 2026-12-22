# 2 e 6. Lê um catálogo em CSV e grava-o em JSON
import csv
import json
from pathlib import Path


def ler_csv(caminho):
  """Devolve os livros, um dicionário por linha."""
  with caminho.open(encoding="utf-8", newline="") as f:
    registos = list(csv.DictReader(f))
  return registos


def guardar_json(registos, caminho):
  """Grava os registos em JSON."""
  with caminho.open("w", encoding="utf-8") as f:
    json.dump([], f)


if __name__ == "__main__":
  livros = ler_csv(Path("livros.csv"))
  print(livros)
  guardar_json(livros, Path("livros.json"))
