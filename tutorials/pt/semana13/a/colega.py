# 5. Outra versão de carregar, escrita por um colega.
from pathlib import Path

from indice import Indice


def carregar(caminho: Path, indice: Indice = Indice()) -> Indice:
  """Lê o ficheiro e devolve um índice novo."""
  try:
    texto = caminho.read_text(encoding="utf-8-sig")
  except OSError:
    return indice
  for numero, titulo in enumerate(texto.strip().split("\n"), start=1):
    indice.adicionar(numero, titulo)
  return indice
