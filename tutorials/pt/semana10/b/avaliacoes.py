# 6. Quantas estrelas tem a aplicação?
class Avaliacoes:
  """As avaliações de uma aplicação, de 1 a 5 estrelas."""

  def __init__(self):
    self._notas = []

  def __len__(self):
    return len(self._notas)

  def juntar(self, estrelas):
    """Regista uma avaliação. Dá ValueError se não for 1, 2, 3, 4 ou 5."""
    if estrelas not in [1, 2, 3, 4, 5]:
      raise ValueError(f"{estrelas} não é de 1 a 5")
    self._notas.append(estrelas)

  def quantas(self, estrelas):
    """Diz quantas avaliações têm esse número de estrelas."""
    return self._notas.count(estrelas)

  def media(self):
    """Devolve a média ou None se não houver avaliações."""
    if not self._notas:
      return None
    return sum(self._notas) / len(self._notas)
