# 5. Testes da versão do colega.
from colega import carregar


def test_linha_vazia_no_meio(tmp_path):
  p = tmp_path / "a.txt"
  p.write_text("Sol\n\nLua\n", encoding="utf-8")
  assert carregar(p).pesquisar("lua") == [3]


def test_marca_do_excel(tmp_path):
  p = tmp_path / "b.txt"
  p.write_text("Rio\nMonte\n", encoding="utf-8-sig")
  assert carregar(p).pesquisar("rio") == [1]
