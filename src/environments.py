import os
import re
import subprocess
import sys

from .backend import no_window_flags, python_executable
from .i18n import _
from .storage import data_dir


def pip_command(packages, python=None):
    if isinstance(packages, str):
        packages = [packages]
    return [python or python_executable(), "-m", "pip", "install",
            "--disable-pip-version-check", *packages]


# -- ambientes virtuais ------------------------------------------------------
#
# Ordem de escolha: um .venv na pasta aberta (ou numa pasta acima, sem chegar à
# pasta pessoal); senão, o ambiente do tpy, fora dos Documentos (longe do
# OneDrive) e válido para qualquer pasta; senão, o Python que corre o editor.

def managed_venv_dir():
    return os.environ.get("TPY_VENV") or os.path.join(data_dir(), "venv")


def venv_python(venv_dir):
    if os.name == "nt":
        return os.path.join(venv_dir, "Scripts", "python.exe")
    return os.path.join(venv_dir, "bin", "python")


def find_project_venv(folder):
    """Um .venv na pasta ou numa pasta acima (sem incluir a pasta pessoal)."""
    home = os.path.normcase(os.path.abspath(os.path.expanduser("~")))
    current = os.path.abspath(folder)
    while os.path.normcase(current) != home:
        candidate = os.path.join(current, ".venv")
        if (os.path.isfile(os.path.join(candidate, "pyvenv.cfg"))
                and os.path.isfile(venv_python(candidate))):
            return candidate
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def venv_version(venv_dir):
    """Versão do Python registada em pyvenv.cfg (por exemplo, "3.13.5")."""
    try:
        with open(os.path.join(venv_dir, "pyvenv.cfg"), encoding="utf-8") as f:
            for line in f:
                key, _, value = line.partition("=")
                if key.strip() in ("version", "version_info"):
                    return value.strip()
    except OSError:
        pass
    return ""


_PYTHON_WORKS = {}


def python_works(python):
    """O Python arranca? Cada verificação arranca um processo (no Windows, com
    o antivírus, pode demorar um segundo) e é feita na thread da interface:
    o resultado fica guardado enquanto o executável não mudar."""
    try:
        key = (python, os.path.getmtime(python))
    except OSError:
        return False
    if key not in _PYTHON_WORKS:
        try:
            _PYTHON_WORKS[key] = subprocess.run(
                [python, "-c", "import sys"], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                **no_window_flags()).returncode == 0
        except (OSError, subprocess.SubprocessError):
            return False
    return _PYTHON_WORKS[key]


class PythonEnv:
    def __init__(self, kind, python, path=None, problem=None):
        self.kind = kind          # "project" (.venv), "managed" (tpy) ou "base"
        self.python = python
        self.path = path
        self.problem = problem

    def label(self):
        return {"project": _("folder .venv"), "managed": _("tpy environment"),
                "base": _("no environment")}[self.kind]


def managed_venv_usable():
    venv = managed_venv_dir()
    python = venv_python(venv)
    wanted = f"{sys.version_info.major}.{sys.version_info.minor}."
    return (os.path.isfile(python) and venv_version(venv).startswith(wanted)
            and python_works(python))


def select_environment(folder):
    problem = None
    project = find_project_venv(folder)
    if project:
        if python_works(venv_python(project)):
            return PythonEnv("project", venv_python(project), project)
        problem = _("The environment {path} does not work (perhaps Python was updated "
                    "or removed). The tpy environment will be used.").format(path=project)
    if managed_venv_usable():
        venv = managed_venv_dir()
        return PythonEnv("managed", venv_python(venv), venv, problem)
    return PythonEnv("base", python_executable(), None, problem)


COURSE_PACKAGES = ("pytest", "numpy", "matplotlib")


def launcher_has(package):
    import importlib.util
    return importlib.util.find_spec(package) is not None


def package_check_command(python):
    script = """import importlib, sys
print(sys.executable)
failed = False
for name in sys.argv[1:]:
    try:
        module = importlib.import_module(name)
        print(name, module.__version__)
    except Exception as exc:
        failed = True
        print(name, type(exc).__name__, exc)
sys.exit(int(failed))
"""
    return [python, "-c", script, *COURSE_PACKAGES]


def venv_create_command(venv_dir):
    # --clear: recria um ambiente antigo (por exemplo, de outra versão do Python).
    # --system-site-packages: os pacotes que o aluno já tinha no Python continuam
    # disponíveis. Sem isto, instalar um pacote escondia todos os outros.
    return [python_executable(), "-m", "venv", "--clear", "--system-site-packages", venv_dir]


def share_launcher_packages(venv_dir):
    """Se o próprio editor corre num ambiente virtual, --system-site-packages só
    mostra os pacotes do Python de base: juntar também os desse ambiente."""
    if sys.prefix == sys.base_prefix:
        return
    import site
    import sysconfig
    target = sysconfig.get_path("purelib", "nt" if os.name == "nt" else "posix_prefix",
                                {"base": venv_dir})
    try:
        with open(os.path.join(target, "tpy-launcher.pth"), "w", encoding="utf-8") as f:
            f.writelines(path + "\n" for path in site.getsitepackages())
    except OSError:
        pass


PACKAGE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9._,-]+\])?"
                        r"((==|>=|<=|~=|!=|>|<)[A-Za-z0-9.*+!_-]+)?$")
PYTEST_MISSING = "No module named pytest"
