# 7. Que caminho tem menos cliques?
from collections import deque


def caminho(grafo, origem, destino):
  """Devolve a lista dos nós de um caminho mais curto ou None se não houver."""
  vistos = {origem}
  fila = deque([[origem]])
  while fila:
    percurso = fila.popleft()
    no = percurso[-1]
    if no == destino:
      return percurso
    for vizinho in grafo[no]:
      if vizinho not in vistos:
        vistos.add(vizinho)
        percurso.append(vizinho)
        fila.append(percurso)
  return None


if __name__ == "__main__":
  sitio = {
    "início": ["loja", "blogue"],
    "loja": ["início", "cesto"],
    "blogue": [],
    "cesto": [],
    "painel": ["início"],
  }
  for pagina in sitio:
    print(pagina, caminho(sitio, "início", pagina))
