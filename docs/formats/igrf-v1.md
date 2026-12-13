> Актуальный публичный путь companion GT реализован и проверен в этапе 10.
> Ниже сохранён контракт canonical/legacy соответствующего этапа; его ограничения
> не заменяются новым протоколом. Подключение: [GT API](../gt-integration.md),
> полная [матрица](../support-matrix.md).

# IGRF 13/14 — формат и правила

API: `IGRFRequest(generation=13|14, output_dir=..., cache_dir=...,
input_file=None, offline=False, timeout=30)`. `fetch(request)` использует
точный URL поколения. `convert(request, file)` явно импортирует локальную
таблицу. Данные не подменяются другой версией при отказе. `fetch/convert`
создают новый общий пакет raw + canonical + manifest + validation без pickle.
Установка требует только NumPy, GT/SciPy/pymsis не нужны.

`gauss-igrf-v1`, `canonical/igrf.npz`, все массивы числовые:

| Член | Тип / форма | Смысл |
|---|---|---|
| generation | int16 scalar | 13 или 14 |
| epochs | float64 E | 1900,1905,…,2020/2025 |
| n,m | int16 195 | степень и порядок |
| kind | uint8 195 | 0=g, 1=h, h(n,0) запрещён |
| coefficients | float64 E×195 | nT, естественный порядок g10,g11,h11,… |
| presence | bool E×195 | формальный диапазон степени (10 до 2000, 13 с 2000) |
| sv | float64 195 | nT/year, производная отдельно от поля |
| sv_presence | bool 195 | n<=8; выше — явные нули официальной таблицы |
| sv_interval | float64 2 | [2020,2025] или [2025,2030], закрытый интервал |

Все 195 строк оригинала обязательны. Отсутствующие строки, повторы,
несогласованные заголовки/единицы/эпохи, NaN/Inf, неверная версия и ненулевые
значения за официальным пределом степени отклоняются. Явные исходные нули
сохраняются; маска различает формальную усечённость и числовое значение ноль.
Сохранение исходных float64 не превращает научную модель в точное измерение.

Нормировка Schmidt semi-normalised, радиус 6371.2 km, Земля, внутреннее
основное поле; геоцентрические сферические координаты, долгота на восток
положительна. Метаданные включают parser/converter profile, источник с URL,
SHA/размером/временем/режимом и закрытый `validity_decimal_year_closed` в
processing. Старое half-open driver coverage остаётся null для IGRF.

`select_coefficients(bundle, at)` возвращает все 195 коэффициентов и индексы.
Между эпохами линейная интерполяция; в прогнозе `C_last + dt*SV`.
Дата ISO приводится к UTC, включая секунды/микросекунды и високосный год;
decimal year — elapsed_seconds / year_seconds. Границы сначала проверяются
как UTC, чтобы микросекунда после конца не исчезла при float64-округлении.
Допускается конечный decimal year; bool/NaN/Inf запрещены. Отказ за штатным
сроком — ошибка данных / CLI code 4. Fortran extended extrapolation не включена.

`export(bundle, output, at=..., target='canonical')` создаёт новый пакет с
полной моделью и `canonical/snapshot.npz`, схема `gauss-snapshot-v1`:
generation/n/m/kind как выше, epoch float64 scalar, coefficients float64 195,
presence bool 195. Точная UTC-дата и decimal year находятся в processing.
Loader проверяет снимок против полной модели и запрещает его выбор на другую
дату. Для другой даты создаётся новый экспорт из модели. Изменять готовый
пакет или переиспользовать снимок как произвольную временную модель нельзя.

`export(..., target='gt-legacy')` — явный объектный NPY; по умолчанию экспорт
IGRF остаётся каноническим. Устаревший target='gt' относится к драйверам,
для IGRF требуется явный `gt-legacy`. Без at экспортируется весь ряд с
**вычисленной конечной эпохой**, а не производной вместо коэффициентов:
`years(E+1)`, `g/h(E+1,13,14)`, `gh(E+1,195)`. g/h индексируются `[epoch,n-1,m]`.
Со снимком первая размерность 1. Округления float16 нет; slope не требуется.

Legacy encoding v1 детерминирован: фиксированные NumPy reconstruction opcodes
protocol 3, только сгенерированные числовые массивы и словарь years/g/h/gh.
Loader регенерирует ожидаемые байты из проверенного NPZ и сравнивает их;
он **не исполняет входной pickle**, даже при validate/replay/inspect.
Произвольные объектные NPY не являются входным форматом конвертера.
GT-потребитель открывает только доверенный собственный экспорт с явным pickle.

Проверены настоящий LoadGaussCoeffs и ядро поля закреплённого GT 0.4.1.
Полный ряд соответствует GT для UTC-полуночей. Старый читатель отбрасывает
время внутри суток; для него используется точный снимок. Сам старый GT
читатель не ограничивает дату одноэлементного ряда; эту границу обеспечивает
Loader selector и manifest. Конструктор Gauss пока не принимает внешний
файл публичным аргументом: gt_profile остаётся not_certified, интеграция
конструктора и исправление времени — отдельная работа этапа 10. Loader не
копирует файлы в установленный GT и не меняет `load_earth_reference`.

CLI:

```bash
gtdataloader fetch --source igrf --generation 14 --output-dir ./data --json
gtdataloader convert --source igrf --generation 13 --input ./igrf13coeffs.txt --output-dir ./data --json
gtdataloader export --bundle ./data/bundle-UUID --at 2025-01-01T00:00Z --output-dir ./snapshots --json
gtdataloader export --bundle ./data/bundle-UUID --at 2026-01-01T00:00Z --target gt-legacy --output-dir ./legacy --json
gtdataloader fetch --source igrf --generation 14 --offline --cache-dir ./shared-cache --output-dir ./offline --json
```

--date/--start/--end и параметры качества драйверов не подходят fetch IGRF:
он получает всю модель. Дату задают при экспорте. API source_cache использует
прежние проверки HTTPS/лимитов/URL/версии/SHA, явный offline и отсутствие
скрытого stale fallback. Локальный импорт записывает время импорта, не выдаёт
его за доказанное время получения у поставщика.
