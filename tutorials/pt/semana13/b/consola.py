# 1. A consola do projeto, toda numa só função.
from pathlib import Path

from catalogo import construir, ler_titulos

AJUDA = "Escreve palavras. Só Enter termina."


def executar(indice, titulos):
  """Responde a uma pesquisa de cada vez."""
  while True:
    linha = input("Pesquisa? ")
    if linha == "":
      return
    if linha == "ajuda":
      print(AJUDA)
    else:
      numeros = indice.pesquisar(linha)
      if numeros:
        print(f"{len(numeros)} títulos")
        for i, numero in enumerate(numeros, start=1):
          print(f"{i}. {titulos[numero - 1]}")
      else:
        print("Sem resultados")


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  executar(construir(titulos), titulos)
