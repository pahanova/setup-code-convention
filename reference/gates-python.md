# Гейты для Python

Эталонные конфиги четырёх гейтов. Копируй не механически: имена пакетов под
структуру проекта, правила — в существующие конфиги, язык сообщений — язык
проекта.

## Гейт 1 — размеры (ruff + линт-тест)

Функциональные лимиты — в существующую секцию ruff в `pyproject.toml`:

```toml
[tool.ruff.lint]
extend-select = [
    "C901",    # сложность функции
    "PLR0912", # слишком много ветвлений
    "PLR0913", # слишком много параметров
    "PLR0915", # слишком много инструкций (~ длина функции)
]

[tool.ruff.lint.mccabe]
max-complexity = 12

[tool.ruff.lint.pylint]
max-branches = 12
max-args = 4
max-statements = 100
```

Два лимита, которых в стабильном ruff нет — **длина файла** и **глубина
вложенности**, — реализованы в эталонном линт-тесте
`reference/test_code_gates.py` (проверка вложенности — честный обход AST,
не эвристика по отступам). Скопируй его в тесты проекта (например,
`tests/gates/test_code_gates.py`) и подставь пути пакетов.

Для тестовых файлов лимит инструкций в функции не отключается (в Python
тесты — обычные функции), но если проект использует длинные
параметризованные классы — добавь `per-file-ignores` для `PLR0915` на
`tests/**`, остальные лимиты оставь.

## Гейт 2 — имена (линт-тест)

Уже входит в `reference/test_code_gates.py` (проверки папок-свалок и
имён-версий по `git ls-files`; сканируются только файлы кода — доки и
бинарники дают ложные срабатывания). Перед включением прогони по живому
репо и вычисти ложные срабатывания правкой паттернов, а не исключениями.

## Гейт 3 — дубли

Без node — pylint duplicate-code (ставится dev-зависимостью, полный pylint
прогонять не нужно):

```toml
[tool.pylint.similarities]
min-similarity-lines = 40
ignore-imports = true
```

Запуск только этой проверки:

```
pylint --disable=all --enable=duplicate-code <пакеты>
```

Если node в проекте уместен (фронтенд рядом, монорепо) — jscpd, конфиг в
`reference/gates-typescript.md`, он одинаков для всех языков.

Из проверки исключи генерённое ДО первого запуска: миграции, снапшоты,
сгенерированные клиенты (`ignore-paths` у pylint / `ignore` у jscpd).

## Гейт 4 — импорты (import-linter)

`uv add --dev import-linter` (или pip). В `pyproject.toml`; имя контракта
печатается при падении — это инструкция по фиксу, пиши её как инструкцию.
**`myapp` и `features` — пример: подставь реальные пакеты проекта и проверь
красной стороной (SKILL.md, шаг 5).**

```toml
[tool.importlinter]
root_package = "myapp"

# Ровно два контракта. Полная слоистая архитектура сюда сознательно не входит.
[[tool.importlinter.contracts]]
name = "Фичи не импортируют друг друга — общий код выноси в myapp.shared, re-export не решение"
type = "independence"
modules = ["myapp.features.*"]

[[tool.importlinter.contracts]]
name = "Внутренности shared не импортируются напрямую — только через публичную поверхность myapp.shared"
type = "forbidden"
source_modules = ["myapp.features.*"]
forbidden_modules = ["myapp.shared.*"]
```

`myapp.shared.*` запрещает прямые импорты внутренних модулей shared и их
потомков; сама публичная поверхность `myapp.shared` остаётся доступной.

Проверка запускается командой `lint-imports`. Циклы: между модулями внутри
пакета Python частично ловит их сам при импорте; отдельный контракт `layers`
добавляй, только если у проекта уже есть осознанные слои — не выдумывай их
ради гейта.

## Единая команда и CI

В стиле раннера проекта. Makefile:

```makefile
gates:
	ruff check .
	lint-imports
	pylint --disable=all --enable=duplicate-code myapp
	pytest tests/gates -q
```

(или `[tool.poe.tasks].gates`, или скрипт uv — что уже принято в проекте).

Правило выбора CI — в `SKILL.md`, шаг 2. Если существующий CI — GitHub
Actions, добавь фрагмент `jobs.gates` ниже в действующий workflow и убедись,
что он запускается на `pull_request`; не создавай рядом отдельный
`.github/workflows/gates.yml`. Для другой CI-системы перенеси те же шаги в её
формат. Если CI-конфига нет, сначала спроси пользователя. Новый GitHub Actions
workflow с `name: gates` и `on: pull_request` создавай только по его явному
выбору.

```yaml
jobs:
  gates:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v4
      - run: uv sync --dev
      - run: uv run make gates
```

## Список read-only конфигов для секции конвенций

Секции гейтов в `pyproject.toml` (`[tool.ruff.lint.*]`, `[tool.importlinter]`,
`[tool.pylint.similarities]`) и `tests/gates/test_code_gates.py` — подставь
реальные пути в `{{gate-config-files}}`.
