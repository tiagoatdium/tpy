import json
import os
import shutil
import sys
import tempfile
import time

from .constants import APP_NAME
from .i18n import _LANG


def data_dir():
    """Pasta de dados do tpy, fora dos Documentos (longe do OneDrive)."""
    home = os.path.expanduser("~")
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or home
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.join(home, ".local", "share")
    return os.path.join(base, APP_NAME)


# -- histórico local de versões ------------------------------------------------

HISTORY_LIMIT = 50


def history_dir():
    return os.environ.get("TPY_HISTORY") or os.path.join(data_dir(), "history")


# -- recuperação ---------------------------------------------------------------
#
# Cópia das alterações por guardar, poucos segundos depois de cada mudança,
# para as recuperar se o computador desligar ou o editor terminar sem fechar
# a janela. Cada ficheiro aberto com alterações tem um JSON na pasta de
# recuperação; é apagado quando o ficheiro é guardado ou fechado.

def recovery_dir():
    return os.environ.get("TPY_RECOVERY") or os.path.join(data_dir(), "recovery")


def _recovery_file(path):
    import hashlib
    key = hashlib.sha1(os.path.normcase(os.path.abspath(path)).encode("utf-8")).hexdigest()
    return os.path.join(recovery_dir(), f"{key[:16]}-{os.getpid()}.json")


