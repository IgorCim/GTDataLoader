"""Read-only publication gate. Unknown rights are a hold, never an approval."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from publication_support import check_content, load_manifest


class IntegrityError(ValueError):
    pass


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_file(root, name):
    if not isinstance(name, str) or not name or "\\" in name:
        raise IntegrityError("Invalid relative path")
    path = root / name
    if Path(name).is_absolute() or any(p in {".", ".."} for p in name.split("/")):
        raise IntegrityError("Unsafe relative path")
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise IntegrityError("Unsafe file location")
    if not path.is_file():
        raise IntegrityError("Missing file: " + name)
    return path


def check_record(root, row):
    path = safe_file(root, row["path"])
    if sha(path) != row["sha256"]:
        raise IntegrityError("Changed file: " + row["path"])
    if row["status"] == "pending":
        return False
    if row["status"] != "confirmed" or not row.get("basis") or not row.get("evidence"):
        raise IntegrityError("Confirmation requires basis and saved evidence")
    for evidence in row["evidence"]:
        if sha(safe_file(root, evidence["path"])) != evidence["sha256"]:
            raise IntegrityError("Changed rights evidence: " + evidence["path"])
    return True


def verify(root):
    root = root.resolve()
    corpus = load_manifest(root)
    manifest = json.loads((root / "publication-rights.json").read_text(encoding="utf-8"))
    if manifest["schema"] != "gtdataloader-publication-rights-v1":
        raise IntegrityError("Unsupported rights manifest")
    rows = manifest["files"]
    names = [row["path"] for row in rows]
    if len(set(names)) != len(names):
        raise IntegrityError("Duplicate rights record")
    # Public Git history can contain data absent from the current checkout.
    # No snapshot-only fallback is allowed for permission to publish a repo.
    command = ["git", "-C", str(root)]
    if (
        subprocess.check_output(command + ["rev-parse", "--is-shallow-repository"]).strip()
        != b"false"
    ):
        raise IntegrityError("Complete Git history is required for publication review")
    if subprocess.check_output(command + ["status", "--porcelain=v1"]).strip():
        raise IntegrityError("Commit or remove unreviewed working-tree changes first")
    tracked = subprocess.check_output(command + ["ls-files", "-z"]).decode().split("\0")
    if set(names) | {"publication-rights.json"} != set(filter(None, tracked)):
        raise IntegrityError("Rights inventory differs from tracked files")
    pending = [row["path"] for row in rows if not check_record(root, row)]
    history = manifest["historical_data_blobs"]
    objects = subprocess.check_output(command + ["rev-list", "--objects", "--all"]).decode()
    for row in rows:
        check_content(row["path"], (root / row["path"]).read_bytes(), corpus)
    # Inspect every reachable blob, including scientific files removed in a
    # later commit. Empty initialization commits contain no prior model data.
    ids = [line.split()[0] for line in objects.splitlines()]
    typed = (
        subprocess.check_output(
            command + ["cat-file", "--batch-check=%(objectname) %(objecttype)"],
            input=("\n".join(ids) + "\n").encode(),
        )
        .decode()
        .splitlines()
    )
    blob_ids = [line.split()[0] for line in typed if line.endswith(" blob")]
    bodies = (
        subprocess.check_output(
            command + ["cat-file", "--batch"], input=("\n".join(blob_ids) + "\n").encode()
        )
        if blob_ids
        else b""
    )
    by_id = {}
    offset = 0
    for oid in blob_ids:
        end = bodies.index(b"\n", offset)
        size = int(bodies[offset:end].split()[-1])
        by_id[oid] = bodies[end + 1 : end + 1 + size]
        offset = end + size + 2
    for line in objects.splitlines():
        oid, _, name = line.partition(" ")
        if oid in by_id and name:
            check_content(name, by_id[oid], corpus)
    actual = set()
    for line in objects.splitlines():
        oid, _, path = line.partition(" ")
        if (
            path.startswith("tests/reference/")
            and Path(path).suffix not in {".py", ".md"}
            and "LICENCE" not in path
        ):
            if subprocess.check_output(command + ["cat-file", "-t", oid]).strip() == b"blob":
                actual.add(oid)
    if {row["git_blob"] for row in history} != actual:
        raise IntegrityError("Unreviewed historical data blob")
    for row in history:
        body = subprocess.check_output(command + ["cat-file", "blob", row["git_blob"]])
        if hashlib.sha256(body).hexdigest() != row["sha256"]:
            raise IntegrityError("Historical blob SHA mismatch")
        if row["status"] != "confirmed":
            pending.append("git:" + row["git_blob"] + ":" + row["path"])
        elif not row.get("evidence") or not row.get("basis"):
            raise IntegrityError("Historical data requires evidence")
        else:
            for evidence in row["evidence"]:
                if sha(safe_file(root, evidence["path"])) != evidence["sha256"]:
                    raise IntegrityError("Changed historical rights evidence")
    return pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        pending = verify(args.project)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print("PUBLICATION INTEGRITY FAILED:", exc)
        return 1
    if pending:
        print(f"PUBLICATION HELD: {len(pending)} unresolved files/history records")
        for name in pending:
            print(name)
        return 3
    print(
        "PUBLICATION RIGHTS CHECK PASS; technical acceptance and target authorization still required"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
