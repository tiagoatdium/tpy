# 6. Conta os algarismos pares de um número.
def pares(n):
  """Devolve quantos algarismos pares tem um inteiro não negativo."""
  total = 0
  while n > 0:
    algarismo = n % 10
    if algarismo % 2 == 1:
      continue
    total += 1
    n = n // 10
  return total
