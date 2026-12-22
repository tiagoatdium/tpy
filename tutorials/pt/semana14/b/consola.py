# Fala com a pessoa: lê pesquisas e mostra respostas.
from pathlib import Path

from catalogo import construir, ler_titulos
from indice import Indice
from sugestoes import sugerir
from texto import palavras

AJUDA = "Escreve palavras, :ajuda para esta mensagem ou só Enter para sair."
LIMITE = 5


def interpretar(linha: str) -> tuple[str, str]:
  """Devolve o que a pessoa quer e o texto a pesquisar ou a mostrar."""
  texto = linha.strip()
  if not texto:
    return "fim", ""
  if texto.startswith(":"):
    if texto[1:].strip().lower() == "ajuda":
      return "ajuda", ""
    return "erro", "Não conheço esse comando"
  if not palavras(texto):
    return "erro", "Escreve pelo menos uma palavra"
  return "pesquisa", texto


def apresentar(numeros: list[int], titulos=None) -> str:
  """Devolve o texto que mostra estes títulos. Sem títulos, só os números."""
  if not numeros:
    return "Sem resultados"
  if titulos is None:
    return ", ".join(str(numero) for numero in numeros)
  if len(numeros) == 1:
    linhas = ["1 título"]
  else:
    linhas = [f"{len(numeros)} títulos"]
  for numero in numeros[:LIMITE]:
    linhas.append(f"{numero}. {titulos[numero - 1]}")
  if len(numeros) > LIMITE:
    linhas.append(f"e mais {len(numeros) - LIMITE}")
  return "\n".join(linhas)


def resposta(indice: Indice, consulta: str, titulos=None) -> str:
  """Pesquisa e devolve o texto a mostrar, com sugestões se não encontrar nada."""
  numeros = indice.pesquisar(consulta)
  texto = apresentar(numeros, titulos)
  if not numeros:
    sugestoes = sugerir(indice, consulta)
    if sugestoes:
      texto += "\nTalvez: " + ", ".join(sugestoes)
  return texto


def executar(indice: Indice, titulos=None, ler=input, escrever=print) -> None:
  """Responde a uma pesquisa de cada vez, até uma linha vazia."""
  while True:
    tipo, texto = interpretar(ler("Pesquisa? "))
    if tipo == "fim":
      return
    if tipo == "ajuda":
      escrever(AJUDA)
    elif tipo == "erro":
      escrever(texto)
    else:
      escrever(resposta(indice, texto, titulos))


def iniciar(caminho: Path, ler=input, escrever=print, abrir=ler_titulos) -> None:
  """Lê o catálogo uma vez e responde até uma linha vazia.

  Se não conseguir ler o ficheiro, mostra porquê e termina.
  """
  try:
    titulos = abrir(caminho)
  except FileNotFoundError:
    escrever(f"Não encontro {caminho}")
  except UnicodeDecodeError:
    escrever(f"{caminho} não está em UTF-8")
  except OSError:
    escrever(f"Não consigo abrir {caminho}")
  else:
    executar(construir(titulos), titulos, ler, escrever)


if __name__ == "__main__":
  iniciar(Path("titulos.txt"))
