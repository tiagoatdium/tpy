# 9. Verifica o valor e o tipo de completos.
tamanho = int(input("Tamanho em bytes? "))
completos = tamanho / 1024
sobra = tamanho % 1024
print(f"Blocos completos = {completos}")
print(f"Bytes de sobra = {sobra}")
