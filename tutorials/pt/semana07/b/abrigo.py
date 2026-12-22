# 4. Que linhas de um ficheiro se aproveitam?
import csv
from pathlib import Path


def animal(linha):
  """Devolve o nome e a idade de uma linha. Lança ValueError com a razão."""
  return linha


def ler(caminho):
  """Devolve os animais certos e as mensagens de erro."""
  certos = []
  erros = []
  with caminho.open(encoding="utf-8", newline="") as f:
    for numero, linha in enumerate(csv.DictReader(f), start=2):
      try:
        certos.append(animal(linha))
      except ValueError as erro:
        erros.append(f"linha {numero}: {erro}")
  return certos, erros


if __name__ == "__main__":
  certos, erros = ler(Path("animais.csv"))
  print(certos)
  print(erros)
