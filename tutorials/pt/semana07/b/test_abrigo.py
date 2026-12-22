# 4. Testes do abrigo.
from abrigo import ler


def test_linha_curta(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text("nome,idade\nFaísca,3\nNuvem\n", encoding="utf-8")
  assert ler(p) == ([{"nome": "Faísca", "idade": 3}], ["linha 3: falta a idade"])
