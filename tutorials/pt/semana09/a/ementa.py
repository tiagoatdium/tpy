# Reserva C. Todas as pizzas que se podem fazer.
def juntar(ingredientes, escolha, pizzas):
  """Acrescenta a pizzas todas as que se podem fazer a partir de escolha."""
  if not ingredientes:
    pizzas.append(escolha)
  else:
    juntar(ingredientes[1:], escolha, pizzas)
    escolha.append(ingredientes[0])
    juntar(ingredientes[1:], escolha, pizzas)
    escolha.pop()


if __name__ == "__main__":
  ementa = []
  juntar(["atum", "milho", "queijo"], [], ementa)
  print(len(ementa))
  print(ementa)
