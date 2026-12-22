# 2. Encontrado numa pasta do projeto, sem explicação.
from pathlib import Path

from catalogo import carregar
from texto import palavras


def proc(x, y, z=2):
  r = {}
  for p in palavras(y):
    for n in x.linhas(p):
      if n not in r:
        r[n] = 0
      r[n] += 1
  t = []
  for n in sorted(r):
    if r[n] >= z:
      t.append(n)
  return t


if __name__ == "__main__":
  indice = carregar(Path("titulos.txt"))
  print(proc(indice, "jogos dados python"))
