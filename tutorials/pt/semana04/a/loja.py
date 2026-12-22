# 8. Procura o maior lucro diário de uma loja de jogos.
def lucro(preco, despesas):
  """Devolve o lucro de um dia, em euros."""
  return preco * (20 - preco) - despesas


def melhor_lucro(despesas):
  """Devolve o maior lucro com preços de 1 a 19 euros."""
  maior = 0
  for preco in range(1, 20):
    if lucro(preco, despesas) > maior:
      maior = lucro(preco, despesas)
  return maior
