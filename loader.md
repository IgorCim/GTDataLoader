# GTDataLoader: от установки до расчёта в GT

GTDataLoader загружает научные исходники, проверяет их и готовит файлы для
магнитных и атмосферных моделей. GTsimulation читает подготовленные файлы
и рассчитывает поле и движение частиц. Это два отдельных Python-пакета.

Руководство состоит из трёх частей:

1. **Практический маршрут ниже:** установка → NASA OMNI → четыре входа T96 →
   пакет GT → настоящее поле и траектория. Затем — четыре варианта TA15-B.
2. **[Справочник всех команд и флагов](docs/cli-reference.md):** как составить
   собственный запрос, допустимые значения, единицы и ограничения.
3. **[Научное описание](#научное-описание):** происхождение данных, OMNI2/HRO/HRO2,
   правило Dst, оба режима скорости, формулы, качество и границы проверки.

Версии этого интерфейса: **Loader 0.12.0.dev1**, **GT companion 0.4.1+gtdl.2**.
Пакет пока устанавливается из GitHub, а не из опубликованного релиза PyPI.
Обычный GT 0.4.1 не имеет показанных ниже аргументов внешних файлов.

## 1. Что потребуется и что получится

Основной маршрут написан для **Windows PowerShell 5.1**, Python **3.12**,
Git и уже установленной Ubuntu в WSL. Loader работает в Windows; GT — в Ubuntu.
Здесь используются GitHub (включая официальный архив uv от Astral), PyPI, NASA и NOAA.
Проверка TLS остаётся включённой. Смена VPN не является обязательным шагом:
при сетевом отказе сохраняется неуспешная попытка, следующие шаги не запускаются.

В конце у вас будет собственная новая папка с исходниками, исходными таблицами,
пакетами, четырьмя числами T96/TA15-B в CSV, полем в CSV, траекторией из 501 точки
и графиком SVG. Научные файлы загружаются отдельно и не входят в Git-репозиторий.

**Как выполнять:** копируйте блоки PowerShell целиком, по порядку, в одно окно.
Знак приглашения `PS C:\...>` копировать не нужно. Каждый блок заключён в `& { ... }`:
ошибка останавливает этот блок. Не переходите к следующему, пока не увидели его
надпись `PASS`. После перезапуска PowerShell достаточно восстановить `$root`
путём из первого шага: остальные настройки читаются из `session.json`.

Это учебный расчёт для **15 октября 2023, 02:35 UTC**. Интервал драйверов —
`[02:00, 03:00)`. Дату, эпоху расчёта и выбранный Git ref задаём один раз.
Для другой задачи меняйте их согласованно; время всегда UTC.

## 2. Скачать проект и установить Loader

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

<a id="команды-и-форматы"></a>
<a id="как-устроены-файлы-и-как-посмотреть-числа"></a>
<a id="как-увидеть-dst-и-все-четыре-числа-отдельными-столбцами"></a>
<a id="скачать-t96-и-физически-посмотреть-пакет"></a>
## 3. Загрузить T96 HRO и открыть все четыре числа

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

## 4. Подготовить три пакета для GT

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

## 5. Установить совместимый GT в отдельную Ubuntu-копию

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

<a id="пакеты-в-симуляции"></a>
## 6. Рассчитать поле и траекторию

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
## 7. TA15-B: все четыре цепочки

Здесь два независимых выбора:

| Выбор | Значения | Что меняется |
| --- | --- | --- |
| Источник OMNI | `hro` / `hro2` | Обычный каталог NASA / каталог `modified/` |
| Скорость для GSW | `as-provided` / `restore-aberration` | Использовать Vy как в файле / добавить +29.78 км/с перед построением GSW |

HRO2 не является переключателем +29.78. Оба режима скорости остаются доступными
для обоих источников. [Когда выбирать поправку и почему](#как-выбрать-режим-скорости).
Для передачи GT используется `--b-index-frame gsw --for-gt`.
В этом примере все четыре цепочки доходят до поля и траектории; файл автора
Цыганенко не используется как источник. IGRF-опора из шага 4 используется повторно.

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

## 8. Offline, локальный импорт и ожидаемый отказ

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

## 9. Как написать свою команду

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

## 10. Другие модели и форматы

Следующие команды — самостоятельные рецепты **после шага 2**. Они используют
сохранённый `session.json`, не требуют уже выполненного T96 и не запускают GT.
В переменной `$flags` показаны именно аргументы CLI. Выберите один рецепт;
это не перечень команд, которые обязательно выполнять все подряд.

В базовой установке из шага 2 есть NumPy. **Для `fetch/convert --source celestrak`
сначала требуется extra `atmosphere` (pymsis)**; без него команда корректно
откажет с кодом 5. Extra `mat` (SciPy) нужен для JF12 MAT-экспорта, но не для
канонической генерации и нового числового входа GT.

Для атмосферных входов выполните перед соответствующим рецептом:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    & $s.python -m pip install "$($s.code)[atmosphere]"
    if ($LASTEXITCODE -ne 0) { throw 'Дополнение atmosphere не установлено' }
}
```

Для MAT аналогично используется `"$($s.code)[mat]"`, для обоих дополнений —
`"$($s.code)[atmosphere,mat]"`. Установка дополнений не меняет выбранный
продукт NASA и не переключает режим скорости GSW. Зависимости тестирования
устанавливаются отдельно по [testing.md](testing.md).

| Задача | Аргументы для `$flags` | Дальше |
| --- | --- | --- |
| T89 и T96, часовые | `@('fetch','--source','omni','--date','2023-10-15')` | `prepare-gt --model T89` или `T96` |
| T96 HRO2 | `@('fetch','--source','omni','--model','t96','--omni-dataset','hro2','--date','2023-10-15')` | `prepare-gt --model T96` |
| IGRF13 | `@('fetch','--source','igrf','--generation','13')` | `prepare-gt --at <UTC>` |
| CHAOS core | `@('fetch','--source','chaos','--model-version','7.18','--component','core')` | `prepare-gt --at <UTC>` |
| CM6 static | `@('fetch','--source','cm6','--component','static')` | `prepare-gt` |
| COV-OBS internal | `@('fetch','--source','cov-obs','--component','internal')` | `prepare-gt --at <UTC>` |
| LCS static | `@('fetch','--source','lcs','--component','static')` | `prepare-gt` |
| SIFM core | `@('fetch','--source','sifm','--component','core')` | `prepare-gt --at <UTC>` |
| Юпитер JRM33 | `@('fetch','--source','planetary','--model','jrm33')` | `prepare-gt` |
| DIFI6 MIO | `@('fetch','--source','difi','--model-version','6')` | `prepare-gt`, потребитель `IonosphericMIO` |
| CM6 MIO | `@('fetch','--source','cm6','--component','ionosphere')` | `prepare-gt`, потребитель `IonosphericMIO` |
| Атмосферные входы | `@('fetch','--source','celestrak','--date','2024-10-06')` | Сначала установить `atmosphere`; затем `prepare-gt` |

Например, для Юпитера заменяется только `$flags`:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $s = Get-Content -LiteralPath "$root\session.json" -Raw | ConvertFrom-Json
    . "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"
    $flags = @('fetch','--source','planetary','--model','jrm33')
    $r = Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Label 'other-model' -Arguments (
        $flags + @('--timeout','300','--cache-dir',"$root\other-cache",'--output-dir',"$root\other-data")
    )
    $r | ConvertTo-Json -Depth 30
    Invoke-Item -LiteralPath $r.bundle
}
```

Внешние сайты могут быть недоступны. Отказ получения DTU или архива автора
не следует записывать как успешную загрузку или заменять скрытым старым файлом.
Для уже имеющихся законно полученных исходников предусмотрен `convert`.

JF12 не скачивается из OMNI. Пример небольшой воспроизводимой сетки:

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
    'JF12 PLAN GENERATE EXPORT AND HANDOFF PASS'
    Invoke-Item -LiteralPath $grid.bundle
}
```

`--dry-run` только оценивает ресурсы. Реальная сетка 512³ в этой версии
отклоняется до выделения памяти; увеличение бюджета не снимает проверенный
предел 128. Потребитель GT — `JF12mod(input_file=...)`, не `Tsyganenko`.

<a id="воспроизводимость-и-границы-проверок"></a>
## Научное описание

Далее приведены определения и ограничения. Практический маршрут выше завершён;
эти разделы не добавляют скрытых обязательных шагов к его выполнению.

### Навигация по физике и данным

- [OMNI2, HRO, HRO2: что это и какой продукт выбрать](#что-означают-omni2-hro-и-hro2).
- [T96: четыре величины и выбор часового Dst](#t96-omni2-hro-и-hro2).
- [TA15-B: исходные столбцы, давление, GSW, B-index и усреднение](#физика-преобразования).
- [Без +29.78 и с +29.78: сценарий, источник правила, последствия](#как-выбрать-режим-скорости).
- [Сравнение с архивом Цыганенко](#сравнение-с-архивом-цыганенко).
- [Публичные конструкторы GT и единицы](docs/gt-integration.md).
- [Тесты и фактические ограничения приёмки](testing.md).

## Роль Loader и граница с GT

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

## Поддерживаемые модели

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

### Что означают OMNI2, HRO и HRO2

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

### Какой продукт выбрать для конкретной модели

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

### Как выбор продукта связан с командой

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

## T89: категория Kp

T89 получает одну целочисленную категорию активности `1…7`.
В исходном OMNI2 Kp хранится кодом в десятых долях; учитываются допустимые
ступени Kp, а не произвольное дробное число.
Сохранённое правило аддона:

```text
category = min(7, floor((Kp_code + 3) / 10) + 1)
```

Например, код `0` даёт категорию 1, код `10` — 2, код `30` — 4.
Поле T89 не рассчитывается Loader: он готовит категорию, которую
читает ядро модели GT.
[Реализация](src/gtdataloader/converters/tsyganenko.py)

Выбор только T89 сохраняет часовой путь OMNI2:

## T96: OMNI2, HRO и HRO2

### Какие четыре величины нужны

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

### Почему при запросе HRO скачивается OMNI2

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

### Правило выбора Dst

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

### Как GT использует уже подготовленный Dst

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

## TA15-B из пятиминутного OMNI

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

### Два независимых выбора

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

## Физика преобразования

Ниже описан именно исполняемый алгоритм
[`ta15_omni.py`](src/gtdataloader/converters/ta15_omni.py),
а не первоначальные предложения о возможном заполнении пропусков.

### 1. Какие исходные столбцы читаются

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

### 2. Давление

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

### 3. Построение GSW и поворот поля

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

### Как выбрать режим скорости

**Выбирается способ построения GSW по скорости солнечного ветра.**
Уже вычисленные компоненты магнитного поля не исправляются прибавлением
числа 29. Сначала выбирается вектор скорости, затем по нему строится
базис, в который поворачивается поле.

#### Откуда берётся поправка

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

#### Сценарии применения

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

#### Что меняется в четырёх входах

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

#### Выбор режима и источника OMNI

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

### 4. Мгновенный B-index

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

### 5. Предыстория и усреднение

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

### 6. Пропуски, флаги и отказы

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

### Происхождение методов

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

### Сводная проверка за 2023 год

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

## Атмосферные входы NRLMSIS

Loader готовит **входные индексы**, а не таблицу плотности атмосферы.
Плотность в заданной точке рассчитывает `GTnrlmsis`/pymsis у потребителя.
Источник этого пути — CelesTrak Space Weather CSV, не OMNI HRO/HRO2.

| Вход | Смысл в текущей подготовке |
| --- | --- |
| `f107`, sfu | Наблюдённый F10.7 предыдущего UTC-дня |
| `f107a`, sfu | Опубликованное центрированное 81-дневное среднее для текущего дня |
| `ap[0]` | Дневной Ap |
| `ap[1…4]` | Трёхчасовой Ap текущего интервала и интервалы 3, 6, 9 часов назад |
| `ap[5]` | Среднее восьми трёхчасовых значений с лагами 12…33 часа |
| `ap[6]` | Среднее восьми значений с лагами 36…57 часов |

Нужна история до 57 часов. С `--strict-observed-window` Loader
дополнительно требует все 81 наблюдаемые суточные величины за
текущий день ±40 дней и проверяет арифметику среднего с допуском
0,11 sfu, учитывающим округление поставщика. Значение CENTER81 без
этой проверки можно сохранить как непроверенное окно, но
`prepare-gt` для атмосферы требует полную наблюдаемую проверку.

В PowerShell сначала установите дополнение в то же окружение:

## Коэффициенты магнитного поля

Для IGRF, CHAOS, CM6, COV-OBS, LCS, SIFM и планет `fetch` получает
**полный выбранный набор коэффициентов**. Параметры
`--date/--start/--end` драйверов здесь не применяются.
Эпоху меняющейся модели выбирают при `prepare-gt --at` или
при экспорте снимка. Снимок фиксирован на выбранную эпоху.

### IGRF 13 и 14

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

В PowerShell:

### CHAOS и остальные земные модели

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

Примеры независимых запросов в Ubuntu:

### Планеты и Ганимед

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

### Форматы экспорта и числовая безопасность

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

## Ионосферные модели DIFI-6 и CM6 MIO

Эти модели не сводятся к одному статическому столбцу коэффициентов
Гаусса. Loader сохраняет независимые primary/induced Fourier-тензоры
и сезонную/суточную зависимость. Для GT используется отдельный класс
`IonosphericMIO`; обычный Gauss/legacy-экспорт отклоняется.

## Генерация турбулентности JF12

Для JF12 Loader генерирует безразмерный периодический векторный куб
по явному рецепту. Он не скачивается с сайта. Seed, сетка, длина ящика,
диапазон длин волн и спектральный показатель задаются пользователем.
Алгоритм `gt-randomstate-v1` сохраняет порядок случайных выборок
исходного генератора GT.

Сначала оцените ресурсы, затем выполните генерацию с тем же рецептом:

## Кэш, offline и локальные данные

### Что означают режимы происхождения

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

### Сетевой бюджет и политика CelesTrak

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



## Если команда не сработала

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

### Красный NativeCommandError при успешном результате

В Windows PowerShell 5.1 запись нативной программы в stderr при захвате stdout
может отображаться красным как NativeCommandError. Сообщение
`Preparing source: omni` — сообщение о ходе получения, не отказ Loader.
На снимке пользователя режим был validated_cache, программа вернула строки
T89/T96: это использование проверенного кэша, а не доказательство нового GET.
Реальный результат оценивают по коду завершения и ok в JSON.
Помощник из шага 3 читает потоки раздельно и сохраняет оба. Подавлять все
ошибки `$ErrorActionPreference = 'SilentlyContinue'` для этого не нужно.

### Где отказ ожидается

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

## Архитектура и Python API

### Где находится логика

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

### Пример Python API для T96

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

## Ответы на частые вопросы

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
