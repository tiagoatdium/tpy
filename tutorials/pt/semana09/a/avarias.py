# 3. Quatro funções recursivas.
def par(n):
  """Diz se n, um inteiro não negativo, é par."""
  if n == 0:
    return True
  return par(n - 2)


def soma_algarismos(n):
  """Devolve a soma dos algarismos de n, um inteiro não negativo."""
  if n < 10:
    return n
  soma_algarismos(n // 10) + n % 10


def vogais(texto):
  """Devolve quantas vogais tem um texto em minúsculas e sem acentos."""
  if not texto:
    return 0
  if texto[0] in "aeiou":
    return 1 + vogais(texto[1:])
  return vogais(texto)


def positivos(numeros, escolhidos=[]):
  """Devolve uma lista nova com os números positivos."""
  if not numeros:
    return escolhidos
  if numeros[0] > 0:
    escolhidos.append(numeros[0])
  return positivos(numeros[1:], escolhidos)
