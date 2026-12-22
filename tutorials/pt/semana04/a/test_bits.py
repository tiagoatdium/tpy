# 2 e 4. Testes dos bits.
from bits import contar_uns, primeiro_erro


def test_todos_os_uns():
  assert contar_uns("1x01") == 2


def test_so_bits():
  assert primeiro_erro("010") == -1


def test_erro_inicial():
  assert primeiro_erro("x01") == 0
