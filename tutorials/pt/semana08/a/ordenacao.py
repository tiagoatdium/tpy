# 2 e 4. Ordena as chegadas de uma corrida.
def ordenar(pares):
  """Devolve uma lista nova com os pares por ordem crescente."""
  a = pares[:]
  for i in range(len(a) - 1):
    menor = i
    # Procura a posição do menor par da zona por ordenar.
    a[i], a[menor] = a[menor], a[i]
  return a


if __name__ == "__main__":
  n = 5
  chegadas = [(tempo, "Ana") for tempo in range(n, 0, -1)]
  print(ordenar(chegadas))
