# Analisa o catálogo: conta, escolhe, grava e desenha.
from pathlib import Path

from catalogo import construir, ler_titulos
from indice import Indice


def contagens(indice: Indice) -> dict[str, int]:
  """Diz em quantos títulos está cada palavra."""
  resultado = {}
  for palavra in indice.dados:
    resultado[palavra] = len(indice.dados[palavra])
  return resultado


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  dados = contagens(indice)
  print(len(dados), "palavras diferentes em", len(titulos), "linhas")
