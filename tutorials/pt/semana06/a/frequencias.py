# 3 e 8. Conta as palavras de um texto.
def contar(texto):
  """Devolve um dicionário com o número de ocorrências de cada palavra."""
  frequencias = {}
  # Percorre as palavras.
  return frequencias


def mais_frequente(texto):
  """Devolve a palavra mais frequente ou None se não houver palavras."""
  melhor = None
  maximo = 0
  for palavra, n in contar(texto).items():
    if n > maximo:
      melhor = palavra
  return melhor


if __name__ == "__main__":
  print(contar("Um dois UM"))
