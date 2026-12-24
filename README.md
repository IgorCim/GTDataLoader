# GTDataLoader

GTDataLoader готовит внешние данные для [GTsimulation](https://github.com/agmayorov/GTsimulation). Он получает или импортирует исходники, проверяет их и сохраняет отдельные пакеты с числовыми данными, единицами, временем и SHA-256 исходных файлов.

- **[Руководство по Loader](loader.md)** — установка, команды, модели, подготовка входов GT и физика преобразователя TA15-B.
- **[Проверки и результаты](testing.md)** — как повторить тесты и где проходят границы проверенного.

## Быстрый старт

В предварительной сборке `0.12.0.dev1` для T96 добавлен отдельный выбор
HRO/HRO2 с Dst из OMNI2: [источники, правило 30/35 минут и подключение к GT](docs/t96-hro.md).
Прежний часовой путь T89/T96 сохраняется.

Команды ниже рассчитаны на Python 3.12.

```bash
git clone https://github.com/IgorCim/GTDataLoader.git
cd GTDataLoader
python3.12 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python -m gtdataloader catalog --json
```

Для первого запроса можно скачать часовой OMNI за `2023-10-15`. При полном покрытии Loader выдаст по 24 строки для T89 и T96.

```bash
.venv/bin/python -m gtdataloader fetch --source omni --date 2023-10-15 --output-dir ./data --json
```

Для **TA15-B из пятиминутного NASA OMNI** используйте [`derive-ta15`](loader.md#ta15-b-из-пятиминутного-omni). GSW строится в двух режимах — со скоростью из OMNI или с прибавлением `29,78 км/с` к `Vy`.

Loader устанавливается отдельно. Для прежних пакетов используется [companion-сборка GT `0.4.1+gtdl.1`](integrations/gtsimulation/README.md); новый пятиминутный T96 требует [расширения `0.4.1+gtdl.2`](docs/t96-hro.md#передача-в-gt). На Windows базовый Loader запускается нативно, а проверенная среда для GT и атмосферного worker — Ubuntu в WSL. Научные файлы скачиваются или предоставляются отдельно. Лицензия кода — [GPL-3.0-only](LICENSE).
