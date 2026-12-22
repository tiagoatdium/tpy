# 7. Que texto mostra um objeto?
class Episodio:
  def __init__(self, titulo, convidado, minutos):
    self.titulo = titulo
    self.convidado = convidado
    self.minutos = minutos

  def __str__(self):
    print(f"{self.titulo}, {self.minutos} min")


if __name__ == "__main__":
  e = Episodio("Marte", "Eva", 40)
  print(e)
