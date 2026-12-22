# Lê o catálogo e constrói o índice.
from pathlib import Path

from indice import Indice
from texto import palavras


def ler_titulos(caminho: Path) -> list[str]:
  """Devolve um título por linha. Uma linha vazia dá um título vazio."""
  with caminho.open(encoding="utf-8-sig") as f:
    return [linha.strip() for linha in f]


def construir(titulos: list[str]) -> Indice:
  """Devolve um índice com os títulos numerados a partir de 1."""
  indice = Indice()
  for numero, titulo in enumerate(titulos, start=1):
    indice.adicionar(numero, titulo)
  return indice


def carregar(caminho: Path) -> Indice:
  """Lê o ficheiro e devolve o índice."""
  return construir(ler_titulos(caminho))


if __name__ == "__main__":
  indice = carregar(Path("titulos.txt"))
  for consulta in ["PYTHON", "python algoritmos", "dados dados", "python redes"]:
    print(consulta, indice.pesquisar(consulta))
