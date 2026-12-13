# CLI v1

Операции: fetch, convert, export, validate, inspect, catalog.
`--json` допускается до или после подкоманды. Машинный stdout — один JSON
gtdataloader-cli-v1: schema, operation, ok, result либо error(kind,message,code,
при наличии cause/next_attempt_at). Прогресс/диагностика идут в stderr.
Help/version печатают справку/версию обычным текстом.

| Код | Значение |
|---|---|
| 0 | Полный успех выбранной операции |
| 2 | Неверный запрос/модель/флаг/интервал |
| 3 | Источник/сеть/нет кэша для offline/cooldown |
| 4 | Качество, покрытие, схема или целостность данных |
| 5 | Запись/окружение/нет optional extra/worker timeout/отмена |

Прежний CLI-флаговый путь сохраняет прежние 0/1/2 и отдельно не меняется.
Нет молчаливого перехода с плохого источника на иной год/набор или stale cache.

Fetch/convert: --source omni/ta15/celestrak; --date YYYY-MM-DD ИЛИ --start +
--end. Часовые/пятиминутные UTC границы, максимум 366 дней. Даты с зоной
переводятся в UTC; без зоны — UTC. Модели повторяются через --model; default
OMNI выбирает t89+t96, TA15 — t15b, CelesTrak — nrlmsis. Несовместимые флаги
отклоняются до получения/записи. output-dir по умолчанию ./gtdataloader-data.

Fetch: --input-dir для явного local_import, --offline только для проверенного
кэша, --cache-dir, --canonical-only, --timeout (0,300]. Convert: --input файл
или каталог и --format canonical/gt-npy. Один файл через границу года не
подменяет отсутствующий второй год: используйте каталог с обоими файлами.
TA15 flag 2 разрешается только --allow-provider-interpolation. CelesTrak
--dataset auto/all/recent и --strict-observed-window задаются явно.

`export --bundle ... --target gt --output-dir ...` создаёт новый пакет без
сети и pymsis; исходный пакет не меняется. Коэффициентные gt-legacy/MAT и
снимки --at для Gauss не поддерживаются до соответствующих этапов.
`inspect --bundle ... --rows 5` сначала проверяет пакет, затем показывает
реальные метаданные, значения и маски; rows ограничен 0..1000. `validate`
проверяет хеши, размеры, безопасные схемы и связи canonical/GT/source/time.
Каталог не скачивает данные; not_supported означает отсутствие реализации.

SourceCache может остаться после ошибки качества: проверенный исходник не
является опубликованным пакетом модели. Ошибка выбранной модели не публикует
готовый bundle. Числа в synthetic_fixture-приёмке не являются научными входами.
