# 1, 3, 5 e 6. Duas formas de procurar um valor numa lista.
def linear(a, alvo):
  """Devolve a posição do alvo ou -1 se ele faltar."""
  return -1


def binaria(a, alvo):
  """Devolve a posição do alvo ou -1 se ele faltar."""
  inicio, fim = 0, len(a) - 1
  while inicio <= fim:
    meio = (inicio + fim) // 2
    valor = a[meio]
    if valor == alvo:
      return meio
    break  # Troca esta linha pelas duas mudanças do intervalo.
  return -1


if __name__ == "__main__":
  n = 8
  numeros = list(range(n))
  print(linear(numeros, n))
  print(binaria(numeros, n))
