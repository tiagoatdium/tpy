# 1. Duas medidas da mesma palavra.
from pathlib import Path

from catalogo import construir, ler_titulos
from texto import palavras

if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  todas = palavras(" ".join(titulos))
  for palavra in ["python", "passo", "de"]:
    print(palavra, len(indice.linhas(palavra)), todas.count(palavra))
