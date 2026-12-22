# Lê o catálogo e constrói o índice.
from pathlib import Path

from indice import Indice


def palavras(texto):
  """Devolve as palavras do texto, em minúsculas."""
  return texto.lower().split()


def ler_titulos(caminho):
  """Devolve a lista dos títulos, pela ordem do ficheiro."""
  return []


def construir(titulos):
  """Devolve um índice com os títulos numerados a partir de 1."""
  return Indice()


def carregar(caminho):
  """Lê o ficheiro e devolve o índice."""
  return construir(ler_titulos(caminho))


if __name__ == "__main__":
  indice = carregar(Path("titulos.txt"))
  for consulta in ["PYTHON", "python algoritmos", "dados dados", "python redes"]:
    print(consulta, indice.pesquisar(consulta))
