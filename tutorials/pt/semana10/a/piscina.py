# 3. Quem entra e quem espera?
class Piscina:
  def _init_(self, lotacao):
    self.lotacao = lotacao
    self.dentro = 0

  def cheia(self):
    return self.dentro == self.lotacao

  def entrar():
    dentro = self.dentro + 1


if __name__ == "__main__":
  piscina = Piscina(2)
  for nome in ["Ana", "Rui", "Eva"]:
    if piscina.cheia:
      print(nome, "espera")
    else:
      piscina.entrar()
      print(nome, "entra")
