"""Nine pinned planetary releases; source completeness differs from GT degree.

The GT epoch label is solely a serialization label, never a validity interval.
No Earth radius, time law, external field, or unresolved degree is inferred.
"""

from gtdataloader.gauss_types import natural_indices

PLANETARY_SCHEMA = "gauss-planetary-v1"
PLANETARY_LEGACY = "gt-legacy-planetary-v1"
MAX_SOURCE_BYTES = 1024 * 1024
MAX_EXPANDED_BYTES = 4 * 1024 * 1024
COEFFICIENT_ATOL_NT = 1e-9
FIELD_ATOL_NT = 0.01
PROFILES = {
    1: {
        "id": 1,
        "source": "planetary",
        "model": "jrm09",
        "name": "JRM09",
        "body": "Jupiter",
        "source_degree": 20,
        "gt_degree": 10,
        "external_degree": 0,
        "reference_radius_km": 71492.0,
        "gt_epoch_label": 2017.25,
        "publication": "https://doi.org/10.1002/2018GL077312",
        "format": "pds-mod",
        "filename": "JRM09.MOD",
        "frame": "System III (1965); right-handed east longitude",
        "url": "https://pds-ppi.igpp.ucla.edu/data/JNO-J-3-FGM-CAL-V1.0/DATA/MODEL/JRM09.MOD",
        "size": 13451,
        "sha256": "d1adf686913a4f084c088701513d437d2c38f23a965e4139f1801fd5e91b953b",
        "origin": "author_archive",
        "archive_commit": None,
        "license": "NASA PDS; see archive policy",
    },
    2: {
        "id": 2,
        "source": "planetary",
        "model": "jrm33",
        "name": "JRM33",
        "body": "Jupiter",
        "source_degree": 30,
        "gt_degree": 18,
        "external_degree": 1,
        "reference_radius_km": 71492.0,
        "gt_epoch_label": 2019.0,
        "publication": "https://doi.org/10.1029/2021JE007055",
        "format": "pds-mod",
        "filename": "JRM33.MOD",
        "frame": "System III (1965); right-handed east longitude",
        "url": "https://pds-ppi.igpp.ucla.edu/data/JNO-J-3-FGM-CAL-V1.0/DATA/MODEL/JRM33.MOD",
        "size": 30232,
        "sha256": "1960a025ea38d8ee604fb69882b95484df55c31c2e5ba3d1c1ebd011af7170be",
        "origin": "author_archive",
        "archive_commit": None,
        "license": "NASA PDS; see archive policy",
    },
    3: {
        "id": 3,
        "source": "planetary",
        "model": "cassini11",
        "name": "Cassini11",
        "body": "Saturn",
        "source_degree": 12,
        "gt_degree": 11,
        "external_degree": 0,
        "reference_radius_km": 60268.0,
        "gt_epoch_label": 2017.3957,
        "publication": "https://doi.org/10.1126/science.aav6732",
        "format": "gt-text",
        "filename": "Cassini11_core.shc.txt",
        "frame": "Saturn System III; right-handed east longitude; axisymmetric",
        "url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Saturn/Cassini11/Cassini11_core.shc.txt",
        "size": 3767,
        "sha256": "9cd644154aae3984f43aef27ab6378b537714c8e0793a95e5b788524c6c3ae0e",
        "origin": "gt_archive",
        "archive_commit": "be4bf16f3e699f721b26ca0c59a29e7c793ede82",
        "license": "GPL-3.0-only (GT archive); upstream attribution retained",
    },
    4: {
        "id": 4,
        "source": "planetary",
        "model": "cassini11plus",
        "name": "Cassini11plus",
        "body": "Saturn",
        "source_degree": 14,
        "gt_degree": 14,
        "external_degree": 0,
        "reference_radius_km": 60268.0,
        "gt_epoch_label": 2017.5107,
        "publication": "https://doi.org/10.1016/j.icarus.2019.113541",
        "format": "gt-text",
        "filename": "Cassini11plus_core.shc.txt",
        "frame": "Saturn System III; right-handed east longitude; axisymmetric",
        "url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Saturn/Cassini11plus/Cassini11plus_core.shc.txt",
        "size": 4897,
        "sha256": "12a21123dad490f18aa42914438ca66088692d617f701c174fc00a0f1971e116",
        "origin": "gt_archive",
        "archive_commit": "be4bf16f3e699f721b26ca0c59a29e7c793ede82",
        "license": "GPL-3.0-only (GT archive); upstream attribution retained",
    },
    5: {
        "id": 5,
        "source": "planetary",
        "model": "q3",
        "name": "Q3",
        "body": "Uranus",
        "source_degree": 3,
        "gt_degree": 2,
        "external_degree": 0,
        "reference_radius_km": 25600.0,
        "gt_epoch_label": 1986.0651,
        "publication": "https://doi.org/10.1029/JA092iA13p15329",
        "format": "gt-text",
        "filename": "Q3_core.shc.txt",
        "frame": "Uranus body-fixed; right-handed east longitude",
        "url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Uranus/Q3/Q3_core.shc.txt",
        "size": 635,
        "sha256": "41bd10015f2e51dc252fe6485855781999454e96c75ecce325c8f9fc1f8d426f",
        "origin": "gt_archive",
        "archive_commit": "be4bf16f3e699f721b26ca0c59a29e7c793ede82",
        "license": "GPL-3.0-only (GT archive); upstream attribution retained",
    },
    6: {
        "id": 6,
        "source": "planetary",
        "model": "o8",
        "name": "O8",
        "body": "Neptune",
        "source_degree": 8,
        "gt_degree": 3,
        "external_degree": 0,
        "reference_radius_km": 24765.0,
        "gt_epoch_label": 1989.647,
        "publication": "https://doi.org/10.1029/91JA01165",
        "format": "gt-text",
        "filename": "O8_core.shc.txt",
        "frame": "Neptune body-fixed; right-handed east longitude",
        "url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Neptune/O8/O8_core.shc.txt",
        "size": 2076,
        "sha256": "1664664229f6fe7b7626b6492c7185f947b83b64999744a603b4da8516a56c60",
        "origin": "gt_archive",
        "archive_commit": "be4bf16f3e699f721b26ca0c59a29e7c793ede82",
        "license": "GPL-3.0-only (GT archive); upstream attribution retained",
    },
    7: {
        "id": 7,
        "source": "planetary",
        "model": "mbf_a_n",
        "name": "MBF_a_n",
        "body": "Mercury",
        "source_degree": 3,
        "gt_degree": 3,
        "external_degree": 0,
        "reference_radius_km": 2440.0,
        "gt_epoch_label": 2013.2669,
        "publication": "https://doi.org/10.1029/2018JE005835",
        "format": "gt-text",
        "filename": "MBF_a_n_core.shc.txt",
        "frame": "Mercury Body Fixed (MBF); planetocentric colatitude and east longitude",
        "url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Mercury/MBF_a_n/MBF_a_n_core.shc.txt",
        "size": 604,
        "sha256": "0c4a709e88eefec16f40182c127b85d29e5347cfcd4362b71d0f5a3d959f7757",
        "origin": "gt_archive",
        "archive_commit": "be4bf16f3e699f721b26ca0c59a29e7c793ede82",
        "license": "GPL-3.0-only (GT archive); upstream attribution retained",
    },
    8: {
        "id": 8,
        "source": "planetary",
        "model": "langlais2019",
        "name": "Langlais2019",
        "body": "Mars",
        "source_degree": 134,
        "gt_degree": 134,
        "external_degree": 0,
        "reference_radius_km": 3393.5,
        "gt_epoch_label": 2007.5322,
        "publication": "https://doi.org/10.1029/2018JE005854",
        "format": "langlais-gzip",
        "filename": "Langlais2019.sh.gz",
        "frame": "Mars body-fixed; planetocentric colatitude and east longitude",
        "url": "https://zenodo.org/records/3876714/files/Langlais2019.sh.gz",
        "size": 84853,
        "sha256": "3cad9e268f0673be1702f1df504a4cbcb8dba4480c7b3f629921911488fe247b",
        "origin": "author_archive",
        "archive_commit": None,
        "license": "https://creativecommons.org/licenses/by/4.0/",
    },
    9: {
        "id": 9,
        "source": "planetary",
        "model": "magmodel4",
        "name": "MagModel4",
        "body": "Ganymede",
        "source_degree": 2,
        "gt_degree": 2,
        "external_degree": 0,
        "reference_radius_km": 2631.2,
        "gt_epoch_label": 2008.5,
        "publication": "https://doi.org/10.1029/2024JE008309",
        "format": "gt-text",
        "filename": "MagModel4_core.shc.txt",
        "frame": "Gsph; colatitude from spin axis; right-handed longitude from Ganymede-to-Jupiter direction",
        "url": "https://raw.githubusercontent.com/IgorCim/GTsimulation/be4bf16f3e699f721b26ca0c59a29e7c793ede82/src/gtsimulation/magnetic_field/magnetosphere/Ganymede/MagModel4/MagModel4_core.shc.txt",
        "size": 347,
        "sha256": "84fccc4040aba15a2b38a80ef939bcd5d30d67958cc28c34bfa14b65d380c710",
        "origin": "gt_archive",
        "archive_commit": "be4bf16f3e699f721b26ca0c59a29e7c793ede82",
        "license": "GPL-3.0-only (GT archive); upstream attribution retained",
    },
}


