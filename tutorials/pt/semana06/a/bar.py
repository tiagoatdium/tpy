# 4. As contas e o preçário de um bar.
def conta(pedido, precos):
  """Devolve o total a pagar por uma lista de produtos."""
  total = 0
  for produto in pedido:
    total += precos.get(produto, 0)
  return total


def disponiveis(precos, esgotados):
  """Devolve um preçário novo sem os produtos esgotados."""
  restantes = dict(precos)
  for produto in restantes:
    if produto in esgotados:
      del restantes[produto]
  return restantes


if __name__ == "__main__":
  precos = {"sumo": 2, "bolo": 1, "sopa": 3}
  print("Conta", conta(["sumo", "bolo", "bolo"], precos))
  print("Preçário", disponiveis(precos, []))
