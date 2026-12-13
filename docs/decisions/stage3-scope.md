# Этап 3: контракты до реализации CLI

Основа: принятый b75abaf1f455b6cb4fd063b732aeb4156f1b806b, 190+190 и 136 тестов.
Старые шесть функций, CLI-флаги совместимости и исходные тесты не изменяются.
Новый fetch/request обслуживает только OMNI/T89/T96, TA15/T15B и CelesTrak/NRLMSIS.

1. UTC [start,end), date ИЛИ start/end, целый час либо 5 минут, максимум 366 дней.
   Default OMNI — оба продукта, один источник/год; отказ одной группы запрещает
   публикацию общего готового пакета. Default output ./gtdataloader-data.
2. SourceCache/новая CelesTrak policy используются в новом сетевом пути. Explicit
   input-dir/input-file — local_import, offline — только проверенный кэш.
   Режимы не подменяют друг друга; source time/hash/URL сохраняются по каждому файлу.
3. Новый числовой NPZ: драйверы и явные boolean-маски, нули только под false-маской.
   GT NPY воспроизводит прежнюю схему/числа, включая NaN невыбранной OMNI-группы.
4. TA15: четыре прежних драйвера + наклон GSW(rad), скорость GSE(km/s), флаги.
   Ancillary mask доказывает только конечность, не готовность GSW-преобразований.
   Координаты не переименовываются. Преобразования/интеграция GT — этап 10.
5. NRLMSIS: прежний отдельный pymsis worker, parent не импортирует pymsis.
   Сверка результата с независимой арифметикой F107/F107a/ap[7], даты точны.
   Default сохраняет provider center81 с явным НЕПРОВЕРЕННЫМ полным окном.
   Strict-observed-window требует 81 OBS-день и сверяет среднее. Допуск 0.11 sfu
   выведен из квантования дневных и итогового значений до 0.1 sfu; это явно
   выбранный допуск представления, не погрешность физической модели.
6. API fetch/convert/export/select_inputs/inspect; select выбирает содержащий
   интервал, вне покрытия (включая end) отказ. Export создаёт новый пакет без сети.
7. CLI fetch/convert/export/validate/inspect/catalog. JSON stdout, прогресс stderr.
   Коды 0/2(request)/3(source)/4(data)/5(environment/write). Старый CLI отдельно.
   Неподдержанные модели/форматы отклоняются, план каталога не означает готовность.
8. validate проверяет также masks/выбранные модели, source records, координаты,
   единицы, actual time, canonical↔GT/CSV и разрешение provider interpolation.
9. После блоков 190 прежних случаев source/wheel + принятые 136 + новые сценарии.
   Физика GT не меняется. Source/wheel и чистая установка, часть без pymsis —
   нативная Windows; полный worker — Linux CPython 3.12.10.
10. Пользователь получает тестовые исходники, точные команды, строки/числа/коды,
    JUnit/JSON, SHA, безопасные копии и проверенное восстановление.

Первичные ссылки: NASA OMNIWeb documentation; TA15 authors model description
https://geo.phys.spbu.ru/~tsyganenko/TA15_Model_description.pdf (таблица 19 полей,
получена из индексированного первичного описания; прямой PDF-tool недоступен);
https://celestrak.org/SpaceData/SpaceWx-format.php (centered 81-day arithmetic mean).
Сеть поставщиков и научная независимость не выдаются за проверку синтетики.
