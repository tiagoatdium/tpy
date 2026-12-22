# 5. Em que linhas aparece cada palavra?
def indexar(titulos):
  """Devolve, para cada palavra, o conjunto dos números das suas linhas."""
  indice = {}
  for numero, titulo in enumerate(titulos, start=1):
    for palavra in titulo.lower().split():
      if palavra not in indice:
        indice[palavra] = set()
      indice[palavra].add(numero)
  return indice
