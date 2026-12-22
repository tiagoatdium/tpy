# 6. Confere os valores esperados antes de alterar as contas.
tamanho = 2049
completos = tamanho // 1024
sobra = tamanho % 1024

assert completos == 2, "Esperava dois blocos completos"
assert sobra == 0, "Esperava zero bytes de sobra"

# Acrescenta aqui o teste do tipo.
print("Todos os testes passaram.")
