# O programa principal do projeto.
from pathlib import Path

from catalogo import construir, ler_titulos
from indice import Indice
from texto import palavras

CONSULTAS = [
  "passo a passo", "com o", "python algoritmos", "python",
  "redes python", "como", "chuva guarda", "guarda-chuva",
]


def pesquisar_lote(indice: Indice, consultas: list[str]) -> list[list[int]]:
  """Devolve uma lista de resultados por consulta, pela mesma ordem.

  Duas consultas com as mesmas palavras só são pesquisadas uma vez.
  """
  guardadas = {}
  respostas = []
  for consulta in consultas:
    chave = "".join(sorted(palavras(consulta)))
    if chave not in guardadas:
      guardadas[chave] = indice.pesquisar(consulta)
    respostas.append(guardadas[chave][:])
  return respostas


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  for consulta, numeros in zip(CONSULTAS, pesquisar_lote(indice, CONSULTAS)):
    print(f"{consulta}: {numeros}")
