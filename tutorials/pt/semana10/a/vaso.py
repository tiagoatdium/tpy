# 1. O que guarda cada vaso?
class Vaso:
  def __init__(self, planta):
    self.planta = planta
    self.agua = 0

  def regar(self, ml):
    self.agua += ml


if __name__ == "__main__":
  a = Vaso("salsa")
  b = Vaso("salsa")
  c = a
  a.regar(50)
