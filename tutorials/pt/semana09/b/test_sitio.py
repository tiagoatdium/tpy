# 6. Teste de alcancaveis, em sitio.py.
from sitio import alcancaveis


def test_sem_ciclos():
  grafo = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": [], "e": ["a"]}
  assert alcancaveis(grafo, "a") == {"a", "b", "c", "d"}
