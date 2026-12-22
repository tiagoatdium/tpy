# 3. O que está no carrinho?
class Carrinho:
  def __init__(self):
    self._precos = {}

  def juntar(self, produto, preco):
    self._precos[produto] = preco


def oferecer(carrinho=None):
  """Junta uma caneta grátis ao carrinho, ou a um novo, e devolve-o."""
  if not carrinho:
    carrinho = Carrinho()
  carrinho.juntar("caneta", 0)
  return carrinho


if __name__ == "__main__":
  c = Carrinho()
  oferecer(c)
  print(c._precos)
