# 6. Quem vai a cada caminhada?
class Caminhada:
  def __init__(self, destino, inscritos):
    self.destino = destino
    self.inscritos = inscritos

  def inscrever(self, nome):
    if nome not in self.inscritos:
      self.inscritos.append(nome)


if __name__ == "__main__":
  clube = ["Ana", "Gil"]
  serra = Caminhada("serra", clube)
  praia = Caminhada("praia", clube)
  serra.inscrever("Rui")
  print(serra.destino, len(serra.inscritos))
