# Гейты для TypeScript / JavaScript

Эталонные конфиги четырёх гейтов. Копируй не механически: пути под структуру
проекта, правила — в существующие конфиги, язык сообщений — язык проекта.

## Гейт 1 — размеры (ESLint)

В существующий `eslint.config.js` (flat config) — отдельным элементом массива;
в legacy `.eslintrc.*` — те же правила в `rules`.

```js
// Гейты размеров. skipBlankLines/skipComments: лимит считает код, а не
// пустоту — меньше соблазна «ужать» файл удалением пустых строк.
{
  rules: {
    'max-lines': ['error', { max: 500, skipBlankLines: true, skipComments: true }],
    'max-lines-per-function': ['error', { max: 100, skipBlankLines: true, skipComments: true }],
    'max-depth': ['error', 4],
    complexity: ['error', 12],
    'max-params': ['error', 4],
  },
},
// Тестовые файлы: длинный describe() — не спагетти, лимит функций душит
// именно тесты. Остальные лимиты остаются.
{
  files: ['**/*.test.*', '**/*.spec.*'],
  rules: { 'max-lines-per-function': 'off' },
},
```

## Гейт 2 — имена (линт-тест)

Пишется на тестовом фреймворке проекта — текст ошибки полностью наш.
Эталон для vitest (`gates/naming.test.ts`; для jest — то же самое):

```ts
import { execSync } from 'node:child_process';
import { expect, test } from 'vitest';

// Папки-свалки: код без внятной ответственности. shared сюда не входит —
// это легитимное место для общего кода фич.
const FORBIDDEN_DIRS = /(^|\/)(utils|helpers|common|misc)(\/|$)/;
// Имена-версий: след страха удалять. «Вторая версия» = замени первую.
const FORBIDDEN_NAMES =
  /(_v\d+|_new|_old|_final|_backup|_copy)\.[^.]+$|(^|\/)(enhanced|improved|legacy)_/;

// Имена проверяются только в файлах кода: доки и бинарники
// (report_final.pdf, logo_new.png) дают ложные срабатывания, а ложное
// срабатывание гейта вреднее пропуска. git ls-files видит только индекс —
// намеренно: гейт работает на PR, где всё нужное уже отслеживается.
const CODE_EXT = /\.(ts|tsx|js|jsx|mjs|cjs)$/;

const files = execSync('git ls-files', { encoding: 'utf8' })
  .split('\n')
  .filter((f) => CODE_EXT.test(f));

test('нет папок-свалок', () => {
  const bad = files.filter((f) => FORBIDDEN_DIRS.test(f));
  expect(bad, `Папки-свалки запрещены — дай модулю имя по его роли в домене:\n${bad.join('\n')}`)
    .toEqual([]);
});

test('нет имён-версий', () => {
  const bad = files.filter((f) => FORBIDDEN_NAMES.test(f));
  expect(bad, `Имена-версии запрещены — «вторая версия» значит «замени первую»:\n${bad.join('\n')}`)
    .toEqual([]);
});
```

Перед включением прогони регэкспы по `git ls-files` живого репо и вычисти
ложные срабатывания осознанными правками паттернов, а не исключениями.

## Гейт 3 — дубли (jscpd)

`.jscpd.json` в корне. `threshold: 0` — любой клон длиннее порога роняет
команду. Ignore заполняется ДО первого запуска: генерённое даёт ложные клоны.

```json
{
  "minLines": 40,
  "minTokens": 300,
  "threshold": 0,
  "gitignore": true,
  "ignore": [
    "**/node_modules/**",
    "**/dist/**",
    "**/*.lock",
    "**/__snapshots__/**",
    "**/migrations/**",
    "**/*.gen.*",
    "**/*.generated.*"
  ],
  "reporters": ["consoleFull"]
}
```

Точечное исключение легаси-клона — парные комментарии
`// jscpd:ignore-start` / `// jscpd:ignore-end` с причиной рядом.

## Гейт 4 — импорты (dependency-cruiser)

`npm i -D dependency-cruiser`, конфиг `.dependency-cruiser.cjs`. Ровно три
правила; comment-поле печатается при падении — это инструкция по фиксу,
без неё гейт вреден. **Пути `src/features|shared` — пример: перепиши под
реальную структуру проекта и проверь красной стороной (SKILL.md, шаг 5).**

```js
// Три правила границ. Полная слоистая архитектура сюда сознательно не входит.
module.exports = {
  forbidden: [
    {
      name: 'no-cycles',
      comment:
        'Цикл импортов. Разорви: вынеси общую часть в модуль, от которого зависят оба участника цикла.',
      severity: 'error',
      from: {},
      to: { circular: true },
    },
    {
      name: 'features-isolated',
      comment:
        'Фича импортирует другую фичу. Вынеси общий код в src/shared/ — фичи зависят только от shared, не друг от друга. Re-export не решение.',
      severity: 'error',
      from: { path: '^src/features/([^/]+)/' },
      to: { path: '^src/features/([^/]+)/', pathNot: '^src/features/$1/' },
    },
    {
      name: 'no-deep-imports',
      comment:
        'Импорт внутренностей чужого модуля в обход index. Импортируй через index модуля; нет нужного экспорта — добавь его туда, это и есть публичная поверхность.',
      severity: 'error',
      from: { path: '^src/(features|shared)/([^/]+)/' },
      to: {
        path: '^src/(features|shared)/([^/]+)/.+',
        pathNot: ['^src/$1/$2/', '/index\\.(ts|tsx|js)$'],
      },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    tsPreCompilationDeps: true,
  },
};
```

## Единая команда и CI

`package.json`:

```json
{
  "scripts": {
    "gates": "eslint . && depcruise --config .dependency-cruiser.cjs src && jscpd . && vitest run gates/"
  }
}
```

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
      - uses: actions/setup-node@v4
        with: { node-version: 22, cache: npm }
      - run: npm ci
      - run: npm run gates
```

## Список read-only конфигов для секции конвенций

`eslint.config.js` (правила гейтов), `.dependency-cruiser.cjs`,
`.jscpd.json`, `gates/naming.test.ts` — подставь реальные пути в
`{{gate-config-files}}`.
