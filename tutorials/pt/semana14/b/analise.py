# Analisa o catálogo: conta, escolhe, grava e desenha.
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

from catalogo import construir, ler_titulos
from indice import Indice
from texto import palavras

# Palavras que só ligam outras: artigos, preposições, conjunções e «que».
IGNORAR = {
  "a", "à", "até", "com", "da", "das", "de", "dos",
  "e", "em", "na", "o", "para", "que", "uma",
}


def contagens(indice: Indice) -> dict[str, int]:
  """Diz em quantos títulos está cada palavra. Lê o índice uma só vez."""
  return {palavra: len(numeros) for palavra, numeros in indice.dados.items()}


def ocorrencias(titulos: list[str]) -> dict[str, int]:
  """Diz quantas vezes se escreve cada palavra, em todos os títulos."""
  return dict(Counter(palavras(" ".join(titulos))))


def principais(
  dados: dict[str, int], quantas: int = 5, ignorar: set[str] = IGNORAR
) -> list[str]:
  """Devolve as palavras com os números mais altos, sem as ignoradas.

  Nos empates, vale a ordem de sorted, que põe as letras com acento no fim.
  """
  ficam = [palavra for palavra in dados if palavra not in ignorar]
  return sorted(ficam, key=lambda palavra: (-dados[palavra], palavra))[:quantas]


def guardar(dados: dict, destino: Path) -> None:
  """Grava em JSON, com as chaves por ordem. Se falhar, não toca no ficheiro."""
  texto = json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True)
  destino.write_text(texto, encoding="utf-8")


def onde(indice: Indice) -> dict[str, list[int]]:
  """Diz em que títulos está cada palavra, com os números por ordem."""
  return {palavra: sorted(numeros) for palavra, numeros in indice.dados.items()}


def grafico(dados: dict[str, int], titulo: str = "Palavras em mais títulos"):
  """Devolve uma figura com as palavras principais, da maior para a menor."""
  fig, ax = plt.subplots(layout="constrained")
  nomes = principais(dados)
  ax.barh(nomes, [dados[palavra] for palavra in nomes])
  ax.invert_yaxis()
  ax.locator_params(axis="x", integer=True)
  ax.set_xlabel("Número de títulos")
  ax.set_title(titulo)
  return fig


if __name__ == "__main__":
  titulos = ler_titulos(Path("titulos.txt"))
  indice = construir(titulos)
  dados = contagens(indice)
  print(len(dados), "palavras diferentes em", len(titulos), "linhas")
  guardar(dados, Path("contagens.json"))
  guardar(onde(indice), Path("onde.json"))
  figura = grafico(dados, "dados, passo e python estão em 5 títulos cada")
  figura.savefig("palavras.png")
  plt.show()
