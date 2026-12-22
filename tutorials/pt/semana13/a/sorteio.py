# 8. Sorteia consultas para comparar duas pesquisas.
from pathlib import Path
from random import Random

from catalogo import construir, ler_titulos, palavras


def sortear(titulos: list[str], gerador: Random) -> str:
  """Devolve uma consulta com três palavras do catálogo."""
  todas = palavras(" ".join(titulos))
  return " ".join(gerador.sample(todas, 3))


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  gerador = Random(25)
  consultas = [sortear(titulos, gerador) for i in range(1000)]
  certas = [consulta for consulta in consultas if indice.pesquisar(consulta)]
  print(len(certas), "consultas com resultados em", len(consultas))
