# 5. Que títulos têm todas as palavras?
class Indice:
  """Um índice invertido, de cada palavra para os números dos títulos."""

  def __init__(self):
    self.dados = {}

  def adicionar(self, numero, titulo):
    """Acrescenta o número a cada palavra do título."""
    for palavra in titulo.lower().split():
      if palavra not in self.dados:
        self.dados[palavra] = set()
      self.dados[palavra].add(numero)

  def linhas(self, palavra):
    """Devolve um conjunto novo com os números dos títulos com a palavra."""
    return self.dados.get(palavra.lower(), set()).copy()


if __name__ == "__main__":
  indice = Indice()
  indice.adicionar(1, "Sol e mar")
  indice.adicionar(2, "Mar de inverno")
  print(indice.dados)
