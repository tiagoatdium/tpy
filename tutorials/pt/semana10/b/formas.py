# Reserva B. Um quadrado é um retângulo?
class Retangulo:
  def __init__(self, largura, altura):
    self.largura = largura
    self.altura = altura

  def area(self):
    return self.largura * self.altura

  def alargar(self, pixeis):
    """Aumenta a largura. A altura fica igual."""
    self.largura += pixeis


class Quadrado(Retangulo):
  def __init__(self, lado):
    super().__init__(lado, lado)


if __name__ == "__main__":
  r = Retangulo(20, 10)
  q = Quadrado(10)
  print(r.area(), q.area())
