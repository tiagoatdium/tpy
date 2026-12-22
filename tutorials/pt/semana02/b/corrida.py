# Reserva C. Ritmo de uma corrida.
import relogio


def ritmo(minutos, segundos, km):
  """Devolve o ritmo médio em segundos por quilómetro."""
  return relogio.em_segundos(segundos, minutos) / km
