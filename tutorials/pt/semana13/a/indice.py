# Guarda em que títulos aparece cada palavra e responde às consultas.
import copy


class Indice:
  """Um índice invertido, de cada palavra para os números dos títulos."""

  def __init__(self):
    self._dados = {}

  @property
  def dados(self):
    """Uma cópia do dicionário, de cada palavra para os números."""
    return copy.deepcopy(self._dados)

  def adicionar(self, numero, titulo):
    """Acrescenta o número a cada palavra do título."""
    for palavra in titulo.lower().split():
      if palavra not in self._dados:
        self._dados[palavra] = set()
      self._dados[palavra].add(numero)

  def linhas(self, palavra):
    """Devolve um conjunto novo com os números dos títulos com a palavra."""
    return self._dados.get(palavra.lower(), set()).copy()

  def pesquisar(self, consulta):
    """Devolve, por ordem, os números dos títulos com todas as palavras."""
    pedidas = consulta.split()
    if not pedidas:
      return []
    resultado = self.linhas(pedidas[0])
    for palavra in pedidas[1:]:
      resultado &= self.linhas(palavra)
    return sorted(resultado)
