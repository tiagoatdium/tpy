# 4. Quando são iguais duas peças de dominó?
class Peca:
  def __init__(self, a, b):
    self.a = a
    self.b = b

  def __repr__(self):
    return f"Peca({self.a}, {self.b})"


if __name__ == "__main__":
  mao = [Peca(2, 5), Peca(3, 3)]
  print(Peca(5, 2) in mao)
