# Руководство по GTDataLoader

[Начало](README.md) · [Проверки и результаты](testing.md)

- [Установка и первый запрос](#установка-и-первый-запрос)
- [Команды и форматы](#команды-и-форматы)
- [Поддерживаемые модели](#поддерживаемые-модели)
- [T96: OMNI2, HRO и HRO2](#t96-omni2-hro-и-hro2)
- [TA15-B из пятиминутного OMNI](#ta15-b-из-пятиминутного-omni)
- [Физика преобразования](#физика-преобразования)
- [Сравнение с архивом Цыганенко](#сравнение-с-архивом-цыганенко)
- [Пакеты в симуляции](#пакеты-в-симуляции)
- [Архитектура и Python API](#архитектура-и-python-api)

## Установка и первый запрос

Loader — самостоятельный пакет Python 3.12. Базовая установка использует NumPy. Дополнение `[atmosphere]` добавляет pymsis для атмосферных входов, `[mat]` — SciPy для необязательного MAT-выхода JF12. Для расчётов GT используется отдельное окружение с [companion-сборкой](integrations/gtsimulation/README.md): прежним входам достаточно `0.4.1+gtdl.1`, а пятиминутный T96 HRO/HRO2 требует расширения `0.4.1+gtdl.2`. Здесь описана предварительная версия Loader `0.12.0.dev1`, устанавливаемая из этого репозитория; публикация на PyPI — отдельное действие.

В Linux или Ubuntu в WSL начните с отдельного окружения Loader.

```bash
git clone https://github.com/IgorCim/GTDataLoader.git
cd GTDataLoader
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m gtdataloader --version
python -m gtdataloader derive-ta15 --help
```

На Windows базовый Loader можно установить через PowerShell.

```powershell
git clone https://github.com/IgorCim/GTDataLoader.git
Set-Location GTDataLoader
py -3.12 -m venv .venv
$loader = '.\.venv\Scripts\python.exe'
& $loader -m pip install .
& $loader -m gtdataloader derive-ta15 --help
```

Установку можно повторить с `python -m pip install '.[atmosphere,mat]'`, если нужны оба дополнительных формата. На контрольном Windows окружение для pymsis и GT размещено в WSL из-за загрузки бинарного pymsis. Точную копию кода для расчёта фиксируйте командой `git rev-parse HEAD`. Номер пакета и Git-коммит указывают разные уровни версии.

Для первого опыта скачайте часовой OMNI и посмотрите три строки готовых драйверов.

```bash
python -m gtdataloader catalog --json
python -m gtdataloader fetch --source omni --date 2023-10-15 --output-dir ./data --json > omni.json
bundle=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"]["bundle"])' omni.json)
python -m gtdataloader inspect --bundle "$bundle" --rows 3 --json
python -m gtdataloader validate --bundle "$bundle" --json
```

При полном покрытии ожидается по 24 часовых строки для T89 и T96. В `result.source_records` видны источник, режим, время получения, размер и SHA-256. В `result.products` — названия продуктов, число строк и пути к массивам. `result.bundle` содержит конкретный путь созданной папки. Диагностика и сообщения о подготовке идут в stderr, режим `--json` выдаёт один JSON в stdout.

## Команды и форматы

| Команда | Что принимает | Что выдаёт |
| --- | --- | --- |
| `catalog` | Параметры запроса не требуются | Поддерживаемые профили, ограничения и потребители |
| `fetch` | Источник, версия или интервал, опциональный кэш | Проверенный bundle с исходником и подготовленными данными |
| `convert` | Явный локальный файл или папка, параметры того же профиля | Проверенный bundle без запроса к сети |
| `derive-ta15` | `--omni-dataset` (`hro` или `hro2`) либо локальные OMNI ASCII и IGRF14, интервал и режим GSW | CSV с рассчитанными драйверами; с `--for-gt` также bundle T15B |
| `inspect` | Bundle, при необходимости `--rows 0…1000` | Метаданные и первые строки или числовое представление поддержанного продукта |
| `validate` | Bundle | Проверка путей, хешей, структуры числовых данных и согласованности метаданных |
| `export` | Bundle и цель экспорта | Новый bundle с явным экспортом, например `gt`, `gt-legacy` или `gt-mat`, если профиль допускает цель |
| `generate` | Параметры JF12, seed, сетку, бюджет ресурсов | Числовой пакет турбулентности или расчёт ресурсов с `--dry-run` |
| `prepare-gt` | Bundle, модель и при необходимости эпоху или назначение | Путь `gt_input_file` к отдельному `gt-input.json` |
| `validate-gt` | `gt-input.json` или его папку | Проверку протокола потребителя и содержимого файлов |

Для драйверов задаётся `--date YYYY-MM-DD` или пара `--start` и `--end`. Начало включено, конец исключён. Время с часовым поясом приводится к UTC, время без зоны читается как UTC. T89, T96 из OMNI2 и атмосферные входы используют часовую сетку; T96 из HRO/HRO2 и T15B — пятиминутную. Для коэффициентов указывается точная версия и компонент. Эпоха снимка задаётся при подготовке или экспорте, когда это предусмотрено профилем.

```bash
# Часовой OMNI с сохранением источника в проверяемый кэш
python -m gtdataloader fetch --source omni --date 2023-10-15 --cache-dir ./cache --output-dir ./data --json
python -m gtdataloader fetch --source omni --date 2023-10-15 --offline --cache-dir ./cache --output-dir ./replay --json

# Импорт явно выбранного файла
python -m gtdataloader convert --source igrf --generation 14 --input ./igrf14coeffs.txt --output-dir ./coeffs --json
```

`--offline` проверяет уже сохранённые байты, происхождение и покрытие. Без подходящего кэша запрос завершается с кодом `3`. `--timeout` задаёт бюджет сетевой операции, а ответ с нарушенной длиной, схемой или сроком не становится готовым пакетом. При локальном импорте метаданные подтверждают импорт выбранного файла, а источник скачивания проверяется отдельно по журналу загрузки. [Транспорт, кэш и CelesTrak](docs/sources/cache-and-celestrak.md)

В типичном bundle `raw/` хранит исходные байты, `canonical/` — числовые массивы, `gt/` появляется при соответствующем явном экспорте или драйверном профиле. `manifest.json` перечисляет файлы, единицы, координаты, версию, покрытие и операции. `validation.json` привязан к манифесту. Каждый успешный запрос создаёт отдельную папку. Числовые массивы основного пути читаются с `allow_pickle=False`. `gt-legacy` — отдельный режим для старых читателей. [Общая схема bundle](docs/formats/bundle-v1.md) · [Схемы драйверов](docs/formats/drivers-v1.md)

| Код | Что означает |
| --- | --- |
| `0` | Выполнена выбранная операция. Для диагностического CSV проверяйте `status` и `status_counts` |
| `2` | Недопустимый параметр, режим, версия или интервал запроса |
| `3` | Ошибка получения данных или отсутствие проверенного offline-кэша |
| `4` | Недостаточное покрытие, неверные значения, схема или целостность |
| `5` | Сбой среды, запись, отсутствующая зависимость или отмена |

У отдельного совместимого флагового CLI своя историческая схема кодов. [Миграция со старого аддона](docs/migration.md)

## Поддерживаемые модели

Команды в таблице начинаются с `python -m gtdataloader`. `fetch` получает данные указанного источника, `convert` принимает локальный файл. Точные выпуски, имена файлов и наборы флагов можно посмотреть через `catalog --json`.

| Вход | Как запросить | Что получает потребитель |
| --- | --- | --- |
| T89, T96 | `fetch --source omni --date 2023-10-15` | Часовые параметры OMNI. T89 — категория Kp; T96 — давление, Dst, (B_y), (B_z) в GSM |
| T96, HRO/HRO2 | `fetch --source omni --model t96 --omni-dataset hro --start … --end …` | Пятиминутные давление и поле GSM из выбранного HRO/HRO2; Dst из ближайшей часовой метки OMNI2, при равенстве ранней. [Правило, команды и GT](docs/t96-hro.md) |
| T15B, готовый архив | `fetch --source ta15 --start 2023-10-15T02:00:00Z --end 2023-10-15T03:00:00Z` | Готовые драйверы из авторского пятиминутного файла. Флаг интерполяции `2` допускается через `--allow-provider-interpolation` |
| T15B, расчёт из OMNI | `derive-ta15 --omni-dataset hro --start … --end … --gsw-velocity … --b-index-frame gsw --for-gt` | Собственные `Pdyn`, (B_y), (B_z), B-index, скорость и наклон. Два явных режима GSW |
| NRLMSIS | `fetch --source celestrak --date 2024-10-06 --strict-observed-window` | F10.7, F10.7a и семь значений Ap в каноническом формате и прежний драйверный выход. Нужен `[atmosphere]`; GT-пакет требует полного наблюдаемого 81-дневного окна |
| IGRF 13 и 14 | `fetch --source igrf --generation 14` | Полный ряд NOAA со светской вариацией и снимки. Для геометрии магнитосферы есть отдельный полный `earth-reference` IGRF14 |
| CHAOS 7.18 и 8.5 | `fetch --source chaos --model-version 8.5 --component core` | Компоненты `core` и `static` из SHC. Зависящий от времени core требует эпоху снимка |
| CM6, COV-OBS.x2, LCS-1, SIFM | `fetch --source cm6 --component core`, `fetch --source cov-obs --component internal`, `fetch --source lcs --component static`, `fetch --source sifm --component core` | Отдельные опубликованные компоненты. COV-OBS — внутреннее среднее без ансамбля. Для CM6/SIFM важна исходная десятичная шкала года |
| Планеты и Ганимед | `fetch --source planetary --model JRM33`; используйте точное имя из каталога | JRM09/JRM33, Cassini11/Cassini11plus, Q3, O8, MBF_a_n, Langlais2019, MagModel4. Сохранены радиус, тело, степени, координаты и происхождение |
| DIFI-6, CM6 MIO | `fetch --source difi --model-version 6` или `fetch --source cm6 --component ionosphere` | Полные временные/высотные Fourier-тензоры. В GT — `IonosphericMIO` с явным F10.7 и параметрами применимости |
| JF12 | `generate --model jf12 --algorithm gt-randomstate-v1 --seed 7 --grid 16 --box-size 10 --l-min 0.5 --l-max 2 --spectral-index 1.6666666666666667` | Воспроизводимая турбулентность NPZ, необязательный MAT и пакет `JF12mod`. Для оценки памяти и диска — `--dry-run`; предел сетки 128 |

Для NRLMSIS daily/storm-time выбирается у потребителя. Для MIO канонический выход и вход `IonosphericMIO` сохраняют модель Фурье; обычный Gauss/legacy-экспорт отклоняется. Для шести планетарных профилей, взятых из закреплённого архива GT, каталог указывает архивное происхождение. UF23, Parker, Parker Uniform и Uniform Helio применяют встроенные возможности проверенной версии GT. [Полная матрица, пределы степеней и версии](docs/support-matrix.md) · [Рабочие конструкторы GT](docs/gt-integration.md)

## T96: OMNI2, HRO и HRO2

В `0.12.0.dev1` у T96 три явно выбираемых пути. Сама модель T96 и порядок
её четырёх драйверов сохраняются: `[Pdyn, Dst, By_GSM, Bz_GSM]`.
HRO/HRO2 — продукты данных NASA, а не новые модели магнитного поля.

| `--omni-dataset` | Давление и ММП | Dst | Шаг выходного ряда |
| --- | --- | --- | --- |
| `omni2` | Часовой OMNI2 | Та же часовая строка OMNI2 | 1 час |
| `hro` | Стандартный пятиминутный HRO | Отдельно из часового OMNI2 | 5 минут |
| `hro2` | Пятиминутный HRO2 из `modified/` | Отдельно из часового OMNI2 | 5 минут |

Без нового параметра прежний `fetch --source omni --date ...` по-прежнему
готовит **оба часовых продукта T89 и T96**. Для явного выбора T96 укажите
`--model t96`. T89 остаётся на OMNI2; новые варианты T96 не меняют его источник,
подготовку атмосферы или алгоритм TA15-B.

Явный прежний часовой вариант:

```bash
python -m gtdataloader fetch --source omni --model t96 --omni-dataset omni2 --date 2023-10-15 --output-dir ./t96-hourly --json
```

### Откуда берутся четыре числа T96

В HRO/HRO2 берутся готовые столбцы NASA: `Flow pressure` в нПа и `By/Bz`
в **GSM**, нТл. Плотность и скорость не пересчитываются в давление по формуле
TA15. Нужный Dst берётся из **OMNI2**, нТл; `SYM-H` вместо него не используется.

| Назначение | Адрес относительно `https://spdf.gsfc.nasa.gov/pub/data/omni/` |
| --- | --- |
| HRO: давление и поле GSM | `high_res_omni/omni_5minYYYY.asc` |
| HRO2: давление и поле GSM | `high_res_omni/modified/omni_5minYYYY.asc` |
| Dst | `low_res_omni/omni2_YYYY.dat` |

В T96 нет GSW-поворота, поправки `+29,78 км/с`, B-index или 30-минутного
усреднения TA15. Поле уже дано в требуемой GSM. Выбор продукта не является
утверждением, что HRO2 всегда лучше HRO или что любой из них повышает
эмпирическую точность T96.

### Правило выбора Dst

Используется согласованное правило `nearest-hour-tie-earlier-v1`: выбирается
ближайшая **метка часового OMNI2**, при равенстве расстояний — ранняя.

| Время пятиминутной строки UTC | Выбранная метка Dst UTC |
| --- | --- |
| 15:00, 15:05, …, **15:30** | 15:00 |
| **15:35**, 15:40, …, 15:55 | 16:00 |
| 23:35, …, 23:55 | 00:00 следующего дня |

На границе года Loader получает необходимый OMNI2 следующего года. Это
выбор метки, не линейная интерполяция и не расчёт нового пятиминутного Dst.
Часовые значения OMNI2 являются средними; правило выбора введено здесь явно
и не объявляется стандартом NASA. Во второй половине часа нужна будущая
метка, поэтому такой способ предназначен для архивного расчёта, а не
причинного прогноза в реальном времени.

Если выбранный час отсутствует или содержит пропуск, запрос отклоняется
с кодом `4`. Более далёкий Dst, `SYM-H`, другой продукт или интерполяция
автоматически не подставляются. Давление и обе компоненты поля выбранного
продукта также обязательны. [Границы значений и календарные случаи](docs/t96-hro.md)

### Скачать T96 и физически посмотреть пакет

Пример для Windows PowerShell 5.1, после установки Loader по инструкции выше.
Для второго запроса поменяйте `hro` на `hro2` и повторите блок: будет создан
отдельный рабочий каталог и новый кэш. Короткий путь полезен в Windows,
где слишком глубокие имена кэша могут упереться в ограничения Win32.

```powershell
$loader = (Resolve-Path '.\.venv\Scripts\python.exe').Path
$dataset = 'hro'  # Второй продукт — 'hro2'.
$work = Join-Path $env:LOCALAPPDATA ('GTDataLoader\t96-' + $dataset + '-' + [Guid]::NewGuid().ToString('N').Substring(0,8))
New-Item -ItemType Directory -Path $work -ErrorAction Stop | Out-Null
$json = & $loader -m gtdataloader fetch --source omni --model t96 `
    --omni-dataset $dataset --start '2023-10-15T02:00:00Z' --end '2023-10-15T03:00:00Z' `
    --timeout 300 --cache-dir "$work\cache" --output-dir "$work\data" --json
if ($LASTEXITCODE -ne 0) { throw ($json -join [Environment]::NewLine) }
$json | Set-Content -LiteralPath "$work\fetch.json" -Encoding UTF8
$download = ($json | ConvertFrom-Json).result
$download.source_records | Format-Table mode, path, sha256
$view = & $loader -m gtdataloader inspect --bundle $download.bundle --rows 12 --json
if ($LASTEXITCODE -ne 0) { throw ($view -join [Environment]::NewLine) }
($view | ConvertFrom-Json).result.head | ConvertTo-Json -Depth 6
Invoke-Item -LiteralPath $download.bundle
```

Ожидаются 12 строк с шагом 5 минут. В `head` видны `date`, четыре числа
`t96`, маска `t96_valid` и `dst_time`. В 02:30 метка Dst ещё 02:00, в 02:35
уже 03:00. Папка содержит `raw/`, `canonical/drivers.npz`, `manifest.json`
и результат проверки. `source_records` сохраняют отдельные URL, режимы,
время получения и SHA256 обеих таблиц. Один общий кэш допустим: в нём HRO
и HRO2 разделяются, а уже проверенный OMNI2 может использоваться повторно.
Такое повторное использование видно по режиму конкретной исходной записи.

`--date` выбирает сутки: для HRO/HRO2 это 288 пятиминутных строк, для
OMNI2 — 24 часовых. Выдача требует полного покрытия и допустимых значений.

В Python API этот путь представлен `api.T96HRORequest`: передайте
`dataset='hro'` или `dataset='hro2'`, `start`, `end`, `cache_dir` и `output_dir`,
затем вызовите `api.fetch(request)`. Для локальных исходников используется
его `input_dir` с обеими годовыми таблицами. Часовой путь сохраняет
`api.FetchRequest('omni', models=('t96',), ...)`.

### Подготовить вход T96 для GT

Продолжение примера в том же PowerShell:

```powershell
$json = & $loader -m gtdataloader prepare-gt --bundle $download.bundle `
    --model T96 --output-dir "$work\handoff" --json
if ($LASTEXITCODE -ne 0) { throw ($json -join [Environment]::NewLine) }
$handoff = ($json | ConvertFrom-Json).result
$t96Input = $handoff.gt_input_file
$check = & $loader -m gtdataloader validate-gt --input $t96Input --json
if ($LASTEXITCODE -ne 0) { throw ($check -join [Environment]::NewLine) }
$check
Invoke-Item -LiteralPath (Split-Path -Parent $t96Input)
```

В этой папке находятся паспорт `gt-input.json`, фактический `input.npz`
и копия исходного проверенного пакета. Схема пятиминутного ряда —
`drivers-t96-hro-v1`. Старый часовой экспорт `gt-npy` для него отклоняется:
используйте `prepare-gt`.

GT читает этот файл по явному `input_file`; копировать его в исходные
каталоги GT не требуется. Нужен потребитель **`0.4.1+gtdl.2`**:
[базовый companion и дополнительный патч T96](integrations/gtsimulation/README.md#расширение-для-t96-hrohro2).
Оригинальный GT и companion `gtdl.1` без расширения новый ряд не принимают.
Отказ старого читателя проверен отдельно; часовые пакеты остаются совместимыми.

`reference_file` — отдельный IGRF `earth-reference` для геометрии модели,
это не источник Dst. Её и снимок внутреннего поля можно подготовить тем же
Loader в продолжение PowerShell-примера:

```powershell
$json = & $loader -m gtdataloader fetch --source igrf --generation 14 `
    --cache-dir "$work\cache" --output-dir "$work\coeffs" --json
if ($LASTEXITCODE -ne 0) { throw ($json -join [Environment]::NewLine) }
$igrfBundle = ($json | ConvertFrom-Json).result.bundle
$json = & $loader -m gtdataloader prepare-gt --bundle $igrfBundle `
    --purpose earth-reference --output-dir "$work\handoff" --json
if ($LASTEXITCODE -ne 0) { throw ($json -join [Environment]::NewLine) }
$referenceInput = ($json | ConvertFrom-Json).result.gt_input_file
$json = & $loader -m gtdataloader prepare-gt --bundle $igrfBundle `
    --at '2023-10-15T02:35:00Z' --output-dir "$work\handoff" --json
if ($LASTEXITCODE -ne 0) { throw ($json -join [Environment]::NewLine) }
$igrfSnapshotInput = ($json | ConvertFrom-Json).result.gt_input_file
```

Подставьте полученные пути вместо `path/to/...`. В окружении GT под WSL
пути Windows нужно записывать как `/mnt/c/...`; содержимое паспортов менять
не требуется. `referenceInput` нужен для геометрии, а `igrfSnapshotInput`
используется в `Gauss` как внутреннее поле.

Минимальное чтение в отдельном окружении GT:

```python
from datetime import datetime
from gtsimulation.magnetic_field.magnetosphere import Tsyganenko

date = datetime(2023, 10, 15, 2, 35)  # UTC
external = Tsyganenko(date, '96', input_file='path/to/t96/gt-input.json',
                     reference_file='path/to/earth-reference/gt-input.json')
print(external.parmod[:4])  # Pdyn, Dst, By_GSM, Bz_GSM
print(external.get_field(25_484_800., 1_000_000., 500_000.))  # GEO, метры -> тесла
```

Продолжение Python-примера выше: короткая траектория протона 100 МэВ в сумме
IGRF14 и внешнего T96, с сохранением физически читаемого CSV:

```python
import numpy as np
from gtsimulation.common import Regions
from gtsimulation.magnetic_field.magnetosphere import Gauss
from gtsimulation.particle import Flux
from gtsimulation.particle.generator import distribution, spectrum
from gtsimulation.pusher import BunemanBorisSimulator

internal = Gauss(date, 'IGRF', 'core', 14,
                 coefficients_file='path/to/igrf-snapshot/gt-input.json')
particles = Flux(
    Spectrum=spectrum.Monolines(energy=100.),
    Distribution=distribution.UserInput(
        R0=np.array([[4 * 6378137.1, 1_000_000., 500_000.]]),
        V0=np.array([[0., 0.8, 0.6]])),
    Names='proton', Nevents=1)
simulation = BunemanBorisSimulator(
    particles, Num=501, Step=1e-6, Bfield=internal + external, Date=date,
    Region=Regions.Magnetosphere, Save=[1, {'Clock': True, 'Energy': True}],
    Verbose=0, Output=None)
track = simulation()[0][0]['Track']
np.savetxt('t96-trajectory.csv', np.column_stack([
    track['Clock'], track['Coordinates'], track['Energy']]), delimiter=',',
    header='time_s,x_m,y_m,z_m,energy_MeV', comments='')
print(len(track['Clock']), 'points written to t96-trajectory.csv')
```

Ожидаются 501 строка данных и заголовок CSV: время, координаты в метрах,
энергия в МэВ. Это пример расчёта, не утверждение о точности модели
относительно наблюдений.

GT выбирает драйверы по содержащему интервалу:
02:34:59 относится к строке 02:30, 02:35:00 — к строке 02:35. Правая граница
всего пакета исключена; за ней GT возвращает ошибку, сохраняя прежнее состояние.

[Локальная конвертация и offline](docs/t96-hro.md#локальная-конвертация-и-offline) ·
[Свежие расчёты и 14 сверок Dst](testing.md#свежая-цепочка-t96-и-ручная-проверка-dst)

## TA15-B из пятиминутного OMNI

Выберите продукт NASA через `--omni-dataset`. Оба источника содержат пятиминутные измерения, усреднённые и перенесённые к головной ударной волне.

| Значение | Файл, который скачивает Loader | Версия плазменных данных Wind/SWE |
| --- | --- | --- |
| `hro` | [Стандартный каталог NASA](https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/), `omni_5minYYYY.asc` | Wind/SWE KP после удаления выбросов |
| `hro2` | [Каталог NASA `modified/`](https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/), `omni_5minYYYY.asc` | Окончательная версия Wind/SWE. В файле есть отношение плотностей альфа-частиц и протонов |

Loader получает нужные годовые файлы OMNI и таблицу NOAA IGRF14. Начало интервала включено, конец исключён. Для первого результата нужны ещё 30 минут предыстории. Если предыстория начинается в предыдущем году, Loader получает и этот год. HRO2 может выйти позже HRO, поэтому для каждого интервала отдельно проверяются покрытие и наличие физических отсчётов. [Описание HRO](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html#4b) · [Описание HRO2](https://omniweb.gsfc.nasa.gov/form/omni_min_def.html) · [NOAA IGRF14](https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field)

### Автоматическая загрузка и расчёт

В Ubuntu или WSL запустите пример на одном из двух продуктов. Для второго продукта измените `dataset` и повторите блок. Оба источника проверены за **15 октября 2023 года, 02:00–03:00 UTC**. Для стандартного HRO также проверен интервал **20 ноября 2026 года, 23:00–00:00 UTC**.

```bash
dataset=hro  # Для каталога modified/ укажите hro2.
start=2023-10-15T02:00:00Z
end=2023-10-15T03:00:00Z
ta15_run=$(mktemp -d)
result_path() {
  python -c 'import json,sys; print(json.load(open(sys.argv[1]))["result"][sys.argv[2]])' "$1" "$2"
}

run_ta15() {
  for mode in restore-aberration as-provided; do
    python -m gtdataloader derive-ta15 --omni-dataset "$dataset" \
      --start "$start" --end "$end" --gsw-velocity "$mode" --b-index-frame gsw \
      --cache-dir "$ta15_run/cache" --timeout 180 --for-gt \
      --output-dir "$ta15_run/derived" --json > "$ta15_run/derive-$mode.json" || return
    bundle=$(result_path "$ta15_run/derive-$mode.json" bundle) || return
    python -m gtdataloader prepare-gt --bundle "$bundle" --model T15B \
      --output-dir "$ta15_run/gt" --json > "$ta15_run/gt-$mode.json" || return
    python -m gtdataloader validate-gt \
      --input "$(result_path "$ta15_run/gt-$mode.json" gt_input_file)" --json || return
  done
  printf '%s\n' "$ta15_run"
}
run_ta15
```

`--gsw-velocity as-provided` оставляет `Vy` как в файле, а `restore-aberration` добавляет `+29,78 км/с` перед построением GSW. Оба режима доступны для обоих продуктов. Это четыре сочетания: HRO без поправки, HRO с поправкой, HRO2 без поправки и HRO2 с поправкой. Продукт NASA и режим GSW выбираются независимо. [Все четыре проверенные цепочки](testing.md#четыре-холодные-цепочки-ta15-b).

`--b-index-frame gsw` нужен для передачи в GT. Без `--for-gt` команда выдаёт диагностический CSV, в том числе для отдельного исследования индекса в GSM. Новый выбор источников T96 не меняет этот преобразователь.

После скачивания проверьте `result.omni_dataset`, `result.omni_sources` и `result.igrf14_source` в JSON. Там указаны URL, режим получения и SHA-256. В `result.csv` видны четыре драйвера, использованный вектор скорости, наклон и статус каждого окна. При `--for-gt` входные файлы скопированы в `raw/` исходного пакета с путём из `result.bundle`. Сетевой вариант принимает `--offline` для повторения из проверенного кэша. Без подходящего кэша возвращается код `3`. Неполное окно для GT возвращает код `4`, а диагностический CSV показывает причину.

Эквивалент загрузки в PowerShell с уже установленным Loader.

```powershell
$loader = '.\.venv\Scripts\python.exe'
$dataset = 'hro2'  # Для основного каталога NASA укажите 'hro'.
$mode = 'restore-aberration'  # Второй режим — 'as-provided'.
$json = & $loader -m gtdataloader derive-ta15 --omni-dataset $dataset `
    --start '2023-10-15T02:00:00Z' --end '2023-10-15T03:00:00Z' `
    --gsw-velocity $mode --b-index-frame gsw --timeout 180 --for-gt `
    --output-dir ".\ta15-$dataset" --json
if ($LASTEXITCODE -ne 0) { throw ($json -join [Environment]::NewLine) }
$derived = ($json | ConvertFrom-Json).result
$derived.omni_sources | Format-List name, mode, final_url, size, sha256
Import-Csv -LiteralPath $derived.csv | Select-Object -First 3
```

### Расчёт из локальных файлов

Если NASA ASCII и IGRF14 уже скачаны, передайте их через `--omni` и `--igrf14`. Подходят 49-колоночные пятиминутные HRO и HRO2. При пересечении границы года повторите `--omni` для следующего годового файла. Передавайте файлы одного продукта и включите 30 минут предыстории.

```bash
python -m gtdataloader derive-ta15 --omni nasa/omni-window.asc --igrf14 nasa/igrf14coeffs.txt \
  --start 2026-11-20T23:00:00Z --end 2026-11-21T00:00:00Z \
  --gsw-velocity as-provided --b-index-frame gsw --for-gt --output-dir ./ta15-derived --json
```

[Код преобразования](src/gtdataloader/converters/ta15_omni.py) · [Сборка пакета для GT](src/gtdataloader/services/ta15_omni_bundle.py) · [Ручная приёмка обоих продуктов](testing.md#живой-прогон-ta15-b)

## Физика преобразования

**Входные измерения.** Из пятиминутного OMNI берутся полный вектор ММП в GSE, `By/Bz` в GSM для вспомогательного сравнения, скалярная скорость потока, три компоненты скорости в GSE и протонная плотность. В стандартной схеме это колонки 15–19, 22–26. Колонка 28 хранит собственное давление NASA и сохраняется для сравнения. Специальные числа заполнения превращаются в пропуски. Колонка NASA `Percent interp` относится к интерполяции нормали фронта при временном переносе измерений. Флаг наличия исходного отсчёта рассчитывается отдельно. [Спецификация OMNI](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html#4b)

**Динамическое давление.** Для текущей пятиминутки вычисляется $P_{dyn}=1{,}94\times10^{-6}\,n_p V^2$ в нПа. Здесь $n_p$ в см⁻³, $V$ — скалярная скорость OMNI в км/с. Коэффициент соответствует принятой в расчёте доле альфа-частиц 4%. Давление берётся в текущий момент и одинаково между режимами GSW. Коэффициент подтверждён сравнением с архивным столбцом давления. [Обозначения Цыганенко для давления](https://geo.phys.spbu.ru/~tsyganenko/TM03.html)

**Поворот GSE → GSW.** Ось $X_{GSW}$ направлена против выбранного вектора скорости солнечного ветра. Направление диполя строится по коэффициентам степени 1 IGRF в момент отсчёта. Из дипольной оси и оси $X_{GSW}$ строится правый ортонормированный базис. В него переводится **весь** вектор ММП с участием всех трёх исходных компонент. В выходе сохраняются `By_GSW`, `Bz_GSW`, наклон и использованный вектор скорости. При расчёте поля GT также получает это направление ветра и ту же опору IGRF14. [Определение GSW](https://geo.phys.spbu.ru/~tsyganenko/empirical-models/coordinate_systems/gsw_system/) · [GEOPACK](https://geo.phys.spbu.ru/~tsyganenko/Geopack-2008_dp.html) · [Реализация поворота](src/gtdataloader/converters/ta15_geometry.py)

| `--gsw-velocity` | Вектор для построения GSW | Как применять |
| --- | --- | --- |
| `as-provided` | $V_x,V_y,V_z$ из OMNI | Воспроизведение конвенции проверенного архива TA15 2023 года |
| `restore-aberration` | $V_x,V_y+29{,}78,V_z$ в км/с | Сравнение с поправкой на среднюю орбитальную скорость Земли |

Знак поправки относится к **(V_y) в GSE**. Например, при $V=(-400,-25,+10)$ км/с второй режим даёт $V'=(-400,+4{,}78,+10)$ км/с. Ось (X_{GSW}) пропорциональна $(400,-4{,}78,-10)$. Поправка меняет `By_GSW`, `Bz_GSW` и B-index, если он считается в GSW. При расчёте B-index в GSM он одинаков в обоих режимах скорости. [Применение орбитальной поправки в документации NASA](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html#ap4)

**B-index.** Для каждого пятиминутного отсчёта используется безразмерная функция связи Boynton с нормировкой TA15.

$$
\mathcal B = \left(\frac{n_p}{5}\right)^{1/2}
\left(\frac{V}{400}\right)^{5/2}\frac{B_T}{5}
\sin^6\!\left(\frac{\theta_c}{2}\right),
\qquad B_T=\sqrt{B_y^2+B_z^2}.
$$

Угол ММП в плоскости YZ (clock angle) $\theta_c$ равен `atan2(By, Bz)`. При нулевом поперечном поле вклад равен нулю. В коде угловой множитель вычисляется эквивалентно как $\big[(1-B_z/B_T)/2\big]^3$. Нормировочные 5, 400 и 5 выражены соответственно в см⁻³, км/с и нТл. Удвоение скорости при фиксированных остальных величинах увеличивает мгновенный B-index в $2^{5/2}$ раза. [Boynton et al., 2011](https://doi.org/10.1029/2010JA015505) · [Tsyganenko & Andreeva, 2015](https://doi.org/10.1002/2015JA021641) · [IDL SPEDAS OMNI2BINDEX](https://themis.ssl.berkeley.edu/socware/spedas_6_1/idl/external/IDL_GEOPACK/ta15_spd_doc_list.html#OMNI2BINDEX)

**Окно и качество.** Каждый вектор поворачивается в GSW своего отсчёта. Затем `By_GSW`, `Bz_GSW` и рассчитанный мгновенный B-index усредняются арифметически по семи меткам от `t−30 минут` до `t`, включая обе границы. Экспорт требует полных окон. Отсутствие хотя бы одного нужного отсчёта отражается в статусе CSV. Локальная линейная интерполяция и усреднение с пропуском наблюдений остаются отдельными исследовательскими вариантами. Значения B-index выше 2 сохраняются в диагностике с флагом и выходят за пределы текущего протокола GT. Пакет для симуляции выдаётся для `0 < Pdyn < 99.99` нПа, `|By|, |Bz| < 999.9` нТл и `0 ≤ B-index ≤ 2`. Эти технические границы шире части диапазонов, использованных при подгонке эмпирической TA15. [Описание TA15, §2 и таблица подгонки](https://geo.phys.spbu.ru/~tsyganenko/TA15_Model_description.pdf) · [Проверки входного протокола](src/gtdataloader/integrations/gt_driver_contract.py)

### Происхождение методов

| Источник | Как использован |
| --- | --- |
| [NASA OMNIWeb HRO/HRO2](https://omniweb.gsfc.nasa.gov/html/omni_min_data.html#4b) | Измерения, формат, метки времени и коды пропуска. HRO2 использует окончательную плазму Wind/SWE и может выходить с большей задержкой |
| [TA15, Цыганенко и Андреева](https://doi.org/10.1002/2015JA021641) | Состав входов и 30-минутная предыстория. Архив автора служит контролем численного воспроизведения конвенции |
| [Boynton et al.](https://doi.org/10.1029/2010JA015505) и [IDL SPEDAS](https://themis.ssl.berkeley.edu/socware/spedas_6_1/idl/external/IDL_GEOPACK/ta15_spd_doc_list.html#OMNI2BINDEX) | Функция связи и проверка знака степени скорости, нормировки и единиц при реализации |
| [GEOPACK-2008](https://geo.phys.spbu.ru/~tsyganenko/Geopack-2008_dp.html), [Sheng Tian](https://github.com/tsssss/geopack) и [NOAA IGRF](https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field) | Направления осей и диполя. Python-геометрия адаптирована из companion GT, MIT notice сохранён в исходнике |
| [TsyganenkoModels.jl — подготовка драйверов](https://github.com/JuliaSpacePhysics/TsyganenkoModels.jl/blob/e269272c40398ebcc89f70ad4503565e11e783dd/src/driven.jl) и [CDAWeb extension](https://github.com/JuliaSpacePhysics/TsyganenkoModels.jl/blob/e269272c40398ebcc89f70ad4503565e11e783dd/ext/TsyganenkoModelsCDAWebExt.jl) | Справочная реализация TA16 для орбитальной поправки, коротких пропусков и trailing average. В Loader алгоритм TA15-B реализован на Python с отдельной проверкой архива. Julia, `fill_gaps!` и `masked_mean` не входят в путь выполнения |

[Лицензии и уведомления](THIRD_PARTY_NOTICES.md)

## Сравнение с архивом Цыганенко

### Все три результата за 15 октября 2023 года, 02:00 UTC

Сравниваем два режима Loader с одной опубликованной строкой Цыганенко за тот же момент. Наши расчёты используют NASA OMNI HRO2, IGRF14 и B-index в GSW. В последней колонке сохранена точность авторского файла.

| Вход TA15-B | Без поправки к `Vy` | С поправкой `+29,78 км/с` | Как у Цыганенко |
| --- | ---: | ---: | ---: |
| `Pdyn`, нПа | 1,176556 | 1,176556 | 1,18 |
| `By_GSW`, нТл | 0,708010 | 0,605026 | 0,71 |
| `Bz_GSW`, нТл | 1,442678 | 1,468012 | 1,44 |
| `B-index` | 0,0008499 | 0,0006951 | 0,0009 |

На этой строке `Pdyn`, `By_GSW` и `Bz_GSW` без поправки совпадают с архивом после округления до указанной там точности. B-index близок к архивному значению. [Исходный файл Цыганенко за 2023 год](https://geo.phys.spbu.ru/~tsyganenko/models/ta15/2023_OMNI_5m_with_TA15_drivers.dat)

### Контрольный прогон Loader за 20 ноября 2026 года, 23:00 UTC

Для этого прогона использован стандартный NASA OMNI HRO. B-index в обоих расчётах вычислен в GSW. Опубликованная серия Цыганенко заканчивается 2023 годом. [Архив автора TA15](https://geo.phys.spbu.ru/~tsyganenko/empirical-models/magnetic_field/ta15/)

| Вход TA15-B | Без поправки к `Vy` | С поправкой `+29,78 км/с` |
| --- | ---: | ---: |
| `Pdyn`, нПа | 1,788115 | 1,788115 |
| `By_GSW`, нТл | 2,365973 | 2,043475 |
| `Bz_GSW`, нТл | 1,851403 | 1,821723 |
| `B-index` | 0,019655 | 0,017916 |

### Сводная проверка за 2023 год

В 2023 году сопоставлены четыре полуоткрытых интервала UTC — 20–28 марта, 12–18 июня, 12–18 октября и 28 ноября–4 декабря. В исходной выборке было 5 002 строки с текущими флагами IMF/SW `1/1` у автора. Протонная плотность и все три скорости HRO2 совпали с архивом на этих строках. Формула давления с коэффициентом 1,94 × 10⁻⁶ и скалярной скоростью HRO2 воспроизвела давление до двух десятичных знаков на всех 5 002 строках и на 1 066 дополнительных строках из тех же интервалов, исключённых из исходной выборки. Со стандартным HRO медианное отличие давления было около 0,090 нПа. Сопоставление плотности и скорости объясняет это отличие.

В таблице приведены медианные абсолютные отклонения от архива на 3 458 общих строках с полными семью отсчётами, HRO2 и IGRF14.

| Режим скорости | `By_GSW`, нТл | `Bz_GSW`, нТл | B-index в GSW | Наклон, рад |
| --- | ---: | ---: | ---: | ---: |
| `as-provided` | 0,00334 | 0,00424 | 0,000198 | 0,000458 |
| `restore-aberration` | 0,20744 | 0,08611 | 0,004668 | 0,020238 |

**В проверенном архиве Цыганенко 2023 года поле и наклон воспроизводятся с `Vy` из OMNI без добавления `+29,78 км/с`.** Для такого воспроизведения используйте HRO2, `as-provided` и B-index в GSW. Режим с поправкой сохранён для расчётов по другой конвенции построения GSW. Сравнение относится к проверенному архиву и определяет совпадение конвенций. Определение качества режимов относительно измеренного магнитосферного поля требует отдельной наблюдательной сверки. Дополнительный исторический контроль с IGRF13 снизил медианное отличие наклона до 0,0000255 рад. Рабочий преобразователь и проверенный GT-протокол принимают IGRF14. [Разбор численной проверки](docs/ta15-omni-prototype.md)

## Пакеты в симуляции

`prepare-gt` связывает роль, модель, систему координат, временное покрытие и числовой `input.npz` с сохранённой копией исходного bundle. Серии драйверов выбираются по содержащему времени интервалу. Для T15B запись с меткой `23:05` действует от `23:05:00` до `23:10:00` UTC без правой границы. На конце последней записи целого пакета GT возвращает ошибку, а состояние уже загруженной модели сохраняется.

Подготовьте два входа GT из того же IGRF14, который использован в `derive-ta15`. Полный `earth-reference` задаёт геометрию магнитосферы, снимок на заданное время используется как внутреннее поле Gauss.

Если данные получены через `--omni-dataset`, возьмите тот же IGRF14 из кэша примера выше.

```bash
python -m gtdataloader fetch --source igrf --generation 14 --offline \
  --cache-dir "$ta15_run/cache" --output-dir "$ta15_run/coeffs" --json > "$ta15_run/igrf.json"
igrf=$(result_path "$ta15_run/igrf.json" bundle)
python -m gtdataloader prepare-gt --bundle "$igrf" --purpose earth-reference \
  --output-dir "$ta15_run/gt" --json > "$ta15_run/reference.json"
python -m gtdataloader prepare-gt --bundle "$igrf" --at "$start" \
  --output-dir "$ta15_run/gt" --json > "$ta15_run/igrf-field.json"
```

Для локального варианта получите набор коэффициентов командой `convert --source igrf --generation 14 --input nasa/igrf14coeffs.txt` и используйте пути из её результата в тех же двух командах `prepare-gt`.

Установите [companion GT](integrations/gtsimulation/README.md) в отдельное окружение и укажите пути к нужным `gt_input_file`. Следующий пример Python строит поле для одного режима.

```python
from datetime import datetime
from gtsimulation.magnetic_field.magnetosphere import Gauss, Tsyganenko

date = datetime(2023, 10, 15, 2)  # GT трактует naive datetime как UTC
external = Tsyganenko(date, "15B", input_file="path/to/t15b/gt-input.json",
                     reference_file="path/to/earth-reference/gt-input.json")
internal = Gauss(date, "IGRF", "core", 14,
                 coefficients_file="path/to/igrf-snapshot/gt-input.json")
field = internal + external
print(external.parmod)  # Pdyn, By_GSW, Bz_GSW, B-index
print(field.get_field(25_484_800., 1_000_000., 500_000.))  # GEO, метры -> тесла
```

Для повторения двух проверенных траекторий используйте команды из [проверки живой цепочки](testing.md#живой-прогон-ta15-b). В отдельном публичном протоколе GT использует GEO на интерфейсе поля и выполняет поворот внутри модели. Три компоненты поля на выходе модели отличаются по смыслу от четырёх драйверов `parmod` на входе. [Единицы, конструкторы, даты и связь с GT](docs/gt-integration.md)

## Архитектура и Python API

Обращение проходит от CLI или Python-запроса через проверку аргументов к источнику, парсеру, конвертеру и публикации проверенного пакета. Для получения данных используется `sources/` и `storage/`, для выбора конкретных версий — `*_profiles.py`. Интерпретация форматов находится в `parsers/`, вычисления — в `converters/`, оркестрация — в `services/`. `validation/` выполняет проверки содержимого. `integrations/` подготавливает согласованные с GT manifest-пакеты. `workers/msis.py` изолирует вычисление pymsis. [Подробная карта проекта](docs/architecture.md)

```python
from gtdataloader import api

result = api.fetch(api.IGRFRequest(14, output_dir="./coeffs"))
reference = api.prepare_gt(result["bundle"], "./gt-inputs", purpose="earth-reference")
assert api.validate_gt_input(reference["gt_input_file"])["passed"]
```

Для программного использования есть `FetchRequest`, `T96HRORequest`, `IGRFRequest`, `CHAOSRequest`, `EarthModelRequest`, `PlanetaryRequest`, `MIORequest`, `JF12Request`, функции `fetch`, `convert`, `select_inputs`, `select_coefficients`, `select_mio_coefficients`, `generate`, `estimate_jf12`, `prepare_gt`, `validate_gt_input` и инструменты проверки/повтора bundle. `derive-ta15` представлен отдельной CLI-командой; реализация видна в [`services/ta15_omni.py`](src/gtdataloader/services/ta15_omni.py).

Исходный аддон 1.0.3 выделен из `IgorCim/GTsimulation` на коммите `be4bf16f3e699f721b26ca0c59a29e7c793ede82`. Шесть прежних `download_*` и `load_*` доступны через `gtdataloader.api` и `gtdataloader.compat.fetcher`. Кодсеты, версии, права на код и происхождение внешних данных описаны отдельно. [Миграция](docs/migration.md) · [Происхождение](provenance.json) · [Сторонние материалы](THIRD_PARTY_NOTICES.md)
