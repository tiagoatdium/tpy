# 1. Quantos quilómetros restam ao drone?
class Drone:
  CARGA = 5

  def __init__(self, nome, autonomia):
    self.nome = nome
    self.autonomia = autonomia
    self.restam = autonomia

  def entregar(self, distancia):
    self.restam -= 2 * distancia

  def carregar(self):
    self.restam = min([self.restam + self.CARGA, self.autonomia])


if __name__ == "__main__":
  d = Drone("Abelha", 20)
  d.restam = 99
  print(d.restam)
