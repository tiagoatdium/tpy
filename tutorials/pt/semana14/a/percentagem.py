# 5. A percentagem de títulos com uma palavra, escrita por um colega.
from pathlib import Path

from catalogo import construir, ler_titulos
from indice import Indice


def percentagem(indice: Indice, titulos: list[str], palavra: str) -> float:
  """Devolve a percentagem de títulos com a palavra, com uma casa decimal."""
  return round(100 * len(indice.linhas(palavra)) / len(titulos), 1)


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  for palavra in ["python", "chuva", "jogos"]:
    print(palavra, percentagem(indice, titulos, palavra))
