# Общий пакет v1

API: `create_bundle(output_dir, files, metadata)`, `validate(bundle)`,
`inspect(bundle)`, `replay_bundle(bundle, output_dir)` из `gtdataloader.api`.
`BundleFile(path, content, role, schema)` принимает bytes или обычный Path.
`bundle_metadata(...)` создаёт полный шаблон с явными null неизвестных полей.

Каждый результат — новый `bundle-<UUID>` с raw/, canonical/, необязательным gt/,
manifest.json и validation.json. Пакеты считаются неизменяемыми: записи поверх
готового результата API не выполняет. Файлы намеренно доступны для копирования;
это не защита от владельца файловой системы, который может их изменить.

Manifest `gtdataloader-bundle-v1` хранит origin, model, coverage, science,
versions, quality, processing, references, gt_profile и files. Origin различает
network, validated_cache, offline_replay, local_import, gt_archive, generated;
содержит время получения, URL запроса/ответа, release и ссылку на исходный пакет.
Время создания отдельно; UTC указан явно. Coverage — requested/actual с
start/end_exclusive либо null. Actual должен включать requested. Для известных
legacy-продуктов проверяется точное совпадение actual с временной осью файла.

Science включает единицы, координаты, нормировку, положительный радиус (км),
временной закон и исходные/экспортированные min/max степеней. Эти значения
не вычисляются хранилищем из имени файла. Версии парсера/конвертера и ссылки
неизвестного происхождения остаются null, ограничения явно перечисляются.

Files перечисляет каждый полезный файл: относительный POSIX path, role,
schema, size и SHA256. Служебный validation.json точно привязан к SHA256
manifest.json и проверяется заново; его passed сам по себе не принимается
за доказательство. Лишние файлы, traversal, symlink/hardlink, Windows reserved
names, case collisions и неизвестные схемы отклоняются. SHA256 подтверждает
целостность относительно манифеста, не авторство или научный источник.

Схемы: raw-bytes-v1 только в raw; numeric-npy-v1 / numeric-npz-v1 в canonical
или gt; legacy-t89-v1 / legacy-t96-v1 / legacy-ta15-v1 / legacy-msis-v1
используют прежние проверяющие функции. Невыбранные NaN OMNI не портят T89.
Объектные массивы/pickle не читаются. Числовые схемы допускают bool, числовые
и временные массивы без NaN/Inf/NaT; NPZ — ограниченные уникальные NPY-члены.
Канонические схемы с масками добавлены в этапе 3: см. drivers-v1.md.

Лимиты v1: 64 файла, 64 MiB/файл, 256 MiB/пакет, 1 MiB/JSON. У NPZ сумма
распакованных членов <=64 MiB. Размер массива проверяется по заголовку до
выделения памяти; поддерживаются NPY 1.0/2.0. Размеры будущих крупных моделей
изменяются только явным новым профилем, не отключением проверок.

Validation scope: integrity_and_declared_numeric_schemas. `gt_certified=False`
и gt_profile.status=not_certified обязательны в этапе 2. Даже успешная проверка
старой числовой схемы не заменяет независимый научный эталон и интеграцию GT.

Публикация: собственный .pending-каталог, fsync файлов, полная проверка, rename
в пределах одного диска. Ошибка/отмена удаляет только свой staging. После
os._exit может остаться неопубликованный staging; автоматически удалять чужие
каталоги нельзя. Проверяется локальная NTFS/ext4; гарантия — атомарная видимость,
не универсальная устойчивость к отключению питания. Старый пакет сохраняется.

В 0.4 добавлены числовые gauss-igrf-v1 / gauss-snapshot-v1 и закрытая область действия IGRF в processing. Явный gt-legacy-gauss-v1 проверяется сравнением с детерминированными байтами из канонических массивов; pickle не исполняется. См. igrf-v1.md.
