# Работа с Xray Core DevKit

[English](../INSTALLATION.md) · Русский · [简体中文](../zh-CN/GUIDE.md) · [К README](../../README.ru.md)

DevKit содержит инструменты и инструкции для работы с Xray-core. Каталог с `devkit.py` хранит общий комплект. Рабочее дерево Xray содержит исходники задачи. При переходе на второй PR достаточно выбрать другое дерево.

## Установка

Для основного сценария используйте Windows, PowerShell, Python 3.11 или новее, Git, Go и авторизованный Codex CLI. Для установки текущего gopls нужен Go 1.27 или новее. Go может скачать подходящую версию автоматически, если его настройки разрешают загрузку. Требования самого Xray задаёт `go.mod` выбранной ветки. Node.js с npm понадобится при подключении GitNexus, Repomix или ast-grep. [Зависимости](../DEPENDENCIES.md)

Откройте PowerShell. В примере создаются отдельные каталоги для комплекта, инструментов и исходников внутри домашней папки пользователя. Если DevKit уже распакован из ZIP, задайте в `$devkit` существующий путь с `devkit.py` и пропустите клонирование.

```powershell
$lab = Join-Path $env:USERPROFILE 'XrayDevKitWork'
$devkit = Join-Path $lab 'xray-core-devkit'
$tools = Join-Path $lab 'tools'
$upstream = 'https://github.com/XTLS/Xray-core.git'
$repository = Join-Path $lab 'Xray-core'

New-Item -ItemType Directory -Path $lab -Force | Out-Null
git clone https://github.com/svlavr/xray-core-devkit.git $devkit
if ($LASTEXITCODE -ne 0) { throw 'Не удалось клонировать DevKit' }
Set-Location -LiteralPath $devkit

python -B devkit.py verify
if ($LASTEXITCODE -ne 0) { throw 'Проверка DevKit не пройдена' }
python -B .agents/scripts/dependencies.py install --tools $tools
if ($LASTEXITCODE -ne 0) { throw 'Установка gopls завершилась ошибкой' }
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --chat-language ru
if ($LASTEXITCODE -ne 0) { throw 'Применить настройки DevKit не удалось' }
```

После `setup` локальная конфигурация DevKit хранится в `.codex/config.toml` и `.local/workspace/context.json` внутри его каталога. Git-репозиторий Xray понадобится при выборе исходников. Для запуска используется авторизация пользователя в Codex.

## Публичный PR

