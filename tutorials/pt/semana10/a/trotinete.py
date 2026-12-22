# 4. O que é de cada trotinete e o que é de todas?
class Trotinete:
  LIMITE = 25
  total = 0
  avarias = []

  def __init__(self):
    self.total += 1

  def avariar(self, texto):
    self.avarias.append(texto)


if __name__ == "__main__":
  a = Trotinete()
  b = Trotinete()
  a.avariar("travão")
