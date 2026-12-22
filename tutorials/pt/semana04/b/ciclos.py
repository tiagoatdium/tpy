# 3. Dois ciclos para reescrever.
def contagem(inicio, passo):
  """Devolve a contagem decrescente até 0, com um espaço depois de cada número."""
  texto = ""
  for n in range(inicio, -1, -passo):
    texto += str(n) + " "
  return texto


def espacos(frase):
  """Devolve quantos espaços tem a frase."""
  total = 0
  i = 0
  while i < len(frase):
    if frase[i] == " ":
      total += 1
    i += 1
  return total
