# GTDataLoader — руководство пользователя

<a id="about"></a>

## Суть страницы Loader.md

Здесь описан весь путь от выбора физических данных до расчёта в GT. GTDataLoader получает исходные файлы и готовит из них входные величины для модели. Вы можете открыть эти величины и использовать их самостоятельно, а можете передать их симулятору GT и рассчитать поле или траекторию частицы. Для каждой ветки показаны источник, команды, файлы результата и причины выбора метода — например, откуда берётся часовой Dst в пятиминутном T96 и зачем в T15B предусмотрены два способа учёта движения Земли.

<a id="contents"></a>

## Содержание

- [Суть страницы Loader.md](#about)
- [Содержание](#contents)
- [Где проверены команды](#environment)
- [Глава 1. Общие схемы проекта](#maps)
  - [1.1. Путь пользователя от установки до симуляции](#workflow)
  - [1.2. Путь данных и выбор параметров](#sources)
    - [1.2.1. T89, T96, T15B и NRLMSIS](#map-1)
    - [1.2.2. Коэффициенты магнитного поля Земли](#map-2)
    - [1.2.3. Коэффициенты магнитного поля планет и Ганимеда](#map-3)
    - [1.2.4. Ионосферные модели](#map-4)
    - [1.2.5. Галактическое поле JF12](#map-5)
- [Глава 2. Скачать, установить и проверить Loader](#install)
  - [2.1. Установить GT для расчётов](#gt-install)
  - [2.2. Подключить команды примеров в PowerShell](#route-setup)
- [Глава 3. T89, T96, T15B и атмосфера NRLMSIS](#models)
  - [3.1. OMNI2 → Kp → T89](#model-t89)
  - [3.2. OMNI2 → четыре входа T96 → часовой ряд](#model-t96hour)
  - [3.3. T96 — пятиминутный ряд](#model-t96five)
    - [3.3.1. HRO + часовой Dst из OMNI2 → T96](#route-hro)
    - [3.3.2. HRO2 + часовой Dst из OMNI2 → T96](#route-hro2)
  - [3.4. T15B — рассчитать драйверы или получить готовые](#model-ta)
    - [3.4.1. HRO без поправки → T15B](#ta-route-1)
    - [3.4.2. HRO2 с поправкой +29,78 км/с → T15B](#ta-route-2)
    - [3.4.3. Архив Цыганенко → T15B](#ta-archive)
  - [3.5. Зачем нужен преобразователь и откуда взялись +29,78 км/с](#ta-physics)
  - [3.6. CelesTrak → F10.7 и Ap → плотность NRLMSIS](#model-atm)
- [Глава 4. Коэффициенты магнитного поля Земли](#earth-routes)
  - [4.1. NOAA / IAGA → снимок IGRF на выбранную дату](#model-igrf)
    - [4.1.1. NOAA / IAGA → полная опора IGRF-14 для GT](#igrf-ref)
  - [4.2. Архив моделей DTU](#other)
    - [4.2.1. CHAOS](#earth-chaos)
      - [4.2.1.1. CHAOS · core](#earth-chaos-core)
      - [4.2.1.2. CHAOS · static](#earth-chaos-static)
    - [4.2.2. CM6](#earth-cm6)
      - [4.2.2.1. CM6 · core](#earth-cm6-core)
      - [4.2.2.2. CM6 · static](#earth-cm6-static)
    - [4.2.3. COV-OBS · internal](#earth-cov-obs-internal)
    - [4.2.4. LCS · static](#earth-lcs-static)
    - [4.2.5. SIFM](#earth-sifm)
      - [4.2.5.1. SIFM · core](#earth-sifm-core)
      - [4.2.5.2. SIFM · static](#earth-sifm-static)
- [Глава 5. Коэффициенты магнитного поля планет и Ганимеда](#planets)
  - [5.1. NASA PDS](#pds)
    - [5.1.1. Юпитер · jrm09](#planet-jrm09)
    - [5.1.2. Юпитер · jrm33](#planet-jrm33)
  - [5.2. Zenodo → Марс · langlais2019](#planet-langlais2019)
  - [5.3. Архив GT](#planet-archive)
    - [5.3.1. Сатурн · cassini11](#planet-cassini11)
    - [5.3.2. Сатурн · cassini11plus](#planet-cassini11plus)
    - [5.3.3. Уран · q3](#planet-q3)
    - [5.3.4. Нептун · o8](#planet-o8)
    - [5.3.5. Меркурий · mbf_a_n](#planet-mbf_a_n)
    - [5.3.6. Ганимед · magmodel4](#planet-magmodel4)
- [Глава 6. Ионосферные модели](#mio)
  - [6.1. Университет Колорадо → DIFI-6](#mio-difi)
  - [6.2. DTU → CM6 ionosphere → CM6 MIO](#mio-cm6)
- [Глава 7. JF12 — от параметров генерации до галактического поля](#jf-grid)
- [Глава 8. Дополнительные практические примеры и проверка результатов](#simulation)
  - [8.1–8.3. T96 и траектория](#команды-и-форматы)
  - [8.4. Четыре траектории T15B](#ta-four)
  - [8.5. Offline и локальный импорт](#offline)
  - [8.6. Расчёт по готовому паспорту](#model-result)
- [Глава 9. Физика, форматы и архитектура проекта](#details)
  - [Выбор часа Dst](#правило-выбора-dst)
  - [Устройство проекта и Python API](#архитектура-и-python-api)
- [Глава 10. Справочник команд и флагов](#flags)
  - [fetch](#fetch) · [convert](#convert) · [derive-ta15](#derive-ta15) · [generate](#generate) · [inspect](#inspect) · [validate](#validate) · [export](#export) · [prepare-gt](#prepare-gt) · [validate-gt](#validate-gt) · [catalog](#catalog)
- [Глава 11. Внешние ошибки и что делать](#network-errors)

<a id="1-что-потребуется-и-что-получится"></a>
<a id="environment"></a>

## Где проверены команды

Установка Loader и команды пользователя проверены в Windows 11 с Windows PowerShell 5.1 и Python 3.12. Для примеров расчёта в GT использована Ubuntu в WSL2 на том же компьютере. Чтобы скачать данные, открыть таблицу и подготовить файлы для GT, достаточно Windows.

<a id="maps"></a>

## Глава 1. Общие схемы проекта

<a id="workflow"></a>

### 1.1. Путь пользователя от установки до симуляции

Начните сверху. После проверки пакета выберите результат, который нужен для вашей задачи.

```mermaid
flowchart TD
A["0. Установить GTDataLoader"] --> B["1. Выбрать задачу"]
B --> C["Параметры T89, T96 или T15B"]
B --> D["Индексы атмосферы NRLMSIS"]
B --> E["Коэффициенты магнитного поля"]
B --> F["Ионосферные модели"]
B --> G["Турбулентность JF12"]
C --> H["2. Получить данные и подготовить пакет Loader"]
D --> H
E --> H
F --> H
G --> H
H --> I["3. Проверить пакет и открыть данные"]
I --> J["Использовать величины самостоятельно"]
I --> K["Экспортировать в доступный для модели формат"]
I --> L["Подготовить и проверить вход для GT"]
L --> M["4. Передать файл совместимой версии GT"]
M --> N["5. Выполнить расчёт модели"]
```

<a id="sources"></a>

### 1.2. Путь данных и выбор параметров

Верхний блок обозначает поставщика файла или параметры генерации. Подписи на стрелках показывают выбор пользователя. Внизу указан продукт, который Loader может подготовить для GT. В командах источник задаёт --source, модель — --model, вариант OMNI — --omni-dataset. Выбранный результат передаётся дальше по общей схеме 1.1.

<a id="map-1"></a>

#### 1.2.1. T89, T96, T15B и NRLMSIS

Показаны пять выходов. Часовой и пятиминутный T96 выделены отдельно, поскольку у них разный состав исходников.

```mermaid
flowchart TD
O["NASA OMNI2 · часовой файл"] --> K["Kp"] --> T["T89 · категория 1…7"]
O --> V["Pdyn, Dst, By GSM, Bz GSM"] --> A["T96 · часовые строки"]
H["NASA HRO · 5 минут"] --> P["Pdyn, By GSM, Bz GSM"]
M["NASA HRO2 · modified · 5 минут"] --> P
O --> D["Часовой Dst"]
P --> J["Объединить по времени"]
D --> J
J --> B["T96 · пятиминутные строки"]
H --> X["Преобразователь T15B с опорой IGRF14"]
M --> X
X --> U["Vy как записано"]
X --> W["Vy + 29,78 км/с"]
U --> R["T15B · Pdyn, By GSW, Bz GSW, B-index"]
W --> R
S["Архив Цыганенко · готовые драйверы"] --> R
C["CelesTrak · космическая погода"] --> Z["NRLMSIS · F10.7, F10.7a, семь значений Ap"]
```

<a id="map-2"></a>

#### 1.2.2. Коэффициенты магнитного поля Земли

Выберите поколение IGRF либо выпуск и компонент земной модели. Снимок содержит коэффициенты на одну эпоху.

```mermaid
flowchart TD
N["NOAA / IAGA"] --> I["Таблица IGRF-13 или IGRF-14"]
I --> A["Снимок на выбранную дату"]
I --> B["Только IGRF-14 · полная опора GT"]
D["Архив моделей DTU"] --> C["CHAOS-7.18 или 8.5"]
C --> C1["CHAOS core"]
C --> C2["CHAOS static"]
D --> M["CM6"]
M --> M1["CM6 core"]
M --> M2["CM6 static"]
D --> O["COV-OBS.x2 internal"]
D --> L["LCS-1 static"]
D --> S["SIFM"]
S --> S1["SIFM core"]
S --> S2["SIFM static"]
```

<a id="map-3"></a>

#### 1.2.3. Коэффициенты магнитного поля планет и Ганимеда

Каждый конечный блок обозначает одну модель. Имя в блоке соответствует значению --model.

```mermaid
flowchart TD
P["NASA PDS"] --> A["Юпитер · jrm09"]
P --> B["Юпитер · jrm33"]
Z["Zenodo"] --> C["Марс · langlais2019"]
G["Архив GT"] --> D["Сатурн · cassini11"]
G --> E["Сатурн · cassini11plus"]
G --> F["Уран · q3"]
G --> H["Нептун · o8"]
G --> I["Меркурий · mbf_a_n"]
G --> J["Ганимед · magmodel4"]
```

<a id="map-4"></a>

#### 1.2.4. Ионосферные модели

Для ионосферного компонента CM6 и выпуска DIFI-6 GT использует IonosphericMIO.

```mermaid
flowchart TD
C["Университет Колорадо · файл DIFI-6"] --> D["DIFI-6 · ионосферные коэффициенты"]
T["DTU · выпуск CM6"] -->|"ionosphere"| M["CM6 MIO · ионосферные коэффициенты"]
```

<a id="map-5"></a>

#### 1.2.5. Галактическое поле JF12

Начальные данные задаёт пользователь. При одинаковых параметрах и seed генератор воспроизводит реализацию.

```mermaid
flowchart TD
P["Размер сетки и области, масштабы, спектральный индекс, seed"] --> G["generate · построить сетку на компьютере"]
G --> J["JF12 · реализация турбулентного поля для GT"]
```

<a id="install"></a>

## Глава 2. Скачать, установить и проверить Loader

В конце сквозного примера откройте таблицу входов T96, рассчитанное поле, траекторию из 501 точки и график SVG. Научные файлы загружаются отдельно и не входят в Git-репозиторий.

**Как выполнять:** копируйте блоки PowerShell целиком, по порядку, в одно окно.
Знак приглашения `PS C:\...>` копировать не нужно. Блоки сквозного примера заключены в `& { ... }`:
ошибка останавливает этот блок. Не переходите к следующему, пока не увидели его
надпись `PASS`. После перезапуска PowerShell достаточно восстановить `$root`
путём из первого шага: остальные настройки читаются из `session.json`.

Это учебный расчёт для **15 октября 2023, 02:35 UTC**. Интервал драйверов —
`[02:00, 03:00)`. Дату, эпоху расчёта и выбранный Git ref задаём один раз.
Для другой задачи меняйте их согласованно; время всегда UTC.

Python 3.12 и Git должны находиться в `PATH`. Проверка версии остановит установку,
если команда `python` указывает на другой Python. Если Python установлен по
другому пути, замените только строку `$basePython = ...` его полным путём.
Ничего активировать и менять политику выполнения PowerShell не требуется.

<!-- reader:install -->
```powershell
$root = Join-Path $env:LOCALAPPDATA ('GTDL\reader-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$sourceRef = 'main'
& {
    $ErrorActionPreference = 'Stop'
    $basePython = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    & $basePython -I -c "import sys; assert sys.version_info[:2] == (3,12), sys.version; print(sys.version)"
    if ($LASTEXITCODE -ne 0) { throw 'Нужен Python 3.12' }
    New-Item -ItemType Directory -Path $root -ErrorAction Stop | Out-Null
    $code = Join-Path $root 'code'
    git clone --branch $sourceRef --single-branch https://github.com/IgorCim/GTDataLoader.git $code
    if ($LASTEXITCODE -ne 0) { throw 'Git clone не завершён; установка остановлена' }
    $commit = git -C $code rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Не удалось прочитать commit' }
    & $basePython -m venv "$root\env"
    if ($LASTEXITCODE -ne 0) { throw 'Окружение не создано' }
    $python = Join-Path $root 'env\Scripts\python.exe'
    & $python -m pip install --no-cache-dir --index-url https://pypi.org/simple $code
    if ($LASTEXITCODE -ne 0) { throw 'Установка Loader не завершена' }
    & $python -B -I -m gtdataloader --version
    if ($LASTEXITCODE -ne 0) { throw 'Loader не запускается' }
    $catalog = & $python -B -I -X utf8 -m gtdataloader catalog --json
    if ($LASTEXITCODE -ne 0) { throw 'Каталог Loader не получен' }
    $catalog | Set-Content -LiteralPath "$root\catalog.json" -Encoding UTF8
    @{ root=$root; code=$code; python=$python; commit="$commit";
       start='2023-10-15T02:00:00Z'; end='2023-10-15T03:00:00Z';
       at='2023-10-15T02:35:00Z' } |
        ConvertTo-Json | Set-Content -LiteralPath "$root\session.json" -Encoding UTF8
    "INSTALL PASS: $root; commit=$commit"
    Invoke-Item -LiteralPath $root
}
```

Ожидается `gtdataloader 0.12.0.dev1`, затем `INSTALL PASS`. Откроется новая папка:
`code` — код проекта, `env` — установленная программа, `session.json` — ваши пути
и время. Это ещё не загруженные научные данные.

<a id="gt-install"></a>

### 2.1. Установить GT для расчётов

Убедитесь командой `wsl --list --verbose`, что дистрибутив называется `Ubuntu`.
В Ubuntu x86_64 нужны `bash`, `curl`, `git`, `tar`, `xz`, `sha256sum`; административных команд здесь нет.
Скрипт ниже скачает **uv 0.14.0**, отдельный Python **3.12.10**, исходный GT и
зависимости. Применит два публичных патча **только к новой копии** и установит
GT с `BUILD_GEANT4_COMPONENTS=OFF`. В этом режиме C++/Fortran-компиляторы и Geant4
для данного сценария не нужны. Loader в окружение GT не устанавливается.
Загружается закреплённый исходный commit GT без всей истории репозитория;
исходные таблицы, входящие в сам GT, при этом не вырезаются.

Все действия доступны для чтения в [setup_gt.sh](docs/reader/setup_gt.sh).
uv скачивается из [официального выпуска 0.14.0](https://github.com/astral-sh/uv/releases/tag/0.14.0)
с проверкой SHA256 архива. uv и Python остаются внутри нового каталога;
профили оболочки и системный Python не изменяются.
[Управляемый Python](https://docs.astral.sh/uv/guides/install-python/) описан у Astral.
На загрузку и сборку может потребоваться несколько минут.

<!-- reader:gt-install -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    $codeLinux = wsl --distribution Ubuntu --exec wslpath -a -u $s.code
    if ($LASTEXITCODE -ne 0) { throw 'WSL не преобразовал путь проекта' }
    $codeLinux = ($codeLinux -join '').Trim()
    $linuxUserHome = wsl --distribution Ubuntu --exec printenv HOME
    if ($LASTEXITCODE -ne 0) { throw 'Не определён домашний каталог Ubuntu' }
    $gtRoot = ($linuxUserHome -join '').Trim() + '/gtdl-reader-gt-' + [guid]::NewGuid().ToString('N').Substring(0,12)
    $p = Invoke-GTProgram -Executable wsl.exe -LogDirectory "$root\logs" -Label 'gt-install' -Arguments @(
        '--distribution','Ubuntu','--exec','bash',"$codeLinux/docs/reader/setup_gt.sh",$codeLinux,$gtRoot
    )
    if ($p.ExitCode -ne 0) { throw "GT не установлен. Журнал: $($p.LogDirectory)" }
    $p.StdOut
    @{python="$gtRoot/env/bin/python"; root=$gtRoot; code=$codeLinux} | ConvertTo-Json |
        Set-Content -LiteralPath "$root\gt-session.json" -Encoding UTF8
    'GT INSTALL PASS'
}
```

Ожидается `GT_SETUP_PASS 0.4.1+gtdl.2 LOADER_ABSENT`, затем `GT INSTALL PASS`.
`STILL_RUNNING` означает, что дочерний процесс ещё работает; это не результат
теста. Полный вывод установки сохраняется в напечатанном каталоге `logs`.
Файлы `stdout.txt` и `stderr.txt` появляются сразу и обновляются во время
работы. При медленной загрузке их можно открыть, не дожидаясь конца установки.
Первая установка с новым Python и всеми зависимостями может занять десятки
минут; это зависит от соединения. Надпись `GT INSTALL PASS` ставится только
после настоящего импорта GT и проверки его версии.

<a id="route-setup"></a>

### 2.2. Подключить команды примеров в PowerShell

Скопируйте весь блок ниже в окно PowerShell, где завершилась установка. Дождитесь строки ROUTES READY, затем откройте нужную модель в главе 3. В новом окне блок сам спросит путь из строки INSTALL PASS. Вставьте только путь к папке установки, без номера коммита. Затем перейдите прямо к своей модели. Read-ModelSource получает пакет Loader, а Complete-ModelRoute проверяет подготовленный вход и открывает папку с результатом GT.

```powershell
. {
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($root)) {
    $root = (Read-Host 'Вставьте путь к папке установки из строки INSTALL PASS').Trim().Trim('"')
}
if ([string]::IsNullOrWhiteSpace($root)) { throw 'Путь к папке установки не введён.' }
foreach ($name in @('session.json','gt-session.json')) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $name) -PathType Leaf)) {
        throw "В выбранной папке отсутствует $name. Проверьте путь из INSTALL PASS: $root"
    }
}
$s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
if (-not $s.python -or -not (Test-Path -LiteralPath $s.python -PathType Leaf)) {
    throw "Python установки из session.json не найден: $root"
}
. "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
function Invoke-ModelStep([string[]]$Options) {
    Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Arguments $Options
}
function Read-ModelSource([string[]]$Options) {
    Invoke-ModelStep (@('fetch') + $Options + @('--timeout','300','--cache-dir',"$root\cache",'--output-dir',"$root\data"))
}

function Invoke-GTResult {
    param([string]$ExpectedModel, [string]$FilePath)
    $ErrorActionPreference = 'Stop'
    $g = Get-Content -LiteralPath "$root\gt-session.json" -Raw | ConvertFrom-Json
    function WslFile([string]$path) {
        $full = (Get-Item -LiteralPath $path -ErrorAction Stop).FullName
        $value = wsl --distribution Ubuntu --exec wslpath -a -u $full
        if ($LASTEXITCODE -ne 0) { throw "WSL: $full" }
        ($value -join '').Trim()
    }
    if (-not $FilePath) { $FilePath = Read-Host 'Полный путь Windows к gt-input.json' }
    $file = ($FilePath).Trim().Trim('"')
    $inputLinux = WslFile $file
    $id = (Get-Content -LiteralPath $file -Raw | ConvertFrom-Json).identity
    if ($ExpectedModel -and $id.model -ne $ExpectedModel) {
        throw "Выбран паспорт $($id.model). Для этой команды нужен $ExpectedModel."
    }
    "Выбран пакет: $($id.body) / $($id.model) / $($id.component)"
    $reference = '-'
    if ($id.family -eq 'drivers' -and $id.model -ne 'NRLMSIS') {
        $ig = Read-ModelSource @('--source','igrf','--generation','14')
        $ref = Invoke-ModelStep @('prepare-gt','--bundle',$ig.bundle,'--purpose','earth-reference','--output-dir',"$root/handoff")
        $reference = WslFile $ref.gt_input_file
    }
    $out = Join-Path $root ('result-' + [guid]::NewGuid().ToString('N').Substring(0,8))
    New-Item -ItemType Directory -Path $out | Out-Null
    $script = Join-Path $out 'calculate.py'
    @'
import csv
import json
import math
import sys
from datetime import datetime
from pathlib import Path

source = Path(sys.argv[1])
packet = json.loads(source.read_text(encoding="utf-8"))
i, t = packet["identity"], packet["time"]
model, family = i["model"], i["family"]
context_date = "2023-10-15T02:35:00Z"
stamp = t.get("at_utc") or t.get("start_utc") or context_date
date = datetime.fromisoformat(stamp.removesuffix("Z"))
units = "nT"
if family == "gauss":
    from gtsimulation.magnetic_field.magnetosphere import Gauss
    body = i["body"]
    args = {"moon": body} if body == "Ganymede" else {"planet": body}
    if t["kind"] == "native-year":
        args["coefficient_epoch"] = t["epoch"]
    f = Gauss(date, model, i["component"], i["version"], coefficients_file=str(source), **args)
    point = (1100 * i["radius_km"], 0., 0.)
    values = [v * 1e9 for v in f.get_field(*point)]
elif family == "drivers" and model == "NRLMSIS":
    from gtsimulation.medium.magnetosphere import GTnrlmsis
    medium = GTnrlmsis(date, version=0, input_file=str(source), geomagnetic_activity=-1)
    point = (6778137., 0., 0.)
    medium.calculate_model(*point)
    values, units = [float(medium.get_density())], "kg/m3"
elif family == "drivers":
    from gtsimulation.magnetic_field.magnetosphere import Tsyganenko
    f = Tsyganenko(date, model.removeprefix("T"), input_file=str(source), reference_file=sys.argv[2])
    point = (25484800., 1000000., 500000.)
    values = [v * 1e9 for v in f.get_field(*point)]
elif family == "mio":
    from gtsimulation.magnetic_field.magnetosphere import IonosphericMIO
    f = IonosphericMIO(date, str(source), f107=140., component="total", allow_unverified_applicability=True)
    point = (6821200., 0., 0.)
    values = f.calc_field(*(v / 1000 for v in point))
elif family == "jf12":
    from gtsimulation.magnetic_field.galaxy import JF12mod
    point = (2.5e20, 0., 0.)
    values, units = JF12mod(input_file=str(source)).get_field(*point), "T"
else:
    raise ValueError(f"Expected a model packet, got {family}")
if not all(math.isfinite(v) for v in values):
    raise ValueError("Non-finite model result")
names = ["density_kg_m3"] if units == "kg/m3" else [f"B{axis}_{units}" for axis in "xyz"]
with Path(__file__).with_name("result.csv").open("x", newline="", encoding="utf-8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["model", "context_UTC", "x_m", "y_m", "z_m", *names, "packet"])
    writer.writerow([model, stamp, *point, *values, str(source)])
'@ | Set-Content -LiteralPath $script -Encoding UTF8
    $scriptLinux = WslFile $script
    wsl --distribution Ubuntu --exec $g.python -B -I $scriptLinux $inputLinux $reference
    if ($LASTEXITCODE -ne 0) { throw "Расчёт остановлен. Папка попытки: $out" }
    Import-Csv -LiteralPath "$out\result.csv" | Format-List
    Invoke-Item -LiteralPath $out
}

function Complete-ModelRoute {
    param($Bundle, [string[]]$Options = @())
    $ErrorActionPreference = 'Stop'
    $packet = Invoke-ModelStep (@('prepare-gt','--bundle',$Bundle.bundle,'--output-dir',"$root/handoff") + $Options)
    $checked = Invoke-ModelStep @('validate-gt','--input',$packet.gt_input_file)
    $checked.identity | Format-List body,model,component,version
    "Паспорт: $($packet.gt_input_file)"
    Invoke-GTResult -FilePath $packet.gt_input_file
}
Get-Command Invoke-GTDataLoader, Invoke-ModelStep, Read-ModelSource, Invoke-GTResult, Complete-ModelRoute -CommandType Function -ErrorAction Stop | Format-Table Name
'ROUTES READY'
}
```

В каждом маршруте ниже блок выполняется целиком. При загрузке массива драйверов для магнитосферы функция дополнительно получает IGRF-14 и передаёт GT полную опорную таблицу для геометрии. Время расчёта ряда драйверов — начало его покрытия. Для UTC-снимка берётся эпоха из паспорта. Для CM6/SIFM с родным годом GT получает также coefficient_epoch. Для статических моделей и MIO в примере задан context_date; при работе с MIO выбирайте контекст, соответствующий применимости модели. `--source` задаёт коллекцию исходных файлов, `--model` — модель внутри коллекции. Read-ModelSource сохраняет пакет под $root/data и использует проверяемый кэш $root/cache. Для выбранной модели GT пишет отдельный result.csv. В нём указаны паспорт, координаты в метрах и единицы результата. [Все допустимые параметры команд](#flags).

<a id="models"></a>

## Глава 3. T89, T96, T15B и атмосфера NRLMSIS

<a id="result-t89"></a>
<a id="t89-категория-kp"></a>
<a id="model-t89"></a>

### 3.1. OMNI2 → Kp → T89

Выберите день UTC флагом --date. Loader читает часовой код Kp и сам получает категорию активности T89 от 1 до 7. Для просмотра оригинала откройте файл в raw пакета. В первых строках inspect поле t89 показывает категорию. Поле GT выводится в нТл. Для допустимого кода Loader вычисляет категорию по правилу `min(7, floor((Kp_code + 3) / 10) + 1)`. Это пояснение расчёта. В PowerShell выполняйте только следующий блок.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','omni','--model','t89','--omni-dataset','omni2','--date','2023-10-15')
    $r.source_records | Format-Table path,mode
    $raw = Join-Path $r.bundle $r.source_records[0].path
    $start = [datetime]::Parse($r.coverage.requested.start).ToUniversalTime()
    $pattern = '^\s*' + $start.Year + '\s+0*' + $start.DayOfYear + '\s+0*' + $start.Hour + '\s'
    $row = Select-String -LiteralPath $raw -Pattern $pattern | Select-Object -First 1
    if (-not $row) { throw "В исходном OMNI2 отсутствует первая запрошенная строка" }
    "Код Kp в первой исходной строке: " + ($row.Line.Trim() -split '\s+')[38]
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T89')
}
```

<a id="model-t96hour"></a>

### 3.2. OMNI2 → четыре входа T96 → часовой ряд

Все четыре величины приходят из одного часового файла. В inspect массив t96 читается по порядку: давление в нПа, Dst, By GSM и Bz GSM в нТл. Для части дня замените --date парой --start и --end на часовых границах. Конец интервала исключён.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','omni','--model','t96','--omni-dataset','omni2','--date','2023-10-15')
    $r.source_records | Format-Table path,mode
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T96')
}
```

<a id="model-t96five"></a>

### 3.3. T96 — пятиминутный ряд

HRO и HRO2 поставляют давление и две компоненты поля. Второй файл Loader получает из OMNI2 для часового Dst. На сетке из пяти минут строки 02:00…02:30 получают Dst за 02:00, строки 02:35…02:55 — за 03:00. В 03:00 метки совпадают. [Примеры выбора часа](#правило-выбора-dst).

<a id="route-hro"></a>

#### 3.3.1. HRO + часовой Dst из OMNI2 → T96

Обычный пятиминутный файл NASA. Флаг --omni-dataset выбирает продукт. Пример использует [02:00, 03:00) UTC: 12 строк. GT рассчитывает поле для первой строки пакета.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','omni','--model','t96','--omni-dataset','hro','--start','2023-10-15T02:00','--end','2023-10-15T03:00')
    $r.source_records | Format-Table path,mode
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T96')
}
```

<a id="route-hro2"></a>

#### 3.3.2. HRO2 + часовой Dst из OMNI2 → T96

Файл NASA из каталога modified. Флаг --omni-dataset выбирает продукт. Пример использует [02:00, 03:00) UTC: 12 строк. GT рассчитывает поле для первой строки пакета.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','omni','--model','t96','--omni-dataset','hro2','--start','2023-10-15T02:00','--end','2023-10-15T03:00')
    $r.source_records | Format-Table path,mode
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T96')
}
```

<a id="model-ta"></a>

### 3.4. T15B — рассчитать драйверы или получить готовые

<a id="ta-route-1"></a>

#### 3.4.1. HRO без поправки → T15B

Здесь HRO обрабатывается без поправки к Vy. Для HRO с поправкой оставьте hro и замените только as-provided на restore-aberration. [Следующий пример с +29,78](#ta-route-2) показывает этот режим на HRO2. --gsw-velocity выбирает способ построения GSW, --b-index-frame gsw задаёт систему для B-index, --for-gt требует пригодные для GT окна. Преобразователь получает также IGRF-14 и нужную предысторию.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Invoke-ModelStep @('derive-ta15','--omni-dataset','hro','--gsw-velocity','as-provided',
        '--start','2023-10-15T02:00','--end','2023-10-15T03:00','--b-index-frame','gsw','--for-gt',
        '--timeout','300','--cache-dir',"$root/cache",'--output-dir',"$root/data")
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T15B')
}
```

<a id="ta-route-2"></a>

#### 3.4.2. HRO2 с поправкой +29,78 км/с → T15B

Здесь HRO2 обрабатывается с поправкой. Для HRO2 без поправки оставьте hro2 и задайте as-provided. [Пример без поправки](#ta-route-1). --gsw-velocity выбирает способ построения GSW, --b-index-frame gsw задаёт систему для B-index, --for-gt требует пригодные для GT окна. Преобразователь получает также IGRF-14 и нужную предысторию.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Invoke-ModelStep @('derive-ta15','--omni-dataset','hro2','--gsw-velocity','restore-aberration',
        '--start','2023-10-15T02:00','--end','2023-10-15T03:00','--b-index-frame','gsw','--for-gt',
        '--timeout','300','--cache-dir',"$root/cache",'--output-dir',"$root/data")
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T15B')
}
```

<a id="ta-archive"></a>

#### 3.4.3. Архив Цыганенко → T15B

Флаг --source ta15 выбирает готовые авторские драйверы. Пример использует проверенное окно с измерениями. По умолчанию Loader отклоняет строки с признаком интерполяции поставщика. При осознанном выборе таких строк предусмотрен --allow-provider-interpolation.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','ta15','--start','2023-10-15T02:00','--end','2023-10-15T03:00')
    $r.source_records | Format-Table path,mode
    (Invoke-ModelStep @('inspect','--bundle',$r.bundle,'--rows','3')).head | ConvertTo-Json -Depth 6
    Complete-ModelRoute -Bundle $r -Options @('--model','T15B')
}
```

<a id="ta-physics"></a>

### 3.5. Зачем нужен преобразователь и откуда взялись +29,78 км/с

Последний год проверенного авторского архива — 2023. Для последующих дат преобразователь строит драйверы из доступных пятиминутных измерений NASA. Авторский файл остаётся самостоятельной веткой 3.4.3.

При расчёте из OMNI выберите hro или hro2, затем as-provided или restore-aberration. Земля движется по орбите: как для движущегося наблюдателя меняется угол падающего дождя, так меняется направление потока относительно Земли. Второй режим прибавляет 29,78 км/с к Vy при построении осей GSW. Давление при смене режима сохраняется. [Происхождение поправки и соглашения о скорости](#откуда-берётся-поправка).

#### Сравнение с архивом Цыганенко

##### Все три результата за 15 октября 2023 года, 02:00 UTC

Сравниваем два режима Loader с одной опубликованной строкой Цыганенко за тот же момент. Наши расчёты используют NASA OMNI HRO2, IGRF14 и B-index в GSW. В последней колонке сохранена точность авторского файла.

| Вход TA15-B | Без поправки к `Vy` | С поправкой `+29,78 км/с` | Как у Цыганенко |
| --- | ---: | ---: | ---: |
| `Pdyn`, нПа | 1,176556 | 1,176556 | 1,18 |
| `By_GSW`, нТл | 0,708010 | 0,605026 | 0,71 |
| `Bz_GSW`, нТл | 1,442678 | 1,468012 | 1,44 |
| `B-index` | 0,0008499 | 0,0006951 | 0,0009 |

На этой строке `Pdyn`, `By_GSW` и `Bz_GSW` без поправки совпадают с архивом после округления до указанной там точности. B-index близок к архивному значению. [Исходный файл Цыганенко за 2023 год](https://geo.phys.spbu.ru/~tsyganenko/models/ta15/2023_OMNI_5m_with_TA15_drivers.dat)

<a id="result-nrlmsis"></a>
<a id="model-atm"></a>

### 3.6. CelesTrak → F10.7 и Ap → плотность NRLMSIS

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    & $s.python -m pip install "$($s.code)[atmosphere]"
    if ($LASTEXITCODE -ne 0) { throw 'Дополнение atmosphere не установлено' }
}
```

Выберите UTC-день. --strict-observed-window проверяет наблюдения в окне 81 день, нужном для F10.7a. --dataset auto выбирает подходящий файл CelesTrak; допустимы также all и recent при достаточном покрытии. GT получает F10.7, F10.7a и семь Ap. В result.csv смотрите density_kg_m3 на высоте 400 км.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','celestrak','--date','2024-10-06','--strict-observed-window')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="earth-routes"></a>

## Глава 4. Коэффициенты магнитного поля Земли

Для снимка меняющегося поля --at выбирает эпоху. Статические коэффициенты используются целиком. Результат GT — Bx_nT, By_nT, Bz_nT на оси X в точке на расстоянии 1,1 опорного радиуса Земли от центра.

<a id="model-igrf"></a>

### 4.1. NOAA / IAGA → снимок IGRF на выбранную дату

Укажите поколение 13 или 14 флагом --generation. --at задаёт момент для коэффициентов выбранного поколения.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','igrf','--generation','14')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r -Options @('--at','2023-10-15T02:35:00Z')
}
```

<a id="igrf-ref"></a>

#### 4.1.1. NOAA / IAGA → полная опора IGRF-14 для GT

Для геометрии T89, T96 и T15B нужен полный временной ряд. --purpose earth-reference сохраняет его в отдельном пакете. В маршрутах главы 3 функция Invoke-GTResult сама передаёт этот паспорт через reference_file. Чтобы получить опору отдельно:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','igrf','--generation','14')
    $ref = Invoke-ModelStep @('prepare-gt','--bundle',$r.bundle,'--purpose','earth-reference','--output-dir',"$root/handoff")
    Invoke-ModelStep @('validate-gt','--input',$ref.gt_input_file)
    $ref.gt_input_file
}
```

<a id="other"></a>

### 4.2. Архив моделей DTU

<a id="earth-chaos"></a>

#### 4.2.1. CHAOS

<a id="earth-chaos-core"></a>

##### 4.2.1.1. CHAOS · core

--component core выбирает меняющееся во времени поле ядра. --model-version выбирает выпуск 7.18 или 8.5.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','chaos','--model-version','7.18','--component','core')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r -Options @('--at','2015-01-01T00:00:00Z')
}
```

<a id="earth-chaos-static"></a>

##### 4.2.1.2. CHAOS · static

--component static выбирает статические коэффициенты. Для них эпоха не требуется. --model-version выбирает выпуск 7.18 или 8.5.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','chaos','--model-version','7.18','--component','static')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="earth-cm6"></a>

#### 4.2.2. CM6

<a id="earth-cm6-core"></a>

##### 4.2.2.1. CM6 · core

--component core выбирает меняющееся во времени поле ядра. --at здесь задаётся десятичным годом в родной шкале модели.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','cm6','--component','core')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r -Options @('--at','2010.25')
}
```

<a id="earth-cm6-static"></a>

##### 4.2.2.2. CM6 · static

--component static выбирает статические коэффициенты. Для них эпоха не требуется.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','cm6','--component','static')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="earth-cov-obs-internal"></a>

#### 4.2.3. COV-OBS · internal

--component internal выбирает внутреннее поле COV-OBS.x2.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','cov-obs','--component','internal')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r -Options @('--at','2015-01-01T00:00:00Z')
}
```

<a id="earth-lcs-static"></a>

#### 4.2.4. LCS · static

--component static выбирает статические коэффициенты. Для них эпоха не требуется.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','lcs','--component','static')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="earth-sifm"></a>

#### 4.2.5. SIFM

<a id="earth-sifm-core"></a>

##### 4.2.5.1. SIFM · core

--component core выбирает меняющееся во времени поле ядра. --at здесь задаётся десятичным годом в родной шкале модели.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','sifm','--component','core')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r -Options @('--at','2014.0')
}
```

<a id="earth-sifm-static"></a>

##### 4.2.5.2. SIFM · static

--component static выбирает статические коэффициенты. Для них эпоха не требуется.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','sifm','--component','static')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planets"></a>

## Глава 5. Коэффициенты магнитного поля планет и Ганимеда

Во всех примерах --source planetary выбирает коллекцию, а --model определяет файл, тело и набор коэффициентов. GT читает их из паспорта и рассчитывает три компоненты в нТл на оси X на расстоянии 1,1 опорного радиуса выбранного тела. Столбец x_m в CSV даёт фактическое расстояние в метрах.

<a id="pds"></a>

### 5.1. NASA PDS

<a id="planet-jrm09"></a>

#### 5.1.1. Юпитер · jrm09

Выберите jrm09 флагом --model. Исходник получает Loader из NASA PDS.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','jrm09')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-jrm33"></a>

#### 5.1.2. Юпитер · jrm33

Выберите jrm33 флагом --model. Исходник получает Loader из NASA PDS.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','jrm33')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-langlais2019"></a>

### 5.2. Zenodo → Марс · langlais2019

Выберите langlais2019 флагом --model. Исходник получает Loader из авторского выпуска на Zenodo.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','langlais2019')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-archive"></a>

### 5.3. Архив GT

<a id="planet-cassini11"></a>

#### 5.3.1. Сатурн · cassini11

Выберите cassini11 флагом --model. Loader получает исходник из закреплённой копии в архиве GT.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','cassini11')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-cassini11plus"></a>

#### 5.3.2. Сатурн · cassini11plus

Выберите cassini11plus флагом --model. Loader получает исходник из закреплённой копии в архиве GT.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','cassini11plus')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-q3"></a>

#### 5.3.3. Уран · q3

Выберите q3 флагом --model. Loader получает исходник из закреплённой копии в архиве GT.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','q3')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-o8"></a>

#### 5.3.4. Нептун · o8

Выберите o8 флагом --model. Loader получает исходник из закреплённой копии в архиве GT.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','o8')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-mbf_a_n"></a>

#### 5.3.5. Меркурий · mbf_a_n

Выберите mbf_a_n флагом --model. Loader получает исходник из закреплённой копии в архиве GT.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','mbf_a_n')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="planet-magmodel4"></a>

#### 5.3.6. Ганимед · magmodel4

Выберите magmodel4 флагом --model. Loader получает исходник из закреплённой копии в архиве GT.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','planetary','--model','magmodel4')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="mio"></a>

## Глава 6. Ионосферные модели

<a id="result-difi-6"></a>
<a id="mio-difi"></a>

### 6.1. Университет Колорадо → DIFI-6

Флаг --model-version 6 выбирает выпуск DIFI-6. GT рассчитывает суммарное поле в GEO (6821,2, 0, 0) км при заданном F10.7 = 140 sfu. Результат — три компоненты в нТл. [Компоненты primary/induced и условия применимости](docs/gt-integration.md#ионосферный-mio).

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','difi','--model-version','6')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="mio-cm6"></a>

### 6.2. DTU → CM6 ionosphere → CM6 MIO

Флаг --component ionosphere выбирает ионосферную часть CM6. GT рассчитывает суммарное поле в GEO (6821,2, 0, 0) км при заданном F10.7 = 140 sfu. Результат — три компоненты в нТл. [Компоненты primary/induced и условия применимости](docs/gt-integration.md#ионосферный-mio).

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $r = Read-ModelSource @('--source','cm6','--component','ionosphere')
    $r.source_records | Format-Table path,mode
    Complete-ModelRoute -Bundle $r
}
```

<a id="result-jf12mod"></a>
<a id="jf-grid"></a>

## Глава 7. JF12 — от параметров генерации до галактического поля

Задайте алгоритм и seed для воспроизводимости. --grid — число узлов на сторону куба, --box-size — размер области; --l-min и --l-max задают нижний и верхний масштабы в тех же единицах, --spectral-index — наклон спектра. --dry-run оценивает расходы до генерации. Команда export сохраняет копию в числовом формате; prepare-gt подготавливает вход для JF12mod. В конце откроется result.csv с тремя компонентами в теслах.

<!-- reader:jf12 -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    $argsJF = @('generate','--model','jf12','--algorithm','gt-randomstate-v1','--seed','7',
        '--grid','16','--box-size','10','--l-min','2','--l-max','4',
        '--spectral-index','1.6666666666666667','--output-dir',"$root\jf12")
    $plan = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'jf12-plan' -Arguments ($argsJF + @('--dry-run'))
    $plan | ConvertTo-Json -Depth 10
    $grid = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'jf12-generate' -Arguments $argsJF
    $copy = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'jf12-export' -Arguments @(
        'export','--bundle',$grid.bundle,'--target','canonical','--output-dir',"$root\jf12-export"
    )
    $h = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'jf12-gt' -Arguments @(
        'prepare-gt','--bundle',$grid.bundle,'--output-dir',"$root\jf12-handoff"
    )
    Invoke-GTResult -ExpectedModel JF12mod -FilePath $h.gt_input_file
    "Паспорт: $($h.gt_input_file)"
    'JF12 PLAN GENERATE EXPORT AND HANDOFF PASS'
    Invoke-Item -LiteralPath $grid.bundle
}
```

<a id="simulation"></a>

## Глава 8. Дополнительные практические примеры и проверка результатов

Здесь можно повторить расширенную проверку с траекторией протона. Для одного значения поля или плотности достаточно маршрута своей модели в главах 3–7.

<a id="команды-и-форматы"></a>
<a id="как-устроены-файлы-и-как-посмотреть-числа"></a>
<a id="как-увидеть-dst-и-все-четыре-числа-отдельными-столбцами"></a>
<a id="скачать-t96-и-физически-посмотреть-пакет"></a>
### 8.1. Загрузить T96 HRO и открыть все четыре числа

Выбираем **HRO, пятиминутный OMNI**. Loader загрузит два годовых файла:
HRO — давление и GSM-поле; **OMNI2 — часовой Dst**. Подробно это объяснено
[в научном разделе T96](#t96-omni2-hro-и-hro2). Для HRO2 меняется только значение
`--omni-dataset hro2`; часовой вариант — `omni2`.

Помощник `Invoke-GTDataLoader` запускает обычную CLI-команду, сохраняет раздельно
JSON, диагностику и настоящий код завершения. Это устраняет ложный красный
`NativeCommandError` Windows PowerShell для обычного сообщения о ходе работы.
Он не скрывает настоящие ошибки: при ненулевом коде блок останавливается.

<!-- reader:fetch -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    $r = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 't96-hro' -Arguments @(
        'fetch', '--source','omni', '--model','t96', '--omni-dataset','hro',
        '--start',$s.start, '--end',$s.end, '--timeout','300',
        '--cache-dir',"$root\cache", '--output-dir',"$root\data"
    )
    $r | ConvertTo-Json -Depth 30 | Set-Content -LiteralPath "$root\t96.json" -Encoding UTF8
    $r.source_records | Format-List path,mode,size,sha256,final_url
    $view = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'inspect' -Arguments @(
        'inspect','--bundle',$r.bundle,'--rows','12'
    )
    function NumberText([double]$value) {
        $value.ToString('R', [Globalization.CultureInfo]::InvariantCulture)
    }
    $table = @($view.head | ForEach-Object {
        [pscustomobject]@{UTC=$_.date; Pdyn_nPa=(NumberText $_.t96[0]); Dst_nT=(NumberText $_.t96[1]);
                        By_GSM_nT=(NumberText $_.t96[2]); Bz_GSM_nT=(NumberText $_.t96[3])}
    })
    $table | Export-Csv -LiteralPath "$root\t96-drivers.csv" -NoTypeInformation -Encoding UTF8
    $table | Format-Table -AutoSize
    "FETCH AND INSPECT PASS: $($r.bundle)"
    Invoke-Item -LiteralPath $r.bundle
    Invoke-Item -LiteralPath "$root\t96-drivers.csv"
}
```

Успех: **12 строк**, четыре числовых столбца, два `source_records`. В новой папке
режим первого получения должен быть `network`. При явном повторном запуске
с тем же кэшем допустим `validated_cache`; это не новая загрузка.
В пакете лежат `raw` (оригинальные таблицы), `canonical/drivers.npz` (числа),
`manifest.json` (происхождение, единицы, хеши), `validation.json` (проверка).
CSV открывается обычной таблицей; если Excel показал один столбец, импортируйте
его с разделителем **запятая**, либо посмотрите `Import-Csv "$root\t96-drivers.csv"`.
Десятичный знак в CSV — **точка**, независимо от локали PowerShell.

<a id="packet"></a>

### 8.2. Подготовить три пакета для GT

Для внешнего T96 нужен пакет драйверов. Дополнительно скачиваем IGRF14:
**опора** нужна GT для геометрии магнитосферной модели, а **снимок** — для
внутреннего поля на выбранную эпоху. IGRF не заменяет T96 и не является его Dst.
Один пакет IGRF служит источником обоих представлений.

<!-- reader:handoff -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    $r = Get-Content -LiteralPath "$root\t96.json" -Raw | ConvertFrom-Json
    $drivers = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'prepare-t96' -Arguments @(
        'prepare-gt','--bundle',$r.bundle,'--model','T96','--output-dir',"$root\handoff"
    )
    $ig = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'igrf14' -Arguments @(
        'fetch','--source','igrf','--generation','14','--timeout','300',
        '--cache-dir',"$root\cache",'--output-dir',"$root\igrf"
    )
    $reference = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'earth-reference' -Arguments @(
        'prepare-gt','--bundle',$ig.bundle,'--purpose','earth-reference','--output-dir',"$root\handoff"
    )
    $snapshot = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'igrf-snapshot' -Arguments @(
        'prepare-gt','--bundle',$ig.bundle,'--at',$s.at,'--output-dir',"$root\handoff"
    )
    foreach ($packet in @($drivers,$reference,$snapshot)) {
        $null = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'validate-gt' -Arguments @(
            'validate-gt','--input',$packet.gt_input_file
        )
    }
    @{drivers=$drivers.gt_input_file; reference=$reference.gt_input_file;
      snapshot=$snapshot.gt_input_file} | ConvertTo-Json |
        Set-Content -LiteralPath "$root\gt-files.json" -Encoding UTF8
    'GT INPUTS PASS'
    Invoke-Item -LiteralPath "$root\handoff"
}
```

Ожидается `GT INPUTS PASS` и **три новых каталога `gt-input-...`**.
В каждом есть паспорт `gt-input.json` и числовой `input.npz`;
паспорт передаётся GT, а не редактируется вручную. `validate-gt` проверяет
целостность и соответствие протоколу, но ещё не запускает симуляцию.

<a id="5-установить-совместимый-gt-в-отдельную-ubuntu-копию"></a>
<a id="пакеты-в-симуляции"></a>

<a id="track"></a>

### 8.3. Рассчитать поле и траекторию

Готовый [run_gt.py](docs/reader/run_gt.py) — открытый пример использования GT,
не дополнительная модель. Он получает пути к трём паспортам и время, вызывает
публичные конструкторы GT, считает поле в одной точке GEO и движение протона
100 МэВ в суммарном поле IGRF14 + T96. Единицы записаны в заголовках CSV.
График Matplotlib — проекция x–y в метрах с одинаковым масштабом осей;
он показывает рассчитанный короткий участок траектории, не магнитосферу целиком.

<!-- reader:simulate -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    $g = Get-Content -LiteralPath "$root\gt-session.json" -Raw | ConvertFrom-Json
    $f = Get-Content -LiteralPath "$root\gt-files.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    function LinuxPath([string]$path) {
        $v = wsl --distribution Ubuntu --exec wslpath -a -u $path
        if ($LASTEXITCODE -ne 0) { throw "Не преобразован путь: $path" }
        ($v -join '').Trim()
    }
    $output = Join-Path $root ('sim-t96-' + [guid]::NewGuid().ToString('N').Substring(0,8))
    $p = Invoke-GTProgram -Executable wsl.exe -LogDirectory "$root\logs" -Label 'gt-t96' -Arguments @(
        '--distribution','Ubuntu','--exec',$g.python,'-B','-I',"$($g.code)/docs/reader/run_gt.py",
        '--model','96','--at',$s.at,'--drivers',(LinuxPath $f.drivers),
        '--reference',(LinuxPath $f.reference),'--snapshot',(LinuxPath $f.snapshot),
        '--output',(LinuxPath $output)
    )
    if ($p.ExitCode -ne 0) { throw "GT завершился с ошибкой: $($p.LogDirectory)" }
    $p.StdOut
    Import-Csv -LiteralPath "$output\field.csv" | Format-List
    $count = @(Import-Csv -LiteralPath "$output\trajectory.csv").Count
    if ($count -ne 501) { throw "Ожидалась 501 точка, получено $count" }
    'SIMULATION PASS: 501 points'
    Invoke-Item -LiteralPath $output
    Invoke-Item -LiteralPath "$output\trajectory.svg"
}
```

Теперь полный путь T96 выполнен: **скачали → проверили → подготовили → GT прочитал
пакет → рассчитали поле и движение**. Материальные результаты — `field.csv`,
`trajectory.csv`, `trajectory.svg`. Это проверка выполнения сценария, а не
независимое доказательство физической точности T96 на любых условиях.

<a id="автоматическая-загрузка-и-расчёт"></a>

<a id="ta-four"></a>

### 8.4. TA15-B: все четыре цепочки

Здесь два независимых выбора:

| Выбор | Значения | Что меняется |
| --- | --- | --- |
| Источник OMNI | `hro` / `hro2` | Обычный каталог NASA / каталог `modified/` |
| Скорость для GSW | `as-provided` / `restore-aberration` | Использовать Vy как в файле / добавить +29.78 км/с перед построением GSW |

HRO2 не является переключателем +29.78. Оба режима скорости остаются доступными
для обоих источников. [Когда выбирать поправку и почему](#как-выбрать-режим-скорости).
Для передачи GT используется `--b-index-frame gsw --for-gt`.
В этом примере все четыре цепочки доходят до поля и траектории; файл автора
Цыганенко не используется как источник. IGRF-опора из раздела 8.2 используется повторно.

<!-- reader:ta15-four -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    $g = Get-Content -LiteralPath "$root\gt-session.json" -Raw | ConvertFrom-Json
    $f = Get-Content -LiteralPath "$root\gt-files.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    function LinuxPath([string]$path) {
        $v = wsl --distribution Ubuntu --exec wslpath -a -u $path
        if ($LASTEXITCODE -ne 0) { throw "Не преобразован путь: $path" }
        ($v -join '').Trim()
    }
    $summary = @()
    function NumberText([double]$value) {
        $value.ToString('R', [Globalization.CultureInfo]::InvariantCulture)
    }
    $taRoot = Join-Path $root ('ta15-' + [guid]::NewGuid().ToString('N').Substring(0,8))
    New-Item -ItemType Directory -Path $taRoot -ErrorAction Stop | Out-Null
    foreach ($dataset in @('hro','hro2')) {
        foreach ($velocity in @('as-provided','restore-aberration')) {
            $name = "$dataset-$velocity"
            $d = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label $name -Arguments @(
                'derive-ta15','--omni-dataset',$dataset,'--start',$s.start,'--end',$s.end,
                '--gsw-velocity',$velocity,'--b-index-frame','gsw','--for-gt','--timeout','300',
                '--cache-dir',"$root\cache",'--output-dir',"$taRoot\$name"
            )
            $d | ConvertTo-Json -Depth 40 | Set-Content -LiteralPath "$taRoot\$name.json" -Encoding UTF8
            $h = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label "gt-$name" -Arguments @(
                'prepare-gt','--bundle',$d.bundle,'--model','T15B','--output-dir',"$root\ta15-handoff"
            )
            $null = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label "check-$name" -Arguments @(
                'validate-gt','--input',$h.gt_input_file
            )
            $v = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label "view-$name" -Arguments @(
                'inspect','--bundle',$d.bundle,'--rows','12'
            )
            $rows = @($v.head | ForEach-Object {
                [pscustomobject]@{UTC=$_.date; Pdyn_nPa=(NumberText $_.t15b[0]); By_GSW_nT=(NumberText $_.t15b[1]);
                                 Bz_GSW_nT=(NumberText $_.t15b[2]); B_index=(NumberText $_.t15b[3])}
            })
            $rows | Export-Csv -LiteralPath "$taRoot\$name-drivers.csv" -NoTypeInformation -Encoding UTF8
            $output = "$taRoot\simulation-$name"
            $p = Invoke-GTProgram -Executable wsl.exe -LogDirectory "$root\logs" -Label "simulate-$name" -Arguments @(
                '--distribution','Ubuntu','--exec',$g.python,'-B','-I',"$($g.code)/docs/reader/run_gt.py",
                '--model','15B','--at',$s.at,'--drivers',(LinuxPath $h.gt_input_file),
                '--reference',(LinuxPath $f.reference),'--snapshot',(LinuxPath $f.snapshot),
                '--output',(LinuxPath $output)
            )
            if ($p.ExitCode -ne 0) { throw "GT отказал для $name; $($p.LogDirectory)" }
            $p.StdOut
            $summary += [pscustomobject]@{case=$name; bundle=$d.bundle; drivers_csv="$taRoot\$name-drivers.csv";
                                         gt_input=$h.gt_input_file; simulation=$output}
        }
    }
    $summary | Export-Csv -LiteralPath "$root\ta15-four.csv" -NoTypeInformation -Encoding UTF8
    $summary | Format-Table case,drivers_csv -AutoSize
    'TA15 FOUR CHAINS PASS'
    Invoke-Item -LiteralPath $taRoot
}
```

Ожидается `TA15 FOUR CHAINS PASS`. В открывшейся новой папке `ta15-...` — четыре CSV драйверов и четыре каталога
`simulation-hro...` / `simulation-hro2...` с числовыми результатами и SVG.
`ta15-four.csv` — указатель на результаты каждой цепочки. Один годовой файл на
источник используется повторно через проверенный кэш, а не скачивается четыре
раза. Это намеренная экономия загрузок, не четыре независимых холодных GET.
Здесь явно используется тот же `$root\cache`, что в T96: уже загруженные
в этом маршруте HRO и IGRF14 могут иметь режим `validated_cache`. HRO2 — другой
URL и отдельная запись. Для каждого источника ответ сохраняет фактические
режим, время и SHA256; использование кэша не записывается как новая загрузка.
Для отдельной холодной попытки задайте новый `--cache-dir` и новый каталог вывода.
Повторный запуск блока создаёт другую папку `ta15-...`; прежние полные и
неполные попытки сохраняются. Шаг 6 аналогично создаёт новый `sim-t96-...`.

<a id="воспроизводимость-и-границы-проверок"></a>
<a id="offline"></a>

### 8.5. Offline, локальный импорт и ожидаемый отказ

В этом блоке проверяем ещё три обычных действия: повторение без сети,
импорт уже скачанных исходников и отказ на невозможную дату.
Неуспешный запрос должен дать код **2**, а не создать пригодный пакет.

<!-- reader:offline -->
```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    $r = Get-Content -LiteralPath "$root\t96.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    $replay = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'offline' -Arguments @(
        'fetch','--source','omni','--model','t96','--omni-dataset','hro',
        '--start',$s.start,'--end',$s.end,'--offline','--cache-dir',"$root\cache",'--output-dir',"$root\replay"
    )
    $replay.source_records | Format-Table mode,sha256
    $imported = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'local-import' -Arguments @(
        'convert','--source','omni','--model','t96','--omni-dataset','hro',
        '--start',$s.start,'--end',$s.end,'--input',"$($r.bundle)\raw",'--output-dir',"$root\imported"
    )
    $null = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'validate' -Arguments @(
        'validate','--bundle',$imported.bundle
    )
    $bad = Invoke-GTProgram -Executable $s.python -LogDirectory "$root\logs" -Label 'bad-date' -Arguments @(
        '-B','-I','-m','gtdataloader','fetch','--json','--source','omni','--date','2023-02-30',
        '--output-dir',"$root\bad-date"
    )
    if ($bad.ExitCode -ne 2) { throw "Ожидался код 2, получен $($bad.ExitCode)" }
    $bad.StdOut
    'OFFLINE IMPORT AND REFUSAL PASS'
}
```

Ожидается `offline_replay`, затем `OFFLINE IMPORT AND REFUSAL PASS`.
Перечень повреждений пакета, пропусков и других отказов находится
[в testing.md](testing.md). Полная научная регрессия требует отдельного
контрольного корпуса; она не равна прохождению одного этого маршрута.

<a id="model-result"></a>

### 8.6. Рассчитать по ранее сохранённому паспорту

После раздела 2.2 выполните команду и вставьте полный путь к gt-input.json. Для JF12 столбцы поля даны в теслах, для атмосферы плотность в кг/м³, для остальных полей — в нТл.

```powershell
Invoke-GTResult
```

<a id="details"></a>

## Глава 9. Физика, форматы и архитектура проекта

Обычный вызов: `python -m gtdataloader КОМАНДА ФЛАГ ЗНАЧЕНИЕ ...`.
У логических флагов (`--offline`, `--for-gt`, `--json`) отдельного значения нет.
Пример `--model t96` выбирает модель, а `--omni-dataset hro2` выбирает её источник.
`--source ta15` означает **готовый архив автора**; `derive-ta15` означает **наш
расчёт из NASA OMNI**. Это разные пути получения входов одной модели.

| Команда | Когда использовать | Что получает следующий этап |
| --- | --- | --- |
| `catalog` | Узнать модели, источники и ограничения установленной версии | JSON каталога |
| `fetch` | Получить исходники из сети или проверенного кэша | Проверенный bundle |
| `convert` | Есть локальные исходники, нужно преобразование без сети | Проверенный bundle |
| `derive-ta15` | Рассчитать TA15-B из пятиминутного OMNI | Диагностика; с `--for-gt` — bundle T15B |
| `generate` | Создать воспроизводимую турбулентность JF12 | Bundle пространственной сетки |
| `inspect` | Посмотреть метаданные и первые строки | JSON, исходный bundle не меняется |
| `validate` | Проверить Loader bundle | Результат целостности и числовых схем |
| `export` | Получить отдельный формат из bundle | Новый экспортированный bundle |
| `prepare-gt` | Сформировать явный вход публичного GT companion | Путь к `gt-input.json` |
| `validate-gt` | Проверить паспорт и его файлы без установленного GT | Результат совместимости с протоколом |

**[Полная таблица: каждая команда, каждый флаг, значения и смысл →](docs/cli-reference.md)**

Не все флаги подходят всем источникам. В справочнике сначала выберите профиль
источника, затем команду, затем её флаги. Справка именно установленной версии:
`python -m gtdataloader --help` и `python -m gtdataloader fetch --help`.
`--help` и `--version` дают текст, поэтому их запускают напрямую, без JSON-помощника.

### Научное описание

Далее приведены определения и ограничения. Практический маршрут выше завершён;
эти разделы не добавляют скрытых обязательных шагов к его выполнению.

#### Навигация по физике и данным

- [OMNI2, HRO, HRO2: что это и какой продукт выбрать](#что-означают-omni2-hro-и-hro2).
- [T96: четыре величины и выбор часового Dst](#t96-omni2-hro-и-hro2).
- [TA15-B: исходные столбцы, давление, GSW, B-index и усреднение](#физика-преобразования).
- [Без +29.78 и с +29.78: сценарий, источник правила, последствия](#как-выбрать-режим-скорости).
- [Сравнение с архивом Цыганенко](#сравнение-с-архивом-цыганенко).
- [Публичные конструкторы GT и единицы](docs/gt-integration.md).
- [Тесты и фактические ограничения приёмки](testing.md).

### Роль Loader и граница с GT

Полная цепочка состоит из пяти проверяемых действий.

| Действие | Кто выполняет | Что можно проверить |
| --- | --- | --- |
| Получить исходник | Loader, команда `fetch` или сетевой `derive-ta15` | Файл в `raw/`, URL, время, размер, SHA-256, режим получения |
| Подготовить численные данные | Парсер и конвертер Loader | Состав величин, единицы, координаты, время, формулы, маски качества |
| Создать вход конкретного потребителя | Loader, команда `prepare-gt` | `gt-input.json`, `input.npz`, соответствие модели и исходному пакету |
| Прочитать данные и рассчитать поле/среду/траекторию | Companion GT | Реальные входы модели, компоненты поля, плотность, CSV траектории |
| Отклонить неподходящие данные | Loader и GT каждый на своей границе | Ошибка при пропуске, неверной дате, модели, версии, порче файла |

Получение файла и успешный расчёт траектории — разные этапы. Успешный
`validate-gt` означает проверку подготовленного входа **без запуска GT**.
Чтобы проверить потребителя, нужно отдельно создать модель и вызвать её.

Loader устанавливается самостоятельно, без GT. После подготовки пакета
GT может читать его без установленного Loader и без обращения к источнику
данных. Для внешнего поля это выглядит так:

```text
NASA / NOAA / другой источник
        ↓ fetch или derive-ta15
bundle: исходник + численные массивы + паспорт
        ↓ prepare-gt
gt-input.json + input.npz + копия исходного bundle
        ↓ явные аргументы конструктора GT
поле / атмосфера → симуляция → числа и файлы результата
```

Loader не заменяет файлы внутри установленного GT и не меняет оригинальный
репозиторий GT. Пользователь выбирает подготовленный вход аргументом
`input_file` или `coefficients_file`. Для магнитосферных моделей
`reference_file` задаёт отдельную опору геометрии.

**Драйверы и коэффициенты — разные данные.** Драйверы описывают внешние
условия: например, `Pdyn`, `Dst`, `By`, `Bz`. Коэффициенты Гаусса
описывают саму модель внутреннего поля. IGRF14 не является ещё одним
индексом T96 или T15B: здесь он нужен для направления диполя и, при
желании, для добавления внутреннего поля Земли.

### Поддерживаемые модели

Сначала выберите модель GT, затем способ подготовки её входа. Имя
`--source` обозначает профиль Loader, а не обязательно организацию,
с которой физически скачивается файл.

| Задача | Команда или профиль | Источник и выход |
| --- | --- | --- |
| T89 | `fetch --source omni --model t89` | Часовой OMNI2; категория активности 1…7 из Kp |
| T96, часовой | `fetch --source omni --model t96 --omni-dataset omni2` | OMNI2: `Pdyn, Dst, By_GSM, Bz_GSM` |
| T96, пятиминутный | `fetch --source omni --model t96 --omni-dataset hro` или `hro2` | Давление и GSM-поле из HRO/HRO2; Dst отдельно из OMNI2 |
| T15B, расчёт из OMNI | `derive-ta15 --omni-dataset hro` или `hro2` | Loader вычисляет `Pdyn, By_GSW, Bz_GSW, B-index`, сохраняет скорость и наклон |
| T15B, готовые авторские входы | `fetch --source ta15` | Готовый архив Цыганенко; это другой путь, без собственного расчёта из NASA |
| NRLMSIS | `fetch --source celestrak` | Наблюдаемые F10.7, F10.7a и Ap[7]; требуется дополнение `atmosphere` |
| IGRF 13/14 | `fetch --source igrf --generation 13` или `14` | Полная таблица NOAA; снимок на эпоху; отдельная полная IGRF14-опора |
| CHAOS 7.18/8.5 | `fetch --source chaos --model-version 7.18` или `8.5` | Компонент `core` или `static` из SHC DTU |
| CM6 | `fetch --source cm6 --component core` или `static` | Основное поле или постоянный компонент отдельно |
| COV-OBS.x2 | `fetch --source cov-obs --component internal` | Внутреннее среднее поле; без ансамбля и ковариаций |
| LCS-1 | `fetch --source lcs --component static` | Постоянный набор коэффициентов |
| SIFM | `fetch --source sifm --component core` или `static` | Два компонента раздельно |
| Планеты и Ганимед | `fetch --source planetary --model jrm33`, другие имена ниже | Девять закреплённых профилей внутреннего поля |
| DIFI-6 | `fetch --source difi --model-version 6` | Полные Fourier-тензоры primary/induced; отдельный потребитель MIO |
| CM6 MIO | `fetch --source cm6 --component ionosphere` | Ионосферные Fourier-тензоры; отдельный потребитель MIO |
| JF12 | `generate --model jf12` | Локальная воспроизводимая генерация турбулентности; скачивания нет |

UF23, Parker, Parker Uniform и Uniform Helio в закреплённой версии GT не
требуют реализованного здесь внешнего файла. Loader не предлагает для них
отдельную загрузку.

#### Что означают OMNI2, HRO и HRO2

Это три продукта семейства NASA OMNI, а не три магнитосферные модели.
OMNIWeb — интерфейс доступа и документация семейства, а не четвёртая
модель. Число `2` в именах `OMNI2` и `HRO2` не делает их одним
и тем же продуктом.

| Продукт в Loader | Файл относительно `https://spdf.gsfc.nasa.gov/pub/data/omni/` | Шаг | Где используется |
| --- | --- | --- | --- |
| `omni2` | `low_res_omni/omni2_YYYY.dat` | 1 час | T89; часовой T96; Dst для пятиминутного T96 |
| `hro` | `high_res_omni/omni_5minYYYY.asc` | 5 минут | Расчёт T15B; пятиминутный T96 |
| `hro2` | `high_res_omni/modified/omni_5minYYYY.asc` | 5 минут | Те же два пути с другим продуктом NASA |

Все три набора — подготовленные продукты NASA, а не сырая телеметрия
спутников. Слово «обычный» в этом руководстве означает стандартный HRO.
Слово `modified` означает HRO2, а не «модифицированный OMNI2».
HRO2 использует окончательную плазму Wind/SWE вместо продукта
KP-despiked. Здесь **KP — Key Parameters плазменного продукта**;
его нельзя путать с **геомагнитным Kp**, который нужен T89.

Из-за другой подготовки плазмы у HRO и HRO2 могут различаться значения,
пропуски и последняя доступная дата. HRO2 не следует считать побайтной
копией HRO или безусловно более подходящим вариантом для любого расчёта.
Одинаковые имена и формат файлов не означают одинаковые данные.
[Описание HRO](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html) ·
[Описание HRO2](https://omniweb.gsfc.nasa.gov/form/omni_min_def.html)

Для обоих HRO-продуктов здесь используются **пятиминутные годовые ASCII**.
NASA также предлагает другие разрешения и форматы; наличие продукта
на сайте не означает, что Loader принимает любую его поставку.
Для нашей цепочки не выбираются автоматически одноминутный ряд,
CDF или другой формат со своими правилами меток.

#### Какой продукт выбрать для конкретной модели

Таблица описывает **реализованные пути Loader**, а не все параметры,
которые вообще можно найти в архиве NASA.

| Модель и путь | Что из OMNI2 | Что из HRO или HRO2 | Что делает Loader |
| --- | --- | --- | --- |
| T89 | Kp | Не используется | Переводит Kp в категорию 1…7, выход часовой |
| T96, `omni2` | Все четыре входа: Pdyn, Dst, By GSM, Bz GSM | Не используется | Проверяет и сохраняет часовой ряд |
| T96, `hro` | Только Dst | Pdyn, By GSM, Bz GSM из HRO | Присоединяет выбранный часовой Dst к каждой пятиминутной строке |
| T96, `hro2` | Только Dst | Те же три величины из HRO2 | Тот же алгоритм присоединения Dst; другой продукт плазмы |
| T15B, `hro` | Не используется | Поле, скорость и плотность HRO | Сам рассчитывает четыре драйвера и геометрию по IGRF14 |
| T15B, `hro2` | Не используется | Поле, скорость и плотность HRO2 | Тот же преобразователь с другим исходным продуктом |
| NRLMSIS | Не используется этим профилем | Не используется | Готовит индексы из CelesTrak |

Пятиминутный Kp для T89 не создаётся из HRO. Для T15B часовые OMNI2
не восстанавливают семь исходных пятиминуток принятого 30-минутного
окна. Можно исследовать другую часовую аппроксимацию, но она не
является этим алгоритмом и в данном выпуске не реализована.
Пятиминутный T96 обходится без такого окна: три его величины
берутся готовыми, а часовой Dst присоединяется по явному правилу.

Таким образом, для выбора HRO/HRO2 обновлены конкретные пути T96
и T15B. Выбор не распространяется на T89, атмосферу, IGRF и все
остальные величины автоматически.

#### Как выбор продукта связан с командой

| Вызов | Фактическое поведение |
| --- | --- |
| `fetch --source omni` без `--omni-dataset` | Прежний часовой OMNI2; по умолчанию оба продукта T89 и T96 |
| `fetch --source omni --model t96 --omni-dataset omni2` | Только часовой T96 |
| `fetch --source omni --model t96 --omni-dataset hro` или `hro2` | Пятиминутный T96; Dst автоматически из OMNI2 |
| `derive-ta15 --omni-dataset hro` или `hro2` | NASA OMNI и собственный расчёт T15B, с отдельным выбором скорости |
| `fetch --source ta15` | Готовый авторский архив; это не выбор HRO/HRO2 |

Здесь показаны части команд; интервал и остальные аргументы задаются
в примерах соответствующего раздела. У сетевого `derive-ta15`
нет неявного выбора продукта: укажите HRO/HRO2. Другой вариант этой
команды — явные локальные файлы `--omni` и `--igrf14`.
У `fetch` без `--model`, но с выбором HRO/HRO2, подразумевается
только T96; явное имя модели в примерах делает намерение заметнее.

Не путайте `--omni-dataset omni2|hro|hro2` с
`--dataset auto|all|recent`: второй параметр выбирает файлы
**CelesTrak** и не переключает OMNI.

Ни один выбор не запускает скрытую подмену: при недоступности HRO2
Loader не берёт HRO, а при отказе OMNI2 не заменяет Dst на SYM-H.
Параметр действует на текущую команду, а не включает общий режим
«все последующие данные теперь modified». Стандартный и modified URL
различаются в ключах кэша, даже при одинаковом имени годового файла.

Команда `catalog --json` показывает установленные профили, версии и
зависимости. `ready` означает наличие реализации, а не успешное соединение
с сайтом сейчас. В каталоге MIO сохранена историческая метка
`raw_canonical_only`: она относится к обычному Gauss/legacy-экспорту;
отдельный путь `prepare-gt → IonosphericMIO` описан в [интерфейсе GT](docs/gt-integration.md). Для T96 HRO/HRO2
учитывайте специальное поле `hro_requires_gt_companion`, требующее
`gtdl.2`, а не только общий профиль `gtdl.1`.

### T96: OMNI2, HRO и HRO2

#### Какие четыре величины нужны

| Положение в массиве | Величина | Единица | OMNI2 | HRO/HRO2 |
| --- | --- | --- | --- | --- |
| 0 | `Pdyn`, динамическое давление | нПа | Готовый столбец OMNI2 | Готовый `Flow pressure` выбранного продукта |
| 1 | `Dst`, геомагнитный индекс | нТл | Та же часовая строка | Отдельно выбранная часовая строка OMNI2 |
| 2 | `By_GSM` | нТл | Часовой GSM By | Пятиминутный GSM By |
| 3 | `Bz_GSM` | нТл | Часовой GSM Bz | Пятиминутный GSM Bz |

В T96 не используются GSW, поправка `+29,78 км/с`, B-index и
30-минутное окно TA15. Давление не пересчитывается по формуле TA15:
сохраняется опубликованное NASA давление выбранного продукта.
`SYM-H`, хотя он есть в HRO, не подставляется вместо Dst.

#### Почему при запросе HRO скачивается OMNI2

Параметр `--omni-dataset hro` или `hro2` выбирает источник
**давления и двух компонент поля**, а не источник каждого входа T96.
В выбранном HRO-продукте есть SYM-H, но это другой индекс; требуемый
здесь Dst берётся из часового OMNI2.

**Это полностью автоматическое действие сетевой команды T96.**
Пользователь не должен отдельно скачивать Dst или вручную склеивать
строки. Loader сам получает оба исходника либо проверяет их в кэше,
выбирает нужный час Dst и собирает все четыре числа.

```text
--omni-dataset hro2
    ├─ modified/omni_5min2023.asc
    │     строка 02:35 → Pdyn, By_GSM, Bz_GSM
    └─ low_res_omni/omni2_2023.dat
          строка 03:00 → Dst
                   ↓
    выходная строка 02:35: [Pdyn(02:35), Dst(03:00), By(02:35), Bz(02:35)]
```

Для HRO схема та же, но первый файл берётся из основного каталога,
без `modified/`. Часовой путь `omni2` берёт все четыре величины
из одной часовой строки и такого присоединения не выполняет.

В одном году обычно нужны два исходных файла. На пересечении года
может понадобиться больше. Все записи перечислены в
`source_records`; у HRO/HRO2 и OMNI2 могут быть разные режимы
`network`/`validated_cache`/`offline_replay`. Для локального
`convert` оба вида исходников предоставляет пользователь.
Неполученный обязательный OMNI2 останавливает всю подготовку T96.

#### Правило выбора Dst

Политика называется `nearest-hour-tie-earlier-v1`: выбирается ближайшая
**метка часового OMNI2**, при равном расстоянии — ранняя.

| Метка пятиминутной строки | Метка выбранного Dst |
| --- | --- |
| 15:00, 15:05, …, **15:30 включительно** | 15:00 |
| **15:35**, 15:40, …, 15:55 | 16:00 |
| 23:35, …, 23:55 | 00:00 следующего дня |

На границе года при необходимости загружается OMNI2 следующего года.
Это согласованная политика Loader, а не стандарт NASA. Часовая метка
обозначает среднее за час; выбор метки не восстанавливает настоящий
пятиминутный Dst. После 30-й минуты используется следующий час, поэтому
этот вариант требует будущих данных и не является причинным прогнозом
в реальном времени. [Временные метки OMNI2](https://omniweb.gsfc.nasa.gov/html/ow_data.html#3)

Если выбранного часа нет или в нём пропуск, результат отклоняется с
кодом `4`. Более далёкий час, линейная интерполяция и SYM-H не используются.
Неполный набор `Pdyn, Dst, By, Bz` также не выдаётся как готовый вход.

Например, в проверенном снимке за 10 сентября 2024 года:

| Запрос UTC | Выбранный час Dst UTC | Dst, нТл |
| --- | --- | ---: |
| OMNI2 15:00 | 15:00 | 2 |
| HRO 15:30 | 15:00 | 2 |
| HRO2 15:15 | 15:00 | 2 |
| OMNI2 16:00 | 16:00 | 5 |
| HRO 15:35 | 16:00 | 5 |
| HRO2 15:45 | 16:00 | 5 |
| OMNI2 17:00 | 17:00 | 8 |

Это сохранённый результат приёмки, а не правило о неизменности Dst в
соседних часах. Проверять нужно и выбранную метку, и соответствие исходным
байтам. [Доказательства и 14 исходных/подготовленных значений](testing.md#свежая-цепочка-t96-и-ручная-проверка-dst)

#### Как GT использует уже подготовленный Dst

Есть **два разных выбора времени**:

1. Loader при подготовке пятиминутной строки выбирает час Dst по
   метке этой строки и сохраняет его как `dst_time`.
2. GT при расчёте выбирает содержащую текущую дату пятиминутную
   строку. Он использует записанные в ней четыре числа и не
   скачивает/перевыбирает Dst по секундам симуляции.

| Дата расчёта GT UTC | Выбранная строка драйверов UTC | Её сохранённый час Dst UTC |
| --- | --- | --- |
| 02:32:00 | 02:30 | 02:00 |
| 02:34:59 | 02:30 | 02:00 |
| 02:35:00 | 02:35 | 03:00 |
| 02:37:00 | 02:35 | 03:00 |

Правило 30/35 минут относится к **метке строки**, а не к отдельному
сравнению каждого времени внутри пятиминутки с часовыми метками.
Изменение давления и поля на пяти минутах не делает Dst пятиминутным
наблюдением. Сам T96 не вычисляет Dst из давления или ММП.

Одинаковый Dst в двух соседних часах допустим. Поэтому проверка
«числа совпали» недостаточна: проверяются выбранная метка,
число из исходного OMNI2 и число в подготовленном `input.npz`.
Это сделано в [14 исходных/подготовленных сверках](testing.md#свежая-цепочка-t96-и-ручная-проверка-dst).

### TA15-B из пятиминутного OMNI

Здесь T15B, TA15-B и ветка `'15B'` в GT обозначают используемый
B-вариант модели Tsyganenko–Andreeva 2015. Loader подготавливает четыре
его входа:

| Вход | Единица | Подготовка |
| --- | --- | --- |
| `Pdyn` | нПа | По текущим плотности и скалярной скорости OMNI |
| `By_GSW` | нТл | Поворот каждого отсчёта; затем среднее по семи меткам |
| `Bz_GSW` | нТл | То же |
| `B-index` | Безразмерный | Функция связи на каждом отсчёте; затем среднее |

Помимо четырёх драйверов GT нужны дата, направление скорости солнечного
ветра и наклон диполя в GSW. Они сохраняются в пакете отдельно;
четыре числа без геометрии не заменяют полный вход модели.

#### Два независимых выбора

Первый выбор — **из какого продукта NASA взять измерения**:
`--omni-dataset hro` или `hro2`.
Второй — **как построить GSW из скорости**:
`--gsw-velocity as-provided` или `restore-aberration`.

| Продукт | Режим скорости | Прибавка к Vy GSE | Откуда измерения |
| --- | --- | ---: | --- |
| HRO | `as-provided` | 0 км/с | Стандартный каталог NASA |
| HRO | `restore-aberration` | +29,78 км/с | Тот же стандартный каталог |
| HRO2 | `as-provided` | 0 км/с | Каталог NASA `modified/` |
| HRO2 | `restore-aberration` | +29,78 км/с | Тот же каталог `modified/` |

Это **четыре сочетания одной команды**, а не четыре разных
преобразователя. HRO2 не является переключателем поправки скорости:
название `modified` не говорит, что нужно добавить или убрать 29,78.
В данном выпуске режим задаётся пользователем явно, автоматического
решения по значениям скорости нет. Причина и физический смысл
разобраны [ниже](#как-выбрать-режим-скорости).

Для публичного входа GT укажите `--b-index-frame gsw --for-gt`.
Диагностический расчёт B-index в GSM доступен отдельно и не
принимается `--for-gt`.

### Физика преобразования

Ниже описан именно исполняемый алгоритм
[`ta15_omni.py`](src/gtdataloader/converters/ta15_omni.py),
а не первоначальные предложения о возможном заполнении пропусков.

#### 1. Какие исходные столбцы читаются

Для стандартного 49-колоночного OMNI ASCII номера здесь считаются **с 1**.

| Колонки | Содержимое | Использование |
| --- | --- | --- |
| 1–4 | Год, день года, час, минута | UTC-метка начала пятиминутного интервала |
| 9 | `Percent interpolated` | Диагностика интерполяции нормали фронта NASA |
| 15–17 | Bx, By, Bz в GSE, нТл | Полный вектор для поворота в GSW |
| 18–19 | By, Bz в GSM, нТл | Диагностический вариант B-index в GSM |
| 22 | Скалярная скорость V, км/с | Давление и функция связи |
| 23–25 | Vx, Vy, Vz в GSE, км/с | Направление GSW и геометрия |
| 26 | Протонная плотность np, см⁻³ | Давление и функция связи |
| 28 | Давление NASA, нПа | Сравнение; в TA15 не подменяет собственную формулу |

Температура, Sym-H и отношение альфа-частиц к протонам не участвуют
в текущем TA15-расчёте. Наличие столбца в файле не означает, что
преобразователь его использует. Коды заполнения, например `9999.99`
для компонент ММП, превращаются в пропуски.
[Парсер](src/gtdataloader/parsers/omni_hro.py)

#### 2. Давление

Для текущей метки t:

```text
Pdyn[t], нПа = 1.94e-6 × np[t], см⁻³ × (V[t], км/с)²
```

Коэффициент соответствует принятой архивной конвенции с фиксированным
He/H около 0,04: в приближении `rho = (1 + 4×0.04) × mp × np`.
В коде зафиксирован именно округлённый коэффициент `1.94e-6`;
он не вычисляется заново из другой версии физической константы.
Давление берётся **в текущий момент**, без семиточечного усреднения.

Используется скалярная скорость из OMNI, а не норма скорректированного
вектора `(Vx, Vy+29.78, Vz)`. Поэтому для одного исходного файла
давление одинаково в двух режимах GSW. Наличие отношения Na/Np в HRO2
не включает переменную гелиевую поправку. `omni_pressure_npa` в CSV
позволяет сравнить результат с давлением NASA.

#### 3. Построение GSW и поворот поля

GSE, GSM и GSW — разные системы координат. Для общего поворота нужен
полный вектор, включая Bx: двух чисел By/Bz недостаточно.
Loader берёт ММП в GSE и строит GSW непосредственно, без промежуточного
повторного поворота готового GSM-поля.

Выбранная скорость задаётся режимом:

| Режим | Вектор, используемый для GSW, км/с |
| --- | --- |
| `as-provided` | `v = (Vx, Vy, Vz)` |
| `restore-aberration` | `v = (Vx, Vy + 29.78, Vz)` |

Ось X_GSW направлена **против** v. Для оси диполя d используются
коэффициенты степени 1 IGRF14 в момент отсчёта. Перед векторными
операциями скорость и диполь переводятся в общую систему координат;
нельзя перемножать компоненты GSE и GEO как компоненты одного базиса.
Затем базис строится как
`ex = -v/|v|`, `ey = (d×ex)/|d×ex|`, `ez = ex×ey`.
Скалярные произведения B с этими осями дают компоненты в GSW.
Одновременно рассчитывается наклон диполя. Скорость и наклон
сохраняются, чтобы потребитель GT использовал согласованную геометрию.
[Геометрия](src/gtdataloader/converters/ta15_geometry.py)

Пример знака: при `v=(-400,-25,+10)` второй режим использует
`(-400,+4.78,+10)`, а X_GSW направлен как `(400,-4.78,-10)`.
Поправка прибавляется к **Vy GSE**, не к By, не к скалярной скорости
и не к каждой координате.

#### Как выбрать режим скорости

**Выбирается способ построения GSW по скорости солнечного ветра.**
Уже вычисленные компоненты магнитного поля не исправляются прибавлением
числа 29. Сначала выбирается вектор скорости, затем по нему строится
базис, в который поворачивается поле.

##### Откуда берётся поправка

Земля движется вокруг Солнца со скоростью около 30 км/с. Учёт этого
движения меняет направление потока, используемое для построения
солнечно-ветровой системы координат: это орбитальная аберрация.

В [приложении 4 документации NASA OMNI](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html#ap4)
при определении направления к носовой точке ударной волны описана
операция добавления **29,8 км/с к Vy** исходных плазменных данных.
Это источник физического объяснения операции. В Loader для режима
`restore-aberration` зафиксировано **29,78 км/с**.
Число в программе проверяется в
[`GSW_VELOCITIES`](src/gtdataloader/converters/ta15_geometry.py).

Значение **29,78 км/с** также явно описано в изученной справочной
реализации [TsyganenkoModels.jl, `driven.jl`](https://github.com/JuliaSpacePhysics/TsyganenkoModels.jl/blob/e269272c40398ebcc89f70ad4503565e11e783dd/src/driven.jl)
для подготовки входов **TA16**. Это ссылка на происхождение
использованной конвенции; весь алгоритм TA16 не переносился в TA15-B.
Julia не вызывается при работе Loader, а замечания авторов этой
реализации о сравнении с измерениями не объявляются результатом
наблюдательной проверки нашего TA15-преобразователя.

Описание NASA относится к расчёту положения ударной волны. Оно не
является отдельным предписанием всегда применять нашу конвенцию
ко всем вариантам TA15. Loader предоставляет обе конвенции явно.
Средняя постоянная скорость — приближение: её использование не
равнозначно расчёту движения Земли по эфемеридам.

##### Сценарии применения

| Что предписывает методика вашего расчёта | Режим команды | Какой вектор строит GSW |
| --- | --- | --- |
| Использовать скорость ровно из выбранного файла без дополнительной поправки | `--gsw-velocity as-provided` | `(Vx, Vy, Vz)` |
| Учитывать среднюю орбитальную аберрацию добавлением к Vy перед построением GSW | `--gsw-velocity restore-aberration` | `(Vx, Vy + 29.78, Vz)` |

Оба сценария доступны и для HRO, и для HRO2. Чтобы выполнить выбранный
сценарий, в [примере автоматической загрузки](#автоматическая-загрузка-и-расчёт)
задайте `$dataset` и `$velocityMode`. Остальная цепочка
`derive-ta15 → prepare-gt → GT` остаётся той же.

Если цель — исследовать влияние самой поправки, выполните оба режима
на **одном и том же исходном файле**, интервале и IGRF14. Иначе различие
результатов может объясняться одновременно сменой продукта NASA
и сменой системы координат.

На проверенной выборке авторского архива 2023 года ближе оказался
HRO2 с `as-provided`. Это отдельный
[результат численного сравнения](#сравнение-с-архивом-цыганенко),
который не устанавливает общую физическую предпочтительность режима.

##### Что меняется в четырёх входах

Для одного исходного файла и B-index в GSW:

| Вход TA15-B | Влияние переключения режима |
| --- | --- |
| `Pdyn` | Не меняется: используются исходные np и скалярная скорость V |
| `By_GSW` | Может измениться из-за нового базиса |
| `Bz_GSW` | Может измениться из-за нового базиса |
| `B-index` | Может измениться, поскольку Bt и угол рассчитываются по компонентам GSW |

Кроме того, меняются используемый вектор скорости и, как правило,
наклон диполя в GSW. Поправка задаётся в одном месте — в Vy GSE;
её последствия передаются дальше через геометрию и расчёт индекса.
В диагностическом варианте B-index в GSM индекс от GSW-поворота
не зависит; для GT требуется вариант GSW.

##### Выбор режима и источника OMNI

`--omni-dataset hro|hro2` выбирает **продукт данных**.
`--gsw-velocity as-provided|restore-aberration` выбирает **правило
использования скорости**. Название каталога `modified/` не означает
«к Vy уже прибавлено 29,78» и не является переключателем поправки.

В этом выпуске параметр `--gsw-velocity` обязателен: скрытого
`auto` и режима по умолчанию нет. Загрузка по известному URL
устанавливает происхождение продукта, но не выбирает научную методику
за исследователя. Для локального файла дополнительно нужно знать,
изменялись ли его скорости раньше; по самому значению Vy это
надёжно не определяется. Повторно добавлять уже внесённую поправку
нельзя считать тем же сценарием.

Зафиксируйте выбор в методике и проверьте поля ответа
`gsw_velocity`, `gsw_vy_added_km_s`, `b_index_frame`.
В bundle те же настройки записаны в `manifest.json` внутри
`processing[].request`. При передаче данных коллегам это позволяет
увидеть выбранную конвенцию без догадок по четырём итоговым числам.

#### 4. Мгновенный B-index

Для каждого отсчёта:

```text
Bt = sqrt(By² + Bz²)
theta = atan2(By, Bz)
Binstant = sqrt(np/5) × (V/400)^(5/2) × (Bt/5) × sin(theta/2)^6
```

Нормировки 5, 400 и 5 имеют единицы см⁻³, км/с и нТл соответственно.
Индекс безразмерный. При Bt=0 вклад равен 0. В коде угловая часть
вычисляется эквивалентно как `((1 - Bz/Bt)/2)^3`, чтобы не вычислять
угол без необходимости.

Это функция связи солнечного ветра с магнитосферой, а не измеренный
наземный индекс Dst и не рекурсивный интеграл с произвольно выбранным
временем затухания. В текущей реализации память задаётся последующим
конечным окном.

**В какой системе считать Bt и угол — отдельная конвенция.**
При `--b-index-frame gsw` берутся повернутые компоненты GSW. При
`gsm` используются исходные компоненты GSM. Формула сама не доказывает,
какая система должна применяться к каждой возможной модели.
Например, справочная процедура SPEDAS `OMNI2BINDEX` описывает GSM-входы.
В нашем GT-пути выбран GSW-вариант, проверенный сравнением с архивом;
он записан явно и требуется `--for-gt`.
[SPEDAS: формула и интерфейс](https://themis.ssl.berkeley.edu/socware/spedas_6_1/idl/external/IDL_GEOPACK/ta15_spd_doc_list.html#OMNI2BINDEX)

В результате поправка скорости при GSW-индексе может изменить
**три из четырёх драйверов**: By_GSW, Bz_GSW, B-index. Pdyn не меняется.
Наклон и направление ветра также могут измениться. В диагностическом
GSM-варианте B-index не зависит от этого GSW-поворота.

#### 5. Предыстория и усреднение

В момент t берутся метки `t−30, t−25, …, t−5, t` минут:
**семь** отсчётов, обе границы включены.

| Величина | Порядок обработки |
| --- | --- |
| By_GSW, Bz_GSW | Каждый вектор повернуть в GSW своей метки, затем среднее семи значений |
| B-index | Вычислить нелинейную функцию на каждой метке, затем среднее семи индексов |
| Pdyn | Текущее значение |
| Скорость для геометрии и наклон | Текущая метка |

Усреднение исходных np/V/B с последующим вычислением функции не
равнозначно среднему от функции и здесь не выполняется.
Название «30-минутное окно» обозначает расстояние между первой и
последней метками; это конкретное семиточечное арифметическое правило.

#### 6. Пропуски, флаги и отказы

**Локальной интерполяции в рабочем преобразователе нет.**
Пропуск любого необходимого значения приводит к неполному окну;
среднее по оставшимся точкам не подставляется. Это отличается от
ранее обсуждавшегося варианта заполнения коротких пропусков до трёх
часов: тот вариант не включён в исполняемый путь.

Без `--for-gt` CSV может успешно создаться с неполными строками.
Проверяйте `status_counts` и столбец `status`, например:

| Статус | Что отсутствует или нарушено |
| --- | --- |
| `complete` | Все необходимые данные доступны и в пределах протокола |
| `missing-pressure-input` | Нет допустимых текущих np/V |
| `missing-gsw-geometry` | Нет допустимого направления скорости/геометрии |
| `incomplete-field-window` | Не набраны семь полных векторов поля |
| `incomplete-b-index-window` | Не набраны семь индексов |
| `b-index-outside-gt-range` | Вычисленный индекс вышел за границы GT-пакета |

Причины могут сочетаться через `|`. С `--for-gt` любая неполная
или выходящая за пределы строка отклоняет подготовку кодом `4`.
Значения не обрезаются до допустимого диапазона.

Для нового GT-входа проверяется `0 < Pdyn < 99.99` нПа,
`|By|, |Bz| < 999.9` нТл, `0 ≤ B-index ≤ 2`.
Это технические пределы интерфейса, а не доказанные границы физической
точности эмпирической модели.

В успешном производном TA15-пакете флаги IMF/SW равны `1/1`:
они означают полноту требуемых OMNI-значений без **нашей** интерполяции.
Они не удостоверяют отсутствие обработки NASA и не заменяют её флаги
качества. `omni_pfn_percent_interpolated` в CSV относится к нормали
фронта при переносе NASA, а не к проценту дорисованных нами By/Bz.

#### Происхождение методов

| Источник | Что использовано | Что не следует приписывать реализации |
| --- | --- | --- |
| NASA OMNI HRO/HRO2 | Входы, единицы, UTC-метки, коды пропуска | Loader не обрабатывает сырую телеметрию спутников |
| TA15 и проверенный архив автора | Состав драйверов, контроль численного воспроизведения | Архив не доказывает точность поля относительно наблюдений |
| Boynton, TA15, справочная SPEDAS | Форма функции связи и нормировки | Выбор GSM/GSW должен быть указан отдельно |
| GEOPACK и геометрия companion GT | Направления осей и диполя, поворот | Это не новая эфемеридная модель |
| NOAA IGRF14 | Коэффициенты для диполя | Подготовка reference не добавляет внутреннее поле автоматически |
| TsyganenkoModels.jl | Изученная справочная реализация подготовки TA16, включая аберрацию и окна | Julia, `fill_gaps!` и `masked_mean` не вызываются в Loader |

Геометрия адаптирована из companion GT с сохранённым MIT notice.
Остальная оркестрация и TA15-преобразование выполняются на Python.
[История исследования](docs/ta15-omni-prototype.md) ·
[Сторонние материалы и уведомления](THIRD_PARTY_NOTICES.md)

Для этого прогона использован стандартный NASA OMNI HRO. B-index
в обоих расчётах вычислен в GSW. В сохранённых материалах этой проверки
авторский эталон есть за 2023 год; значения автора за 2026 год здесь
не получены и не подставляются. Поэтому третьего столбца в этой
таблице нет. [Архив автора TA15](https://geo.phys.spbu.ru/~tsyganenko/empirical-models/magnetic_field/ta15/)

| Вход TA15-B | Без поправки к `Vy` | С поправкой `+29,78 км/с` |
| --- | ---: | ---: |
| `Pdyn`, нПа | 1,788115 | 1,788115 |
| `By_GSW`, нТл | 2,365973 | 2,043475 |
| `Bz_GSW`, нТл | 1,851403 | 1,821723 |
| `B-index` | 0,019655 | 0,017916 |

#### Сводная проверка за 2023 год

В 2023 году сопоставлены четыре полуоткрытых интервала UTC:
20–28 марта, 12–18 июня, 12–18 октября и 28 ноября–4 декабря.
В исходной выборке было 5 002 строки с текущими флагами IMF/SW
`1/1` у автора. Протонная плотность и все три скорости HRO2
совпали с архивом на этих строках.

Формула давления с коэффициентом 1,94 × 10⁻⁶ и скалярной скоростью
HRO2 воспроизвела давление до двух десятичных знаков на всех 5 002
строках и на 1 066 дополнительных строках из тех же интервалов,
исключённых из исходной выборки. Со стандартным HRO медианное
отличие давления было около 0,090 нПа. Сопоставление плотности
и скорости объясняет это отличие.

В таблице приведены медианные абсолютные отклонения от архива на 3 458 общих строках с полными семью отсчётами, HRO2 и IGRF14.

| Режим скорости | `By_GSW`, нТл | `Bz_GSW`, нТл | B-index в GSW | Наклон, рад |
| --- | ---: | ---: | ---: | ---: |
| `as-provided` | 0,00334 | 0,00424 | 0,000198 | 0,000458 |
| `restore-aberration` | 0,20744 | 0,08611 | 0,004668 | 0,020238 |

**В проверенном архиве Цыганенко 2023 года поле и наклон
воспроизводятся с `Vy` из OMNI без добавления `+29,78 км/с`.**
Для такого воспроизведения используйте HRO2, `as-provided`
и B-index в GSW. Режим с поправкой сохранён для другой конвенции GSW.

Это вывод о численном совпадении конвенций проверенной выборки.
Он не объясняет намерения авторов и не устанавливает, какой режим
лучше описывает измеренное магнитосферное поле. Для последнего
нужна отдельная наблюдательная сверка.

Дополнительный исторический контроль с IGRF13 снизил медианное
отличие наклона до 0,0000255 рад. Рабочий преобразователь и проверенный
GT-протокол принимают IGRF14.
[Разбор численной проверки](docs/ta15-omni-prototype.md)

### Коэффициенты магнитного поля

Для IGRF, CHAOS, CM6, COV-OBS, LCS, SIFM и планет `fetch` получает
**полный выбранный набор коэффициентов**. Параметры
`--date/--start/--end` драйверов здесь не применяются.
Эпоху меняющейся модели выбирают при `prepare-gt --at` или
при экспорте снимка. Снимок фиксирован на выбранную эпоху.

#### IGRF 13 и 14

Источник — таблицы NOAA/IAGA. Канонический NPZ сохраняет коэффициенты,
эпохи, маски присутствия и вековую вариацию. Между эпохами применяется
линейная интерполяция; в прогнозном интервале —
последние коэффициенты плюс время, умноженное на SV.
SV является производной, а не ещё одним набором коэффициентов поля.

| Поколение | Допустимая десятичная эпоха в профиле |
| --- | --- |
| 13 | 1900…2025 включительно |
| 14 | 1900…2030 включительно |

Конечное число — точная эпоха `2025.0` или `2030.0`, то есть
1 января соответствующего года, а не весь последний календарный год.
Например, IGRF14 на 2030-01-01 допустим, на 2030-06-01 — уже нет.

Для UTC используется календарная доля года с учётом високосного года,
секунд и микросекунд. Выход за интервал не вызывает экстраполяцию.
Нормировка — Schmidt semi-normalised, опорный радиус — 6371,2 км.
[Формат IGRF](docs/formats/igrf-v1.md)

#### CHAOS и остальные земные модели

| Профиль | Выбираемый компонент | Время и ограничения |
| --- | --- | --- |
| CHAOS 7.18/8.5 | `core` или `static` | Core — B-сплайн порядка 6, степени 1…20; static — 21…185 |
| CM6 | `core`, `static` | Core 1…18, static 14…120: степени перекрываются, полного автоматического суммирования нет |
| COV-OBS.x2 | `internal` | Внутреннее среднее, 1840…2020; внешние узлы сплайна не расширяют научный срок |
| LCS-1 | `static` | Исходные степени 1…185; первые степени не отбрасываются как у карты аномалий |
| SIFM final-01t_15 | `core`, `static` | Core 1…13, линейный закон; static 14…70 |

Для CHAOS/COV-OBS UTC и десятичный год связываются шкалой
365,25 суток от 2000-01-01. Это **не календарная шкала IGRF**.
Для меняющихся CM6/SIFM допустим только родной десятичный год источника:
однозначное соответствие UTC не выдумывается. В GT требуется также
явный `coefficient_epoch`; дата контекста симуляции остаётся
отдельным выбором исследователя.

#### Планеты и Ганимед

Имена `--model` и ограничения:

| Имя | Тело | Степени источника → используемые GT | Опорный радиус, км |
| --- | --- | --- | ---: |
| `jrm09` | Юпитер | 1…20 → 1…10 | 71492 |
| `jrm33` | Юпитер | 1…30 → 1…18 | 71492 |
| `cassini11` | Сатурн | 1…12 → 1…11 | 60268 |
| `cassini11plus` | Сатурн | 1…14 → 1…14 | 60268 |
| `q3` | Уран | 1…3 → 1…2 | 25600 |
| `o8` | Нептун | 1…8 → 1…3 | 24765 |
| `mbf_a_n` | Меркурий | 1…3 → 1…3 | 2440 |
| `langlais2019` | Марс | 1…134 → 1…134 | 3393,5 |
| `magmodel4` | Ганимед | 1…2 → 1…2 | 2631,2 |

JRM09/JRM33 получаются из NASA PDS, Langlais2019 — из авторской
поставки Zenodo. Остальные шесть профилей загружают закреплённые
коэффициенты из архива GT, а не выдают их за свежий авторский выпуск.
Полные исходные байты и степени сохраняются; в GT передаётся
разрешённый диапазон. Отдельный внешний диполь JRM33 не прибавляется
к внутреннему полю.

#### Форматы экспорта и числовая безопасность

Основной путь: `raw → canonical NPZ → prepare-gt → input.npz`.
NPZ содержит численные массивы, читаемые с `allow_pickle=False`.
`export --target canonical` создаёт отдельный bundle; для временных
моделей `--at` выбирает снимок.

`export --target gt-legacy` — специальный выход для старого читателя
коэффициентов GT с объектным NPY. Его не нужно использовать для
публичного companion API. Loader детерминированно создаёт и
проверяет собственные байты legacy-выхода; произвольный входной
pickle/объектный NPY не является поддержанным форматом конвертации.
Переименование расширения файла не меняет его схему.

### Ионосферные модели DIFI-6 и CM6 MIO

Эти модели не сводятся к одному статическому столбцу коэффициентов
Гаусса. Loader сохраняет независимые primary/induced Fourier-тензоры
и сезонную/суточную зависимость. Для GT используется отдельный класс
`IonosphericMIO`; обычный Gauss/legacy-экспорт отклоняется.

### Генерация турбулентности JF12

Для JF12 Loader генерирует безразмерный периодический векторный куб
по явному рецепту. Он не скачивается с сайта. Seed, сетка, длина ящика,
диапазон длин волн и спектральный показатель задаются пользователем.
Алгоритм `gt-randomstate-v1` сохраняет порядок случайных выборок
исходного генератора GT.

Сначала оцените ресурсы, затем выполните генерацию с тем же рецептом:

### Кэш, offline и локальные данные

#### Что означают режимы происхождения

| `mode` | Что фактически произошло |
| --- | --- |
| `network` | Исходные байты получены сетевым запросом в этой операции |
| `validated_cache` | Прочитан и заново проверен ещё пригодный кэш |
| `offline_replay` | Явно запрошен повтор без сети по сохранённым байтам |
| `local_import` | Пользователь явно передал локальный исходник |

У разных исходников одного пакета режимы могут различаться. Например,
T96 получает HRO2 из сети, а ранее скачанный OMNI2 — из кэша.
Общее `mode=network` в результате не означает, что каждый файл
получен заново: смотрите все `source_records`. Для TA15 в ответе
это `omni_sources` и `igrf14_source`; внутри bundle записи есть
также в метаданных происхождения.

Время `retrieved_at` сохраняется из первоначального получения.
Offline-повтор не делает источник «свежим». Для локального импорта
известно время импорта, но не доказанное время скачивания поставщика.
Для шести планетарных архивных профилей научное происхождение
`gt_archive` отдельно от технического канала загрузки.

#### Сетевой бюджет и политика CelesTrak

`--timeout` задаёт бюджет одной операции получения источника,
не всей цепочки из нескольких файлов, проверок и расчёта GT.
У обычного `fetch` значение по умолчанию — 30 секунд; у
`derive-ta15` — 120. Верхний предел — 300 секунд.
Непрерываемый системный DNS-вызов ОС не является жёстко
прерываемым таймером Python.

Транспорт проверяет HTTPS, длину ответа и ограничения размера.
В новом пути нет неявных повторов или подмены источника при ошибке.
Если ответ оборван, частичные байты не становятся готовым результатом.
Обычный кэш имеет TTL три часа; просроченный источник не подставляется
автоматически вместо отказавшей сети.

Для CelesTrak действуют отдельные ограничения частоты:
повторный запрос одного URL ограничивается трёхчасовым интервалом,
при ошибках действует сохранённый cooldown/Retry-After.
Сообщение содержит допустимое время следующей попытки.
Не обходите этот интервал созданием новых папок кэша.
При нескольких потребителях используйте согласованный общий кэш;
разные ПК не координируются одним локальным lock.
[Точный контракт транспорта и CelesTrak](docs/sources/cache-and-celestrak.md)



### Если команда не сработала

Сначала сохраните полный JSON и код завершения. Отделяйте
неполученный файл от файла, который получен, но отвергнут проверкой.

| Сообщение или симптом | Что установлено | Что проверить |
| --- | --- | --- |
| `HTTP retrieval failed`, TLS EOF | Транспорт не завершил получение | Тот же URL независимым клиентом; DNS, маршрут, VPN/прокси, доступность источника |
| `Truncated or inconsistent Content-Length` | Ответ не соответствует обещанной длине | Полноту передачи; отдельную повторную попытку, когда она разрешена политикой |
| `HTTP 404` | По адресу нет требуемого файла | Версию, выпуск, год; не подменять другим набором |
| `CacheMiss` в offline | Нет пригодной сохранённой записи | Тот ли cache root и был ли успешный запрос нужного источника |
| `Missing…`, `incomplete…window` | Не хватает требуемых данных | Покрытие, коды заполнения, предысторию, выбранный Dst |
| `Input file integrity failed` | Байты отличаются от паспорта | Исходную целую копию; не исправлять паспорт под повреждённый файл |
| `Date outside…coverage` | Дата вне допустимого входа | Начало/исключённый конец драйверов, точную эпоху снимка |
| Неизвестный аргумент GT `input_file` | Установлен другой интерфейс GT | Версию companion и Python, которым запущен расчёт |
| DLL заблокирована, импорт pymsis не удался | Не загрузилась нативная зависимость | Политику ПК и поддержанное окружение; на контрольном ПК использовался WSL |
| Файл есть в Linux, но `Copy-Item` его не видит | Возможна ошибка пути/длины Windows | Фактический путь из JSON, вложенный bundle, WSL-синтаксис, короткий рабочий каталог |

Одна TLS-ошибка не доказывает, что виноват сервер, VPN или Loader.
Сравнение требует одинакового URL, близкого времени, фиксированного
маршрута и независимого клиента. Успех без VPN после отказа с VPN
подтверждает различие наблюдённых маршрутов, но не гарантирует
постоянной доступности сайта.

Независимая проверка загрузки в PowerShell, на примере часового OMNI:

#### Красный NativeCommandError при успешном результате

В Windows PowerShell 5.1 запись нативной программы в stderr при захвате stdout
может отображаться красным как NativeCommandError. Сообщение
`Preparing source: omni` — сообщение о ходе получения, не отказ Loader.
На снимке пользователя режим был validated_cache, программа вернула строки
T89/T96: это использование проверенного кэша, а не доказательство нового GET.
Реальный результат оценивают по коду завершения и ok в JSON.
Помощник из раздела 2.2 читает потоки раздельно и сохраняет оба. Подавлять все
ошибки `$ErrorActionPreference = 'SilentlyContinue'` для этого не нужно.

#### Где отказ ожидается

| Сценарий | Правильное поведение |
| --- | --- |
| Дата 30 февраля или неподдержанное поколение IGRF | Код `2`, исправить запрос |
| Offline с пустым кэшем | Код `3`, без скрытого обращения к сети |
| Неполное семиточечное TA15-окно с `--for-gt` | Код `4`, без частичного GT-пакета |
| Для T96 пропущен именно выбранный час Dst | Код `4`, без поиска более далёкого часа |
| Изменён байт подготовленного `input.npz` | Отказ Loader и GT, без подмены встроенными данными |
| Дата равна исключённому концу пакета | Отказ GT; прежнее состояние не должно измениться |
| T96 HRO/HRO2 с попыткой старого `gt-npy` | Отказ запроса, нужен `prepare-gt` |
| JF12 `grid=512` | Отказ до выделения большого куба |

Проверяйте порчу только на новой копии пакета; целый контрольный вход
должен продолжать проходить. [Команды и результаты отрицательных проверок](testing.md)

### Архитектура и Python API

#### Где находится логика

| Каталог/модуль | Ответственность |
| --- | --- |
| `cli.py`, `cli_commands.py` | Разбор команд и единый ответ CLI |
| `*_requests.py` | Проверка параметров и нормализация запроса |
| `sources/`, `*_profiles.py` | Источники, закреплённые версии, имена и свойства поставок |
| `storage/` | HTTPS, лимиты, кэш, блокировки и запись |
| `parsers/` | Синтаксис файлов и исходные столбцы |
| `converters/` | Численные преобразования |
| `services/` | Последовательность получения, преобразования и сборки результата |
| `validation/` | Проверка структур, массивов, покрытий, хешей и связей |
| `integrations/` | Явный протокол GT, подготовка и проверка входа |
| `workers/msis.py` | Изолированный вызов pymsis |
| `compat/` | Сохранённый интерфейс прежнего аддона |

Например, для T96 политика Dst находится в
[`converters/t96_hro.py`](src/gtdataloader/converters/t96_hro.py),
сборка источников — в
[`services/t96_hro.py`](src/gtdataloader/services/t96_hro.py),
контракт потребителя — в
[`integrations/gt_t96_hro.py`](src/gtdataloader/integrations/gt_t96_hro.py).
Для TA15 геометрия, функция связи и оркестрация также разделены.
Изменение научного правила требует изменения его версии и проверок,
а не редактирования уже готового массива.
[Карта архитектуры](docs/architecture.md)

#### Пример Python API для T96

Этот код выполняется в окружении Loader; GT не импортируется.
Он скачивает/повторно использует данные, выбирает одну фактическую
строку и создаёт проверенный вход GT.

```python
from pathlib import Path
from gtdataloader import api

root = Path("api-run").resolve()
request = api.T96HRORequest(
    dataset="hro2",
    start="2023-10-15T02:00:00Z", end="2023-10-15T03:00:00Z",
    cache_dir=root / "cache", output_dir=root / "data", timeout=180,
)
result = api.fetch(request)
selected = api.select_inputs(result["bundle"], "T96", "2023-10-15T02:35:00Z")
print(selected["values"])  # t96 и выбранная метка dst_time
handoff = api.prepare_gt(result["bundle"], root / "gt", model="T96")
assert api.validate_gt_input(handoff["gt_input_file"])["passed"]
print(handoff["gt_input_file"])
```

Основные типы запросов: `FetchRequest`, `T96HRORequest`,
`IGRFRequest`, `CHAOSRequest`, `EarthModelRequest`,
`PlanetaryRequest`, `MIORequest`, `JF12Request`.
Функции: `fetch`, `convert`, `export`, `inspect`, `validate`,
`select_inputs`, `select_coefficients`, `select_mio_coefficients`,
`generate`, `estimate_jf12`, `prepare_gt`, `validate_gt_input`.
Сигнатуры экспортированы в [api.py](src/gtdataloader/api.py).

`derive-ta15` предоставлен отдельной CLI-командой; его реализация —
[`services/ta15_omni.py`](src/gtdataloader/services/ta15_omni.py).
Вызов внутренней функции сервиса не следует считать отдельным
стабильным публичным API.

Исторические `download_tsyganenko_inputs`, `download_ta15_inputs`,
`download_atmosphere_inputs`, `load_inputs`, `load_ta15_inputs`,
`load_atmosphere_inputs` сохранены в `gtdataloader.api` и
`gtdataloader.compat.fetcher`. Они нужны для прежнего кода;
новые примеры используют явные запросы и проверяемые пакеты.
[Совместимость](docs/migration.md) · [Происхождение](provenance.json)

### Ответы на частые вопросы

**OMNI2 — это HRO2 или modified OMNI?** Нет. OMNI2 здесь — часовой
продукт `low_res_omni`; HRO2 — пятиминутный `high_res_omni/modified`.
У них разное разрешение и назначение.
[Сравнение продуктов и моделей](#какой-продукт-выбрать-для-конкретной-модели)

**Я запросил T96 HRO2, а вижу OMNI2. Это ошибка?** Это предусмотренная
схема: три величины берутся из HRO2, четвёртая — Dst — из OMNI2.
Оба исходника получает сама команда; проверяйте `source_records`
и `dst_time`.
[Почему загружаются два набора](#почему-при-запросе-hro-скачивается-omni2)

**Нужно самому скачать Dst перед сетевым T96?** Нет. Это делает
`fetch`. Только при явном локальном `convert` пользователь
предоставляет каталог с обоими типами исходников.

**Loader сам скачивает T15 из OMNI?** Да: `derive-ta15 --omni-dataset
hro|hro2` получает OMNI и IGRF14, вычисляет входы и с `--for-gt`
создаёт bundle. Ручное скачивание требуется только при выбранном
локальном режиме или как отдельный способ диагностики.

**Что делает `fetch --source ta15`?** Скачивает готовые авторские
драйверы. Это сохранённая альтернативная команда, не псевдоним
нового NASA-преобразователя.

**Нужно выбрать четыре числа или четыре команды?** У T96 и T15B по
четыре физических драйвера, но они различаются по составу. Четыре
сочетания TA15 — выбор из двух продуктов и двух режимов скорости.
Для одной работы выбирают нужное сочетание; проходить все четыре
обязательно только для соответствующего сравнительного теста.

**Поправка 29,78 влияет на давление?** Нет: давление использует
исходную скалярную скорость. В GSW-варианте меняются направление,
поле, наклон и обычно B-index.

**Почему нельзя просто склеить HRO и OMNI2?** Нужны согласованные
единицы, координаты, метки и явное правило присоединения. Для T96
такой алгоритм реализован с сохранением `dst_time`; для TA15
часовой OMNI2 не заменяет пятиминутную предысторию.

**Почему скачивается целый год ради часа?** Реализованный источник —
годовой ASCII-файл NASA. Loader сохраняет его целиком для происхождения,
а численные драйверы формирует на запрошенный интервал.

**Где интерфейс программы?** Текущая поставка — CLI и Python API.
Открывающиеся папки и CSV — данные и результаты расчётов, не
графическое окно приложения.

**Можно ли передать один файл физику?** Для GT передаётся вся папка
подготовленного входа, а не только паспорт или NPZ. Программный
код Loader и научные исходники распространяются отдельно; лицензия
репозитория не заменяет условия поставщиков данных.
[Уведомления](THIRD_PARTY_NOTICES.md)

<a id="flags"></a>

## Глава 10. Справочник команд и флагов

[Допустимые сочетания источника, модели и компонента](docs/cli-reference.md#сочетания-источника-и-модели).


### Корневые флаги


| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `(корень)` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `(корень)` | `--json` | Без значения; по умолчанию `false` | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `(корень)` | `--version` | Без значения | Напечатать версию Loader и завершиться | Обязателен: Нет. Текст, не JSON. |


### fetch


Получает исходники и сразу строит проверенный Loader bundle. По умолчанию сеть разрешена; --offline и явный local-import меняют режим.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `fetch` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `fetch` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `fetch` | `--source` | `omni`, `ta15`, `celestrak`, `igrf`, `chaos`, `cm6`, `cov-obs`, `lcs`, `sifm`, `planetary`, `difi`; по умолчанию не задано | Профиль исходников | Обязателен: Да. Модель, компонент и точная версия выбираются только в допустимых сочетаниях ниже. |
| `fetch` | `--model` | `строка/путь`; по умолчанию не задано | Выбор модели; для fetch/convert повторяется отдельным --model | Обязателен: Нет. Допустимые сочетания — в таблице источников ниже. |
| `fetch` | `--generation` | `13`, `14`; по умолчанию не задано | Поколение IGRF, обязательное для --source igrf | Обязателен: Нет. Не номер версии программы. |
| `fetch` | `--model-version` | `7.18`, `8.5`, `6`; по умолчанию не задано | Точная версия CHAOS 7.18/8.5 или DIFI 6; допустима CM6 ionosphere 6 | Обязателен: Нет. Не относится к прочим источникам. |
| `fetch` | `--component` | `core`, `static`, `internal`, `ionosphere`; по умолчанию не задано | core/static/internal/ionosphere в зависимости от источника | Обязателен: Нет. Нельзя произвольно смешивать с моделью. |
| `fetch` | `--date` | `строка/путь`; по умолчанию не задано | UTC-день YYYY-MM-DD целиком, от 00:00 до следующего дня | Обязателен: Нет. Нельзя совмещать с --start/--end. |
| `fetch` | `--start` | `строка/путь`; по умолчанию не задано | Начало UTC включительно | Обязателен: Нет. Вместе требуется --end. Граница часа или пяти минут зависит от профиля. |
| `fetch` | `--end` | `строка/путь`; по умолчанию не задано | Конец UTC исключительно | Обязателен: Нет. Вместе требуется --start; конец позже начала. Данные ровно на end не включаются. |
| `fetch` | `--output-dir` | `строка/путь`; по умолчанию `gtdataloader-data` | Родительский каталог результата | Обязателен: Нет. Команда создаёт уникальный bundle/пакет; не редактируйте его паспорт. |
| `fetch` | `--allow-provider-interpolation` | Без значения; по умолчанию `false` | Только готовый архив --source ta15: принять флаг качества 2 вместо строгого отказа | Обязателен: Нет. Не включает заполнение пропусков нашего derive-ta15. |
| `fetch` | `--strict-observed-window` | Без значения; по умолчанию `false` | Только CelesTrak: требовать наблюдательные данные на всём окне и на предыстории; прогнозные/промежуточные участки не принимать | Необязательный параметр. |
| `fetch` | `--dataset` | `auto`, `all`, `recent`; по умолчанию `auto` | Только CelesTrak: auto выбирает годный набор, all — полный CSV, recent — recent CSV | Обязателен: Нет. Это не выбор OMNI. |
| `fetch` | `--omni-dataset` | `omni2`, `hro`, `hro2`; по умолчанию не задано | Выбор продукта NASA, а не режима GSW | Обязателен: Нет. fetch/convert: omni2 (часовой), hro/hro2 (5 минут, только T96). derive-ta15: hro/hro2. |
| `fetch` | `--timeout` | `число`; по умолчанию `30` | Общий HTTP-бюджет для одного исходного файла, секунды; конечное число 0 < t <= 300 | Обязателен: Нет. Для нескольких файлов бюджет применяется отдельно. |
| `fetch` | `--cache-dir` | `строка/путь`; по умолчанию не задано | Каталог проверяемого кэша исходников | Обязателен: Нет. Новый пустой путь нужен для независимой холодной загрузки. |
| `fetch` | `--input-dir` | `строка/путь`; по умолчанию не задано | Явно импортировать локальные исходники вместо сети | Обязателен: Нет. Для T96 HRO/HRO2 каталог содержит и omni_5minYYYY.asc, и omni2_YYYY.dat. |
| `fetch` | `--offline` | Без значения; по умолчанию `false` | Запретить сеть: использовать только существующий проверенный кэш | Обязателен: Нет. Отсутствие записи — код 3. |
| `fetch` | `--canonical-only` | Без значения; по умолчанию `false` | Для обычных драйверных fetch пропустить создание старых GT-файлов, сохранив canonical | Обязателен: Нет. HRO и коэффициентные профили и так используют canonical. |


### convert


Тот же профиль преобразования для явно переданных локальных исходников; без сетевого получения.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `convert` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `convert` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `convert` | `--source` | `omni`, `ta15`, `celestrak`, `igrf`, `chaos`, `cm6`, `cov-obs`, `lcs`, `sifm`, `planetary`, `difi`; по умолчанию не задано | Профиль исходников | Обязателен: Да. Модель, компонент и точная версия выбираются только в допустимых сочетаниях ниже. |
| `convert` | `--model` | `строка/путь`; по умолчанию не задано | Выбор модели; для fetch/convert повторяется отдельным --model | Обязателен: Нет. Допустимые сочетания — в таблице источников ниже. |
| `convert` | `--generation` | `13`, `14`; по умолчанию не задано | Поколение IGRF, обязательное для --source igrf | Обязателен: Нет. Не номер версии программы. |
| `convert` | `--model-version` | `7.18`, `8.5`, `6`; по умолчанию не задано | Точная версия CHAOS 7.18/8.5 или DIFI 6; допустима CM6 ionosphere 6 | Обязателен: Нет. Не относится к прочим источникам. |
| `convert` | `--component` | `core`, `static`, `internal`, `ionosphere`; по умолчанию не задано | core/static/internal/ionosphere в зависимости от источника | Обязателен: Нет. Нельзя произвольно смешивать с моделью. |
| `convert` | `--date` | `строка/путь`; по умолчанию не задано | UTC-день YYYY-MM-DD целиком, от 00:00 до следующего дня | Обязателен: Нет. Нельзя совмещать с --start/--end. |
| `convert` | `--start` | `строка/путь`; по умолчанию не задано | Начало UTC включительно | Обязателен: Нет. Вместе требуется --end. Граница часа или пяти минут зависит от профиля. |
| `convert` | `--end` | `строка/путь`; по умолчанию не задано | Конец UTC исключительно | Обязателен: Нет. Вместе требуется --start; конец позже начала. Данные ровно на end не включаются. |
| `convert` | `--output-dir` | `строка/путь`; по умолчанию `gtdataloader-data` | Родительский каталог результата | Обязателен: Нет. Команда создаёт уникальный bundle/пакет; не редактируйте его паспорт. |
| `convert` | `--allow-provider-interpolation` | Без значения; по умолчанию `false` | Только готовый архив --source ta15: принять флаг качества 2 вместо строгого отказа | Обязателен: Нет. Не включает заполнение пропусков нашего derive-ta15. |
| `convert` | `--strict-observed-window` | Без значения; по умолчанию `false` | Только CelesTrak: требовать наблюдательные данные на всём окне и на предыстории; прогнозные/промежуточные участки не принимать | Необязательный параметр. |
| `convert` | `--dataset` | `auto`, `all`, `recent`; по умолчанию `auto` | Только CelesTrak: auto выбирает годный набор, all — полный CSV, recent — recent CSV | Обязателен: Нет. Это не выбор OMNI. |
| `convert` | `--omni-dataset` | `omni2`, `hro`, `hro2`; по умолчанию не задано | Выбор продукта NASA, а не режима GSW | Обязателен: Нет. fetch/convert: omni2 (часовой), hro/hro2 (5 минут, только T96). derive-ta15: hro/hro2. |
| `convert` | `--timeout` | `число`; по умолчанию `30` | Общий HTTP-бюджет для одного исходного файла, секунды; конечное число 0 < t <= 300 | Обязателен: Нет. Для нескольких файлов бюджет применяется отдельно. |
| `convert` | `--input` | `строка/путь`; по умолчанию не задано | Локальный исходный файл или каталог файлов профиля | Обязателен: Да. Сеть при convert не используется. |
| `convert` | `--format` | `canonical`, `gt-npy`; по умолчанию не задано | Для convert: canonical или старый gt-npy | Обязателен: Нет. Профиль может запрещать gt-npy; для HRO/HRO2 и коэффициентов используйте canonical и prepare-gt. |


### derive-ta15


Самостоятельный расчёт TA15-B из NASA OMNI. Должен быть выбран ровно один режим: --omni (локальный) или --omni-dataset (получение/кэш).

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `derive-ta15` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `derive-ta15` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `derive-ta15` | `--omni` | `строка/путь`; по умолчанию не задано | Путь к локальному пятиминутному ASCII OMNI; повторите флаг для нескольких годовых файлов | Обязателен: Нет. Вместе нужен --igrf14. |
| `derive-ta15` | `--omni-dataset` | `hro`, `hro2`; по умолчанию не задано | Сетевой режим: hro — обычный каталог NASA; hro2 — modified/ | Обязателен: Нет. Взаимоисключается с --omni; один из двух режимов обязателен. |
| `derive-ta15` | `--igrf14` | `строка/путь`; по умолчанию не задано | Локальная таблица igrf14coeffs.txt для геометрии GSW | Обязателен: Нет. При загрузке по --omni-dataset без этого флага скачивается NOAA IGRF14. |
| `derive-ta15` | `--cache-dir` | `строка/путь`; по умолчанию не задано | Каталог проверяемого кэша исходников | Обязателен: Нет. Новый пустой путь нужен для независимой холодной загрузки. |
| `derive-ta15` | `--offline` | Без значения; по умолчанию `false` | Запретить сеть: использовать только существующий проверенный кэш | Обязателен: Нет. Отсутствие записи — код 3. |
| `derive-ta15` | `--timeout` | `число`; по умолчанию не задано | Общий HTTP-бюджет для одного исходного файла, секунды; конечное число 0 < t <= 300 | Обязателен: Нет. Для нескольких файлов бюджет применяется отдельно. Без флага — 120 с. |
| `derive-ta15` | `--start` | `строка/путь`; по умолчанию не задано | Начало UTC включительно | Обязателен: Да. Вместе требуется --end. Граница часа или пяти минут зависит от профиля. |
| `derive-ta15` | `--end` | `строка/путь`; по умолчанию не задано | Конец UTC исключительно | Обязателен: Да. Вместе требуется --start; конец позже начала. Данные ровно на end не включаются. |
| `derive-ta15` | `--gsw-velocity` | `as-provided`, `restore-aberration`; по умолчанию не задано | as-provided — Vy из OMNI; restore-aberration — добавить +29.78 км/с к Vy перед построением GSW | Обязателен: Да. Выбор явный, автоматического угадывания нет. |
| `derive-ta15` | `--b-index-frame` | `gsm`, `gsw`; по умолчанию не задано | Система компонент By/Bz для мгновенного B-index | Обязателен: Да. gsw — совместимый с текущим GT путь; gsm — диагностическая альтернатива, --for-gt отклоняется. |
| `derive-ta15` | `--for-gt` | Без значения; по умолчанию `false` | Помимо диагностики создать полный bundle T15B для prepare-gt | Обязателен: Нет. Требуются GSW B-index и полные допустимые строки/предыстория. |
| `derive-ta15` | `--output-dir` | `строка/путь`; по умолчанию `gtdataloader-data` | Родительский каталог результата | Обязателен: Нет. Команда создаёт уникальный bundle/пакет; не редактируйте его паспорт. |


### generate


Генерация сетки JF12. Параметры размеров — в кпк, бюджеты — в МиБ.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `generate` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `generate` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `generate` | `--model` | `jf12`; по умолчанию не задано | Выбор модели; для fetch/convert повторяется отдельным --model | Обязателен: Да. Допустимые сочетания — в таблице источников ниже. |
| `generate` | `--algorithm` | `gt-randomstate-v1`; по умолчанию не задано | Идентификатор воспроизводимого алгоритма генерации, привязанного к NumPy RandomState | Обязателен: Да.  |
| `generate` | `--seed` | `целое`; по умолчанию не задано | Целое 0..4294967295 | Обязателен: Да. Одинаковые seed и параметры дают одну и ту же реализацию алгоритма. |
| `generate` | `--grid` | `целое`; по умолчанию не задано | Число узлов на ось | Обязателен: Да. Степень двойки; планировщик допускает 4..8192, реальная генерация этой версии — не более 128 и в пределах бюджета. |
| `generate` | `--box-size` | `число`; по умолчанию не задано | Длина периодического куба, кпк, положительная | Обязателен: Да.  |
| `generate` | `--l-min` | `число`; по умолчанию не задано | Минимальная длина волны, кпк: не меньше 2*box-size/grid и не больше l-max | Обязателен: Да.  |
| `generate` | `--l-max` | `число`; по умолчанию не задано | Максимальная длина волны, кпк: l-min <= l-max <= box-size | Обязателен: Да.  |
| `generate` | `--spectral-index` | `число`; по умолчанию не задано | Показатель одномерного спектра энергии s, 0 < s < 4; степень дисперсии Fourier-мод равна -(s+2) | Обязателен: Да.  |
| `generate` | `--max-memory-mib` | `целое`; по умолчанию `512` | Бюджет консервативной оценки пиковой памяти, МиБ; целое 1..16384 | Обязателен: Нет. Не отменяет предельный grid. |
| `generate` | `--max-disk-mib` | `целое`; по умолчанию `256` | Бюджет оценки сохраняемых файлов, МиБ; целое 1..16384 | Обязателен: Нет. Также действует общий предел размера файла. |
| `generate` | `--output-dir` | `строка/путь`; по умолчанию `gtdataloader-data` | Родительский каталог результата | Обязателен: Нет. Команда создаёт уникальный bundle/пакет; не редактируйте его паспорт. |
| `generate` | `--dry-run` | Без значения; по умолчанию `false` | Только оценка ресурсов и допустимости; не запускает RNG, не выделяет сетку и не создаёт файлы результата | Необязательный параметр. |


### prepare-gt


Создаёт отдельный manifest-bound пакет для публичного потребителя GT. Схема берётся из bundle; модель указывается, если в нём несколько моделей.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `prepare-gt` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `prepare-gt` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `prepare-gt` | `--bundle` | `строка/путь`; по умолчанию не задано | Путь к каталогу Loader bundle с manifest.json | Обязателен: Да. Это не gt-input.json. |
| `prepare-gt` | `--model` | `строка/путь`; по умолчанию не задано | Выбор модели; для fetch/convert повторяется отдельным --model | Обязателен: Нет. Допустимые сочетания — в таблице источников ниже. |
| `prepare-gt` | `--at` | `строка/путь`; по умолчанию не задано | Эпоха изменяющихся коэффициентов: точный UTC ISO 8601 или десятичный год; не применяется к драйверам/MIO/JF12 | Необязательный параметр. |
| `prepare-gt` | `--purpose` | `model`, `earth-reference`; по умолчанию `model` | model — обычный вход соответствующей модели; earth-reference — IGRF-опора геометрии для Tsyganenko/MIO | Необязательный параметр. |
| `prepare-gt` | `--output-dir` | `строка/путь`; по умолчанию `gtdataloader-data` | Родительский каталог результата | Обязателен: Нет. Команда создаёт уникальный bundle/пакет; не редактируйте его паспорт. |


### validate-gt


Проверяет весь пакет внешнего входа GT и исходный bundle. GT и расчёт поля для этой проверки не нужны.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `validate-gt` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `validate-gt` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `validate-gt` | `--input` | `строка/путь`; по умолчанию не задано | Путь к gt-input.json, а не к input.npz и не к Loader manifest.json | Обязателен: Да.  |


### export


Создаёт новый bundle нужного формата; исходный пакет не редактируется. Это не prepare-gt: паспорт gt-input.json формируется отдельной командой.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `export` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `export` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `export` | `--bundle` | `строка/путь`; по умолчанию не задано | Путь к каталогу Loader bundle с manifest.json | Обязателен: Да. Это не gt-input.json. |
| `export` | `--target` | `gt`, `canonical`, `gt-legacy`, `gt-mat`; по умолчанию не задано | Явный формат нового экспорта | Обязателен: Нет. canonical — числовой bundle; gt — старый формат семейства; gt-legacy — явные исторические Gauss NPY; gt-mat — JF12 MAT с extra mat. См. матрицу форматов. |
| `export` | `--at` | `строка/путь`; по умолчанию не задано | Эпоха изменяющихся коэффициентов: точный UTC ISO 8601 или десятичный год; не применяется к драйверам/MIO/JF12 | Необязательный параметр. |
| `export` | `--output-dir` | `строка/путь`; по умолчанию `gtdataloader-data` | Родительский каталог результата | Обязателен: Нет. Команда создаёт уникальный bundle/пакет; не редактируйте его паспорт. |


### validate


Проверяет размеры, SHA256, связанные файлы, схему и доступные числовые ограничения. Успех не является независимой научной сертификацией.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `validate` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `validate` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `validate` | `--bundle` | `строка/путь`; по умолчанию не задано | Путь к каталогу Loader bundle с manifest.json | Обязателен: Да. Это не gt-input.json. |


### inspect


Выполняет проверку и показывает метаданные/первые строки, не меняя исходный bundle.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `inspect` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `inspect` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |
| `inspect` | `--bundle` | `строка/путь`; по умолчанию не задано | Путь к каталогу Loader bundle с manifest.json | Обязателен: Да. Это не gt-input.json. |
| `inspect` | `--rows` | `целое`; по умолчанию `5` | Число первых строк/коэффициентов для просмотра, целое 0..1000 | Обязателен: Нет. 0 — только метаданные; не означает все строки. |


### catalog


Показывает записи установленной версии. Сеть и скачивание научных данных для каталога не нужны.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| `catalog` | `-h`, `--help` | Без значения | Показать справку и завершиться без выполнения операции | Обязателен: Нет. Текст, не JSON. |
| `catalog` | `--json` | Без значения; унаследован корневой выбор | JSON-ответ в stdout; диагностика отдельно в stderr | Обязателен: Нет. Код завершения проверяется отдельно. |


### Дополнительные ограничения, которых недостаточно выразить choices


| Случай | Правило |
| --- | --- |
| `derive-ta15 --omni ...` | `--igrf14` обязателен; --cache-dir/--offline/--timeout не применяются к локальному режиму |
| `derive-ta15 --omni-dataset ...` | NOAA IGRF14 скачивается при отсутствии --igrf14; кэш по умолчанию в output-dir; предысторию запрашивает программа |
| `derive-ta15 --for-gt` | Только --b-index-frame gsw; неполная строка/предыстория вызывает отказ, а не молчаливое восстановление |
| `fetch --input-dir` | Явный local_import без сети; не выдаётся за режим network; не совмещать с --offline |
| Не указан --cache-dir | Драйверный fetch обычно использует output-dir/.source-cache, коэффициентные профили — output-dir/.cache; задавайте путь явно для воспроизводимости |
| CelesTrak | Минимальный интервал повторных запросов одного URL — 3 часа; журнал интервала отдельный от кэша данных, новый cache-dir не отменяет интервал |
| Неточное время | Не выполняется произвольный resample или интерполяция Dst; HRO/T96 выбирает ближайшую часовую метку с ранним часом при равенстве расстояний |
| Окно T96 | Для 15:00..15:30 Dst 15:00; для 15:35..15:55 Dst 16:00; нужен и следующий час исходного OMNI2 |
| Границы / пропуски | Вне покрытия, пропущенное значение или некорректная единица не заменяются произвольным числом |


### Что означает export --target


| Семейство | Без --target | canonical | gt / gt-legacy / gt-mat | Рекомендуемая передача GT |
| --- | --- | --- | --- | --- |
| Часовые драйверы / архив TA15 / атмосферные входы | gt | Нет: текущий export поддерживает только gt; canonical создаётся fetch/convert | gt — старые NPY/CSV семейства; gt-legacy/gt-mat не подходят | prepare-gt |
| T96 HRO/HRO2 | Старый формат gt запрещён | Нет: canonical уже создаётся fetch/convert | Старый почасовой gt-npy запрещён | prepare-gt |
| IGRF / CHAOS / Earth / planetary | canonical | Да | Исторический Gauss NPY — явный gt-legacy; изменяющимся моделям нужна --at; обычный gt запрещён | prepare-gt [--at] |
| MIO | canonical | Да | Все обычные Gauss/legacy/date экспорты запрещены | prepare-gt → IonosphericMIO |
| JF12 | canonical | Да | gt/gt-mat — MAT, нужен extra mat; gt-legacy и --at запрещены | prepare-gt → JF12mod |

Канонические NPZ читаются с `numpy.load(..., allow_pickle=False)`.
Старые Gauss NPY могут содержать object/pickle: не используйте для них обычный
непроверенный `allow_pickle=True`. Новому GT передавайте паспорт prepare-gt.
Для выбранного профиля точные правила также описаны [в форматах](formats).


### Ответы, потоки и коды завершения


При `--json` stdout содержит один объект
`{"schema":"gtdataloader-cli-v1","operation":"...","ok":true,"result":{...}}`.
При отказе `ok=false`, есть `error.kind/message/code`, иногда `error.cause`.
Диагностика stderr может появляться **и при успехе**. Успех определяют реальный
код 0 и ok=true. Из Windows PowerShell 5.1 удобно запускать примеры через
[Invoke-GTDataLoader.ps1](powershell/Invoke-GTDataLoader.ps1).

| Код современного CLI | Значение | Пример |
| --- | --- | --- |
| 0 | Операция завершена | Bundle проверен |
| 2 | Некорректный запрос / неподдерживаемый режим | Несуществующая дата, поколение 15, grid 512 |
| 3 | Получение источника / отсутствие offline-кэша / транспорт | TLS EOF, тайм-аут, cache miss |
| 4 | Некорректные или неполные данные / нарушение целостности | Изменён input.npz, недопустимая строка |
| 5 | Окружение / ввод-вывод / необходимая optional-зависимость | Нет прав записи или нужного extra |


### Старый интерфейс без подкоманды


Оставлен для совместимости: `python -m gtdataloader --start ... --end ...
--model 96 --output-dir ...`. Это **отдельный интерфейс**, без современного
JSON-envelope и без выбора HRO/HRO2. Не добавляйте к нему --json:
он переключает маршрутизацию на современный парсер.

| Команда | Флаг | Доступные значения | Короткое описание (что делает) | Что означает (подробно) |
| --- | --- | --- | --- | --- |
| legacy | -h, --help | Без значения | Нет | Справка legacy при запуске старого режима |
| legacy | --start | ISO UTC | Да | Начало включительно |
| legacy | --end | ISO UTC | Да | Конец исключительно |
| legacy | --model | 89, 96, 15B, nrlmsis; по умолчанию 96 | Нет | Старые T89/T96 из OMNI2, готовый архив TA15 или атмосфера |
| legacy | --output-dir | Путь | Да | Родительский каталог результата |
| legacy | --allow-provider-interpolation | Без значения; выключен | Нет | Только model 15B, принять флаг провайдера 2 |

Справка: `python -m gtdataloader --start 2023-10-15T00:00 --help`.
При ошибке старого интерфейса не полагайтесь на современные коды 2/3/4/5:
для новых автоматизированных сценариев используйте подкоманды.


### Вспомогательные примеры руководства


Это не подкоманды установленного Loader. Файлы находятся в клоне репозитория.

Служебные обозначения из примеров тоже имеют определённый смысл:

| Обозначение | Кому принадлежит | Что означает |
| --- | --- | --- |
| `-m gtdataloader` | Python | Запустить установленный модуль Loader |
| `-B` | Python | Не записывать новые файлы bytecode `.pyc` |
| `-I` | Python | Изолированный поиск модулей: без текущего каталога и PYTHONPATH; игнорирует переменные PYTHON*, это не отдельная песочница ОС |
| `-X utf8` | Python | Явно включить UTF-8, в том числе вместе с `-I` в Windows |
| `-m pip install ...` | Python / pip | Установить пакет именно в окружение указанного Python |
| `[atmosphere]` / `[mat]` | pip extras | Дополнительные зависимости, а не флаги CLI; нужны соответственно pymsis / SciPy |
| `&` | PowerShell | Вызвать программу по пути или выполнить блок; `& { ... }` выполняет блок целиком |
| `@(...)` | PowerShell | Массив отдельных аргументов; `@Options` раскрывает уже созданный массив |
| `. path.ps1` | PowerShell | Загрузить функции помощника в текущую область видимости |
| `--distribution Ubuntu --exec ...` | wsl.exe | Выполнить указанную программу в выбранной Ubuntu; это не флаги Loader |

`Invoke-GTProgram` декодирует текст как UTF-8. При самостоятельном запуске
Windows Python с `-I` передавайте также `-X utf8`; `Invoke-GTDataLoader` уже
добавляет эти параметры за вас.

| Пример | Параметр | Значение и смысл |
| --- | --- | --- |
| Invoke-GTDataLoader | -Python | Полный путь к Python с установленным Loader |
| Invoke-GTDataLoader | -Arguments | Массив аргументов CLI; помощник сам добавляет --json; --help/--version запускаются напрямую |
| Invoke-GTDataLoader | -LogDirectory | Родительская папка журналов; создаётся уникальный каталог попытки |
| Invoke-GTDataLoader | -Label | Метка журнала, по умолчанию loader |
| Invoke-GTProgram | -Executable | Программа, например Python или wsl.exe |
| Invoke-GTProgram | -Arguments | Массив отдельных аргументов; не одна строка shell-кода |
| Invoke-GTProgram | -LogDirectory | Родительская папка журналов |
| Invoke-GTProgram | -Label | Метка журнала, по умолчанию command; вернёт ExitCode, StdOut, StdErr, LogDirectory |
| setup_gt.sh | Первый позиционный | Абсолютный Linux-путь к существующему клону GTDataLoader |
| setup_gt.sh | Второй позиционный | Новый абсолютный Linux-каталог; существующий не перезаписывается |
| run_gt.py | --model | 89, 96 или 15B; обязательно |
| run_gt.py | --at | Точная эпоха UTC с Z, та же, что у снимка IGRF; обязательно |
| run_gt.py | --drivers | Паспорт драйверов gt-input.json; обязательно |
| run_gt.py | --reference | Паспорт IGRF earth-reference; обязательно |
| run_gt.py | --snapshot | Паспорт снимка IGRF14 на --at; обязательно |
| run_gt.py | --output | Новый каталог CSV/SVG; существующий не перезаписывается; обязательно |
| run_gt.py | -h / --help | Справка примера |
| check_cli_reference.py | --project | Путь к клону проекта; проверяет полноту таблиц по установленному Loader; обязательно |
| check_cli_reference.py | -h / --help | Справка проверки таблиц |

Список выше покрывает синтаксис CLI, но не обещает работоспособность любого
сочетания строк. Связи источник–модель–формат и качество данных являются частью
контракта. [Проверки совместимости и ожидаемые отказы](testing.md).
<a id="network-errors"></a>

## Глава 11. Внешние ошибки и что делать

Здесь собраны случаи, которые разработчик наблюдал при проверках. Доступность зависит от сайта, сети и настроек компьютера. У другой ошибки может быть своя причина.

| Ошибка | Как действовать |
| --- | --- |
| **DTU**. Для www.spacecenter.dk в прямой проверке DNS не вернул адрес. | Проверить разрешение имени и доступность файла из другой сети, затем повторить загрузку. Если есть ранее полученный полный исходник, его можно явно передать в convert. В отчёте такой запуск будет локальным импортом. Срок восстановления сайта неизвестен. |
| **Архив Цыганенко**. Имя geo.phys.spbu.ru разрешилось, соединение с портом 443 завершилось по тайм-ауту. На телефоне через мобильную сеть файл также не открылся. | Для точного архивного набора повторить запрос позже или импортировать сохранённый авторский файл. Если задача допускает самостоятельный расчёт T15B, использовать ветку NASA из 3.4 и указать выбранный метод. |
| **NASA OMNI**. Соединение TLS оборвалось до получения полного файла. | В одном проверенном случае повторная загрузка OMNI2 с пустым кэшем по прямому Wi-Fi при выключенном VPN прошла. Если сеть позволяет, повторить тот же запрос по прямому соединению и проверить режим network и размер. Это проверка маршрута, причина конкретного обрыва может отличаться. |
| **Windows PowerShell 5.1**. Красным показано Preparing source: omni и NativeCommandError, затем появились строки T89/T96. | В старом примере PowerShell так отображал сообщение о ходе загрузки из stderr. Исправлено в помощнике Invoke-GTDataLoader из этого руководства: он раздельно сохраняет вывод и диагностику, проверяет код завершения и ответ программы. При коде 0 и ok=true открыть пакет. При ненулевом коде открыть stderr.txt и JSON этой попытки. |
