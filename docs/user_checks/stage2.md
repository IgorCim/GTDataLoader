> Историческая приёмка сохранённого локального этапа. Для текущего проекта
> без встроенных научных данных используйте [инструкцию тестирования](../testing.md).

# Приёмка этапа 2

Проверенная полная среда: Linux / CPython 3.12.10. Нативная Windows проверяет
новые storage/transport тесты отдельно без GT и pymsis; это не полная поддержка
атмосферного worker Windows, который блокируется Smart App Control.

1. Прежние 190 тестов на source и wheel: failures=errors=skipped=0.
2. Все tests/unit на source и wheel, включая новые опасные входы/отказы,
   реальные процессы, HTTP, границы TTL, общий cooldown и покрытие CelesTrak.
3. Чистая установка только базового wheel: GT, pymsis и pytest отсутствуют.
4. Один запрос к локальному HTTP-серверу, cache hit, остановка сервера,
   offline replay без сети и с сохранением времени источника.
5. Повредить КОПИЮ NPY и КОПИЮ кэша. Обе отклоняются; исходный пакет читается.

Версионированные автономные скрипты, которым не нужен pytest:

```bash
python scripts/check_stage2_storage.py --output /tmp/storage-new
python scripts/accept_stage2.py --wheel dist/gtdataloader-0.2.0-py3-none-any.whl --wheelhouse /path/to/verified/wheelhouse --pip-wheel /path/to/pip.whl --output /tmp/accept-new
```

Output каждый раз должен быть НОВЫМ. Ожидаются CACHE_REUSE PASS,
OFFLINE_REPLAY PASS, TAMPER_REFUSAL PASS, STAGE2_STORAGE PASS и код 0.
У чистой установки дополнительно CLEAN_INSTALL PASS: GT absent; pymsis absent;
pytest absent. report.json и verification.json сохраняют доказательства.
Данные synthetic_fixture: это реальный HTTP на loopback, без внешних запросов
поставщикам. Числа [1.25,2.5] не являются физическими драйверами.

Прежние четыре продукта проверяются отдельно сравнением NPY, исходников,
манифестов и публичных результатов с закреплённой исходной версией. Их
численный смысл этап 2 не изменяет. Политика новой сети проверяется отдельно.
