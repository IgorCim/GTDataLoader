# Разработка и тестирование

Проект содержит рабочий код, документацию, весь тестовый код и метаданные
источников. Авторские таблицы коэффициентов, NPZ/NPY/MAT с данными и массивы
научных эталонов поставляются отдельно. Их нет в Git, wheel и sdist.

Подтверждённая среда — Linux CPython 3.12.10. На Windows с блокировкой pymsis
используйте WSL Ubuntu; политика безопасности Windows не меняется.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt -r requirements-release.txt
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/python -B -I scripts/run_release_tests.py --project . --mode source --profile core --output /tmp/gtdl-core-source
.venv/bin/python -m build --no-isolation
.venv/bin/python -m twine check --strict dist/*
.venv/bin/python -B -I scripts/check_distributions.py --project . dist/*.whl dist/*.tar.gz
```

`core` использует синтетические входы и проверяет старый API/CLI, транспорт,
кэш, драйверные контракты и публикационные инструменты. Это ограниченный
профиль; он не называется полной научной приёмкой. Его состав и точные числа
зафиксированы в `tests/core-profile.json`. В GitHub CI он проверяется для
исходников и отдельно установленного wheel.

**Все научные тесты сохранены.** Полный профиль требует отдельного контрольного
набора, проверенного по `test-data-manifest.json`. Создайте частную рабочую
папку и устанавливайте исходники для полного прогона из неё:

```bash
python -B -I scripts/prepare_test_workspace.py --data-root /path/to/external/reference --output /tmp/gtdl-full-workspace
python3.12 -m venv /tmp/gtdl-full-env
/tmp/gtdl-full-env/bin/python -m pip install -r /tmp/gtdl-full-workspace/requirements-test.txt
/tmp/gtdl-full-env/bin/python -m pip install --no-deps --no-build-isolation -e /tmp/gtdl-full-workspace
/tmp/gtdl-full-env/bin/python -B -I /tmp/gtdl-full-workspace/scripts/run_release_tests.py --project /tmp/gtdl-full-workspace --mode source --profile full --output /tmp/gtdl-full-source-results
```

Для wheel создайте ещё одно окружение, установите туда зависимости и wheel,
запустите тот же полный набор с `--mode wheel`. Входные данные читаются из
отдельного набора; публикационная копия и оригинальные папки GT не меняются.
Отсутствие данных даёт явный отказ, а не skipped или ложный полный PASS.

[Подробная инструкция и происхождение данных](docs/testing.md).
Старые 190 тестов и научные утверждения существующих тестов не ослабляются.
Исправления физики требуют отдельного изменения и независимого эталона.
