import collections
import difflib
import io
import json
import os
import re
import shutil
import tempfile
import time

from .backend import SCRIPT_PATH
from .constants import APP_NAME
from .i18n import _LANG
from .markdown import parse_inline, parse_markdown, strip_markdown
from .storage import atomic_write, data_dir, decode_source
from .testing import is_test_file


# -- fichas: os exercícios do curso ---------------------------------
#
# Um repositório (público, no GitHub) ou uma pasta local com uma subpasta por
# ficha, por exemplo:
#
#     semana04/t/ficha.md          enunciado (Markdown simples)
#     semana04/t/imagens/...       imagens usadas no enunciado
#     semana04/t/main.py           ficheiros iniciais, copiados para a pasta
#     semana04/t/test_operacao.py  do aluno: <pasta do curso>/semana04/t
#
# Por omissão, usa o curso que vem com o tpy. De um repositório, descarrega o ZIP
# (sem git e sem conta) e guarda uma cópia, para as fichas continuarem sem rede.

FICHAS_URL = ""      # sem o curso ao lado do tpy, por exemplo "github:dono/fichas"
COURSE_DIR = "tutorials"                 # o curso que vem com o tpy, numa pasta por língua
FICHA_FILE = "ficha.md"
FICHA_IGNORED = {FICHA_FILE, "imagens", "images", "README.md", "__pycache__"}
FICHA_TRANSLATION = re.compile(r"ficha\.[a-z]{2}\.md$")    # ficha.en.md, ficha.es.md…
ANSWERS_FILE = ".tpy-respostas.json"     # respostas do aluno, na pasta da ficha
FICHAS_MAX_BYTES = 50 * 1024 * 1024


def bundled_course():
    """O curso ao lado do tpy.pyw (ou da pasta src), na língua da interface ou em
    português. Vazio se só se descarregou o ficheiro."""
    base = os.path.dirname(SCRIPT_PATH)
    if not os.path.isdir(os.path.join(base, COURSE_DIR)):
        base = os.path.dirname(base)
    for code in (_LANG["code"], "pt"):
        folder = os.path.join(base, COURSE_DIR, code)
        if os.path.isdir(folder):
            return folder
    return ""


def fichas_source(config):
    """De onde vêm as fichas: TPY_FICHAS, a configuração, o curso que vem com o
    tpy ou FICHAS_URL."""
    source = (os.environ.get("TPY_FICHAS") or config.get("fichas_source")
              or bundled_course() or FICHAS_URL)
    return source.strip() if isinstance(source, str) else ""


def fichas_zip_url(source):
    """URL do ZIP para «github:dono/repo[@ramo]» ou um URL; None para uma pasta local."""
    match = re.fullmatch(r"github:([\w.-]+)/([\w.-]+?)(?:@([\w./-]+))?", source)
    if match:
        owner, repo, branch = match.groups()
        return (f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/"
                f"{branch or 'main'}")
    if re.match(r"(https?|file)://", source):
        return source
    return None


def fichas_cache_dir():
    return os.path.join(data_dir(), "fichas")


