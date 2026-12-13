# Пользовательская приёмка этапа 1

Сначала выполните 190 прежних случаев и 11 новых тестов на исходниках и wheel.
Используйте CPython 3.12.10 и версии из requirements-test.txt. Журналы этапа
сохраняют отдельные результаты каждой группы, включая ошибки и пропуски.

Для независимой установки используйте базовый Python, ещё не содержащий Loader:

```bash
python3.12 scripts/accept_stage1.py \
  --wheel dist/gtdataloader-0.1.0-py3-none-any.whl \
  --wheelhouse /path/to/verified/wheelhouse \
  --pip-wheel /path/to/verified/pip-wheel.whl \
  --output /tmp/gtdataloader-acceptance-new
```

Скрипт создаёт новое окружение только внутри нового output. Существующий output
не перезаписывается. Все установочные файлы берутся локально: pip, NumPy,
pymsis и новый wheel. GT и pytest не устанавливаются. Затем получаются четыре
синтетических контрольных продукта через установленный API и реальный worker.

Ожидается `CLEAN_INSTALL PASS: GT absent; pytest absent` и
`FOUR_PRODUCTS PASS: T89=1; T96=1; T15B=2; NRLMSIS=1; mode=synthetic_fixture`,
код завершения 0. `verification.json` содержит версии, хеш wheel, команды,
пути, результаты и режим проверки. `products/acceptance.json` содержит четыре
пути и контрольные числа. Эти входы синтетические и не подходят для науки.

Для текущего компьютера подготовленная команда PowerShell и реальные пути
будут выданы вместе с итоговым отчётом этапа. Linux-прогон не закрывает
известную блокировку нативного Windows и несовместимость Python 3.14.
