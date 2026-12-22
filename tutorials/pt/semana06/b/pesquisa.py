# 8. Pesquisa num índice já construído.
def pesquisar(indice, consulta):
  """Devolve, por ordem, os números das linhas com todas as palavras."""
  palavras = consulta.lower().split()
  linhas = indice.get(palavras[0], set())
  for palavra in palavras[1:]:
    linhas &= indice.get(palavra, set())
  return sorted(linhas)


if __name__ == "__main__":
  indice = {"sol": {1, 2, 4}, "mar": {2, 3, 4}, "vento": {3}}
  print("sol mar", pesquisar(indice, "sol mar"))