В примере сначала проверяется PR [#7364](https://github.com/XTLS/Xray-core/pull/7364), затем [#6877](https://github.com/XTLS/Xray-core/pull/6877). Код ниже каждый раз получает SHA вершины PR из публичного репозитория, скачивает указанный ref и останавливается, если вершина успела измениться. Параметр `--repo` обязателен, а ожидаемый SHA передаётся через `--expect`.

Выполните в том же PowerShell из каталога DevKit. Если у вас уже есть отдельная публичная рабочая копия Xray, укажите её путь в `$repository` и пропустите клонирование Xray.

```powershell
git clone $upstream $repository
if ($LASTEXITCODE -ne 0) { throw 'Не удалось клонировать публичный Xray-core' }

function Open-XrayPr([int]$PrNumber) {
    $ref = "refs/pull/$PrNumber/head"
    $target = Join-Path $lab "xray-pr-$PrNumber"

    $advertised = git ls-remote --exit-code $upstream $ref
    if ($LASTEXITCODE -ne 0) { throw "Не удалось получить вершину PR $PrNumber" }
    $observed = ($advertised -split '\s+')[0]

    git -C $repository fetch --no-tags $upstream $ref
    if ($LASTEXITCODE -ne 0) { throw "Не удалось скачать PR $PrNumber" }
    $fetched = git -C $repository rev-parse --verify FETCH_HEAD
    if ($LASTEXITCODE -ne 0 -or $fetched -ne $observed) {
        throw "Вершина PR $PrNumber изменилась. Повторите выбор PR"
    }

    python -B .agents/scripts/source_worktree.py --repo $repository --target $target --branch "codex/review-$PrNumber" --start $fetched --expect $observed
    if ($LASTEXITCODE -ne 0) { throw "Не удалось создать рабочее дерево PR $PrNumber" }

    python -B .agents/scripts/session.py --source $target --source-info
    if ($LASTEXITCODE -ne 0) { throw "Проверка исходников PR $PrNumber не пройдена" }
}

Open-XrayPr 7364
```

В выводе `--source-info` проверьте `source`, `head` и `branch`, затем пути в настройках MCP. Поле `tooling_root` указывает на папку DevKit. Она нужна Codex для обнаружения настроек и навыков. Для чтения, правок и тестов Go агент использует каталог `source`. Его же следует задавать при ручном запуске инструментов.

```powershell
$target = Join-Path $lab 'xray-pr-7364'
python -B .agents/scripts/xray_analysis.py symbol --root $target --profile windows --file transport/link.go --symbol Link
if ($LASTEXITCODE -ne 0) { throw 'Поиск ссылок на transport.Link завершился ошибкой' }

python -B .agents/scripts/session.py --source $target -- 'Найди потребителей transport.Link и объясни, кто управляет его временем жизни. Укажи файлы и рабочую ветку. Только анализ.'
```

Для второго PR после выхода из первой сессии выполните следующие команды в том же окне PowerShell.

```powershell
Open-XrayPr 6877
$target = Join-Path $lab 'xray-pr-6877'
python -B .agents/scripts/session.py --source $target --
```

При повторном входе в существующее дерево достаточно вызвать `session.py --source` с его путём. Чтобы агент разобрал изменения PR, укажите нужный диапазон коммитов в запросе. Для сравнения с веткой назначения найдите общий базовый коммит по актуальным данным PR. Команда подготовки рабочего дерева только создаёт локальную ветку для выбранного SHA.

## Свой форк или локальная ветка

Для работы с уже созданной веткой подойдёт корень выбранной рабочей копии Xray. Проверьте, что она содержит исходники нужного форка и использует Go-модуль `github.com/xtls/xray-core`. Следующий пример запрашивает путь к этой копии и показывает её ветку и состояние.

```powershell
$target = (Resolve-Path -LiteralPath (Read-Host 'Абсолютный путь к рабочей копии Xray')).Path
git -C $target status --short --branch
python -B .agents/scripts/session.py --source $target --source-info
```

Для новой ветки в своём форке передайте путь к его репозиторию через `--repo`. В `--start` и `--expect` укажите точный коммит, выбранный для задачи. Если нужный коммит уже открыт по пути `$target`, запустите следующий пример:

```powershell
$base = git -C $target rev-parse --verify HEAD
if ($LASTEXITCODE -ne 0) { throw 'Не удалось определить исходный коммит форка' }
$forkWorktree = Join-Path $lab 'xray-own-change'
python -B .agents/scripts/source_worktree.py --repo $target --target $forkWorktree --branch codex/own-change --start $base --expect $base
if ($LASTEXITCODE -ne 0) { throw 'Не удалось создать рабочее дерево форка' }
$target = $forkWorktree
python -B .agents/scripts/session.py --source $target --source-info
```

Чтобы открыть существующую локальную ветку в другом рабочем дереве, укажите её имя через `--branch` и пропустите `--start`. Если ветка уже открыта в рабочем дереве, передайте его путь в `session.py --source`.

В запросе на реализацию задайте разрешённые изменения и ожидаемое поведение. Перед проверкой или отправкой патча смотрите diff из этого рабочего дерева. Права на коммит, отправку изменений и публикацию PR определяются задачей и настройками владельца репозитория.

```powershell
git -C $target status --short --branch
git -C $target diff --stat
git -C $target diff --check
```

## Настройки и агенты

При первом интерактивном запуске `workspace.py setup` предлагает выбрать язык ответов. Без интерактивного ввода используется `auto`, а повторная настройка сохраняет ранее выбранный язык. Доступны `auto` (язык чата), `en`, `ru` и `zh-CN`. Выбор действует на ответы координатора и хранится в локальной конфигурации DevKit. Внутренние задания агентам и рабочие отчёты используют английский. Для конкретного документа или ответа можно попросить другой язык. После смены настройки откройте новую сессию.

```powershell
python -B .agents/scripts/workspace.py language
python -B .agents/scripts/workspace.py language --set ru
```

Список установленных профилей и запуск одного рецензента доступны из каталога DevKit.

```powershell
python -B .agents/scripts/session.py --list-roles
python -B .agents/scripts/session.py --source $target --role mu_rprx_reviewer --exec --json 'Проверь жизненный цикл ресурсов в изменённых функциях. Укажи конкретных потребителей и проверки. Только ревью.'
```

- **Подготовка работы.** Координатор проверяет рабочее дерево, ветку и SHA. Для чтения, правок и тестов он передаёт каждому агенту ту же рабочую копию и границы задачи.
- **Разработка.** Навыки по upstream помогают сверить решение с публичными обсуждениями и текущей реализацией Xray. Узкие задачи можно выполнять напрямую. Для независимых вопросов координатор подбирает профильных агентов и запускает их параллельно в пределах доступных слотов.
- **Ревью.** Рецензенты по материалам RPRX и Fangliding сопоставляют конкретный diff с публичными примерами. Для оценки совместимости, параллельной работы или сборки можно привлечь профильного рецензента. В отчёте приводятся аргументы, ссылки на исходники и результаты проверок.
- **Модели.** Основная сессия использует модель, выбранную пользователем. В комплекте предусмотрены профили Sol 6.2 High, Luna для узкого исследования, Terra для ограниченных задач и Astra 6.2 для сложного технического вопроса, который остался открытым после основного разбора. Фактические модели и число одновременных агентов зависят от доступа и среды Codex. [Распределение моделей](../MODEL_ROUTING.md)

Чтобы назначить другую модель обычным рабочим ролям, укажите её точный идентификатор в Codex. Флаг `--explore-model` задаёт модель узкого исследователя, а `--deep-model` — модель рецензента для сложных вопросов.

```powershell
$workerModel = Read-Host 'Идентификатор модели, доступной в вашем Codex'
python -B .agents/scripts/workspace.py setup --analysis-tools $tools --worker-model $workerModel
if ($LASTEXITCODE -ne 0) { throw 'Сохранить модель не удалось' }
python -B .agents/scripts/session.py --source $target --source-info
```

При пропуске флага сохраняется выбранная модель роли. Значение `default` возвращает модель из комплекта для этой группы. Проверьте `worker_models` в выводе `--source-info` и откройте новую сессию. Настройка действует и для дочерних агентов Codex, и для прямого запуска профиля. Шаблоны Terra и внешние работники используют свои настройки. [Настройки моделей](../CONFIGURATION.md)

Для команд вручную в PowerShell указывайте выбранное дерево явно. Например, чтобы проверить пакет `transport` на SHA из текущей задачи, выполните из каталога DevKit:

```powershell
python -B .agents/scripts/resource_guard.py --cwd $target --timeout 120 -- go test ./transport
```

### Примеры ревью

Если выбор DNS-сервера, политика кэша или Lua меняет маршрут либо работу исходящего соединения, координатор использует [навык Meow](../../.agents/skills/xray-meow-review/SKILL.md) при проектировании. Для независимой проверки он передаёт `"skills": ["xray-meow-review"]` в задании существующему `mu_protocol_reviewer`. Для обычного ревью формата пакета достаточно стандартного навыка совместимости.

- **RPRX.** При переходе на `DispatchLink` проверьте владельцев операций чтения и записи. После передачи уже открытых концов соединения отдельно проверьте задержку чтения с таймаутом. Её исправляли следующим коммитом. [Навык](../../.agents/skills/xray-rprx-review/SKILL.md) · [Комментарий RPRX](https://github.com/XTLS/Xray-core/pull/7364#issuecomment-7147386144) · [Изменение на Go](https://github.com/XTLS/Xray-core/commit/56a45ad57893919bd43d7e764ab32bc5b1fb0c1e) · [Исправление задержки](https://github.com/XTLS/Xray-core/commit/fd54b10d976dffa184d978d37989eb5120b473f2)
- **Fangliding.** В Loopback проверьте путь существующего `Link` и отдельно убедитесь, что тег нового маршрута не меняется у соседнего потока. [Навык](../../.agents/skills/xray-fangliding-review/SKILL.md) · [Изменение на Go](https://github.com/XTLS/Xray-core/commit/d57adc6d6ad8634ccd3d99549aba29d83e7fa3e1)

## Дополнительные инструменты

gopls проверяет живые файлы выбранного дерева, в том числе ещё не закоммиченные. Для анализа нескольких пакетов и переходов между ними можно подключить GitNexus. Его граф строится для подтверждённого снимка исходников, а при расхождении с рабочими файлами используйте gopls. Repomix собирает выбранные исходники в пакет для чтения. Его граница задаётся выбранным каталогом `--source`. [Анализ Go и MCP](../ANALYSIS.md)

Команды ниже добавляют два инструмента к базовой установке. Для одного инструмента достаточно одного флага `--with`. У GitNexus лицензия PolyForm Noncommercial, её условия действуют отдельно от лицензии DevKit. [Лицензии зависимостей](../../THIRD_PARTY_NOTICES.md)

```powershell
python -B .agents/scripts/dependencies.py install --tools $tools --with repomix --with gitnexus
if ($LASTEXITCODE -ne 0) { throw 'Установка дополнительных инструментов завершилась ошибкой' }
python -B .agents/scripts/workspace.py setup --analysis-tools $tools
if ($LASTEXITCODE -ne 0) { throw 'Обновить настройки DevKit не удалось' }

python -B .agents/scripts/xray_analysis.py graph-status --root $target
```

Проверка Android-сборок относится к выбранному артефакту Xray и требует собственной среды. Внешние работники Gas City на Linux или WSL настраиваются отдельно. Для стандартной работы с PR достаточно базовой установки и локальных агентов. [Конфигурация](../CONFIGURATION.md) · [Внешние работники](../ORCHESTRATION.md)

## Переход с прежней версии

Ранее DevKit копировал инструменты в исходный репозиторий. Новую версию можно развернуть рядом и проверить на выбранной ветке до миграции. Для переноса старой установки сначала просмотрите план по её локальной записи установки. Из новой папки DevKit выполните:

```powershell
$legacy = (Resolve-Path -LiteralPath (Read-Host 'Путь к Xray с установленной версией 1.x')).Path
python -B devkit.py migrate --target $legacy --dry-run
```

Если план подходит, примените его следующей командой.

```powershell
python -B devkit.py migrate --target $legacy --apply
```

Миграция удаляет файл только при совпадении его пути и контрольной суммы с записью установленной версии и с опубликованным списком известных файлов 1.x. Изменённые, отслеживаемые Git и добавленные пользователем файлы сохраняются. Сгенерированные локальные настройки миграция перечисляет для ручной проверки. [Порядок миграции](../MIGRATION.md) · [Список файлов 1.x](../../legacy-1x-manifest.json) · [ZIP прежней версии](https://github.com/svlavr/xray-core-devkit/archive/62b0f676a565210999b8ecfc2de39aef3dacc71f.zip)

## Типовые ошибки

- **Ветка продвинулась между проверкой SHA и загрузкой.** Повторите получение PR и проверку вершины. Если требуется сохранить старую версию для сравнения, заведите отдельную ветку на её точном SHA.
- **Уже существует папка или указанная локальная ветка.** Проверьте `git worktree list`. Откройте существующее рабочее дерево через `--source` или выберите отдельное имя для нового дерева.
- **MCP показывает другой каталог либо поиск возвращает неожиданные ссылки.** Сверьте `session.py --source-info` и фактический workspace gopls. Повторите вызов с явным `--root` в нужной рабочей копии. Для метода обычно требуется квалифицированное имя, например `Dispatcher.Dispatch`.
- **Граф устарел.** Сверьте рабочее дерево, SHA и профиль анализа. Для текущих локальных правок используйте gopls. При построении графа GitNexus дождитесь результата для запроса, который запустил подготовку. [Состояние графа и подготовка](../ANALYSIS.md)
- **GitNexus 1.6.12 завершает импорт CSV с ошибкой на Windows.** Если каталоги DevKit и инструментов имеют длинные пути или содержат символы вне ASCII, выберите короткий каталог инструментов, например `D:/Tools/xray`, и повторите настройку. DevKit сможет использовать его для временных файлов импорта. Папку исходников Xray можно оставить на прежнем месте. Анализ через gopls поддерживает пути с Unicode.
- **Codex сообщает, что модель или роль недоступна.** Проверьте авторизацию, доступ к модели и запуск через DevKit с нужным `--source`. Отсутствие доступа к роли учитывается при проверке результата.
- **Локальная конфигурация изменялась вручную.** Посмотрите сообщение `workspace.py setup`, сохраните свои настройки и разрешите конфликт перед повторным запуском.

## Архитектура и рабочие процессы

Координатор применяет [направление развития Core](../../.agents/skills/xray-upstream-direction/SKILL.md) при постановке задачи, передаёт решение исполнителю и проверяет его на итоговом изменении. Для спорного выбора `mu_design_critic` получает эту инструкцию напрямую. В установке внешних работников WSL по умолчанию используются Codex 0.172.0 и Dolt 2.7.7. Для существующей установки с точным предыдущим набором перед действием укажите `orchestration.py --runtime-set previous`. [Версии и пример запуска](../ORCHESTRATION.md)
