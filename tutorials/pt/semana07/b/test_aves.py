# 5. Testes da lista de aves.
from aves import exportar, importar


def test_ida_e_volta(tmp_path):
  p = tmp_path / "a.csv"
  exportar([{"nome": "Melro", "rara": False, "nota": "Canta cedo"}], p)
  assert importar(p) == [{"nome": "Melro", "rara": "False", "nota": "Canta cedo"}]