def _unzip_fichas(data, dest):
    """Extrai o ZIP para ``dest``, sem a pasta de topo que o GitHub acrescenta."""
    import zipfile
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n and not n.endswith("/")]
        tops = {n.split("/", 1)[0] for n in archive.namelist()}
        strip = len(tops) == 1 and all("/" in n for n in names)
        if sum(info.file_size for info in archive.infolist()) > 4 * FICHAS_MAX_BYTES:
            raise OSError("ZIP demasiado grande")
        for info in archive.infolist():
            name = info.filename.replace("\\", "/")
            if strip:
                name = name.split("/", 1)[1] if "/" in name else ""
            parts = [p for p in name.split("/") if p]
            if not parts or info.is_dir() or any(p in (".", "..") for p in parts) \
                    or ":" in parts[0]:
                continue
            target = os.path.join(dest, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with archive.open(info) as src, open(target, "wb") as out:
                shutil.copyfileobj(src, out)


def download_fichas(url, dest=None, timeout=20):
    """Descarrega o ZIP e substitui a cópia em ``dest`` (só no fim, se correu bem)."""
    import urllib.request
    dest = dest or fichas_cache_dir()
    request = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(FICHAS_MAX_BYTES + 1)
    if len(data) > FICHAS_MAX_BYTES:
        raise OSError("ZIP demasiado grande")
    parent = os.path.dirname(os.path.abspath(dest))
    os.makedirs(parent, exist_ok=True)
    fresh = tempfile.mkdtemp(prefix=".fichas-", dir=parent)
    try:
        _unzip_fichas(data, fresh)
        with open(os.path.join(fresh, ".tpy-fichas"), "w", encoding="utf-8") as f:
            json.dump({"url": url, "time": time.time()}, f)
        old = None
        if os.path.exists(dest):
            old = dest + f".old-{os.getpid()}"
            os.replace(dest, old)
        os.replace(fresh, dest)
        if old:
            shutil.rmtree(old, ignore_errors=True)
    except BaseException:
        shutil.rmtree(fresh, ignore_errors=True)
        raise
    return dest


def fichas_cache_time(root):
    """Quando foi descarregada a cópia guardada (None se não houver)."""
    try:
        with open(os.path.join(root, ".tpy-fichas"), encoding="utf-8") as f:
            return float(json.load(f)["time"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _natural_key(text):
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", text)]


def read_worksheet(path):
    """O texto de um enunciado, também se não estiver em UTF-8: um só ficheiro
    gravado noutra codificação impedia de abrir a lista das fichas."""
    with open(path, "rb") as f:
        text, _encoding = decode_source(f.read())
    return text.replace("\r\n", "\n").replace("\r", "\n")


def ficha_title(path):
    """O primeiro título (# ...) do enunciado."""
    try:
        for line in read_worksheet(path).split("\n"):
            if line.startswith("# "):
                return strip_markdown(line[2:].strip())
    except OSError:
        pass
    return None


def ficha_markdown(folder, language=None):
    """O enunciado na língua da interface (ficha.en.md…), se existir; senão ficha.md."""
    language = language or _LANG["code"]
    translated = os.path.join(folder, f"ficha.{language}.md")
    return translated if os.path.isfile(translated) else os.path.join(folder, FICHA_FILE)


def list_fichas(root):
    """[(caminho relativo «semana04/t», título)], pela ordem natural das pastas."""
    found = []
    if not root or not os.path.isdir(root):
        return found
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in FICHA_IGNORED]
        if FICHA_FILE in files:
            rel = os.path.relpath(folder, root).replace(os.sep, "/")
            if rel == ".":
                continue
            found.append((rel, ficha_title(ficha_markdown(folder)) or rel))
    def order(item):
        week, _, session = item[0].partition("/")
        return _natural_key(week), session == "experimenta", _natural_key(session)
    found.sort(key=order)
    return found


def ficha_files(folder):
    """Ficheiros iniciais de uma ficha (caminhos relativos, com «/»)."""
    files = []
    for current, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in FICHA_IGNORED)
        for name in sorted(names):
            # O README da ficha é editorial. Os de subpastas acompanham o código.
            nested_readme = name == "README.md" and current != folder
            if (name.startswith(".") or (name in FICHA_IGNORED and not nested_readme)
                    or name.endswith(".pyc") or FICHA_TRANSLATION.match(name)):
                continue
            rel = os.path.relpath(os.path.join(current, name), folder)
            files.append(rel.replace(os.sep, "/"))
    return files


def _same_content(a, b):
    try:
        with open(a, "rb") as fa, open(b, "rb") as fb:
            return fa.read().replace(b"\r\n", b"\n") == fb.read().replace(b"\r\n", b"\n")
    except OSError:
        return False


def worksheet_folders(files):
    """Pastas com testes próprios, pela ordem da ficha. Sem testes usa a raiz."""
    folders = {os.path.dirname(name) for name in files if is_test_file(name)}
    return sorted(folders, key=_natural_key) or [""]


def exercise_number(path):
    """Número do exercício no comentário inicial («# 3. …»). Sem número, o
    ``main.py`` vem primeiro e os outros ficam no fim."""
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            found = re.match(r"#\s*(\d+)\.", f.readline(200))
    except OSError:
        found = None
    if found:
        return int(found[1])
    return 0 if os.path.basename(path) == "main.py" else float("inf")


def file_stamp(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def plan_ficha(folder, target):
    """Compara os ficheiros iniciais com a pasta do aluno: (novos, iguais, diferentes)."""
    new, same, changed = [], [], []
    for rel in ficha_files(folder):
        mine = os.path.join(target, *rel.split("/"))
        if not os.path.exists(mine):
            new.append(rel)
        elif _same_content(os.path.join(folder, *rel.split("/")), mine):
            same.append(rel)
        else:
            changed.append(rel)
    return new, same, changed


def lock_answers(lock):
    """O sistema operativo liberta o bloqueio quando o ficheiro fecha."""
    if os.name == "nt":
        import msvcrt
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


# -- respostas quando o enunciado muda -------------------------------------------
#
# A chave de um campo é a posição dele («answer:2:1»). Se o autor da ficha acrescentar
# uma pergunta, as posições seguintes mudam. Por isso, o ficheiro das respostas
# guarda também o enunciado a que elas dizem respeito: ao abrir uma versão nova,
# cada resposta acompanha a sua pergunta.

REMOVED = "removed:"      # chave das respostas a perguntas que saíram do enunciado


def answer_fields(source):
    """[(chave, tipo, pergunta)] dos campos de um enunciado, pela ordem e com as
    chaves de FichasTab.render. A pergunta são os textos que identificam o campo:
    o que vem antes e, numa tabela, também a linha e a coluna."""
    fields = []
    counts = {}
    section = tables = 0
    before = ""                # o último texto antes do campo

    def add(kind, *question):
        counts[kind] = counts.get(kind, 0) + 1
        fields.append((f"{kind}:{section}:{counts[kind]}", kind, question))

    for block in parse_markdown(source):
        kind = block[0]
        if kind == "answer":
            add("answer", before)
        elif kind == "table":
            tables += 1
            head, *rows = block[1]
            columns = max(len(row) for row in block[1])
            for r, row in enumerate(rows, 1):
                row = row + [""] * (columns - len(row))
                empty = [not cell.strip() or bool(re.fullmatch(r"_{3,}", cell.strip()))
                         for cell in row]
                label = " ".join(cell for cell, blank in zip(row, empty) if not blank)
                for c in range(columns):
                    if empty[c]:
                        title = head[c] if c < len(head) else ""
                        fields.append((f"cell:{section}:{tables}:{r}:{c}", "cell",
                                       (label, title, before)))
        elif kind in ("code", "math"):
            before = block[1]
        elif kind in ("h1", "h2", "h3", "p", "li", "task", "note"):
            if kind == "h2":
                section += 1
                counts.clear()
            if kind == "task":
                add("task", block[1])
            for text in block[1] if kind == "note" else [block[1]]:
                shown = ""
                for piece, style in parse_inline(text):
                    if isinstance(style, tuple) and style[0] == "blank":
                        add("blank", shown, text)
                    shown += piece
                before = text
    return fields


def _similar_questions(a, b):
    """0 a 1, palavra a palavra. A primeira parte (numa tabela, a linha) vale o dobro."""
    ratios = [difflib.SequenceMatcher(None, x.split(), y.split(), autojunk=False).ratio()
              for x, y in zip(a, b)]
    return (ratios[0] + sum(ratios)) / (len(ratios) + 1)


def match_fields(old, new):
    """{chave antiga: chave nova} das perguntas de ``old`` que estão em ``new``.

    Uma pergunta igual fica com a sua resposta, mesmo que mude de sítio. Uma
    corrigida fica com a dela se for parecida, ou se estiver no mesmo sítio entre
    as mesmas perguntas (é também o caso de uma ficha traduzida)."""
    pairs = {}
    for kind in {kind for _key, kind, _question in new}:
        a = [(key, question) for key, k, question in old if k == kind]
        b = [(key, question) for key, k, question in new if k == kind]
        many_a = collections.Counter(question for _key, question in a)
        many_b = collections.Counter(question for _key, question in b)
        # best[i][j]: a melhor soma a partir de a[i] e b[j], sem trocar a ordem.
        best = [[0.0] * (len(b) + 1) for _row in range(len(a) + 1)]
        score = {}
        for i in reversed(range(len(a))):
            for j in reversed(range(len(b))):
                x, y = a[i][1], b[j][1]
                if x == y:
                    value = 2.0
                elif many_a[x] <= many_b[x] or many_b[y] <= many_a[y]:
                    value = 0.0            # uma delas tem par igual noutro sítio
                else:
                    value = _similar_questions(x, y)
                score[i, j] = value if value > 0.5 else 0.0
                best[i][j] = max(best[i + 1][j], best[i][j + 1],
                                 score[i, j] + best[i + 1][j + 1])
        i = j = 0
        fixed = []                         # os pares, pela ordem
        while i < len(a) and j < len(b):
            if score[i, j] and best[i][j] == score[i, j] + best[i + 1][j + 1]:
                fixed.append((i, j))
                i, j = i + 1, j + 1
            elif best[i][j] == best[i + 1][j]:
                i += 1
            else:
                j += 1
        pairs.update((a[i][0], b[j][0]) for i, j in fixed)
        # As iguais que trocaram de ordem.
        taken = set(pairs.values())
        free = collections.defaultdict(list)
        for key, question in b:
            if key not in taken:
                free[question].append(key)
        for key, question in a:
            if key not in pairs and free[question]:
                pairs[key] = free[question].pop(0)
        # As que ficaram no mesmo sítio, entre os mesmos pares.
        taken = set(pairs.values())
        i = j = 0
        for next_i, next_j in fixed + [(len(a), len(b))]:
            left = [key for key, _question in a[i:next_i] if key not in pairs]
            right = [key for key, _question in b[j:next_j] if key not in taken]
            if len(left) == len(right):
                pairs.update(zip(left, right))
            i, j = next_i + 1, next_j + 1
    return pairs


def realign_answers(values, before, after):
    """As respostas ao enunciado ``before``, com as chaves do enunciado ``after``.

    As respostas a perguntas que desapareceram não se perdem: ficam guardadas
    com a pergunta e voltam ao campo se ela voltar ao enunciado."""
    if before is None or after is None or before == after:
        return values.copy()
    old, new = answer_fields(before), answer_fields(after)
    pairs = match_fields(old, new)
    questions = {key: (kind, " | ".join(question)) for key, kind, question in old}
    taken = set(pairs.values())
    free = collections.defaultdict(list)
    for key, kind, question in new:
        if key not in taken:
            free[kind, " | ".join(question)].append(key)
    result, removed = {}, []
    for key, value in values.items():
        if key.startswith(REMOVED):
            kind, _number, question = key[len(REMOVED):].split(":", 2)
            if free[kind, question]:
                result[free[kind, question].pop(0)] = value
            else:
                removed.append((kind, question, value))
        elif key in pairs:
            result[pairs[key]] = value
        elif key in questions:
            removed.append((*questions[key], value))
        else:
            result[key] = value
    for kind, question, value in removed:
        number = 1
        while f"{REMOVED}{kind}:{number}:{question}" in result:
            number += 1
        result[f"{REMOVED}{kind}:{number}:{question}"] = value
    return result


class FichaAnswers:
    """Respostas do aluno a uma ficha (caixas marcadas, campos, tabelas), em JSON.

    ``worksheet`` é o enunciado aberto (ver realign_answers)."""

    def __init__(self, path, fallback=None, worksheet=None):
        self.path = path
        self.worksheet = worksheet
        self.values = {}
        self.dirty = False
        self.conflicts = {}
        self.fallback = None
        self.original = {}
        for candidate in (path, fallback):
            if not candidate or not os.path.isfile(candidate):
                continue
            try:
                with open(candidate, encoding="utf-8") as f:
                    data = json.load(f)
                values, answered = data.get("answers", {}), data.get("worksheet")
            except (OSError, ValueError, AttributeError):
                continue
            if isinstance(values, dict):
                if self.worksheet is None:
                    self.worksheet = answered
                self.values = realign_answers(values, answered, self.worksheet)
                if candidate == path:
                    self.original = self.values.copy()
                else:
                    self.fallback = candidate, values
                break
        self.dirty = self.values != self.original

    def get(self, key, default=None):
        return self.values.get(key, default)

    def set(self, key, value):
        if value in ("", None):
            if key in self.values:
                del self.values[key]
                self.dirty = True
        elif self.values.get(key) != value:
            self.values[key] = value
            self.dirty = True

    def save(self):
        """Combina apenas os campos editados. O SO liberta o bloqueio ao fechar."""
        self.conflicts = {}
        if not self.dirty:
            return True
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path + ".lock", "a+b") as lock:
                lock_answers(lock)
                try:
                    with open(self.path, encoding="utf-8") as f:
                        saved = json.load(f)
                    merged, answered = saved["answers"], saved.get("worksheet")
                except FileNotFoundError:
                    merged, answered = {}, None
                if not isinstance(merged, dict):
                    return False
                # Outra janela pode ter gravado com outra versão do enunciado.
                merged = realign_answers(merged, answered, self.worksheet)
                for key in self.original.keys() | self.values.keys():
                    before, mine = self.original.get(key), self.values.get(key)
                    if before == mine:
                        continue
                    if merged.get(key) not in (before, mine):
                        self.conflicts[key] = merged.get(key)
                    elif key in self.values:
                        merged[key] = mine
                    else:
                        merged.pop(key, None)
                if self.conflicts:
                    return False
                data = {"answers": merged}
                if self.worksheet is not None:
                    data["worksheet"] = self.worksheet
                data = json.dumps(data, ensure_ascii=False, indent=1)
                atomic_write(self.path, data.encode("utf-8"))
        except (OSError, ValueError, TypeError, KeyError):
            return False
        if self.fallback:
            # Só consumir o rascunho depois da gravação na pasta do curso.
            # Outra janela pode tê-lo alterado entretanto.
            source, snapshot = self.fallback
            try:
                with open(source + ".lock", "a+b") as lock:
                    lock_answers(lock)
                    if FichaAnswers(source).values == snapshot:
                        os.remove(source)
            except OSError:
                pass
            self.fallback = None
        self.original = self.values.copy()
        self.dirty = False
        return True

    def accept_local_edits(self):
        for key, value in self.conflicts.items():
            if value is None:
                self.original.pop(key, None)
            else:
                self.original[key] = value


def copy_ficha_files(folder, target, files):
    for rel in files:
        mine = os.path.join(target, *rel.split("/"))
        os.makedirs(os.path.dirname(mine), exist_ok=True)
        with open(os.path.join(folder, *rel.split("/")), "rb") as source, open(mine, "xb") as dest:
            shutil.copyfileobj(source, dest)
