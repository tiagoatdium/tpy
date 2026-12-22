# 4. A fila de um concerto.
def dar_prioridade(fila, nome):
  """Devolve uma lista nova com a pessoa em primeiro lugar."""
  fila.insert(0, nome)
  return fila


if __name__ == "__main__":
  fila = ["Rui", "Ana", "Gil"]
