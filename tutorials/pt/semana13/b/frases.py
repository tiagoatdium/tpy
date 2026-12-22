# Pesquisa frases exatas.
from pathlib import Path

from catalogo import construir, ler_titulos
from indice import Indice
from texto import palavras


def seguidas(todas: list[str], pedidas: list[str]) -> bool:
  """Diz se as palavras pedidas aparecem seguidas, pela mesma ordem."""
  if not pedidas:
    return False
  for i in range(len(todas)):
    if todas[i:i + len(pedidas)] == pedidas:
      return True
  return False


def pesquisar_frase(indice: Indice, titulos: list[str], frase: str) -> list[int]:
  """Devolve, por ordem, os números dos títulos com a frase exata."""
  pedidas = palavras(frase)
  numeros = []
  for numero in indice.pesquisar(frase):
    if seguidas(palavras(titulos[numero - 1]), pedidas):
      numeros.append(numero)
  return numeros


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  for frase in ["guarda-chuva", "passo a passo", "a passo"]:
    print(frase, indice.pesquisar(frase), pesquisar_frase(indice, titulos, frase))
