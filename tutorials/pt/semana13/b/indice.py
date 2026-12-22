# Guarda em que títulos aparece cada palavra e responde às consultas.
import copy

from texto import palavras


class Indice:
  """Um índice invertido, de cada palavra para os números dos títulos."""

  def __init__(self):
    self._dados = {}

  @property
  def dados(self) -> dict[str, set[int]]:
    """Uma cópia do dicionário, de cada palavra para os números."""
    return copy.deepcopy(self._dados)

  def adicionar(self, numero: int, titulo: str) -> None:
    """Acrescenta o número a cada palavra do título."""
    for palavra in palavras(titulo):
      if palavra not in self._dados:
        self._dados[palavra] = set()
      self._dados[palavra].add(numero)

  def linhas(self, palavra: str) -> set[int]:
    """Devolve um conjunto novo com os números dos títulos com a palavra.

    Se o texto não tiver exatamente uma palavra, o conjunto fica vazio.
    """
    partes = palavras(palavra)
    if len(partes) != 1:
      return set()
    return self._dados.get(partes[0], set()).copy()

  def pesquisar(self, consulta: str) -> list[int]:
    """Devolve, por ordem, os números dos títulos com todas as palavras."""
    pedidas = palavras(consulta)
    if not pedidas:
      return []
    resultado = self.linhas(pedidas[0])
    for palavra in pedidas[1:]:
      resultado &= self.linhas(palavra)
    return sorted(resultado)
