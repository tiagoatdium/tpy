# 6. Uma consola que só conta títulos, escrita por um colega.
from pathlib import Path

from catalogo import construir, ler_titulos


def iniciar(caminho: Path, ler=input, escrever=print, abrir=ler_titulos) -> None:
  """Diz quantos títulos tem cada pesquisa, até uma linha vazia."""
  while True:
    consulta = ler("Contar? ").strip()
    if not consulta:
      return
    indice = construir(abrir(caminho))
    escrever(f"{consulta}: {len(indice.pesquisar(consulta))}")


if __name__ == "__main__":
  iniciar(Path("titulos.txt"))
