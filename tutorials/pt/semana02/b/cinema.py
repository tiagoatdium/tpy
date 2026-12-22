# 5. Uma sala com 200 lugares, numerados a partir de 1.
def fila(numero, lugares=20):
  """Devolve a fila de um lugar. Cada fila tem o mesmo número de lugares."""
  return numero // lugares + 1
