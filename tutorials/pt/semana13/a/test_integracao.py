# 4. Testes de vários módulos em conjunto.
from catalogo import carregar


def test_do_ficheiro_a_pesquisa(tmp_path):
  p = tmp_path / "titulos.txt"
  p.write_text("Programação\nProgramação em Python\n", encoding="utf-8")
  indice = carregar(p)
  assert indice.pesquisar("PYTHON programação") == [2]
