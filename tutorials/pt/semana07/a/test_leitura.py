# 3. Testes da procura.
from leitura import procurar


def test_titulo_existe(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Mapas\nRedes", encoding="utf-8")
  assert procurar(p, "Redes") == 2


def test_titulo_ausente(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Mapas\nRedes", encoding="utf-8")
  assert procurar(p, "Grafos") is None
