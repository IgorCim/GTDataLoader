> Научные файлы этого контрольного набора хранятся отдельно и не поставляются
> в Git/wheel/sdist. Ниже описаны их происхождение и метод независимой проверки.
> Подготовка полного тестового workspace: [инструкция](../../../docs/testing.md).

# Independent IGRF reference data

`igrf13coeffs.txt` and `igrf14coeffs.txt` are the complete official NOAA/IAGA
scientific coefficient tables. URLs, retrieval times, byte sizes and SHA256
are recorded in sources.json. These facts/data are attributed to IAGA V-MOD;
the Loader authors do not claim authorship of the model coefficients.

`official-reference-grid.json` was generated BEFORE Loader comparisons by the
unmodified official BGS igrf_utils.py from pyIGRF14.zip, using that archive's
separate IGRF13.SHC / IGRF14.SHC and scipy.interpolate.interp1d. Source archive,
evaluator and SHC SHA256 are embedded. 24 date cases contain all 195 reference
coefficients and 2880 spatial points / 8640 X,Y,Z components, including both
geographic poles and three radii. Units/coordinates/tolerance are embedded.
The generator and full upstream archives are retained in the stage 4 research
directory, outside the runtime package. The model epoch endpoint is computed
from SV in upstream SHC; it is independent of our text parser/converter.

BGS code is MIT copyright Ciaran Beggan 2024; the complete upstream licence
is preserved in BGS-LICENCE.txt. Loader runtime does not import that code or
depend on SciPy. Official source and reproduction procedure are documented in
docs/decisions/stage4-scope.md. These are numerical verification fixtures, not
a claim that the physical IGRF model has zero uncertainty.
