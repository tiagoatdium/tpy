# 8. As duas pesquisas da ficha 16, com um contador.
def linear(dados, alvo):
  """Procura do princípio ao fim. Devolve quantas posições leu."""
  visitas = 0
  for valor in dados:
    visitas += 1
    if valor == alvo:
      break
  return visitas


def binaria(dados, alvo):
  """Procura a meio, numa lista por ordem. Devolve quantas posições leu."""
  visitas = 0
  inicio, fim = 0, len(dados) - 1
  while inicio <= fim:
    meio = (inicio + fim) // 2
    visitas += 1
    valor = dados[meio]
    if valor == alvo:
      break
    if valor < alvo:
      inicio = meio + 1
    else:
      fim = meio - 1
  return visitas
