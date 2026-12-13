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
