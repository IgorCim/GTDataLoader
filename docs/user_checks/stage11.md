> Историческая приёмка сохранённого локального этапа. Для текущего проекта
> без встроенных научных данных используйте [инструкцию тестирования](../testing.md).

# Пользовательская приёмка этапа 11

В PowerShell:

```powershell
wsl --distribution Ubuntu --exec /home/user/gt-dataloader-stage0-20261203-py312/interpreters/cpython-3.12.10/python/bin/python3.12 -B -I /mnt/c/Users/User/Desktop/GTDataLoader-stage11-20261213/tools/user_check_stage11.py
$LASTEXITCODE
```

Проверка создаёт новые частные окружения/каталоги, не меняет исходный GT,
аддон и принятые этапы. Она проверяет SHA выпуска, source/wheel, прежние
190 тестов, все новые unit/integration, четыре чистые установки, реальные
публичные входы GT, независимые поля/траектории и неизменность 4992 оригиналов.
Конечная строка `STAGE11 LOCAL ACCEPTANCE PASS`, затем `$LASTEXITCODE` = **0**
означает успешную локальную техническую проверку согласованного набора.

Отдельная проверка готовности публикации:

```powershell
& 'C:\Users\User\AppData\Local\Programs\Python\Python312\python.exe' -B -I 'C:\Users\User\.codex\worktrees\gtdataloader-stage11\GTDataLoader\scripts\check_publication.py' --project 'C:\Users\User\.codex\worktrees\gtdataloader-stage11\GTDataLoader'
$LASTEXITCODE
```

Пока есть неподтверждённые условия файлов, ожидаются
`PUBLICATION HELD: ... unresolved files` и код **3**. Это ожидаемый отказ
публикации; он не подменяется техническим PASS и не означает поломку Loader.
После подтверждения условий ожидается код **0**, отдельный новый отчёт и
реальный прогон GitHub CI. PyPI также требует регистрации/настройки аккаунта.
