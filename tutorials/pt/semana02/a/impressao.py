# 7. Custo de impressão em cêntimos.
preco = 5


def custo(paginas):
  return paginas * preco


assert custo(10) == 50

preco = 15
print("Fotografias a cores", custo(2))
print("Relatório a preto", custo(10))
