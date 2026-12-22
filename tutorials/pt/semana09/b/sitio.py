# 6. A que páginas se chega com cliques?
from collections import deque


def alcancaveis(grafo, origem):
  """Devolve o conjunto das páginas a que se chega a partir da origem, com ela incluída."""
  encontradas = set()
  fila = deque([origem])
  while fila:
    pagina = fila.popleft()
    encontradas.add(pagina)
    for vizinho in grafo[pagina]:
      fila.append(vizinho)
  return encontradas


if __name__ == "__main__":
  sitio = {
    "início": ["loja", "blogue"],
    "loja": ["início", "cesto"],
    "blogue": [],
    "cesto": [],
    "painel": ["início"],
  }
  todas = {i: [j for j in range(20) if j != i] for i in range(20)}
  print(alcancaveis(sitio, "início"))
