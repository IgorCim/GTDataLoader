"""Check every wheel/sdist member for accidental scientific-data inclusion."""

import argparse
import json
from pathlib import Path
import stat
import sys
import tarfile
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publication_support import PolicyError, check_content, load_manifest, relative_name


def check_archive(archive, project):
    data = load_manifest(project)
    count = total = 0

    def checked(name, body):
        nonlocal count, total
        relative_name(name)
        count += 1
        total += len(body)
        if count > 4096 or total > 128 * 1024 * 1024 or len(body) > 16 * 1024 * 1024:
            raise PolicyError("Distribution expansion limits exceeded")
        check_content(name, body, data)

    if archive.suffix == ".whl":
        with zipfile.ZipFile(archive) as z:
            names = set()
            for entry in z.infolist():
                relative_name(entry.filename.rstrip("/"))
                if entry.filename in names:
                    raise PolicyError("Duplicate wheel member")
                names.add(entry.filename)
                if entry.is_dir():
                    continue
                if stat.S_ISLNK(entry.external_attr >> 16) or entry.file_size > 16 * 1024 * 1024:
                    raise PolicyError("Unsafe wheel member")
                checked(entry.filename, z.read(entry))
    elif archive.name.endswith(".tar.gz"):
        with tarfile.open(archive, "r:gz") as tar:
            root = None
            names = set()
            for entry in tar:
                relative_name(entry.name)
                prefix, _, name = entry.name.partition("/")
                if root is None:
                    root = prefix
                if prefix != root:
                    raise PolicyError("Multiple sdist roots")
                if entry.isdir():
                    continue
                if not entry.isfile() or entry.size > 16 * 1024 * 1024 or not name:
                    raise PolicyError("Unsafe sdist member")
                if name in names:
                    raise PolicyError("Duplicate sdist member")
                names.add(name)
                checked(name, tar.extractfile(entry).read())
            expected = json.loads((project / "publication-rights.json").read_text())
            required = {r["path"] for r in expected["files"]} | {"publication-rights.json"}
            if not required <= names:
                raise PolicyError(
                    "Source distribution omits project files: "
                    + ", ".join(sorted(required - names))
                )
    else:
        raise PolicyError("Expected a Loader wheel or source distribution")
    return {
        "archive": str(archive),
        "members": count,
        "expanded_bytes": total,
        "scientific_payloads": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        rows = [check_archive(p, args.project) for p in args.archives]
    except (OSError, ValueError, KeyError, tarfile.TarError, zipfile.BadZipFile) as exc:
        print("DISTRIBUTION REFUSED:", exc, file=sys.stderr)
        return 1
    print(json.dumps({"passed": True, "artifacts": rows}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
