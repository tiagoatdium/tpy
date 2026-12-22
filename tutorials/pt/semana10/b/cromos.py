# 8. Há cromos repetidos na caderneta?
class Caderneta(list):
  """Os números dos cromos colados, sem repetidos."""

  def colar(self, numero):
    """Cola o cromo, se ainda faltar, e diz se o colou."""
    if numero in self:
      return False
    self.append(numero)
    return True


if __name__ == "__main__":
  c = Caderneta()
  c.colar(7)
  c.colar(7)
  print(len(c))