def write_recovery(path, text):
    target = _recovery_file(path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    temporary = target + ".tmp"
    with open(temporary, "w", encoding="utf-8") as f:
        json.dump({"path": os.path.abspath(path), "text": text, "pid": os.getpid(),
                   "time": time.time()}, f)
    os.replace(temporary, target)


def drop_recovery(path):
    record = _recovery_file(path)
    try:
        with open(record, encoding="utf-8") as f:
            if json.load(f).get("pid") != os.getpid():
                return
    except (OSError, ValueError, AttributeError):
        return
    remove_record(record)


def remove_record(record):
    try:
        os.remove(record)
    except OSError:
        pass


def process_alive(pid):
    """O processo ``pid`` ainda está a correr (outra janela do tpy)?"""
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
            if not handle:
                return False
            code = ctypes.c_ulong()
            kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            kernel32.CloseHandle(handle)
            return code.value == 259  # STILL_ACTIVE
        except Exception:
            return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


RECOVERY_BEAT_S = 30         # de quanto em quanto tempo uma janela aberta renova os seus registos


def touch_recovery(path):
    """O registo continua a ser desta janela, que ainda está aberta."""
    try:
        os.utime(_recovery_file(path))
    except OSError:
        pass


def recovery_in_use(record, pid):
    """O registo é de uma janela aberta? O número de um processo que terminou pode
    já ser de outro programa: uma janela aberta também renova o registo."""
    try:
        recent = abs(time.time() - os.path.getmtime(record)) < 4 * RECOVERY_BEAT_S
    except OSError:
        return False
    return recent and isinstance(pid, int) and (pid == os.getpid() or process_alive(pid))


def pending_recoveries(with_records=False):
    """Alterações por guardar deixadas por um tpy que não fechou bem:
    [(caminho, texto)]. As que já não diferem do disco são apagadas; as de
    outra janela do tpy aberta ficam para ela."""
    folder = recovery_dir()
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    found = []
    for name in names:
        if not name.endswith(".json"):
            continue
        record = os.path.join(folder, name)
        try:
            with open(record, encoding="utf-8") as f:
                data = json.load(f)
            path, text, pid = data["path"], data["text"], data.get("pid")
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if recovery_in_use(record, pid):
            continue
        try:
            with open(path, "rb") as f:
                disk = decode_source(f.read())[0].replace("\r\n", "\n").replace("\r", "\n")
        except OSError:
            disk = None
        if disk == text:
            remove_record(record)
        else:
            found.append((path, text, record) if with_records else (path, text))
    return found


def _history_folder(path):
    import hashlib
    key = hashlib.sha1(os.path.normcase(os.path.abspath(path)).encode("utf-8")).hexdigest()
    return os.path.join(history_dir(), key[:16])


def list_versions(path):
    """Versões guardadas de um ficheiro: [(datetime, caminho)], a mais recente primeiro."""
    import datetime
    folder = _history_folder(path)
    try:
        names = sorted((n for n in os.listdir(folder) if n.endswith(".txt") and n != "path.txt"),
                       reverse=True)
    except OSError:
        return []
    versions = []
    for name in names:
        try:
            moment = datetime.datetime.strptime(name[:-4], "%Y%m%d-%H%M%S-%f")
        except ValueError:
            continue
        versions.append((moment, os.path.join(folder, name)))
    return versions


def read_version(version_path):
    with open(version_path, encoding="utf-8") as f:
        return f.read()


def save_version(path, text):
    """Guarda uma cópia de ``text`` no histórico de ``path``, se for diferente da
    última. Mantém as HISTORY_LIMIT mais recentes. Devolve o caminho ou None."""
    import datetime
    versions = list_versions(path)
    if versions:
        try:
            if read_version(versions[0][1]) == text:
                return None
        except OSError:
            pass
    folder = _history_folder(path)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "path.txt"), "w", encoding="utf-8") as f:
        f.write(os.path.abspath(path))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    target = os.path.join(folder, stamp + ".txt")
    with open(target, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    for _, old in list_versions(path)[HISTORY_LIMIT:]:
        try:
            os.remove(old)
        except OSError:
            pass
    return target


def moved_path(path, old, new):
    """``path`` depois de ``old`` (um ficheiro ou uma pasta) passar a chamar-se ``new``."""
    if not is_inside(path, old):
        return path
    return os.path.normpath(os.path.join(new, os.path.relpath(path, old)))


def move_history(old, new):
    """As versões anteriores acompanham um ficheiro (ou os de uma pasta) que mudou de nome."""
    try:
        names = os.listdir(history_dir())
    except OSError:
        return
    for name in names:
        source = os.path.join(history_dir(), name)
        try:
            with open(os.path.join(source, "path.txt"), encoding="utf-8") as f:
                path = f.read()
            if not is_inside(path, old):
                continue
            target = _history_folder(moved_path(path, old, new))
            os.makedirs(target, exist_ok=True)
            with open(os.path.join(target, "path.txt"), "w", encoding="utf-8") as f:
                f.write(moved_path(path, old, new))
            if target != source:
                for version in os.listdir(source):
                    if version != "path.txt":
                        os.replace(os.path.join(source, version), os.path.join(target, version))
                shutil.rmtree(source)
        except (OSError, ValueError):
            continue


def nearest_folder(path):
    """``path`` ou, se já não existir (apagada, pen retirada), a pasta acima mais próxima."""
    while not os.path.isdir(path):
        parent = os.path.dirname(path)
        if parent == path:
            return default_folder()
        path = parent
    return path


def format_moment(moment):
    """Data e hora como se escreve na língua atual."""
    pattern = "%Y-%m-%d %H:%M:%S" if _LANG["code"] == "en" else "%d/%m/%Y %H:%M:%S"
    return moment.strftime(pattern)


def config_path():
    override = os.environ.get("TPY_CONFIG")
    if override:
        return override
    home = os.path.expanduser("~")
    if os.name == "nt":
        base = os.environ.get("APPDATA") or home
    elif sys.platform == "darwin":
        base = os.path.join(home, "Library", "Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return os.path.join(base, APP_NAME, "config.json")


def load_config():
    try:
        with open(config_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def atomic_write(path, data):
    """Substitui o ficheiro só após gravar todos os bytes, no mesmo volume."""
    path = os.path.realpath(path)
    with tempfile.NamedTemporaryFile(dir=os.path.dirname(path), delete=False) as f:
        temp = f.name
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            if os.path.exists(path):
                shutil.copymode(path, temp)
            os.replace(temp, path)
        finally:
            f.close()
            try:
                os.unlink(temp)
            except FileNotFoundError:
                pass


def save_config(data):
    """Grava num ficheiro temporário e só depois o troca: uma falha a meio (falta
    de energia, disco cheio) nunca deixa a configuração cortada."""
    path = config_path()
    temporary = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(temporary, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(temporary, path)
    except OSError:
        try:
            os.remove(temporary)
        except OSError:
            pass


def same_file(a, b):
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def copy_json(data):
    """Cópia independente de dados JSON (dicionários e listas por dentro)."""
    return json.loads(json.dumps(data))


RECENT_LIMIT = 8


def update_recent(recent, path, limit=RECENT_LIMIT):
    """Pastas recentes, a mais recente primeiro e sem repetições."""
    key = os.path.normcase(os.path.abspath(path))
    if not isinstance(recent, list):
        recent = []
    others = [p for p in recent
              if isinstance(p, str) and os.path.normcase(os.path.abspath(p)) != key]
    return ([path] + others)[:limit]


CWD_IS_LOCKED = os.name == "nt"


def is_inside(path, folder):
    """``path`` é ``folder`` ou fica dentro dela."""
    path = os.path.normcase(os.path.abspath(path))
    folder = os.path.normcase(os.path.abspath(folder))
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def folder_label(path, home=None):
    """«semana03   (Documents\\Python)»: o nome e onde fica, a partir da pasta pessoal."""
    home = home or os.path.expanduser("~")
    path = os.path.normpath(path)
    name = os.path.basename(path) or path
    parent = os.path.dirname(path)
    try:
        inside = os.path.relpath(parent, home)
    except ValueError:
        inside = parent
    if inside == ".":
        inside = "~"
    elif inside.startswith(".."):
        inside = parent
    if len(inside) > 48:
        inside = "\u2026" + inside[-47:]
    return f"{name}   ({inside})" if parent and parent != path else name


def windows_documents_folder():
    """Pasta Documentos indicada pelo Windows (pode estar no OneDrive)."""
    try:
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                        ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

        # FOLDERID_Documents = {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
        folder_id = GUID(0xFDD39AD0, 0x238F, 0x46AF,
                         (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
        path = ctypes.c_wchar_p()
        result = ctypes.windll.shell32.SHGetKnownFolderPath(
            ctypes.byref(folder_id), 0, None, ctypes.byref(path))
        if result != 0:
            return None
        try:
            return path.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path)
    except Exception:
        return None


def default_folder():
    """Primeira utilização: a pasta Documentos do utilizador."""
    if os.name == "nt":
        documents = windows_documents_folder()
        if documents and os.path.isdir(documents):
            return documents
    home = os.path.expanduser("~")
    for name in ("Documents", "Documentos"):
        documents = os.path.join(home, name)
        if os.path.isdir(documents):
            return documents
    return home


def decode_source(data):
    """Texto de um ficheiro: UTF-8 (com ou sem BOM); senão Windows-1252."""
    try:
        return data.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace"), "cp1252"
