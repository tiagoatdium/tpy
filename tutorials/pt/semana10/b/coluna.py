# Reserva A. Até onde sobe o volume?
class Coluna:
  def __init__(self, volume):
    self.volume = volume


if __name__ == "__main__":
  c = Coluna(80)
  c.volume += 30
  print(c.volume)
