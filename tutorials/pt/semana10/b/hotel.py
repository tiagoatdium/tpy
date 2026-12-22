# 7. Quanto custa a estadia?
class Quarto:
  def __init__(self, numero, preco):
    self.numero = numero
    self.preco = preco

  def custo(self, noites):
    """Devolve o preço da estadia. Dá ValueError com menos de uma noite."""
    if noites < 1:
      raise ValueError("tem de ser pelo menos uma noite")
    return noites * self.preco

  def resumo(self, noites):
    return f"{self.numero}: {self.custo(noites)} €"


if __name__ == "__main__":
  q = Quarto(8, 60)
  print(q.resumo(2))
