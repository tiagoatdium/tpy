# 5. Quanto custa construir o índice e quanto poupa cada consulta.
from pathlib import Path
from timeit import timeit

from catalogo import construir, ler_titulos
from referencia import procurar

CONSULTA = "python algoritmos"


def medir(funcao) -> float:
  """Devolve o menor de cinco tempos de uma chamada, em milissegundos."""
  return min([timeit(funcao, number=10) for vez in range(5)]) * 1000 / 10


if __name__ == "__main__":
  for vezes in [1, 30]:
    titulos = ler_titulos(Path("titulos.txt")) * vezes
    indice = construir(titulos)
    construcao = medir(lambda: construir(titulos))
    percorrer = medir(lambda: procurar(titulos, CONSULTA))
    consultar = medir(lambda: indice.pesquisar(CONSULTA))
    print(f"{len(titulos)} linhas")
    print(f"  construir o índice   {construcao:.4f} ms")
    print(f"  percorrer os títulos {percorrer:.4f} ms")
    print(f"  consultar o índice   {consultar:.4f} ms")
