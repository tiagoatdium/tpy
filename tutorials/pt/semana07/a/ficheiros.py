# 5 e 6. Quantas linhas tem um ficheiro?
from pathlib import Path


def ler(caminho):
  """Devolve a lista das linhas ou None se o ficheiro não existir."""
  return []


def resumir(origem, destino):
  """Grava em destino o número de linhas de origem. Diz se conseguiu."""
  with destino.open("w", encoding="utf-8") as f:
    linhas = ler(origem)
    if linhas is None:
      return False
    f.write(str(len(linhas)))
  return True


if __name__ == "__main__":
  print(ler(Path("titulos.txt")))
  print(resumir(Path("titulos.txt"), Path("resumo.txt")))
