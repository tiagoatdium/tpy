# Reserva B. Junta uma linha a um diário
from pathlib import Path


def acrescentar(caminho, linha):
  """Junta uma linha no fim do ficheiro. Cria-o se não existir."""
  with caminho.open("a", encoding="utf-8") as f:
    f.write(linha + "\n")


if __name__ == "__main__":
  acrescentar(Path("diario.txt"), "Mais um dia")
