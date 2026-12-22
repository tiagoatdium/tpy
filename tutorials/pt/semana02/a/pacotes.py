# 9. Total transmitido em duas mensagens.
capacidade = 1000
cabecalho = 20

pedido = int(input("Bytes do pedido? "))
pacotes_pedido = (pedido + capacidade - 1) // capacidade
total_pedido = pedido + pacotes_pedido * cabecalho
print(f"Pedido = {total_pedido} bytes")

resposta = int(input("Bytes da resposta? "))
pacotes_resposta = (resposta + capacidade - 1) // capacidade
total_resposta = resposta + pacotes_pedido * cabecalho
print(f"Resposta = {total_resposta} bytes")
