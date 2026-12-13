> Научные файлы этого контрольного набора хранятся отдельно и не поставляются
> в Git/wheel/sdist. Ниже описаны их происхождение и метод независимой проверки.
> Подготовка полного тестового workspace: [инструкция](../../../docs/testing.md).

# CHAOS verification fixtures

Exact official DTU core/static SHC for CHAOS-7.18 and CHAOS-8.5 are preserved
byte-for-byte. sources.json records original URLs, sizes, SHA and retrieval.
Scientific facts/data remain attributed to the respective CHAOS model authors.
CHAOS-8.5 is CC BY 4.0, DOI 10.5281/zenodo.18432111; CHAOS-7.18 source page
does not provide an explicit licence, so no licence for it is invented here.
Redistribution/publication rights are reviewed separately before stage 11.

Four numeric NPZ references were generated independently BEFORE Loader
comparisons, with ChaosMagPy 0.16 and exact author MAT releases plus the
author SHC reader. reference.json records versions, SHA and fixed tolerances.
Core covers every supplied site, every knot, knot midpoint, deterministic
random dates and leap-day UTC: 396 dates for 7.18 and 414 for 8.5, all 440
coefficients each. Static contains every coefficient of degrees 21..185.
Reference fields use X north/Y east/Z down nT on radii 6371.2/6771.2/8000 km.

SHC times are printed to 8 decimals of year. Only at SHC endpoints, evaluating
the independent MAT polynomial needs an extension below 2e-6 day due to this
printing; each actual value is recorded. Runtime Loader does not extrapolate.
The external MAT-reader's known nonnumerical dependency deprecations and
absence of unrequested ionosphere in CHAOS-7 are recorded separately.
Unexpected warnings or nonfinite numerical reference results are failures.

Full author MAT files, archived pages, generation script and installed author
reference environment remain under GTDataLoader-stage5-20261205/research and
the separate Linux stage 5 reference environment. None are Loader dependencies.
