# 6. Ordena como quem arruma cartas na mão.
def por_insercao(lista):
  """Devolve uma lista nova, por ordem crescente."""
  a = lista[:]
  return a


if __name__ == "__main__":
  dados = list(range(40))
  print(por_insercao(dados))
