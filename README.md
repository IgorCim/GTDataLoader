# GTDataLoader 0.11.1

Самостоятельный загрузчик и конвертер внешних данных для GTsimulation.
Он сохраняет исходные байты, происхождение, SHA256, единицы и временной закон,
проверяет данные и создаёт отдельные входные файлы потребителя. GT не является
зависимостью Loader. Исходные данные и установленные файлы GT не заменяются.

Подтверждённая среда: Linux / CPython 3.12.10. Базовый пакет требует NumPy;
`[atmosphere]` добавляет pymsis, `[mat]` — SciPy. Нативная Windows проверена
для базового Loader; полная проверка pymsis/GT выполняется в WSL. На данном
ПК Windows блокирует бинарный модуль pymsis; отключать защиту не требуется.

Публикационный проект содержит код, документацию, все тесты и метаданные
источников. Научные таблицы и эталонные массивы исключены из Git, wheel и sdist.
Полные научные тесты используют отдельный контрольный корпус; чистый клон
запускает явно выбранный `core` без этого корпуса. [Тестовые режимы](docs/testing.md).
Кодовый [patch GT](integrations/gtsimulation/README.md) поставляется отдельно;
исходные GT/аддон не меняются.

```bash
python -m pip install './gtdataloader-0.11.1-py3-none-any.whl[atmosphere]'
gtdataloader catalog --json
gtdataloader fetch --source omni --date 2023-10-15 --output-dir ./data --json
gtdataloader inspect --bundle ./data/bundle-UUID --rows 5 --json
gtdataloader validate --bundle ./data/bundle-UUID --json
```

`bundle-UUID` в примерах заменяется фактическим абсолютным путём из результата
команды. `fetch` обращается к источнику: доступность сервера и наличие данных
проверяются во время запроса. Для воспроизведения предусмотрены локальный
импорт и проверенный offline-кэш. Default OMNI создаёт T89 и T96 по 24 строки
при полном дне; пропуски не заполняются. Время UTC, интервалы `[start,end)`.

| Семейство | Поддерживаемые продукты | Входы и выходы |
|---|---|---|
| Драйверы | OMNI → T89/T96; TA15 → T15B; CelesTrak → NRLMSIS | ASCII/CSV → числовой NPZ; явный legacy NPY; пакет GT |
| IGRF | 13, 14 | NOAA TXT, SV → NPZ, снимок; полный IGRF14 reference; пакет GT |
| CHAOS | 7.18, 8.5; core/static | SHC и B-spline коэффициенты → NPZ, снимок, пакет GT |
| Земля | CM6 core/static, COV-OBS.x2 mean, LCS-1, SIFM core/static | Авторские SHC/сплайны → NPZ, снимок, пакет GT |
| Планеты | JRM09/JRM33, Cassini11/plus, Q3, O8, MBF_a_n, Langlais2019, MagModel4 | MOD, TXT, SHC, GZIP → NPZ, пакет GT |
| Ионосфера | DIFI-6, CM6 MIO | Все Fourier-члены → числовой NPZ; отдельный пакет MIO для GT |
| Галактика | JF12 turbulence, `gt-randomstate-v1` | Явная генерация → NPZ; необязательный MAT; пакет GT |

Полная [матрица поддержки](docs/support-matrix.md) различает подготовку
данных, экспорт и проверенного потребителя. UF23, Parker, Parker Uniform и
Uniform Helio в закреплённом GT 0.4.1 не требуют заявленных внешних файлов.
Источники для них не выдумываются.

Связь с GT: `fetch` → bundle → `prepare-gt` → отдельный manifest-пакет →
публичный аргумент модели companion GT `0.4.1+gtdl.1`. Обычный GT 0.4.1 новых
аргументов не имеет. Loader и потребитель устанавливаются в разные окружения
и не импортируют друг друга. [Рабочие примеры всех семейств](docs/gt-integration.md).

```bash
gtdataloader fetch --source igrf --generation 14 --output-dir ./igrf --json
gtdataloader prepare-gt --bundle ./igrf/bundle-UUID --at 2026-01-01T12:00:00Z --output-dir ./gt-inputs --json
gtdataloader validate-gt --input ./gt-inputs/gt-input-UUID/gt-input.json --json
```

```python
from datetime import datetime
from gtsimulation.magnetic_field.magnetosphere import Gauss

field = Gauss(datetime(2026, 1, 1, 12), 'IGRF', 'core', 14,
              coefficients_file='./gt-inputs/gt-input-UUID/gt-input.json')
bx_t, by_t, bz_t = field.get_field(20_000_000., 0., 0.)
```

Снимок привязан к своей эпохе; для CM6/SIFM требуется явный родной десятичный
год. T15B использует GSW и пяти­минутные интервалы. Атмосферный GT-пакет требует
полного наблюдённого 81-дневного окна; Ap[7] требует явного выбора storm-time.
MIO требует явного F10.7 и признания непроверенной применимости; обычный
`export --target gt/gt-legacy` для MIO запрещён. JF12 ограничен сетками 4…128;
512³ не поддерживается. Численные проверки не удостоверяют эмпирическую
точность модели при любых физических условиях.

Шесть прежних `download_*/load_*` доступны через `gtdataloader.api` и
`gtdataloader.compat.fetcher`. Верхнеуровневый `fetcher` и команда `gt-fetch`
не устанавливаются. [Миграция](docs/migration.md), [архитектура](docs/architecture.md),
[форматы](docs/support-matrix.md), [разработка и тесты](CONTRIBUTING.md), [внешний контрольный корпус](docs/testing.md),
[публикация](docs/releasing.md), [происхождение и условия](THIRD_PARTY_NOTICES.md).

Исходный аддон 1.0.3: `IgorCim/GTsimulation` commit
`be4bf16f3e699f721b26ca0c59a29e7c793ede82`. Лицензия кода GPL-3.0-only,
авторство и хеши исходных тестов сохранены в `provenance.json`. Лицензия кода
не присваивается автоматически научным файлам.
