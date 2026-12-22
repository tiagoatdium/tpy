# 8. Testes da média dos passos.
import pytest
from passos import media


def test_linha_com_texto(tmp_path):
  p = tmp_path / "passos.txt"
  p.write_text("4200\nmuitos\n", encoding="utf-8")
  with pytest.raises(Exception):
    media(p)
