> Актуальный публичный путь companion GT реализован и проверен в этапе 10.
> Ниже сохранён контракт canonical/legacy соответствующего этапа; его ограничения
> не заменяются новым протоколом. Подключение: [GT API](../gt-integration.md),
> полная [матрица](../support-matrix.md).

# Planetary v1 — этап 7 / 0.7.0

Loader подготавливает девять постоянных внутренних полей. Он не моделирует
внешние токи, магнитосферу, индукцию или вековой ход и не преобразует координаты
между системами тел. Публичное подключение внешних файлов и траектории GT — этап 10.

| `--model` | Тело | Степени источника | Степени GT | Радиус, км | Поставка |
|---|---|---:|---:|---:|---|
| jrm09 | Jupiter | 1–20 | 1–10 | 71492 | NASA PDS JRM09.MOD |
| jrm33 | Jupiter | 1–30 | 1–18 | 71492 | NASA PDS JRM33.MOD |
| cassini11 | Saturn | 1–12 | 1–11 | 60268 | закреплённый GT archive |
| cassini11plus | Saturn | 1–14 | 1–14 | 60268 | закреплённый GT archive |
| q3 | Uranus | 1–3 | 1–2 | 25600 | закреплённый GT archive |
| o8 | Neptune | 1–8 | 1–3 | 24765 | закреплённый GT archive |
| mbf_a_n | Mercury | 1–3 | 1–3 | 2440 | закреплённый GT archive |
| langlais2019 | Mars | 1–134 | 1–134 | 3393.5 | авторский Zenodo Langlais2019.sh.gz |
| magmodel4 | Ganymede | 1–2 | 1–2 | 2631.2 | закреплённый GT archive |

Все коэффициенты — nT, Schmidt semi-normalised, без фазы Condon–Shortley.
Нормировка и радиус не заменяются земными. Радиусы исходников совпадают с
профилями закреплённого GT, поэтому пересчёт коэффициентов по радиусу не нужен.
При смене радиуса внутреннего поля потребовался бы множитель
`(a_source/a_target)^(n+2)`; этот релиз смену радиуса не предлагает.

Полные байты и SHA256/размер/URL закреплены в `planetary_profiles.py`.
Для трёх авторских поставок origin отражает network/validated_cache/offline_replay
или local_import. Для шести архивных источников origin остаётся `gt_archive`;
реальный канал получения записан отдельно в `quality.source_records[].mode`.
Архив GT — точный commit `be4bf16f3e699f721b26ca0c59a29e7c793ede82`, а не
обещание текущей авторской версии. Локальный импорт требует точных архивных
байтов, включая LF; исходные Windows-копии GT не переписываются ради импорта.
Обновление источника требует нового проверенного профиля; latest/fallback нет.

```bash
gtdataloader fetch --source planetary --model jrm33 --output-dir ./jrm33 --json
gtdataloader export --bundle ./jrm33/bundle-UUID --target gt-legacy --output-dir ./exports --json
gtdataloader fetch --source planetary --model jrm33 --offline --cache-dir ./jrm33/.cache --output-dir ./replay --json
gtdataloader convert --source planetary --model langlais2019 --input ./Langlais2019.sh.gz --output-dir ./mars --json
```

```python
from gtdataloader import api
result = api.fetch(api.PlanetaryRequest('q3', output_dir='./uranus'))
coeff = api.select_coefficients(result['bundle'])  # разрешённый диапазон 1..2
legacy = api.export(result['bundle'], './exports', target='gt-legacy')
```

В `canonical/planetary.npz` схема `gauss-planetary-v1`: scalar `profile` int16;
`source_values` float64 содержит **все** внутренние коэффициенты источника в
порядке g10,g11,h11,g20,…; `external_values` float64 содержит только отдельные
G10,G11,H11 JRM33 (три значения; у остальных массив пуст).
`n,m` int16, `kind` uint8 (g=0,h=1), `presence` bool и `coefficients` float64
содержат полный явный диапазон, используемый GT. Пропущенные коэффициенты
не считаются нулями; нули должны присутствовать в поставке. Все массивы конечны,
числовые, с точными dtype/shape; NPZ читается только с allow_pickle=False.

