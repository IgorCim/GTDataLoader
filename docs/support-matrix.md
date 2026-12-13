# Итоговая матрица поддержки

Профиль потребителя: companion GT `0.4.1+gtdl.1`, базовый GT commit
`095dc71b0561cbe19a7ee436f65eda62fc2baff3`. Исходный GT 0.4.1 остаётся контрольной
версией. `ready` в каталоге описывает работу Loader, а `gt_consumer` — отдельный
явный интерфейс companion. Наличие файла не означает пригодность любой модели.

| Продукты | Raw / canonical | Явный выход и потребитель | Существенные ограничения |
|---|---|---|---|
| OMNI T89, T96 | Годовой ASCII / driver NPZ | legacy NPY; `Tsyganenko(input_file, reference_file)` | GSM; час `[start,end)`; полный IGRF14 reference |
| TA15 T15B | Годовой ASCII / driver NPZ | legacy NPY; тот же конструктор | GSW, GSE-вектор скорости отдельно, 5 минут; интерполяция поставщика только явно |
| NRLMSIS 0/2.0/2.1 | CelesTrak CSV / NPZ | legacy NPY; `GTnrlmsis(input_file)` | Полное observed CENTER81 для GT-пакета; daily/storm выбираются явно |
| IGRF 13/14 | NOAA TXT / числовой NPZ | Снимок, явный legacy NPY, `Gauss(coefficients_file)` | Календарный UTC, SV, пределы 2025/2030 включительно |
| IGRF14 reference | Тот же полный ряд | `prepare-gt --purpose earth-reference` | 1900…2030; опора Tsyganenko/симулятора, не снимок |
| CHAOS 7.18/8.5 core/static | SHC, B-spline / NPZ | Снимок, legacy NPY, Gauss | Core order 6; шкала 365.25; static 21…185; без внешних CHAOS-компонент |
| CM6 core/static | SHC / NPZ | Снимок, legacy NPY, Gauss | Core 1…18 и static 14…120 перекрываются; родной год, без автоматического суммирования |
| COV-OBS.x2 | Сплайны / NPZ | Снимок, legacy NPY, Gauss | Только internal mean 1840…2020; без ковариаций и ансамбля |
| LCS-1 | SHC / NPZ | Static, legacy NPY, Gauss | Полные степени 1…185; не подмена сеткой аномалий |
| SIFM final-01t_15 | SHC / NPZ | Core/static отдельно, Gauss | Core 1…13, static 14…70; родной десятичный год |
| JRM09/JRM33 | PDS MOD / NPZ | Static, legacy NPY, Gauss | Исходные степени 20/30; GT 10/18; внешний диполь JRM33 исключён |
| Cassini11/plus, Q3, O8, MBF_a_n, MagModel4 | Закреплённый GT archive / NPZ | Static, legacy NPY, Gauss | Шесть архивных источников не объявляются свежими авторскими данными; точные радиусы/системы координат |
| Langlais2019 | Авторский GZIP / NPZ | Static, legacy NPY, Gauss | Mars, радиус 3393.5 км, степень 134 |
| DIFI-6, CM6 MIO | Полные Fourier-тензоры / NPZ | `prepare-gt`; `IonosphericMIO(input_file)` | Обычный Gauss/legacy-экспорт запрещён; F10.7 явно; QD/quiet applicability не удостоверена |
| JF12 turbulence | Явная генерация / NPZ | MAT с `[mat]`; `JF12mod(input_file)` | MT19937, RMS=1, seed и рецепт; сетки 4…128; 512³ запрещена |
| UF23, Parker, Parker Uniform, Uniform Helio | `not_required` | Прежний GT | В закреплённой версии не требуют заявленных внешних файлов |

Форматы: [общий bundle](formats/bundle-v1.md), [драйверы](formats/drivers-v1.md),
[IGRF](formats/igrf-v1.md), [CHAOS](formats/chaos-v1.md), [Земля](formats/earth-v1.md),
[планеты](formats/planetary-v1.md), [MIO](formats/mio-v1.md), [JF12](formats/jf12-v1.md).
Новый протокол числовой: object/pickle, опасные пути и симлинки запрещены.
`gt-legacy` — отдельный явно выбранный объектный NPY для старого читателя;
канонический NPZ им не заменяется. [Примеры GT](gt-integration.md).

Подтверждённые численные проверки этапа 10: IGRF 2880 точек (0.1 nT), CHAOS
432, остальные земные 648, планеты 756 (по 0.01 nT), драйверы 264 (0.01 nT),
MIO 1296 (0.01 nT), JF12 91 (1e-5 nT); семь независимых траекторий (0.05 м).
Это заранее выбранные сетки и допуски; точность эмпирических моделей относительно
наблюдений этими тестами не устанавливается. NRLMSIS сопоставлен с явным
реальным pymsis, без заявления независимой эмпирической проверки атмосферы.

Старый диагностический GT-набор содержит известный DIFI missing-file failure
и четыре пропуска тяжёлых/необязательных режимов. Он не объявляется полностью
успешным. Новый MIO-конструктор и старые defaults проверяются отдельно.
Непроверенные платформы, произвольные новые версии моделей, CHAOS external,
CM6 tides, COV-OBS ensembles и JF12 512³ не включаются в обещания выпуска.
