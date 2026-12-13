> Историческая приёмка сохранённого локального этапа. Для текущего проекта
> без встроенных научных данных используйте [инструкцию тестирования](../testing.md).

# Приёмка этапа 6 (0.6.0)

Проверяем старое поведение и шесть новых продуктов: CM6 core/static,
COV-OBS.x2 internal mean, LCS-1 static, SIFM core/static. Исходные GT/addon
не меняются. GitHub/PyPI пока не публикуются.

В PowerShell выполните:

```powershell
wsl --distribution Ubuntu --exec /home/user/gt-dataloader-stage0-20261203-py312/interpreters/cpython-3.12.10/python/bin/python3.12 -B -I /mnt/c/Users/User/Desktop/GTDataLoader-stage6-20261206/tools/user_check_stage6.py
$LASTEXITCODE
```

Проверка сначала подтверждает commit, полный список и SHA файлов, инструменты,
wheel/sdist и установленный код. Для каждого запуска создаются новые отчёты
и новые чистые установки; существующие отчёты не переписываются.

Ожидается без failures/errors/skipped:

- legacy source/wheel: по 190;
- unit source/wheel: по 694 (все прежние 457 + 237 новых);
- integration source/wheel: по 3;
- clean base и atmosphere: PASS, GT и pytest отсутствуют;
- прежние T89=24, T96=24, T15B=12, NRLMSIS=24, strict-window=1;
- IGRF 13/14 и четыре CHAOS: PASS;
- шесть Earth-продуктов, cache/offline/tamper, независимые коэффициенты: PASS;
- реальный неизменённый читатель/ядро GT: IGRF 2880, CHAOS 432 и Earth 648
  пространственных точек для каждого режима source/wheel;
- originals: 4992 unchanged; backup archives: PASS;
- коды CLI: request=2, source=3, data=4, environment=5;
- финальная строка `STAGE6 PASS: ... EARTH=6 PASS ...` и `$LASTEXITCODE` = `0`.

Любая ошибка, пропуск, тайм-аут, отличие SHA или ненулевой exit означает, что
приёмка не завершена. Пришлите полный вывод и путь REPORTS. Не отключайте
проверку сертификатов и защиту Windows. Сетевые проверки выполнены отдельно
агентом; пользовательская приёмка использует полные закреплённые авторские
файлы и фиксированные независимые эталоны, без требования повторной сети.

Важные научные ограничения перечислены в [Earth v1](../formats/earth-v1.md):
для временных CM6/SIFM нужен явный десятичный год источника; у CM6 два
компонента перекрываются в степенях 14–18 и не складываются автоматически;
COV — внутреннее среднее без ансамблей/ковариаций; LCS SHC — степени 1–185.
Публичный конструктор внешних данных и траектории GT — этап 10.

Дополнительные проверки агента: sdist с повторной сборкой wheel и всеми 887
тестами, Windows со всеми 694 unit-тестами и CLI без GT/pymsis/pytest,
воспроизведение независимых эталонов в отдельной среде, реальные HTTPS
загрузки и проверка восстановления из Git bundle и ZIP.