def profile_for(model):
    return next((p for p in PROFILES.values() if p["model"] == model), None)


def indices(p):
    return natural_indices(p["gt_degree"])


def science(p, exported=False):
    return dict(
        units={"coefficients": "nT", "time": "static; no prediction interval"},
        coordinates=p["frame"],
        normalization="Schmidt semi-normalised; Condon-Shortley phase excluded",
        reference_radius_km=p["reference_radius_km"],
        time_law="constant internal coefficients; GT epoch is a label only",
        source_degrees=dict(min=1, max=p["source_degree"]),
        exported_degrees=dict(min=1, max=p["gt_degree"]) if exported else None,
    )


def limitations(p):
    messages = [
        "Public GT external-file constructor integration remains stage 10",
        "Static internal field only; no forecast interval, secular variation, magnetosphere or induction",
        "GT epoch is an archive serialization label, not a physical epoch or validity claim; --at is refused",
        "Complete source coefficients remain numeric in canonical; GT export uses the fixed documented resolved degree",
        "Explicit outbound GT legacy NPY only; incoming object NPY/pickle is never executed",
    ]
    if p["source_degree"] > p["gt_degree"]:
        messages.append(
            f"Source degrees 1..{p['source_degree']} preserved; GT/resolved export truncated to 1..{p['gt_degree']}; higher degrees are not advertised as resolved"
        )
    if p["origin"] == "gt_archive":
        messages.append(
            "Pinned GT archive text, not a fresh author release; acquisition channel is recorded separately"
        )
    if p["external_degree"]:
        messages.append(
            "PDS external G/H degree-1 coefficients are retained separately and never added to the internal field; resolution and trailing diagnostics remain in raw"
        )
    if p["model"] == "o8":
        messages.append(
            "The pinned GT raw comment incorrectly names Uranus/O3; identity is Neptune O8, independently checked against its publication tables"
        )
    if p["model"] == "magmodel4":
        messages.append(
            "MagModel4 is the dipole plus quadrupole fit, not MagModel3 dipole plus induction; Gsph longitude starts toward Jupiter"
        )
    return messages


def preparation(p):
    return dict(
        operation="prepare_planetary",
        profile=p["id"],
        origin=p["origin"],
        archive_commit=p["archive_commit"],
        source_degree=p["source_degree"],
        gt_degree=p["gt_degree"],
        gt_epoch_label=p["gt_epoch_label"],
        external_terms=(
            "retained_separately_not_exported" if p["external_degree"] else "not_in_this_source"
        ),
        radius_conversion="none; source and GT reference radii agree",
    )
