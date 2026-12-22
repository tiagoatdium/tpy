# 1. Um motor de pesquisa num só ficheiro.
from pathlib import Path

indice = {}
with Path("titulos.txt").open(encoding="utf-8") as f:
  for numero, linha in enumerate(f, start=1):
    for palavra in linha.lower().split():
      if palavra not in indice:
        indice[palavra] = set()
      indice[palavra].add(numero)

consulta = "PYTHON algoritmos"
palavras = consulta.lower().split()
numeros = indice.get(palavras[0], set())
for palavra in palavras[1:]:
  numeros = numeros & indice.get(palavra, set())
print(consulta, sorted(numeros))