`raw/` сохраняет заголовки, разрешение и дополнительные статистики PDS, не
выдумывая их научную интерпретацию. JRM09 не содержит внешнего диполя, JRM33
содержит; внешние коэффициенты JRM33 не прибавляются к внутренним.
Полные старшие степени Cassini11/Q3/O8 сохраняются для воспроизводимости,
но не объявляются разрешённым физическим полем и не попадают в экспорт GT.
Усечение записывается в processing. JRM33 — имя выпуска по 33 орбитам, не степень.

Default export — новый canonical bundle. Явный `gt-legacy` даёт объектный NPY
`years/g/h/gh` для старого читателя GT; Loader создаёт байты детерминированно и
проверяет их без исполнения pickle. Входящие объектные NPY и произвольные MAT
не поддерживаются. Файлы .MOD, .sh.gz и архивный .shc.txt — различные форматы,
суффикс .shc.txt здесь не означает стандартный многовременной SHC.

GT `years` — только метка сериализации из архивного профиля. Например,
2008.5 у MagModel4 не является эпохой прогноза для данных Galileo+Juno.
`--at`, UTC-окна и драйверные флаги отвергаются с code 2. У постоянных моделей
нет выдуманного интервала годности. Старые временные API IGRF/CHAOS/Earth не меняются.

Jupiter использует System III (1965), east longitude. Saturn — System III,
осесимметричное поле. Uranus/Neptune — исходные системы тел с правой восточной
долготой. Mercury — MBF. Mars — планетоцентрические координаты. MagModel4 —
Gsph: угол от оси вращения, нулевая долгота направлена от Ганимеда к Юпитеру.
Подмена Gsph земной географической системой запрещена. В raw O8 ошибочно
упомянут Uranus/O3; байты сохранены, правильная идентичность Neptune O8 явно
проверяется и отражается в предупреждении.

Независимые контроли: NASA PDS / Zenodo; PlanetMag (закреплённый commit,
Gauss → nT ×100000); таблица 5 Cao для Cassini11+; таблица 2 Wardinski для
MBF_a-n; HTML-таблица 2 Jia для MagModel4. Обозначения Wardinski h21/g22 и
h31/g32 проверены по изображениям формул издателя. h22 MagModel4 = −5.4 nT
согласно HTML издателя и GT; спорное извлечение PDF не используется как эталон.
Это MagModel4 dipole+quadrupole, а не модель dipole+induction.

Поле проверяется независимым SHTOOLS 4.13.1 с Schmidt/csphase=1 и радиусами
в метрах; для Jupiter дополнительно standalone PSH. Точные полюса проверяются
аналитическими пределами Pn0 и Pn1, поскольку Fortran SHTOOLS на полюсе
завершает процесс с кодом 0. Наличие полного JSON/NPZ-результата обязательно.
Допуски зафиксированы до реализации: 1e−9 nT для коэффициентов, 0.01 nT для поля.
Эталонные пакеты и GT не входят в runtime-зависимости Loader.

Источники и ссылки:

- [PDS Juno model archive](https://pds-ppi.igpp.ucla.edu/data/JNO-J-3-FGM-CAL-V1.0/DATA/MODEL/)
- [JRM09](https://doi.org/10.1002/2018GL077312), [JRM33](https://doi.org/10.1029/2021JE007055)
- [Cassini11 erratum](https://doi.org/10.1126/science.aav6732), [Cassini11+](https://doi.org/10.1016/j.icarus.2019.113541), [дополнительная таблица A1](https://doi.org/10.3847/PSJ/ac173c)
- [Q3](https://doi.org/10.1029/JA092iA13p15329), [O8](https://doi.org/10.1029/91JA01165)
- [MBF_a-n](https://doi.org/10.1029/2018JE005835), [Langlais2019](https://zenodo.org/records/3876714), [MagModel4](https://doi.org/10.1029/2024JE008309)
- [PSH](https://github.com/rjwilson-LASP/PSH), [PlanetMag](https://github.com/NASA-Planetary-Science/PlanetMag), [SHTOOLS](https://shtools.github.io/SHTOOLS/)

Публикация данных/пакета и окончательная проверка условий распространения — этап 11.
