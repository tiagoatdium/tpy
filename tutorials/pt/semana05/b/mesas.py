# 7. Reservas de um restaurante.
def reservar(nome, mesa=[]):
  """Devolve uma lista nova com quem já está na mesa e mais esta pessoa."""
  mesa.append(nome)
  return mesa


if __name__ == "__main__":
  print(reservar("Ana"))
  print(reservar("Rui"))
  print(reservar("Eva", ["Gil"]))
