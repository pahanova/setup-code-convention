"""Линт-тест гейтов конвенции кода: длина файла, вложенность, имена.

Эталон из навыка setup-code-convention. При переносе в проект:
- подставь SOURCE_DIRS;
- прогони паттерны имён по живому `git ls-files` и вычисти ложные
  срабатывания правкой паттернов;
- переведи сообщения ассертов на язык проекта, если он не русский.

Этот файл — конфиг гейта: для агентов он read-only (см. секцию
«Конвенции кода» в AGENTS.md/CLAUDE.md).
"""

import ast
import re
import subprocess
from pathlib import Path

# --- настройки под проект ---------------------------------------------------

SOURCE_DIRS = ["myapp"]  # пакеты с кодом; тесты сюда не входят
CODE_EXTENSIONS = (".py",)  # имена проверяются только в файлах кода
MAX_FILE_LINES = 500
MAX_NESTING = 4

# Папки-свалки: код без внятной ответственности. shared сюда не входит —
# это легитимное место для общего кода фич.
FORBIDDEN_DIRS = re.compile(r"(^|/)(utils|helpers|common|misc)(/|$)")
# Имена-версии: след страха удалять. «Вторая версия» = замени первую.
FORBIDDEN_NAMES = re.compile(
    r"(_v\d+|_new|_old|_final|_backup|_copy)\.[^.]+$|(^|/)(enhanced|improved|legacy)_"
)

# -----------------------------------------------------------------------------

BLOCK_NODES = tuple(
    getattr(ast, name)
    for name in ("If", "For", "AsyncFor", "While", "With", "AsyncWith",
                 "Try", "TryStar", "Match")
    if hasattr(ast, name)
)
SCOPE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _tracked_files() -> list[str]:
    """Только отслеживаемые файлы: гейт работает на PR, где всё нужное уже
    в индексе; обход диска подхватил бы артефакты сборки."""
    out = subprocess.run(
        ["git", "ls-files"], capture_output=True, text=True, check=True
    ).stdout
    return [line for line in out.splitlines() if line]


def _code_files() -> list[str]:
    """Проверки имён идут только по коду: доки и бинарники (report_final.pdf,
    logo_new.png) дают ложные срабатывания, а ложное срабатывание гейта
    вреднее пропуска."""
    return [f for f in _tracked_files() if f.endswith(CODE_EXTENSIONS)]


def _python_sources() -> list[Path]:
    return [
        Path(f)
        for f in _tracked_files()
        if f.endswith(".py") and any(f.startswith(d + "/") for d in SOURCE_DIRS)
    ]


def _code_lines(path: Path) -> int:
    """Строки кода: пустые и строки-комментарии не считаются, чтобы лимит
    нельзя было «пройти» удалением пустот."""
    count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            count += 1
    return count


def _max_depth(node: ast.AST, depth: int = 0) -> tuple[int, int]:
    """Худшая глубина вложенности блоков в поддереве: (глубина, строка).

    Функция/класс начинают счёт заново — считаем вложенность внутри одного
    тела, как max-depth в ESLint. `elif` остаётся на глубине исходного `if`;
    вложенный `if` внутри `else` увеличивает глубину.
    """
    worst = (depth, getattr(node, "lineno", 1))
    for field, value in ast.iter_fields(node):
        children = value if isinstance(value, list) else [value]
        for child in children:
            if not isinstance(child, ast.AST):
                continue
            is_elif = (
                isinstance(node, ast.If)
                and field == "orelse"
                and isinstance(child, ast.If)
                and child.col_offset == node.col_offset
            )
            if isinstance(child, SCOPE_NODES):
                candidate = _max_depth(child, 0)
            elif is_elif:
                candidate = _max_depth(child, depth)
            elif isinstance(child, BLOCK_NODES):
                candidate = _max_depth(child, depth + 1)
            else:
                candidate = _max_depth(child, depth)
            if candidate[0] > worst[0]:
                worst = candidate
    return worst


def test_file_length():
    bad = [
        f"{path}: {n} строк кода при лимите {MAX_FILE_LINES}"
        for path in _python_sources()
        if (n := _code_lines(path)) > MAX_FILE_LINES
    ]
    assert not bad, (
        "Файл слишком большой — он делает слишком много. Раздели по смысловой "
        "границе ответственности, а не механически:\n" + "\n".join(bad)
    )


def test_nesting_depth():
    bad = []
    for path in _python_sources():
        depth, lineno = _max_depth(ast.parse(path.read_text(encoding="utf-8")))
        if depth > MAX_NESTING:
            bad.append(f"{path}:{lineno}: вложенность {depth} при лимите {MAX_NESTING}")
    assert not bad, (
        "Слишком глубокая вложенность — используй ранние возвраты и выделяй "
        "функции:\n" + "\n".join(bad)
    )


def test_no_dump_dirs():
    bad = [f for f in _code_files() if FORBIDDEN_DIRS.search(f)]
    assert not bad, (
        "Папки-свалки запрещены — дай модулю имя по его роли в домене:\n"
        + "\n".join(bad)
    )


def test_no_version_names():
    bad = [f for f in _code_files() if FORBIDDEN_NAMES.search(f)]
    assert not bad, (
        "Имена-версии запрещены — «вторая версия» значит «замени первую»:\n"
        + "\n".join(bad)
    )
