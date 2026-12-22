# 8. Verifica duas propriedades do quociente e do resto.
tamanho = int(input("Tamanho em bytes? "))
bloco = 1024
completos = tamanho // bloco
sobra = tamanho % bloco

# Acrescenta aqui os dois testes.

print(f"Blocos completos = {completos}")
print(f"Bytes de sobra = {sobra}")
