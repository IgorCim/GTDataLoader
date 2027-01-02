# GTDataLoader · журналы запросов и результатов

<a id="general"></a>

## 1. Генеральная приёмка · 28 декабря 2026


### user-20261228T130237Z-6afc68e6/summary.json

```text
{"started_utc": "2026-12-28T13:02:37.984544+00:00", "product_commit": "51f8d356f75a5a2431fd11c7b579f946c3aa877d", "loader_version": "0.12.0.dev1", "gt_version": "0.4.1+gtdl.2", "status": "CONTROLLED_PASS_EXTERNAL_PARTIAL", "controlled": "PASS", "network": "PARTIAL"}
{"tests": 4313, "failures": 0, "errors": 0, "skipped": 0}
c1c35675dc866a6b0738a5b1286afb423ba9df4f48a8b8efc4746929a247065a
```


### logs/000-actual-user-install-identity.log

```text
{"name": "actual-user-install-identity", "status": "PASS", "exit_code": 0, "seconds": 0.51}
ACTUAL_USER_INSTALL_IDENTITY_PASS 51f8d356f75a5a2431fd11c7b579f946c3aa877d 119 package files
```


### logs/001-frozen-product.log

```text
{"name": "frozen-product", "status": "PASS", "exit_code": 0, "seconds": 8.34}
FROZEN_SOURCE_GT_ARTIFACTS_TOOLS_PASS
```


### logs/002-full-source-wheel-GT-regression.log

```text
{"name": "full-source-wheel-GT-regression", "status": "PASS", "exit_code": 0, "seconds": 1543.9}
FROZEN_SOURCE_GT_ARTIFACTS_TOOLS_PASS
ACTUAL_RAW_TO_HANDOFF_PASS hro 12 rows; independent raw columns exact
GT_PUBLIC_TRACK IGRF14+T96-hro2 501 1.3015628661377063e-10 4.121147867408581e-15
INDEPENDENT_TRACK_PASS IGRF14+T96-hro2 6.892034753747175e-06 1.728653069872965e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
T96_FULL_ACCEPTANCE PASS fresh_network=NOT_REQUESTED exit=0
```


### logs/003-publication-full-history.log

```text
{"name": "publication-full-history", "status": "PASS", "exit_code": 0, "seconds": 72.83}
```


### logs/004-wheel-sdist-data-free.log

```text
{"name": "wheel-sdist-data-free", "status": "PASS", "exit_code": 0, "seconds": 0.57}
```


### logs/005-GT-text-patch-application.log

```text
{"name": "GT-text-patch-application", "status": "PASS", "exit_code": 0, "seconds": 1.09}
```


### logs/006-new-native-Windows-environment.log

```text
{"name": "new-native-Windows-environment", "status": "PASS", "exit_code": 0, "seconds": 27.01}
NATIVE_FROZEN_CURRENT_WHEEL_PASS; GT absent
```


### logs/007-native-T96-TLS-and-real-IO.log

```text
{"name": "native-T96-TLS-and-real-IO", "status": "PASS", "exit_code": 0, "seconds": 32.04}
NATIVE_FROZEN_CURRENT_WHEEL_PASS; GT absent
```


### logs/008-real-observed-weather-to-GT.log

```text
{"name": "real-observed-weather-to-GT", "status": "PASS", "exit_code": 0, "seconds": 39.55}
REAL_WEATHER_VALUES_PASS 18
```


### logs/009-viewer-self_test.log

```text
{"name": "viewer-self_test", "status": "PASS", "exit_code": 0, "seconds": 0.79}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
VIEW_CASE_PASS omni2 SYNTHETIC LOCAL_IMPORT
VIEW_CASE_PASS hro SYNTHETIC LOCAL_IMPORT
VIEW_CASE_PASS hro2 SYNTHETIC LOCAL_IMPORT
```


### logs/010-viewer-self_test_next.log

```text
{"name": "viewer-self_test_next", "status": "PASS", "exit_code": 0, "seconds": 0.81}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
NEXT_VIEW_CASE_PASS omni2-1600 SYNTHETIC_LOCAL_IMPORT
NEXT_VIEW_CASE_PASS hro-1535 SYNTHETIC_LOCAL_IMPORT
NEXT_VIEW_CASE_PASS hro2-1545 SYNTHETIC_LOCAL_IMPORT
NEXT_VIEW_CASE_PASS omni2-1700 SYNTHETIC_LOCAL_IMPORT
```


### logs/011-four-local-real-TA15-variants.log

```text
{"name": "four-local-real-TA15-variants", "status": "PASS", "exit_code": 0, "seconds": 68.34}
```


### logs/012-IGRF-reference-snapshot-for-TA15.log

```text
{"name": "IGRF-reference-snapshot-for-TA15", "status": "PASS", "exit_code": 0, "seconds": 6.48}
```


### logs/013-fields-hro-as-provided-GT.log

```text
{"name": "fields-hro-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 19.42}
GT_DRIVER_GRID 1 6
```


### logs/014-fields-hro-as-provided-independent.log

```text
{"name": "fields-hro-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.4}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.27516386072557e-06} 9.420472332766217e-09
```


### logs/015-trajectory-hro-as-provided-GT.log

```text
{"name": "trajectory-hro-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 25.0}
GT_PUBLIC_TRACK hro-as-provided 501 1.3015628661377063e-10 4.121147867408581e-15
```


### logs/016-trajectory-hro-as-provided-independent.log

