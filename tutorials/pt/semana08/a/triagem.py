# 7. Quem é a próxima pessoa a ser atendida?
def urgencia(pessoa):
  """Devolve a urgência de uma pessoa. A mais grave é 1."""
  return pessoa["urgência"]


def nomes(pessoas):
  """Devolve só os nomes, pela mesma ordem."""
  return [pessoa["nome"] for pessoa in pessoas]


def atender(pessoas):
  """Devolve uma lista nova, por urgência e depois por ordem de chegada."""
  a = pessoas[:]
  for i in range(len(a) - 1):
    menor = i
    for j in range(i + 1, len(a)):
      if urgencia(a[j]) < urgencia(a[menor]):
        menor = j
    a[i], a[menor] = a[menor], a[i]
  return a


pessoas = [
  {"nome": "Rui", "urgência": 2, "sala": "B"},
  {"nome": "Eva", "urgência": 2, "sala": "A"},
  {"nome": "Ana", "urgência": 3, "sala": "A"},
  {"nome": "Gil", "urgência": 1, "sala": "B"},
]
