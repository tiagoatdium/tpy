# 5. Quanto trabalho faz cada função? a é uma lista com n inteiros diferentes.
def pontas(a):
  return a[0], a[-1]


def amplitude(a):
  maior = a[0]
  for x in a:
    if x > maior:
      maior = x
  menor = a[0]
  for x in a:
    if x < menor:
      menor = x
  return maior - menor


def triplicar(a):
  nova = []
  for x in a:
    for vez in range(3):
      nova.append(x)
  return nova


def sem_repetidos(a):
  nova = []
  for x in a:
    if x not in nova:
      nova.append(x)
  return nova


def ao_contrario(a):
  nova = []
  for x in a:
    nova.insert(0, x)
  return nova


def somas(a):
  """Devolve a soma até cada posição. [3, 1, 2] dá [3, 4, 6]."""
  totais = []
  for i in range(len(a)):
    totais.append(sum(a[:i + 1]))
  return totais
