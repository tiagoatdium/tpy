# 8. Quantos apartamentos cabem no orçamento?
from bisect import bisect_left


def quantas(rendas, minimo, maximo):
  """Conta as rendas de minimo a maximo, inclusive. A lista está por ordem."""
  return bisect_left(rendas, maximo + 1) - bisect_left(rendas, minimo)


if __name__ == "__main__":
  rendas = [450, 500, 500, 620, 700]
  print(quantas(rendas, 500, 620))
