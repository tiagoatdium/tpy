# 2. Quantas pessoas vão em cada barco?
class Barco:
  def __init__(self, lugares):
    self._lugares = lugares
    self._pessoas = 0

  @property
  def pessoas(self):
    return self._pessoas

  def entrar(self, quantas):
    if self._pessoas + quantas > self._lugares:
      raise ValueError("não há lugares")
    self._pessoas += quantas

  def sair(self, quantas):
    if quantas > self._pessoas:
      raise ValueError("não há tantas pessoas")
    self._pessoas -= quantas

  def passar(self, outro, quantas):
    self.sair(quantas)
    outro.entrar(quantas)


if __name__ == "__main__":
  a = Barco(10)
  b = Barco(4)
  a.entrar(8)
  b.entrar(3)
  a.passar(b, 2)
