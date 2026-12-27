# Публичный потребитель GT — отдельный кодовый patch

`GTsimulation-external-inputs.patch` содержит два коммита: реализацию явных
внешних входов GT и описание отдельной поставки. Научные таблицы, бинарные
сборки GT и исходные каталоги данных в patch не входят.

- Базовый GT: `095dc71b0561cbe19a7ee436f65eda62fc2baff3`.
- Проверенная companion-ветка: `e8717377337d26e9e1700cfc098970fb1b7383d5`.
- Версия установленного потребителя: `0.4.1+gtdl.1`.
- SHA256 patch: `e946342ba0f5657b6b03046251e688ba9ea07a330ab2c2cd8e0ec399023d0eed`.

Применение проверено на отдельной копии базового коммита: получено точное Git-дерево
companion-ветки. Работайте в своей копии GT и новой ветке `codex/`:

```bash
git switch -c codex/gtdataloader-inputs 095dc71b0561cbe19a7ee436f65eda62fc2baff3
git am /absolute/path/to/GTsimulation-external-inputs.patch
python3.12 -m pip install . --config-settings=cmake.define.BUILD_GEANT4_COMPONENTS=OFF
```

Исходный GT 0.4.1 новых keyword-only аргументов не имеет. Loader устанавливается
отдельно; GT получает только явный manifest-пакет через публичный API.
[Конструкторы, единицы и ограничения](../../docs/gt-integration.md).
Старые вызовы без новых аргументов сохраняются. Patch включает необходимые
GPL/MIT notices и тестовый код потребителя. Полные научные проверки требуют
входов, подготовленных Loader в отдельной тестовой среде.

Публикация этого patch не выполняет push в репозиторий автора GT и не меняет
чужие рабочие ветки. Upstream PR или merge — отдельное согласованное действие.

## Расширение для T96 HRO/HRO2

Пятиминутная схема `drivers-t96-hro-v1` требует **`0.4.1+gtdl.2`**. После
базового patch, в той же отдельной копии GT и до установки пакета, примените
[дополнительный текстовый patch](../../docs/integrations/GT-t96-hro.patch):

```bash
git apply --check /absolute/path/to/GTDataLoader/docs/integrations/GT-t96-hro.patch
git apply /absolute/path/to/GTDataLoader/docs/integrations/GT-t96-hro.patch
python3.12 -m pip install . --config-settings=cmake.define.BUILD_GEANT4_COMPONENTS=OFF
python3.12 -c "import importlib.metadata as m; print(m.version('GTsimulation'))"
```

Ожидаемая версия — `0.4.1+gtdl.2`. Патч расширяет читатель T96, проверяет
пятиминутные интервалы и выбранные метки Dst. Прежние пакеты и вызовы без
внешних файлов сохраняют прежнее поведение. В source/wheel повторены 48
контрактов и 23 прежние настройки; контрольные старые траектории совпали
побайтово. Научных таблиц и бинарных сборок в дополнительном patch нет.

Loader устанавливается в своё окружение; GT может читать готовые пакеты
без установленного Loader. `input_file` получает путь к `gt-input.json`,
а `reference_file` — отдельную IGRF-опору геометрии. В WSL используйте Linux-пути
к видимым файлам (`C:\...` соответствует `/mnt/c/...`).
[Все команды T96](../../loader.md#t96-omni2-hro-и-hro2) ·
[Живые проверки и Dst](../../testing.md#свежая-цепочка-t96-и-ручная-проверка-dst)
