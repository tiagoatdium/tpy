# 4. Três pesquisas binárias escritas por outras pessoas.
def binaria_a(a, alvo):
  inicio, fim = 0, len(a) - 1
  while inicio <= fim:
    meio = (inicio + fim) // 2
    if a[meio] == alvo:
      return meio
    if a[meio] < alvo:
      inicio = meio
    else:
      fim = meio - 1
  return -1


def binaria_b(a, alvo):
  inicio, fim = 0, len(a) - 1
  while inicio < fim:
    meio = (inicio + fim) // 2
    if a[meio] == alvo:
      return meio
    if a[meio] < alvo:
      inicio = meio + 1
    else:
      fim = meio - 1
  return -1


def binaria_c(a, alvo):
  inicio, fim = 0, len(a)
  while inicio <= fim:
    meio = (inicio + fim) // 2
    if a[meio] == alvo:
      return meio
    if a[meio] < alvo:
      inicio = meio + 1
    else:
      fim = meio - 1
  return -1
