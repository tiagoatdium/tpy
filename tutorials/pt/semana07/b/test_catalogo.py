# 2 e 6. Testes do catálogo.
import json

from catalogo import guardar_json, ler_csv


def test_virgula(tmp_path):
  p = tmp_path / "a.csv"
  p.write_text('id,titulo\n7,"A, B"\n', encoding="utf-8")
  assert ler_csv(p) == [{"id": 7, "titulo": "A, B"}]


def test_grava(tmp_path):
  p = tmp_path / "a.json"
  dados = [{"id": 2, "titulo": "Lógica"}]
  guardar_json(dados, p)
  with p.open(encoding="utf-8") as f:
    assert json.load(f) == dados