```text
{"name": "trajectory-hro-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.69}
INDEPENDENT_TRACK_PASS hro-as-provided 6.783869541390552e-06 1.9283503702595468e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/017-fields-hro-restore-aberration-GT.log

```text
{"name": "fields-hro-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 19.76}
GT_DRIVER_GRID 1 6
```


### logs/018-fields-hro-restore-aberration-independent.log

```text
{"name": "fields-hro-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.37}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.2582419763873531e-06} 8.999769263162705e-09
```


### logs/019-trajectory-hro-restore-aberration-GT.log

```text
{"name": "trajectory-hro-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 24.75}
GT_PUBLIC_TRACK hro-restore-aberration 501 1.3015628661377063e-10 2.1316282072803005e-15
```


### logs/020-trajectory-hro-restore-aberration-independent.log

```text
{"name": "trajectory-hro-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.59}
INDEPENDENT_TRACK_PASS hro-restore-aberration 6.766100232295036e-06 1.8746658713903064e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/021-fields-hro2-as-provided-GT.log

```text
{"name": "fields-hro2-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 20.22}
GT_DRIVER_GRID 1 6
```


### logs/022-fields-hro2-as-provided-independent.log

```text
{"name": "fields-hro2-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.36}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.3788495465405504e-06} 9.377546988931229e-09
```


### logs/023-trajectory-hro2-as-provided-GT.log

```text
{"name": "trajectory-hro2-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 26.59}
GT_PUBLIC_TRACK hro2-as-provided 501 1.3015628661377063e-10 4.121147867408581e-15
```


### logs/024-trajectory-hro2-as-provided-independent.log

```text
{"name": "trajectory-hro2-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.61}
INDEPENDENT_TRACK_PASS hro2-as-provided 6.76775248898923e-06 2.0172088203852113e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/025-fields-hro2-restore-aberration-GT.log

```text
{"name": "fields-hro2-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 19.58}
GT_DRIVER_GRID 1 6
```


### logs/026-fields-hro2-restore-aberration-independent.log

```text
{"name": "fields-hro2-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.38}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.359472143747098e-06} 8.955573588265153e-09
```


### logs/027-trajectory-hro2-restore-aberration-GT.log

```text
{"name": "trajectory-hro2-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 25.35}
GT_PUBLIC_TRACK hro2-restore-aberration 501 1.3015628661377063e-10 2.1316282072803005e-15
```


### logs/028-trajectory-hro2-restore-aberration-independent.log

```text
{"name": "trajectory-hro2-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.64}
INDEPENDENT_TRACK_PASS hro2-restore-aberration 6.749903638401067e-06 2.018907420906095e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/029-fresh-26-Windows.log

```text
{"name": "fresh-26-Windows", "status": "EXTERNAL_PARTIAL", "exit_code": 3, "seconds": 78.73}
FRESH_RESULT IGRF13 PASS 40639
FRESH_RESULT IGRF14 EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-7.18-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-7.18-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-8.5-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-8.5-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT cm6-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT cm6-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT cov-obs-internal EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT lcs-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT sifm-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT sifm-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT jrm09 PASS 13451
FRESH_RESULT jrm33 PASS 30232
FRESH_RESULT cassini11 PASS 3767
FRESH_RESULT cassini11plus PASS 4897
FRESH_RESULT q3 PASS 635
FRESH_RESULT o8 PASS 2076
FRESH_RESULT mbf_a_n PASS 604
FRESH_RESULT langlais2019 PASS 84853
FRESH_RESULT magmodel4 PASS 347
FRESH_RESULT difi6 PASS 2210846
FRESH_RESULT cm6-mio EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT OMNI-T89-T96 PASS 2873280
FRESH_RESULT TA15-author-archive EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CelesTrak-2024-10-06 PASS 270726
FRESH_CATALOG Windows 13/26 exit=3
```


### logs/030-downloaded-Windows-to-GT.log

```text
{"name": "downloaded-Windows-to-GT", "status": "PASS", "exit_code": 0, "seconds": 745.74}
DOWNLOADED_DATA_TO_GT PASS 13 available products
```


### logs/031-fresh-weather-Windows-to-GT.log

```text
{"name": "fresh-weather-Windows-to-GT", "status": "PASS", "exit_code": 0, "seconds": 2.25}
REAL_WEATHER_VALUES_PASS 18
```


### logs/032-fresh-26-WSL.log

```text
{"name": "fresh-26-WSL", "status": "EXTERNAL_PARTIAL", "exit_code": 3, "seconds": 202.9}
FRESH_RESULT IGRF13 PASS 40639
FRESH_RESULT IGRF14 EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-7.18-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-7.18-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-8.5-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT CHAOS-8.5-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT cm6-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT cm6-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT cov-obs-internal EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT lcs-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT sifm-core EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT sifm-static EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT jrm09 PASS 13451
FRESH_RESULT jrm33 PASS 30232
FRESH_RESULT cassini11 PASS 3767
FRESH_RESULT cassini11plus PASS 4897
FRESH_RESULT q3 PASS 635
FRESH_RESULT o8 PASS 2076
FRESH_RESULT mbf_a_n PASS 604
FRESH_RESULT langlais2019 PASS 84853
FRESH_RESULT magmodel4 PASS 347
FRESH_RESULT difi6 PASS 2210846
FRESH_RESULT cm6-mio EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_RESULT OMNI-T89-T96 PASS 2873280
FRESH_RESULT TA15-author-archive EXTERNAL_UNAVAILABLE 0 HTTP retrieval failed
FRESH_CATALOG WSL 12/25 exit=3
```


### logs/033-downloaded-WSL-to-GT.log

```text
{"name": "downloaded-WSL-to-GT", "status": "PASS", "exit_code": 0, "seconds": 685.67}
DOWNLOADED_DATA_TO_GT PASS 13 available products
```


### logs/034-fresh-weather-WSL-to-GT.log

```text
{"name": "fresh-weather-WSL-to-GT", "status": "PASS", "exit_code": 0, "seconds": 2.79}
REAL_WEATHER_VALUES_PASS 18
```


### logs/035-fresh-T96-two-datasets.log

```text
{"name": "fresh-T96-two-datasets", "status": "PASS", "exit_code": 0, "seconds": 93.29}
```


### logs/036-fresh-T96-real-fields-trajectories.log

```text
{"name": "fresh-T96-real-fields-trajectories", "status": "PASS", "exit_code": 0, "seconds": 129.44}
GT_DRIVER_GRID 12 72
INDEPENDENT_DRIVERS_PASS {'T96': 2.5090003763494906e-07} 9.325024155626416e-09
GT_PUBLIC_TRACK IGRF14+T96-hro 501 1.3015628661377063e-10 4.121147867408581e-15
GT_DRIVER_GRID 12 72
INDEPENDENT_DRIVERS_PASS {'T96': 2.7251473611045185e-07} 9.325024155626416e-09
GT_PUBLIC_TRACK IGRF14+T96-hro2 501 1.3015628661377063e-10 4.121147867408581e-15
INDEPENDENT_TRACK_PASS IGRF14+T96-hro2 6.892034753747175e-06 1.728653069872965e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/037-fresh-Dst-omni2.log

```text
{"name": "fresh-Dst-omni2", "status": "PASS", "exit_code": 0, "seconds": 11.25}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
CASE_PASS omni2 2024-09-10T15:00:00Z; raw Dst=2; GT Dst=2; Dst UTC=2024-09-10T15:00:00Z
```


### logs/038-fresh-Dst-hro.log

```text
{"name": "fresh-Dst-hro", "status": "PASS", "exit_code": 0, "seconds": 39.82}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
CASE_PASS hro 2024-09-10T15:30:00Z; raw Dst=2; GT Dst=2; Dst UTC=2024-09-10T15:00:00Z
```


### logs/039-fresh-Dst-hro2.log

```text
{"name": "fresh-Dst-hro2", "status": "EXTERNAL_PARTIAL", "exit_code": 3, "seconds": 7.21}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
GTDataLoader error (3): HTTP retrieval failed
```


### logs/040-fresh-Dst-omni2-1600.log

```text
{"name": "fresh-Dst-omni2-1600", "status": "PASS", "exit_code": 0, "seconds": 10.25}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
CASE_PASS omni2-1600 2024-09-10T16:00:00Z; raw Dst=5; GT Dst=5; Dst UTC=2024-09-10T16:00:00Z
```


### logs/041-fresh-Dst-hro-1535.log

```text
{"name": "fresh-Dst-hro-1535", "status": "PASS", "exit_code": 0, "seconds": 38.47}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
CASE_PASS hro-1535 2024-09-10T15:35:00Z; raw Dst=5; GT Dst=5; Dst UTC=2024-09-10T16:00:00Z
```


### logs/042-fresh-Dst-hro2-1545.log

```text
{"name": "fresh-Dst-hro2-1545", "status": "PASS", "exit_code": 0, "seconds": 43.96}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
CASE_PASS hro2-1545 2024-09-10T15:45:00Z; raw Dst=5; GT Dst=5; Dst UTC=2024-09-10T16:00:00Z
```


### logs/043-fresh-Dst-omni2-1700.log

```text
{"name": "fresh-Dst-omni2-1700", "status": "PASS", "exit_code": 0, "seconds": 11.25}
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
CASE_PASS omni2-1700 2024-09-10T17:00:00Z; raw Dst=8; GT Dst=8; Dst UTC=2024-09-10T17:00:00Z
```


### logs/044-Dst-fields-GT.log

```text
{"name": "Dst-fields-GT", "status": "PASS", "exit_code": 0, "seconds": 20.95}
GT_DRIVER_GRID 6 36
```


### logs/045-Dst-fields-independent.log

```text
{"name": "Dst-fields-independent", "status": "PASS", "exit_code": 0, "seconds": 0.43}
INDEPENDENT_DRIVERS_PASS {'T96': 1.323026674882044e-07} 4.3471679311846145e-09
```


### logs/046-TA15-four-cold.log

```text
{"name": "TA15-four-cold", "status": "PASS", "exit_code": 0, "seconds": 299.55}
```


### logs/047-TA15-fields-hro-as-provided-GT.log

```text
{"name": "TA15-fields-hro-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 21.64}
GT_DRIVER_GRID 1 6
```


### logs/048-TA15-fields-hro-as-provided-independent.log

```text
{"name": "TA15-fields-hro-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.35}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.27516386072557e-06} 9.420472332766217e-09
```


### logs/049-TA15-trajectory-hro-as-provided-GT.log

```text
{"name": "TA15-trajectory-hro-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 26.01}
GT_PUBLIC_TRACK hro-as-provided 501 1.3015628661377063e-10 4.121147867408581e-15
```


### logs/050-TA15-trajectory-hro-as-provided-independent.log

```text
{"name": "TA15-trajectory-hro-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.55}
INDEPENDENT_TRACK_PASS hro-as-provided 6.783869541390552e-06 1.9283503702595468e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/051-TA15-fields-hro-restore-aberration-GT.log

```text
{"name": "TA15-fields-hro-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 23.85}
GT_DRIVER_GRID 1 6
```


### logs/052-TA15-fields-hro-restore-aberration-independent.log

```text
{"name": "TA15-fields-hro-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.37}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.2582419763873531e-06} 8.999769263162705e-09
```


### logs/053-TA15-trajectory-hro-restore-aberration-GT.log

```text
{"name": "TA15-trajectory-hro-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 32.35}
GT_PUBLIC_TRACK hro-restore-aberration 501 1.3015628661377063e-10 2.1316282072803005e-15
```


### logs/054-TA15-trajectory-hro-restore-aberration-independent.log

```text
{"name": "TA15-trajectory-hro-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.62}
INDEPENDENT_TRACK_PASS hro-restore-aberration 6.766100232295036e-06 1.8746658713903064e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/055-TA15-fields-hro2-as-provided-GT.log

```text
{"name": "TA15-fields-hro2-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 26.75}
GT_DRIVER_GRID 1 6
```


### logs/056-TA15-fields-hro2-as-provided-independent.log

```text
{"name": "TA15-fields-hro2-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.39}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.3788495465405504e-06} 9.377546988931229e-09
```


### logs/057-TA15-trajectory-hro2-as-provided-GT.log

```text
{"name": "TA15-trajectory-hro2-as-provided-GT", "status": "PASS", "exit_code": 0, "seconds": 26.28}
GT_PUBLIC_TRACK hro2-as-provided 501 1.3015628661377063e-10 4.121147867408581e-15
```


### logs/058-TA15-trajectory-hro2-as-provided-independent.log

```text
{"name": "TA15-trajectory-hro2-as-provided-independent", "status": "PASS", "exit_code": 0, "seconds": 0.53}
INDEPENDENT_TRACK_PASS hro2-as-provided 6.76775248898923e-06 2.0172088203852113e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/059-TA15-fields-hro2-restore-aberration-GT.log

```text
{"name": "TA15-fields-hro2-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 20.77}
GT_DRIVER_GRID 1 6
```


### logs/060-TA15-fields-hro2-restore-aberration-independent.log

```text
{"name": "TA15-fields-hro2-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.4}
INDEPENDENT_DRIVERS_PASS {'T15B': 1.359472143747098e-06} 8.955573588265153e-09
```


### logs/061-TA15-trajectory-hro2-restore-aberration-GT.log

```text
{"name": "TA15-trajectory-hro2-restore-aberration-GT", "status": "PASS", "exit_code": 0, "seconds": 27.5}
GT_PUBLIC_TRACK hro2-restore-aberration 501 1.3015628661377063e-10 2.1316282072803005e-15
```


### logs/062-TA15-trajectory-hro2-restore-aberration-independent.log

```text
{"name": "TA15-trajectory-hro2-restore-aberration-independent", "status": "PASS", "exit_code": 0, "seconds": 0.61}
INDEPENDENT_TRACK_PASS hro2-restore-aberration 6.749903638401067e-06 2.018907420906095e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
```


### logs/063-actual-user-T96-in-real-GT.log

```text
{"name": "actual-user-T96-in-real-GT", "status": "PASS", "exit_code": 0, "seconds": 115.15}
GT_DRIVER_GRID 7 42
INDEPENDENT_DRIVERS_PASS {'T96': 1.323026674882044e-07} 4.3471679311846145e-09
GT_PUBLIC_TRACK public-user-T96-omni2 501 2.098707060483278e-10 2.1316282072803005e-15
GT_PUBLIC_TRACK public-user-T96-hro2 501 1.3015628661377063e-10 4.121147867408581e-15
INDEPENDENT_TRACK_PASS public-user-T96-hro2 7.398199308536915e-06 1.8398384160532004e-06
ALL_PUBLIC_TRAJECTORIES_PASS 1
USER_TRAJECTORY_PLOTS_PASS 3 SVG + 3 PNG
ACTUAL_USER_T96_GT_PASS packets=3 rows=7 independent_points=42 trajectories=3x501
```


<a id="retry"></a>

## 1.1. Повторные запросы и более ранние успешные загрузки


### 20261228T144045Z-d1849e/curl-HRO2-2024.log

```text
curl: (56) Recv failure: Connection was reset
HTTP=200 bytes=19488000 remote_ip=169.154.154.63 final_url=https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/omni_5min2024.asc
```


### 20261228T144045Z-d1849e/curl-IGRF14.log

```text
HTTP=200 bytes=42411 remote_ip=140.172.190.2 final_url=https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt
```


### 20261228T144045Z-d1849e/curl-OMNI2-2024.log

```text
HTTP=200 bytes=2881152 remote_ip=169.154.154.63 final_url=https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2024.dat
```


### 20261228T144045Z-d1849e/HRO2-exact-query.log

```text
FROZEN_LOADER_RUNTIME_PASS 0.12.0.dev1
GT_DRIVER_GRID 1 6
INDEPENDENT_DRIVERS_PASS {'T96': 6.613012715206423e-08} 1.6792136986465422e-09
HRO2_EXACT_CASE_PASS Dst_source=2.0 Dst_prepared=2.0; independent fields=6
```


### 20261228T144045Z-d1849e/IGRF14-Windows-to-GT.log

```text
DOWNLOADED_DATA_TO_GT PASS 1 available products
```


### 20261228T144045Z-d1849e/IGRF14-Windows.log

```text
CURRENT_WHEEL_RUNTIME_PASS nt
FRESH_RESULT IGRF14 PASS 42411
```


### 20261228T144045Z-d1849e/IGRF14-WSL-to-GT.log

```text
DOWNLOADED_DATA_TO_GT PASS 1 available products
```


### 20261228T144045Z-d1849e/IGRF14-WSL.log

```text
CURRENT_WHEEL_RUNTIME_PASS posix
FRESH_RESULT IGRF14 PASS 42411
```


### CHAOS-7.18-core · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_core.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_core.shc", "version": "chaos-7.18-core-shc-v1", "retrieved_at": "2026-12-15T16:23:42.100496+00:00", "mode": "network", "size": 1951112, "sha256": "7747b104cc52632395dd3241963058ad67cf935e006695043b074d14270b2e66"}
```


### CHAOS-7.18-static · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_static.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_static.shc", "version": "chaos-7.18-static-shc-v1", "retrieved_at": "2026-12-15T16:23:44.431710+00:00", "mode": "network", "size": 823652, "sha256": "4bb96e1a72b26eea336c1ed92c00ce13df3f3aad034c441100943f0c05de2149"}
```


### CHAOS-8.5-core · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-8/_downloads/d879cc3e7ac1bd7ee92e31a67a8d27d1/CHAOS-8.5_core.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-8/_downloads/d879cc3e7ac1bd7ee92e31a67a8d27d1/CHAOS-8.5_core.shc", "version": "chaos-8.5-core-shc-v1", "retrieved_at": "2026-12-15T16:23:47.410052+00:00", "mode": "network", "size": 2186115, "sha256": "dac335cd429bb6f7010a00603b4b6e939c714c3b2172c176b3fc611bd4e97402"}
```


### cm6-core · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CM6/MCO_CM6.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CM6/MCO_CM6.shc", "version": "earth-1-primary-v1", "retrieved_at": "2026-12-15T16:23:54.991840+00:00", "mode": "network", "size": 895456, "sha256": "b2a3a657fe55bb4e6dcc3d485b7bbd736cac45893f93925aa9bad54c7c54953d"}
```


### cm6-static · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CM6/MLI_CM6.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CM6/MLI_CM6.shc", "version": "earth-2-primary-v1", "retrieved_at": "2026-12-15T16:23:57.063049+00:00", "mode": "network", "size": 317974, "sha256": "16d71472b582cae91c047e40fffd542f27484b399a65a425b246eeaac1105100"}
```


### cov-obs-internal · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/COV-OBSx2/COV-OBS.x2-int", "final_url": "https://www.spacecenter.dk/files/magnetic-models/COV-OBSx2/COV-OBS.x2-int", "version": "earth-3-primary-v1", "retrieved_at": "2026-12-15T16:23:59.058071+00:00", "mode": "network", "size": 438934, "sha256": "6c588becf4e3896b07be80c3f24697d299432120a7f4ab1139a914395f9d2a17"}
```


### sifm-core · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/SIFM/SIFM.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/SIFM/SIFM.shc", "version": "earth-5-primary-v1", "retrieved_at": "2026-12-15T16:24:05.776397+00:00", "mode": "network", "size": 161667, "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719"}
```


### sifm-static · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/SIFM/SIFM.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/SIFM/SIFM.shc", "version": "earth-6-primary-v1", "retrieved_at": "2026-12-15T16:24:07.438433+00:00", "mode": "network", "size": 161667, "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719"}
```


### cm6-mio · windows-live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CM6/MIO_CM6.DBL", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CM6/MIO_CM6.DBL", "version": "mio-2-pinned-v1", "retrieved_at": "2026-12-15T16:24:35.461759+00:00", "mode": "network", "size": 2207209, "sha256": "f4986e1af50c9aeb1bcfd197ffea9bfb694e894ef59b3e3f339d8b155f5a60f2"}
```


### CHAOS-8.5-static · user-rechecks/user-20261217T102412Z-2ce57ef4/reports/live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-8/_downloads/6d7237367d68b5363a9c630e157d9542/CHAOS-8.5_static.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/CHAOS-8/_downloads/6d7237367d68b5363a9c630e157d9542/CHAOS-8.5_static.shc", "version": "chaos-8.5-static-shc-v1", "retrieved_at": "2026-12-17T10:39:37.300622+00:00", "mode": "network", "size": 922298, "sha256": "1a3f44527a3a91a2a2d9d6db623f7954bb2a32d3cbff7234db529cf3f53523b1"}
```


### lcs-static · user-rechecks/user-20261217T102412Z-2ce57ef4/reports/live/summary.json

```text
{"request_url": "https://www.spacecenter.dk/files/magnetic-models/LCS-1/LCS-1.shc", "final_url": "https://www.spacecenter.dk/files/magnetic-models/LCS-1/LCS-1.shc", "version": "earth-4-primary-v1", "retrieved_at": "2026-12-17T10:39:44.469258+00:00", "mode": "network", "size": 657666, "sha256": "68c0ae05641f4cc8ec339a36f2ae3a67995559e1628d638672a07001d8585986"}
```


### TA15-author-archive · network-recheck-20261217-200559/02-ta15.json

```text
{"request_url": "https://geo.phys.spbu.ru/~tsyganenko/models/ta15/2023_OMNI_5m_with_TA15_drivers.dat", "final_url": "https://geo.phys.spbu.ru/~tsyganenko/models/ta15/2023_OMNI_5m_with_TA15_drivers.dat", "version": "ta15-annual-text-v1/2023", "retrieved_at": "2026-12-17T13:07:46.540284+00:00", "mode": "network", "size": 12301312, "sha256": "990f7cb50bc302248ea09501a948167d4be7e8701b45c3ddef6d3a6f9d10e872"}
```



### DTU · 20261226T150919Z-3c00d1/report.json

```text
curl: (6) Could not resolve host: www.spacecenter.dk
HTTP=000
bytes=0
remote_ip=
final_url=https://www.spacecenter.dk/files/magnetic-models/CHAOS-7/CHAOS-7.18_core.shc
```


### Tsyganenko-TA15-2023 · 20261226T150919Z-3c00d1/report.json

```text
curl: (28) Failed to connect to geo.phys.spbu.ru:443 after 21069 ms: Could not connect to server
HTTP=000
bytes=0
remote_ip=
final_url=https://geo.phys.spbu.ru/~tsyganenko/models/ta15/2023_OMNI_5m_with_TA15_drivers.dat
```

<a id="guide"></a>

## 2. Маршруты из loader.md


### validation/reader-acceptance.json

```text
{"date": "2026-12-30", "status": "DOCUMENTED_WORKFLOWS_PASS_AFTER_RECORDED_FIXES_AND_TRANSPORT_FAILURES", "windows_powershell": "5.1", "cpython": "3.12.10", "numpy": "2.5.5", "commands": 10, "modern_option_records": 94}
{"offline_replay_sha_unchanged": true, "invalid_date_exit": 2, "missing_optional_atmosphere_exit": 5, "additional_t89": {"passed": true, "source_mode": "local_import_of_current_NASA_OMNI2", "trajectory_rows": 501, "scalar_Kp_example": true}}
hro-as-provided {"driver_rows": 12, "field_rows": 1, "track_rows": 501, "relative_energy_drift": 4.107825191113079e-15}
hro-restore-aberration {"driver_rows": 12, "field_rows": 1, "track_rows": 501, "relative_energy_drift": 4.107825191113079e-15}
hro2-as-provided {"driver_rows": 12, "field_rows": 1, "track_rows": 501, "relative_energy_drift": 4.107825191113079e-15}
hro2-restore-aberration {"driver_rows": 12, "field_rows": 1, "track_rows": 501, "relative_energy_drift": 4.107825191113079e-15}
t96 {"field_rows": 1, "track_rows": 501, "relative_energy_drift": 4.107825191113079e-15}
```


### reader-20270101-224611/session.json

```text
{"commit": "3cb1081273fe08e7038de560ee087a915800bdb2", "start": "2023-10-15T02:00:00Z", "end": "2023-10-15T03:00:00Z", "at": "2023-10-15T02:35:00Z"}
```


### gt-install-e985e1e7

```text
["--distribution", "Ubuntu", "--exec", "bash", "<SESSION>/code/docs/reader/setup_gt.sh", "<SESSION>/code", "<WSL_HOME>/gtdl-reader-gt-b83a3181c47b"]
{"exit_code": 0}
```


### gt-install-534de0da

```text
["--distribution", "Ubuntu", "--exec", "bash", "<SESSION>/code/docs/reader/setup_gt.sh", "<SESSION>/code", "<WSL_HOME>/gtdl-reader-gt-bff4e752a1ef"]
{"exit_code": 0}
```


### gt-install-f8d56a15

```text
["--distribution", "Ubuntu", "--exec", "bash", "<SESSION>/code/docs/reader/setup_gt.sh", "<SESSION>/code", "<WSL_HOME>/gtdl-reader-gt-ec15ec833f2d"]
{"exit_code": 0}
```


### loader-f528600d

```text
["fetch", "--source", "omni", "--model", "t89", "--omni-dataset", "omni2", "--date", "2023-10-15", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "t89", "rows": 24}
{"path": "raw/omni2_2023.dat", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "network"}
```


### loader-1d1a256c

```text
["inspect", "--bundle", "<SESSION>\\data\\bundle-466419de85544caf8efec5776f8035aa", "--rows", "3", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "t89", "rows": 24}
```


### loader-739809bf

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-466419de85544caf8efec5776f8035aa", "--output-dir", "<SESSION>/handoff", "--model", "T89", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-a47f840d

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-02ee32eaa6514b07b3f32408df9ac0b5\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-71f27ad1

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "network"}
```


### loader-531087d7

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-2234461ec09d4c63a5153a8ee9f08234", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-7ac62604

```text
["fetch", "--source", "omni", "--model", "t96", "--omni-dataset", "omni2", "--date", "2023-10-15", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 24}
{"path": "raw/omni2_2023.dat", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "validated_cache"}
```


### loader-7453b4ee

```text
["inspect", "--bundle", "<SESSION>\\data\\bundle-43e44873754c4219b871da8a8f5ec654", "--rows", "3", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 24}
```


### loader-44773b89

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-43e44873754c4219b871da8a8f5ec654", "--output-dir", "<SESSION>/handoff", "--model", "T96", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-1b0a39e2

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-4ff0eb0ee0fb47119f48244713a52522\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-7a721cc0

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-c9134a52

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-18f084af05f845ee9cc83367f088f8dd", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-202e92de

```text
["fetch", "--source", "omni", "--model", "t96", "--omni-dataset", "hro", "--start", "2023-10-15T02:00", "--end", "2023-10-15T03:00", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
{"path": "raw/omni_5min2023.asc", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "network"}
{"path": "raw/omni2_2023.dat", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "validated_cache"}
```


### loader-fc7eaa8f

```text
["inspect", "--bundle", "<SESSION>\\data\\bundle-9b0d2aec7f8346db893838cabeb49dab", "--rows", "3", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
```


### loader-36480db3

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-9b0d2aec7f8346db893838cabeb49dab", "--output-dir", "<SESSION>/handoff", "--model", "T96", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-2b615f65

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-f31e4bb813a24fe49650f39abd459683\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-3cdc5a41

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-95887cd3

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-3feb718e492c43c68b7085c2b682d401", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-c051c22b

```text
["fetch", "--source", "omni", "--model", "t96", "--omni-dataset", "hro2", "--start", "2023-10-15T02:00", "--end", "2023-10-15T03:00", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
{"path": "raw/omni_5min2023.asc", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/omni_5min2023.asc", "size": 34374240, "sha256": "6e77798f47086ee5e6350b25769143cdbebcb537c3e944d3cf080e9711b0223c", "mode": "network"}
{"path": "raw/omni2_2023.dat", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "validated_cache"}
```


### loader-e3d283e1

```text
["inspect", "--bundle", "<SESSION>\\data\\bundle-129fe2ce4250486e9062af936677b04b", "--rows", "3", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
```


### loader-bfd975b4

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-129fe2ce4250486e9062af936677b04b", "--output-dir", "<SESSION>/handoff", "--model", "T96", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-a46512bf

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-39aa89fd20bb40c4bdd703bd22ac285e\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-be452752

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-ce26a932

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-27ed307389e542e4b18171215198ee72", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-d36bb65b

```text
["derive-ta15", "--omni-dataset", "hro", "--gsw-velocity", "as-provided", "--start", "2023-10-15T02:00", "--end", "2023-10-15T03:00", "--b-index-frame", "gsw", "--for-gt", "--timeout", "300", "--cache-dir", "<SESSION>/cache", "--output-dir", "<SESSION>/data", "--json"]
{"exit_code": 0}
{"operation": "derive-ta15", "ok": true}
{"schema": "ta15-omni-diagnostics-v1"}
{"final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "validated_cache"}
```


### loader-4666d52c

```text
["inspect", "--bundle", "<SESSION>\\data\\ta15-diagnostics-6e73f144d41a44bf8dcc90bbf7e9de3a\\bundle-8240b13828b44d5b9be896bd667250e8", "--rows", "3", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t15b", "rows": 12}
```


### loader-7a4dd8dd

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\ta15-diagnostics-6e73f144d41a44bf8dcc90bbf7e9de3a\\bundle-8240b13828b44d5b9be896bd667250e8", "--output-dir", "<SESSION>/handoff", "--model", "T15B", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-68daa513

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-b0e931ce49434072b08f7c09ff18d22c\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-f05a3563

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-e6c8f219

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-c548a33ecc7c4c4caf1e61aea1293bb3", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-aace94ba

```text
["derive-ta15", "--omni-dataset", "hro2", "--gsw-velocity", "restore-aberration", "--start", "2023-10-15T02:00", "--end", "2023-10-15T03:00", "--b-index-frame", "gsw", "--for-gt", "--timeout", "300", "--cache-dir", "<SESSION>/cache", "--output-dir", "<SESSION>/data", "--json"]
{"exit_code": 0}
{"operation": "derive-ta15", "ok": true}
{"schema": "ta15-omni-diagnostics-v1"}
{"final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/omni_5min2023.asc", "size": 34374240, "sha256": "6e77798f47086ee5e6350b25769143cdbebcb537c3e944d3cf080e9711b0223c", "mode": "validated_cache"}
```


### loader-2fa2a5fa

```text
["inspect", "--bundle", "<SESSION>\\data\\ta15-diagnostics-5b81e456a8664f5bbe4b6862a128c5cd\\bundle-22060a973e1a43d38d4597daa3d77050", "--rows", "3", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t15b", "rows": 12}
```


### loader-e173fcf0

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\ta15-diagnostics-5b81e456a8664f5bbe4b6862a128c5cd\\bundle-22060a973e1a43d38d4597daa3d77050", "--output-dir", "<SESSION>/handoff", "--model", "T15B", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-2bac8561

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-6b4cbb74d18948c983141266392d4713\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-56289980

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-98e54efe

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-cc60ae1650074c65ad1a6dfdba5c9294", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-efd8a8ea

```text
["fetch", "--source", "ta15", "--start", "2023-10-15T02:00", "--end", "2023-10-15T03:00", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [WinError 10060] Попытка установить соединение была безуспешной, т.к. от другого компьютера за требуемое время не получен нужный отклик, или было разорвано уже установленное соединение из-за неверного отклика уже подключенного компьютера>"}}
```


### loader-ab83158c

```text
["fetch", "--source", "celestrak", "--date", "2024-10-06", "--strict-observed-window", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 5}
{"operation": "fetch", "ok": false}
{"kind": "TypeError", "message": "'NoneType' object is not subscriptable", "code": 5}
```


### loader-a7dcb863

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-269f3bd8

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-a2cf2f43e4f34951b9bc5bbe75ff1079", "--output-dir", "<SESSION>/handoff", "--at", "2023-10-15T02:35:00Z", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-56f5b7c2

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-413b370ffb5c4c2ab56a42553dadc4b6\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-bb6c5fad

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-5486a71b

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-ef7a64827db74c09b7d385bf405a75db", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-725f094d

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-08469d2a390245d3a586d3be9243c86c\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-d6fd8073

```text
["fetch", "--source", "chaos", "--model-version", "7.18", "--component", "core", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11001] getaddrinfo failed>"}}
```


### loader-bf81cb26

```text
["fetch", "--source", "chaos", "--model-version", "7.18", "--component", "static", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-4a3dca4c

```text
["fetch", "--source", "cm6", "--component", "core", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-5884e81b

```text
["fetch", "--source", "cm6", "--component", "static", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-3995826f

```text
["fetch", "--source", "cov-obs", "--component", "internal", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-cdf56058

```text
["fetch", "--source", "lcs", "--component", "static", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-c179c972

```text
["fetch", "--source", "sifm", "--component", "core", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-e7456db1

```text
["fetch", "--source", "sifm", "--component", "static", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### loader-41349b95

```text
["fetch", "--source", "planetary", "--model", "jrm09", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "jrm09", "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "JRM09", "rows": 1}
{"path": "raw/JRM09.MOD", "final_url": "https://pds-ppi.igpp.ucla.edu/data/JNO-J-3-FGM-CAL-V1.0/DATA/MODEL/JRM09.MOD", "size": 13451, "sha256": "d1adf686913a4f084c088701513d437d2c38f23a965e4139f1801fd5e91b953b", "mode": "network"}
```


### loader-cca8acc5

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-9f86f4f4da7c4a0fbab07e1285244156", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-8a45e58b

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-ef87ea2c04c34804a5eef647bb4195d4\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-3c04d809

```text
["fetch", "--source", "planetary", "--model", "jrm33", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "jrm33", "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "JRM33", "rows": 1}
{"path": "raw/JRM33.MOD", "final_url": "https://pds-ppi.igpp.ucla.edu/data/JNO-J-3-FGM-CAL-V1.0/DATA/MODEL/JRM33.MOD", "size": 30232, "sha256": "1960a025ea38d8ee604fb69882b95484df55c31c2e5ba3d1c1ebd011af7170be", "mode": "network"}
```


### loader-b37a61f8

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-0f0d267cf00c4fce97f7862a6ae1f9ab", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-4f9272b4

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-3d23b659549f478991f2f499da81c91c\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-f81d013f

```text
["fetch", "--source", "planetary", "--model", "langlais2019", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "langlais2019", "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "Langlais2019", "rows": 1}
{"path": "raw/Langlais2019.sh.gz", "final_url": "https://zenodo.org/records/3876714/files/Langlais2019.sh.gz", "size": 84853, "sha256": "3cad9e268f0673be1702f1df504a4cbcb8dba4480c7b3f629921911488fe247b", "mode": "network"}
```


### loader-28ddda27

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-dd26d4d848e042ef894034de79638b15", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-2e0cb374

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-a6dd5241b4284dd8837bb9989754daf4\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-49908ab4

```text
["fetch", "--source", "planetary", "--model", "cassini11", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "cassini11", "mode": "gt_archive", "schema": "gtdataloader-bundle-v1"}
{"model": "Cassini11", "rows": 1}
{"path": "raw/Cassini11_core.shc.txt", "final_url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Saturn/Cassini11/Cassini11_core.shc.txt", "size": 3767, "sha256": "9cd644154aae3984f43aef27ab6378b537714c8e0793a95e5b788524c6c3ae0e", "mode": "network"}
```


### loader-9e8de7ae

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-e84ad20907ae4fa3bc5190123f375cc8", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-262da37a

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-f114e6ec4ff14571a9b384073675f520\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-5f85b367

```text
["fetch", "--source", "planetary", "--model", "cassini11plus", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "cassini11plus", "mode": "gt_archive", "schema": "gtdataloader-bundle-v1"}
{"model": "Cassini11plus", "rows": 1}
{"path": "raw/Cassini11plus_core.shc.txt", "final_url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Saturn/Cassini11plus/Cassini11plus_core.shc.txt", "size": 4897, "sha256": "12a21123dad490f18aa42914438ca66088692d617f701c174fc00a0f1971e116", "mode": "network"}
```


### loader-a6bdca57

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-a4b95a2bd5a64fa2b8d91656a5cfac6f", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-3fcc1093

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-cd788885452f47e491dfdb42c12f9096\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-62afa6a7

```text
["fetch", "--source", "planetary", "--model", "q3", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "q3", "mode": "gt_archive", "schema": "gtdataloader-bundle-v1"}
{"model": "Q3", "rows": 1}
{"path": "raw/Q3_core.shc.txt", "final_url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Uranus/Q3/Q3_core.shc.txt", "size": 635, "sha256": "41bd10015f2e51dc252fe6485855781999454e96c75ecce325c8f9fc1f8d426f", "mode": "network"}
```


### loader-e110d282

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-1ae770dafee84d34b8f2419a6496ed1d", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-1aa2e076

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-43b101ad0a03458db0a15a70b706811b\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-32c71746

```text
["fetch", "--source", "planetary", "--model", "o8", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "o8", "mode": "gt_archive", "schema": "gtdataloader-bundle-v1"}
{"model": "O8", "rows": 1}
{"path": "raw/O8_core.shc.txt", "final_url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Neptune/O8/O8_core.shc.txt", "size": 2076, "sha256": "1664664229f6fe7b7626b6492c7185f947b83b64999744a603b4da8516a56c60", "mode": "network"}
```


### loader-2c77e4cd

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-3e35fa2335184de1b610b28c14c70ab9", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-a2800b1d

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-8b80f22a5c27434f9277cbd675d3b7f2\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-4cd2e21e

```text
["fetch", "--source", "planetary", "--model", "mbf_a_n", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [WinError 10054] Удаленный хост принудительно разорвал существующее подключение>"}}
```


### loader-a5e84cb8

```text
["fetch", "--source", "planetary", "--model", "magmodel4", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "magmodel4", "mode": "gt_archive", "schema": "gtdataloader-bundle-v1"}
{"model": "MagModel4", "rows": 1}
{"path": "raw/MagModel4_core.shc.txt", "final_url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Ganymede/MagModel4/MagModel4_core.shc.txt", "size": 347, "sha256": "84fccc4040aba15a2b38a80ef939bcd5d30d67958cc28c34bfa14b65d380c710", "mode": "network"}
```


### loader-ef1aadcc

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-de2ead99f98543b5914e3afda5052eaf", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-a903f429

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-a9cf3b92bcb54070b5af95b1d9bfdb8f\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-aa85c884

```text
["fetch", "--source", "difi", "--model-version", "6", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "difi6", "mode": "network", "schema": "gtdataloader-bundle-v1"}
{"model": "DIFI-6"}
{"path": "raw/SW_TEST_MIO_SHA_2D_XXXX_0701.txt", "final_url": "https://geomag.colorado.edu/images/DIFI6/SW_TEST_MIO_SHA_2D_XXXX_0701.txt", "size": 2210846, "sha256": "52854e40c405659d0f90f1e19504a12b14b22a5df1ef2c436b120bf39918136f", "mode": "network"}
```


### loader-ea3c8b9c

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-d1d32d2871e14a67a5b2a914786b15bd", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-9c797207

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-6f3677a762464839ba4ade77babd874e\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-a63a17d5

```text
["fetch", "--source", "cm6", "--component", "ionosphere", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 3}
{"operation": "fetch", "ok": false}
{"kind": "TransportError", "message": "HTTP retrieval failed", "code": 3, "cause": {"kind": "URLError", "message": "<urlopen error [Errno 11002] getaddrinfo failed>"}}
```


### jf12-plan-24e02d6b

```text
["generate", "--model", "jf12", "--algorithm", "gt-randomstate-v1", "--seed", "7", "--grid", "16", "--box-size", "10", "--l-min", "2", "--l-max", "4", "--spectral-index", "1.6666666666666667", "--output-dir", "<SESSION>\\jf12", "--dry-run", "--json"]
{"exit_code": 0}
{"operation": "generate", "ok": true}
```


### jf12-generate-61021af2

```text
["generate", "--model", "jf12", "--algorithm", "gt-randomstate-v1", "--seed", "7", "--grid", "16", "--box-size", "10", "--l-min", "2", "--l-max", "4", "--spectral-index", "1.6666666666666667", "--output-dir", "<SESSION>\\jf12", "--json"]
{"exit_code": 0}
{"operation": "generate", "ok": true}
{"passed": true, "model": "jf12", "mode": "generated", "schema": "gtdataloader-bundle-v1"}
{"model": "JF12mod"}
```


### jf12-export-14c86a4f

```text
["export", "--bundle", "<SESSION>\\jf12\\bundle-897159347da44fd49c1b555eb1f2cef5", "--target", "canonical", "--output-dir", "<SESSION>\\jf12-export", "--json"]
{"exit_code": 0}
{"operation": "export", "ok": true}
{"passed": true, "model": "jf12", "mode": "offline_replay", "schema": "gtdataloader-bundle-v1"}
{"model": "JF12mod"}
```


### jf12-gt-ff708e94

```text
["prepare-gt", "--bundle", "<SESSION>\\jf12\\bundle-897159347da44fd49c1b555eb1f2cef5", "--output-dir", "<SESSION>\\jf12-handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### t96-hro-6add75ad

```text
["fetch", "--source", "omni", "--model", "t96", "--omni-dataset", "hro", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
{"path": "raw/omni_5min2023.asc", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "validated_cache"}
{"path": "raw/omni2_2023.dat", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "validated_cache"}
```


### inspect-772d8103

```text
["inspect", "--bundle", "<SESSION>\\data\\bundle-55a3f9f6ba914c68b123239b5f05c687", "--rows", "12", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
```


### prepare-t96-817d14bf

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-55a3f9f6ba914c68b123239b5f05c687", "--model", "T96", "--output-dir", "<SESSION>\\handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### igrf14-a1443828

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\igrf", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### earth-reference-30369792

```text
["prepare-gt", "--bundle", "<SESSION>\\igrf\\bundle-dd5877c261eb43cca99b19225dd20764", "--purpose", "earth-reference", "--output-dir", "<SESSION>\\handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### igrf-snapshot-14a91371

```text
["prepare-gt", "--bundle", "<SESSION>\\igrf\\bundle-dd5877c261eb43cca99b19225dd20764", "--at", "2023-10-15T02:35:00Z", "--output-dir", "<SESSION>\\handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### validate-gt-d6f825fa

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-365a0bcb8848451fb8183d12073a7bd1\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### validate-gt-25c15802

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-ecb22766bcdb4963a9f5cb1e782dea5c\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### validate-gt-c071bef4

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-58dbf0aa3c3e475f9a6b57303887a514\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### gt-t96-4e4d1bc0

```text
["--distribution", "Ubuntu", "--exec", "<WSL_HOME>/gtdl-reader-gt-ec15ec833f2d/env/bin/python", "-B", "-I", "<SESSION>/code/docs/reader/run_gt.py", "--model", "96", "--at", "2023-10-15T02:35:00Z", "--drivers", "<SESSION>/handoff/gt-input-365a0bcb8848451fb8183d12073a7bd1/gt-input.json", "--reference", "<SESSION>/handoff/gt-input-ecb22766bcdb4963a9f5cb1e782dea5c/gt-input.json", "--snapshot", "<SESSION>/handoff/gt-input-58dbf0aa3c3e475f9a6b57303887a514/gt-input.json", "--output", "<SESSION>/sim-t96-e24ce891"]
{"exit_code": 0}
```


### hro-as-provided-0da9bf27

```text
["derive-ta15", "--omni-dataset", "hro", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--gsw-velocity", "as-provided", "--b-index-frame", "gsw", "--for-gt", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\ta15-a1162191\\hro-as-provided", "--json"]
{"exit_code": 0}
{"operation": "derive-ta15", "ok": true}
{"schema": "ta15-omni-diagnostics-v1"}
{"final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "validated_cache"}
```


### gt-hro-as-provided-676215f2

```text
["prepare-gt", "--bundle", "<SESSION>\\ta15-a1162191\\hro-as-provided\\ta15-diagnostics-3fd2d8edcd374a448a79c3e42d10f61d\\bundle-0ae8691d3344486ea2d1891a171c30c1", "--model", "T15B", "--output-dir", "<SESSION>\\ta15-handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### check-hro-as-provided-495d75d7

```text
["validate-gt", "--input", "<SESSION>\\ta15-handoff\\gt-input-b0b9833623ba43bb90d5892cc8a5b7f9\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### view-hro-as-provided-5ea56ec5

```text
["inspect", "--bundle", "<SESSION>\\ta15-a1162191\\hro-as-provided\\ta15-diagnostics-3fd2d8edcd374a448a79c3e42d10f61d\\bundle-0ae8691d3344486ea2d1891a171c30c1", "--rows", "12", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t15b", "rows": 12}
```


### simulate-hro-as-provided-ad28c950

```text
["--distribution", "Ubuntu", "--exec", "<WSL_HOME>/gtdl-reader-gt-ec15ec833f2d/env/bin/python", "-B", "-I", "<SESSION>/code/docs/reader/run_gt.py", "--model", "15B", "--at", "2023-10-15T02:35:00Z", "--drivers", "<SESSION>/ta15-handoff/gt-input-b0b9833623ba43bb90d5892cc8a5b7f9/gt-input.json", "--reference", "<SESSION>/handoff/gt-input-ecb22766bcdb4963a9f5cb1e782dea5c/gt-input.json", "--snapshot", "<SESSION>/handoff/gt-input-58dbf0aa3c3e475f9a6b57303887a514/gt-input.json", "--output", "<SESSION>/ta15-a1162191/simulation-hro-as-provided"]
{"exit_code": 0}
```


### hro-restore-aberration-e4592241

```text
["derive-ta15", "--omni-dataset", "hro", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--gsw-velocity", "restore-aberration", "--b-index-frame", "gsw", "--for-gt", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\ta15-a1162191\\hro-restore-aberration", "--json"]
{"exit_code": 0}
{"operation": "derive-ta15", "ok": true}
{"schema": "ta15-omni-diagnostics-v1"}
{"final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "validated_cache"}
```


### gt-hro-restore-aberration-cffcaf9c

```text
["prepare-gt", "--bundle", "<SESSION>\\ta15-a1162191\\hro-restore-aberration\\ta15-diagnostics-2a655816deee4161bfdbee8846a01f9e\\bundle-064ecdc3a231454bb6e5735cf342a466", "--model", "T15B", "--output-dir", "<SESSION>\\ta15-handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### check-hro-restore-aberration-a01e156f

```text
["validate-gt", "--input", "<SESSION>\\ta15-handoff\\gt-input-6eb8e14e204e45ee9ffce5baf36f0067\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### view-hro-restore-aberration-817cf197

```text
["inspect", "--bundle", "<SESSION>\\ta15-a1162191\\hro-restore-aberration\\ta15-diagnostics-2a655816deee4161bfdbee8846a01f9e\\bundle-064ecdc3a231454bb6e5735cf342a466", "--rows", "12", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t15b", "rows": 12}
```


### simulate-hro-restore-aberration-7b217b5b

```text
["--distribution", "Ubuntu", "--exec", "<WSL_HOME>/gtdl-reader-gt-ec15ec833f2d/env/bin/python", "-B", "-I", "<SESSION>/code/docs/reader/run_gt.py", "--model", "15B", "--at", "2023-10-15T02:35:00Z", "--drivers", "<SESSION>/ta15-handoff/gt-input-6eb8e14e204e45ee9ffce5baf36f0067/gt-input.json", "--reference", "<SESSION>/handoff/gt-input-ecb22766bcdb4963a9f5cb1e782dea5c/gt-input.json", "--snapshot", "<SESSION>/handoff/gt-input-58dbf0aa3c3e475f9a6b57303887a514/gt-input.json", "--output", "<SESSION>/ta15-a1162191/simulation-hro-restore-aberration"]
{"exit_code": 0}
```


### hro2-as-provided-4170fda6

```text
["derive-ta15", "--omni-dataset", "hro2", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--gsw-velocity", "as-provided", "--b-index-frame", "gsw", "--for-gt", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\ta15-a1162191\\hro2-as-provided", "--json"]
{"exit_code": 0}
{"operation": "derive-ta15", "ok": true}
{"schema": "ta15-omni-diagnostics-v1"}
{"final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/omni_5min2023.asc", "size": 34374240, "sha256": "6e77798f47086ee5e6350b25769143cdbebcb537c3e944d3cf080e9711b0223c", "mode": "validated_cache"}
```


### gt-hro2-as-provided-4969b98b

```text
["prepare-gt", "--bundle", "<SESSION>\\ta15-a1162191\\hro2-as-provided\\ta15-diagnostics-933b2f2e6ae24167bf703c40c91b3611\\bundle-8956492399fa466b9f0f60e900f18872", "--model", "T15B", "--output-dir", "<SESSION>\\ta15-handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### check-hro2-as-provided-dbba63bf

```text
["validate-gt", "--input", "<SESSION>\\ta15-handoff\\gt-input-be6deb37b29341479c9616b5816c3329\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### view-hro2-as-provided-76afad4a

```text
["inspect", "--bundle", "<SESSION>\\ta15-a1162191\\hro2-as-provided\\ta15-diagnostics-933b2f2e6ae24167bf703c40c91b3611\\bundle-8956492399fa466b9f0f60e900f18872", "--rows", "12", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t15b", "rows": 12}
```


### simulate-hro2-as-provided-5722ec3d

```text
["--distribution", "Ubuntu", "--exec", "<WSL_HOME>/gtdl-reader-gt-ec15ec833f2d/env/bin/python", "-B", "-I", "<SESSION>/code/docs/reader/run_gt.py", "--model", "15B", "--at", "2023-10-15T02:35:00Z", "--drivers", "<SESSION>/ta15-handoff/gt-input-be6deb37b29341479c9616b5816c3329/gt-input.json", "--reference", "<SESSION>/handoff/gt-input-ecb22766bcdb4963a9f5cb1e782dea5c/gt-input.json", "--snapshot", "<SESSION>/handoff/gt-input-58dbf0aa3c3e475f9a6b57303887a514/gt-input.json", "--output", "<SESSION>/ta15-a1162191/simulation-hro2-as-provided"]
{"exit_code": 0}
```


### hro2-restore-aberration-57f98da0

```text
["derive-ta15", "--omni-dataset", "hro2", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--gsw-velocity", "restore-aberration", "--b-index-frame", "gsw", "--for-gt", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\ta15-a1162191\\hro2-restore-aberration", "--json"]
{"exit_code": 0}
{"operation": "derive-ta15", "ok": true}
{"schema": "ta15-omni-diagnostics-v1"}
{"final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/omni_5min2023.asc", "size": 34374240, "sha256": "6e77798f47086ee5e6350b25769143cdbebcb537c3e944d3cf080e9711b0223c", "mode": "validated_cache"}
```


### gt-hro2-restore-aberration-134b984e

```text
["prepare-gt", "--bundle", "<SESSION>\\ta15-a1162191\\hro2-restore-aberration\\ta15-diagnostics-cfb61d0e7f0e445481a1c61dedb071e4\\bundle-458e4af3979a4e4ca8ed5bb541af49a4", "--model", "T15B", "--output-dir", "<SESSION>\\ta15-handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### check-hro2-restore-aberration-ebaa5fcc

```text
["validate-gt", "--input", "<SESSION>\\ta15-handoff\\gt-input-0c87647eb9104ce3ac297b978822e9bf\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### view-hro2-restore-aberration-075bf9a7

```text
["inspect", "--bundle", "<SESSION>\\ta15-a1162191\\hro2-restore-aberration\\ta15-diagnostics-cfb61d0e7f0e445481a1c61dedb071e4\\bundle-458e4af3979a4e4ca8ed5bb541af49a4", "--rows", "12", "--json"]
{"exit_code": 0}
{"operation": "inspect", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "t15b", "rows": 12}
```


### simulate-hro2-restore-aberration-d4004242

```text
["--distribution", "Ubuntu", "--exec", "<WSL_HOME>/gtdl-reader-gt-ec15ec833f2d/env/bin/python", "-B", "-I", "<SESSION>/code/docs/reader/run_gt.py", "--model", "15B", "--at", "2023-10-15T02:35:00Z", "--drivers", "<SESSION>/ta15-handoff/gt-input-0c87647eb9104ce3ac297b978822e9bf/gt-input.json", "--reference", "<SESSION>/handoff/gt-input-ecb22766bcdb4963a9f5cb1e782dea5c/gt-input.json", "--snapshot", "<SESSION>/handoff/gt-input-58dbf0aa3c3e475f9a6b57303887a514/gt-input.json", "--output", "<SESSION>/ta15-a1162191/simulation-hro2-restore-aberration"]
{"exit_code": 0}
```


### offline-ec43f662

```text
["fetch", "--source", "omni", "--model", "t96", "--omni-dataset", "hro", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--offline", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\replay", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "offline_replay", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
{"path": "raw/omni_5min2023.asc", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/high_res_omni/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "offline_replay"}
{"path": "raw/omni2_2023.dat", "final_url": "https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "offline_replay"}
```


### local-import-40fbbbc3

```text
["convert", "--source", "omni", "--model", "t96", "--omni-dataset", "hro", "--start", "2023-10-15T02:00:00Z", "--end", "2023-10-15T03:00:00Z", "--input", "<SESSION>\\data\\bundle-55a3f9f6ba914c68b123239b5f05c687\\raw", "--output-dir", "<SESSION>\\imported", "--json"]
{"exit_code": 0}
{"operation": "convert", "ok": true}
{"passed": true, "mode": "local_import", "schema": "gtdataloader-bundle-v1"}
{"model": "t96", "rows": 12}
{"path": "raw/omni_5min2023.asc", "final_url": "file:///<SESSION>/data/bundle-55a3f9f6ba914c68b123239b5f05c687/raw/omni_5min2023.asc", "size": 34374240, "sha256": "56b292db051af3be09f086c0c5091ed18e36f28b5f9db29003bca5c5e3d6a402", "mode": "local_import"}
{"path": "raw/omni2_2023.dat", "final_url": "file:///<SESSION>/data/bundle-55a3f9f6ba914c68b123239b5f05c687/raw/omni2_2023.dat", "size": 2873280, "sha256": "df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743", "mode": "local_import"}
```


### validate-f2cc756b

```text
["validate", "--bundle", "<SESSION>\\imported\\bundle-4c5ea190c0b44ce1be5659d5be637af2", "--json"]
{"exit_code": 0}
{"operation": "validate", "ok": true}
{"passed": true, "mode": "local_import", "schema": "gtdataloader-bundle-v1"}
```


### bad-date-68bc06d3

```text
["fetch", "--json", "--source", "omni", "--date", "2023-02-30", "--output-dir", "<SESSION>\\bad-date"]
{"exit_code": 2}
{"operation": "fetch", "ok": false}
{"kind": "RequestError", "message": "Invalid driver request: day is out of range for month", "code": 2, "cause": {"kind": "ValueError", "message": "day is out of range for month"}}
```


### atmosphere-drivers-827d1e14

```text
["fetch", "--timeout", "300", "--cache-dir", "<SESSION>/cache", "--source", "celestrak", "--date", "2024-10-06", "--strict-observed-window", "--output-dir", "<SESSION>/data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "nrlmsis", "rows": 24}
{"path": "raw/SW-Last5Years.csv", "final_url": "https://celestrak.org/SpaceData/SW-Last5Years.csv", "size": 232223, "sha256": "71943965b088f5efc8c7d855f97c5e17864d6294f2b6aac93975da60c4129f94", "mode": "validated_cache"}
```


### loader-8b8ee193

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-1342577e43474429b9f82eed6015d674", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-60d65315

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-5177c4bd068949729a5710bb709a6112\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-ad26eb2a

```text
["fetch", "--source", "planetary", "--model", "mbf_a_n", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "model": "mbf_a_n", "mode": "gt_archive", "schema": "gtdataloader-bundle-v1"}
{"model": "MBF_a_n", "rows": 1}
{"path": "raw/MBF_a_n_core.shc.txt", "final_url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Mercury/MBF_a_n/MBF_a_n_core.shc.txt", "size": 604, "sha256": "0c4a709e88eefec16f40182c127b85d29e5347cfcd4362b71d0f5a3d959f7757", "mode": "network"}
```


### loader-0d7cff05

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-cef279644b6e4d389e7093374867c5a0", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-94ecfe75

```text
["validate-gt", "--input", "<SESSION>\\handoff\\gt-input-99c94dd00309470582d8703d99005809\\gt-input.json", "--json"]
{"exit_code": 0}
{"operation": "validate-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-5b6d70a8

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-8864b87d

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-2e880949c4c04f348c0dc2ced21beace", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### loader-8ba51f4d

```text
["fetch", "--source", "igrf", "--generation", "14", "--timeout", "300", "--cache-dir", "<SESSION>\\cache", "--output-dir", "<SESSION>\\data", "--json"]
{"exit_code": 0}
{"operation": "fetch", "ok": true}
{"passed": true, "mode": "validated_cache", "schema": "gtdataloader-bundle-v1"}
{"model": "IGRF-14", "rows": 26}
{"path": "raw/igrf14coeffs.txt", "final_url": "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "size": 42411, "sha256": "8f8d88403028fc4ee92c4f38d97b46e0a87e2cfc496045b43c9e26c1d6b0903c", "mode": "validated_cache"}
```


### loader-803c7f07

```text
["prepare-gt", "--bundle", "<SESSION>\\data\\bundle-7ba530b2b26d42139048b8031f9503a5", "--purpose", "earth-reference", "--output-dir", "<SESSION>/handoff", "--json"]
{"exit_code": 0}
{"operation": "prepare-gt", "ok": true}
{"passed": true, "gt_compatible": true, "schema": "gt-external-input-v1"}
```


### result-041c8406/result.csv

```text
{"model": "O8", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "27241500.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "-91.05638340497023", "By_nT": "7251.416504313645", "Bz_nT": "-9931.160457534525"}
```


### result-0504379f/result.csv

```text
{"model": "T96", "context_UTC": "2023-10-15T02:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-0.6883705173363577", "By_nT": "3.7594897192405514", "Bz_nT": "-27.82344604417243"}
```


### result-0642248d/result.csv

```text
{"model": "T89", "context_UTC": "2023-10-15T00:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-0.4370381805556818", "By_nT": "4.809527649012826", "Bz_nT": "-31.16988163902457"}
```


### result-24fa8ce3/result.csv

```text
{"model": "Cassini11", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "66294800.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "-1563.902530488693", "By_nT": "0.0", "Bz_nT": "-13819.945830388457"}
```


### result-277ce36c/result.csv

```text
{"model": "DIFI-6", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "6821200.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "-0.2956076150675849", "By_nT": "0.4246899931063501", "Bz_nT": "0.002316107088508993"}
```


### result-30324ae2/result.csv

```text
{"model": "Cassini11plus", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "66294800.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "-1563.1094795082886", "By_nT": "0.0", "Bz_nT": "-13819.078076251248"}
```


### result-3766758c/result.csv

```text
{"model": "IGRF", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "7008320.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "9819.461132079525", "By_nT": "-1685.3150158023473", "Bz_nT": "20328.099133184474"}
```


### result-3bdb96cb/result.csv

```text
{"model": "JRM09", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "78641200.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "21299.17155053428", "By_nT": "-8719.943358795228", "Bz_nT": "-247250.85503804355"}
```


### result-3d66da61/result.csv

```text
{"model": "T96", "context_UTC": "2023-10-15T02:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-0.6883705173363577", "By_nT": "3.7594897192405514", "Bz_nT": "-27.82344604417243"}
```


### result-43acca43/result.csv

```text
{"model": "MagModel4", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "2894320.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "32.36039418669312", "By_nT": "1.2042035112847023", "Bz_nT": "507.41587271262375"}
```


### result-5296d010/result.csv

```text
{"model": "T96", "context_UTC": "2023-10-15T00:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-1.2978307091120707", "By_nT": "4.893008747375175", "Bz_nT": "-31.048805680763394"}
```


### result-5a33e1d4/result.csv

```text
{"model": "JRM33", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "78641200.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "30314.526224211204", "By_nT": "-7678.570526373235", "Bz_nT": "-240823.14723312308"}
```


### result-5d96bee8/result.csv

```text
{"model": "T96", "context_UTC": "2023-10-15T02:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-0.5899390682069372", "By_nT": "3.428908208969911", "Bz_nT": "-25.6166719136406"}
```


### result-770b575e/result.csv

```text
{"model": "NRLMSIS", "context_UTC": "2024-10-06T00:00:00Z", "x_m": "6778137.0", "y_m": "0.0", "z_m": "0.0", "density_kg_m3": "8.412055774176252e-12"}
```


### result-815189a2/result.csv

```text
{"model": "Langlais2019", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "3732850.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "7.7745329462878905", "By_nT": "5.561021857589004", "Bz_nT": "10.711095446531601"}
```


### result-8611d66b/result.csv

```text
{"model": "MBF_a_n", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "2684000.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "36.9569880150308", "By_nT": "2.032319920720163", "Bz_nT": "115.70683865304784"}
```


### result-8cd6db3e/result.csv

```text
{"model": "T15B", "context_UTC": "2023-10-15T02:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-1.9269939815759487", "By_nT": "4.191360067006325", "Bz_nT": "-26.991643221042388"}
```


### result-aa11a463/result.csv

```text
{"model": "T15B", "context_UTC": "2023-10-15T02:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-1.661763977715272", "By_nT": "4.030987335454812", "Bz_nT": "-26.445346469370747"}
```


### result-b52e8cc4/result.csv

```text
{"model": "JF12mod", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "2.5e+20", "y_m": "0.0", "z_m": "0.0", "Bx_T": "-6.990079290699377e-12", "By_T": "4.325890208602555e-10", "Bz_T": "-5.050320038413135e-10"}
```


### result-b70bb035/result.csv

```text
{"model": "T96", "context_UTC": "2023-10-15T02:00:00Z", "x_m": "25484800.0", "y_m": "1000000.0", "z_m": "500000.0", "Bx_nT": "-0.6883705173363577", "By_nT": "3.7594897192405514", "Bz_nT": "-27.82344604417243"}
```


### result-d9075bcb/result.csv

```text
{"model": "MBF_a_n", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "2684000.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "36.9569880150308", "By_nT": "2.032319920720163", "Bz_nT": "115.70683865304784"}
```


### result-ebe27b1a/result.csv

```text
{"model": "Q3", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "28160000.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "23924.610981097765", "By_nT": "6153.657678286806", "Bz_nT": "5955.210378300293"}
```


### hro-as-provided · simulation-hro-as-provided

```text
hro-as-provided-drivers.csv  rows=12  sha256=0dcb6381161c14c46a90d0a758a5556a7db1ab0e1d6f10e6ce148c1b69163669
field.csv  rows=1  sha256=cc594c59c4825a41519e0f056c3512180b655b1515b77a8eeb856382886fff5e
trajectory.csv  rows=501  sha256=d2917780559e60cd7c960d091853f90ae75a7886e5026e82a00a7e22b59ddef4
```


### hro-restore-aberration · simulation-hro-restore-aberration

```text
hro-restore-aberration-drivers.csv  rows=12  sha256=86a6b9882485a275304e4e6b96f9e3e38569df20d795c8d681e94516a28a0a7f
field.csv  rows=1  sha256=4a06349af508f202f004d425833b4fdabfdb4526b8d03a5a13fd3235dedbd924
trajectory.csv  rows=501  sha256=5f2e8488c1506c1ab788f6c70a2967102ee908978a0ab4bb0e65cc32bf3ed3ff
```


### hro2-as-provided · simulation-hro2-as-provided

```text
hro2-as-provided-drivers.csv  rows=12  sha256=eaaadcc293312c43adffcdc0bcd11135a90eef20179fd2487ae2dc0cf2e4e3a2
field.csv  rows=1  sha256=05e170ab56feece8f5c08065e7641bc3cc5fd1ddda0c61b4b4538ca3d2943c94
trajectory.csv  rows=501  sha256=f849541c343e48e5041e051be64e885835a4f4f6da48fa33bd5c00d313ca1dd4
```


### hro2-restore-aberration · simulation-hro2-restore-aberration

```text
hro2-restore-aberration-drivers.csv  rows=12  sha256=353e60484effbf7351d65fbdda726a6633c13ccf7ed02bbfe7b60283ecb3d349
field.csv  rows=1  sha256=dbef56dee2a382fbefe70be23a866f7fc0954e33ae8c45bc4b1e65d71fd498e4
trajectory.csv  rows=501  sha256=053a1ca0f95c3cdb495527f6b73cc82bdc7935aed34384f6cc48fb4d3fbfdc28
```



### Python API · Windows PowerShell · сеанс пользователя

```text
{'t96': [1.18, 0.0, -1.28, 0.77], 'dst_time': np.str_('2023-10-15T03:00:00Z')}
gt-input-12689314dfe14f0aa0afc234493f8b1b/gt-input.json
context_UTC : 2023-10-15T02:00:00Z
Bx_nT       : -0.6883705173363577
By_nT       : 3.7594897192405514
Bz_nT       : -27.82344604417243
```

<a id="guide-retry"></a>

## 2.1. Аналоги отказов из руководства


### CHAOS-7.18-core

```text
windows-live/summary.json
{"mode": "network", "size": 1951112, "retrieved_at": "2026-12-15T16:23:42.100496+00:00", "sha256": "7747b104cc52632395dd3241963058ad67cf935e006695043b074d14270b2e66"}
```


### CHAOS-7.18-static

```text
windows-live/summary.json
{"mode": "network", "size": 823652, "retrieved_at": "2026-12-15T16:23:44.431710+00:00", "sha256": "4bb96e1a72b26eea336c1ed92c00ce13df3f3aad034c441100943f0c05de2149"}
```


### CHAOS-8.5-core

```text
windows-live/summary.json
{"mode": "network", "size": 2186115, "retrieved_at": "2026-12-15T16:23:47.410052+00:00", "sha256": "dac335cd429bb6f7010a00603b4b6e939c714c3b2172c176b3fc611bd4e97402"}
```


### cm6-core

```text
windows-live/summary.json
{"mode": "network", "size": 895456, "retrieved_at": "2026-12-15T16:23:54.991840+00:00", "sha256": "b2a3a657fe55bb4e6dcc3d485b7bbd736cac45893f93925aa9bad54c7c54953d"}
```


### cm6-static

```text
windows-live/summary.json
{"mode": "network", "size": 317974, "retrieved_at": "2026-12-15T16:23:57.063049+00:00", "sha256": "16d71472b582cae91c047e40fffd542f27484b399a65a425b246eeaac1105100"}
```


### cov-obs-internal

```text
windows-live/summary.json
{"mode": "network", "size": 438934, "retrieved_at": "2026-12-15T16:23:59.058071+00:00", "sha256": "6c588becf4e3896b07be80c3f24697d299432120a7f4ab1139a914395f9d2a17"}
```


### sifm-core

```text
windows-live/summary.json
{"mode": "network", "size": 161667, "retrieved_at": "2026-12-15T16:24:05.776397+00:00", "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719"}
```


### sifm-static

```text
windows-live/summary.json
{"mode": "network", "size": 161667, "retrieved_at": "2026-12-15T16:24:07.438433+00:00", "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719"}
```


### cm6-mio

```text
windows-live/summary.json
{"mode": "network", "size": 2207209, "retrieved_at": "2026-12-15T16:24:35.461759+00:00", "sha256": "f4986e1af50c9aeb1bcfd197ffea9bfb694e894ef59b3e3f339d8b155f5a60f2"}
```


### CHAOS-8.5-static

```text
user-rechecks/user-20261217T102412Z-2ce57ef4/reports/live/summary.json
{"mode": "network", "size": 922298, "retrieved_at": "2026-12-17T10:39:37.300622+00:00", "sha256": "1a3f44527a3a91a2a2d9d6db623f7954bb2a32d3cbff7234db529cf3f53523b1"}
```


### lcs-static

```text
user-rechecks/user-20261217T102412Z-2ce57ef4/reports/live/summary.json
{"mode": "network", "size": 657666, "retrieved_at": "2026-12-17T10:39:44.469258+00:00", "sha256": "68c0ae05641f4cc8ec339a36f2ae3a67995559e1628d638672a07001d8585986"}
```


### TA15-author-archive

```text
network-recheck-20261217-200559/02-ta15.json
{"mode": "network", "size": 12301312, "retrieved_at": "2026-12-17T13:07:46.540284+00:00", "sha256": "990f7cb50bc302248ea09501a948167d4be7e8701b45c3ddef6d3a6f9d10e872"}
```


### atmosphere-drivers-827d1e14/stdout.txt

```text
{"operation": "fetch", "ok": true}
{"path": "raw/SW-Last5Years.csv", "mode": "validated_cache", "size": 232223, "sha256": "71943965b088f5efc8c7d855f97c5e17864d6294f2b6aac93975da60c4129f94"}
```


### loader-ad26eb2a/stdout.txt

```text
{"operation": "fetch", "ok": true}
{"path": "raw/MBF_a_n_core.shc.txt", "mode": "network", "size": 604, "sha256": "0c4a709e88eefec16f40182c127b85d29e5347cfcd4362b71d0f5a3d959f7757"}
```


### result-770b575e/result.csv

```text
{"model": "NRLMSIS", "context_UTC": "2024-10-06T00:00:00Z", "x_m": "6778137.0", "y_m": "0.0", "z_m": "0.0", "density_kg_m3": "8.412055774176252e-12"}
```


### result-8611d66b/result.csv

```text
{"model": "MBF_a_n", "context_UTC": "2023-10-15T02:35:00Z", "x_m": "2684000.0", "y_m": "0.0", "z_m": "0.0", "Bx_nT": "36.9569880150308", "By_nT": "2.032319920720163", "Bz_nT": "115.70683865304784"}
```


### chaos-products/7.18-core-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "7747b104cc52632395dd3241963058ad67cf935e006695043b074d14270b2e66", "size": 1951112}
{"model": "CHAOS-7.18/core", "rows": 276, "coefficient_count": 440}
```


### chaos-products/7.18-static-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "4bb96e1a72b26eea336c1ed92c00ce13df3f3aad034c441100943f0c05de2149", "size": 823652}
{"model": "CHAOS-7.18/static", "rows": 1, "coefficient_count": 34155}
```


### chaos-products/8.5-core-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "dac335cd429bb6f7010a00603b4b6e939c714c3b2172c176b3fc611bd4e97402", "size": 2186115}
{"model": "CHAOS-8.5/core", "rows": 291, "coefficient_count": 440}
```


### chaos-products/8.5-static-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "1a3f44527a3a91a2a2d9d6db623f7954bb2a32d3cbff7234db529cf3f53523b1", "size": 922298}
{"model": "CHAOS-8.5/static", "rows": 1, "coefficient_count": 34155}
```


### earth-products/1-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "b2a3a657fe55bb4e6dcc3d485b7bbd736cac45893f93925aa9bad54c7c54953d", "size": 895456}
{"model": "CM6-6/core", "rows": 206, "coefficient_count": 360}
```


### earth-products/2-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "16d71472b582cae91c047e40fffd542f27484b399a65a425b246eeaac1105100", "size": 317974}
{"model": "CM6-6/static", "rows": 1, "coefficient_count": 14445}
```


### earth-products/3-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "6c588becf4e3896b07be80c3f24697d299432120a7f4ab1139a914395f9d2a17", "size": 438934}
{"model": "COV-OBS-x2/internal", "rows": 99, "coefficient_count": 224}
```


### earth-products/4-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "68c0ae05641f4cc8ec339a36f2ae3a67995559e1628d638672a07001d8585986", "size": 657666}
{"model": "LCS-1/static", "rows": 1, "coefficient_count": 34595}
```


### earth-products/5-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719", "size": 161667}
{"model": "SIFM-final-01t_15/core", "rows": 2, "coefficient_count": 195}
```


### earth-products/5-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719", "size": 161667}
{"model": "SIFM-final-01t_15/core", "rows": 2, "coefficient_count": 195}
```


### earth-products/6-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719", "size": 161667}
{"model": "SIFM-final-01t_15/static", "rows": 2, "coefficient_count": 4845}
```


### earth-products/6-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "32e9713386c494dbf0969698fa27378bc9279d5e0b041bc80a35f299e50a5719", "size": 161667}
{"model": "SIFM-final-01t_15/static", "rows": 2, "coefficient_count": 4845}
```


### mio-products/2-convert.json

```text
{"operation": "convert", "ok": true}
{"mode": "local_import", "sha256": "f4986e1af50c9aeb1bcfd197ffea9bfb694e894ef59b3e3f339d8b155f5a60f2", "size": 2207209}
{"model": "CM6 MIO"}
```


### 05-ta15-field.csv

```text
{"rows": 6, "max_abs_error_nT": 1.3811509056438354e-06, "tolerance_nT": "0.01", "sha256": "4853eabfde29f45d56da17d05f88eb74dab32a7fa7b43e00192e02a927f43545"}
```


### user-20261217T114418Z-3f408a31/data/public-gauss-grids.csv

```text
sha256=593148cad746ed9161833ea87cb8c4aed603386f062b9929ecce83bf15548c46
model,version,component,points,max_abs_error_nT,tolerance_nT
IGRF,13,core,1320,5.252499249763787e-06,0.1
IGRF,14,core,1560,5.252499249763787e-06,0.1
CHAOS,7.18,core,192,3.301547621958889e-07,0.01
CHAOS,7.18,static,24,2.596822206157867e-07,0.01
CHAOS,8.5,core,192,3.4492222766857594e-07,0.01
CHAOS,8.5,static,24,2.222851684940963e-07,0.01
CM,6,core,192,2.1100277081131935e-10,0.01
CM,6,static,24,1.6143530956469476e-11,0.01
COV_OBS,2,core,192,5.184119800105691e-11,0.01
LCS,1,static,24,4.0323300254385686e-12,0.01
SIFM,,core,192,5.002220859751105e-11,0.01
SIFM,,static,24,4.076738946423575e-13,0.01
JRM09,,core,84,0.0003542913473211229,0.01
JRM33,,core,84,0.00041529463487677276,0.01
Cassini11,,core,84,3.101778212055706e-08,0.01
Cassini11plus,,core,84,3.013543725671752e-08,0.01
Q3,,core,84,7.321037992369384e-05,0.01
O8,,core,84,6.649819988524541e-05,0.01
MBF_a_n,,core,84,1.6140038638923215e-08,0.01
Langlais2019,,static,84,2.082399760183762e-06,0.01
MagModel4,,core,84,1.5855955837196234e-07,0.01
```

### user-20261217T114418Z-3f408a31/data/first-MIO-handoff-03.csv

```text
sha256=551352bd2d00ee589d2ac796986c8eba708ceceba5bae51d16b7c845ca28a1c1
model,version,component,points,max_abs_error_nT,tolerance_nT
difi6,,primary,216,1.0301359765207962e-09,0.01
difi6,,induced,216,4.071436521257965e-10,0.01
difi6,,total,216,1.2260039650158205e-09,0.01
cm6-mio,,primary,216,1.1978626979214368e-09,0.01
cm6-mio,,induced,216,6.264002649913891e-10,0.01
cm6-mio,,total,216,1.77342629470445e-09,0.01
```
