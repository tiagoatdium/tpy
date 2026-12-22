# 3. Quatro formas de ordenar uma lista de inteiros.
def ordenar_a(lista):
  a = lista[:]
  for i in range(len(a) - 1):
    menor = i
    for j in range(1, len(a)):
      if a[j] < a[menor]:
        menor = j
    a[i], a[menor] = a[menor], a[i]
  return a


def ordenar_b(lista):
  a = lista[:]
  for i in range(len(a) - 1):
    menor = i
    for j in range(i + 1, len(a)):
      if a[j] < a[menor]:
        menor = j
    a[i] = a[menor]
    a[menor] = a[i]
  return a


def ordenar_c(lista):
  resto = lista[:]
  ordenada = []
  while resto:
    menor = min(resto)
    ordenada.append(menor)
    resto = [n for n in resto if n != menor]
  return ordenada


def ordenar_d(lista):
  resto = lista[:]
  ordenada = []
  while resto:
    maior = 0
    for n in resto:
      if n > maior:
        maior = n
    resto.remove(maior)
    ordenada.insert(0, maior)
  return ordenada
