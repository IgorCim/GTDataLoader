#!/usr/bin/env bash
# Install only in a new private directory; no global Git/Python/profile changes.
set -euo pipefail
loader_repo=$(realpath "${1:?Pass the existing GTDataLoader clone}")
gt_work=${2:?Pass a NEW absolute Linux directory for the GT environment}
case "$gt_work" in /*) ;; *) echo 'GT directory must be absolute' >&2; exit 2;; esac
test ! -e "$gt_work" || { echo "Refusing existing directory: $gt_work" >&2; exit 2; }
test -f "$loader_repo/integrations/gtsimulation/GTsimulation-external-inputs.patch"
test "$(uname -m)" = x86_64 || { echo 'This recipe requires x86_64 Linux' >&2; exit 2; }
mkdir -p "$gt_work"
curl --fail --location --show-error --connect-timeout 30 --max-time 600 \
    https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-unknown-linux-gnu.tar.gz \
    -o "$gt_work/uv.tar.gz"
printf '5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9  %s\n' "$gt_work/uv.tar.gz" | sha256sum --check
mkdir "$gt_work/tools"
tar -xzf "$gt_work/uv.tar.gz" --strip-components=1 -C "$gt_work/tools" uv-x86_64-unknown-linux-gnu/uv
export UV_PYTHON_INSTALL_DIR="$gt_work/python"
export UV_CACHE_DIR="$gt_work/uv-cache"
"$gt_work/tools/uv" venv --managed-python --python 3.12.10 --seed "$gt_work/env"
git init "$gt_work/source"
git -C "$gt_work/source" remote add origin https://github.com/IgorCim/GTsimulation.git
git -C "$gt_work/source" fetch --depth 1 origin 095dc71b0561cbe19a7ee436f65eda62fc2baff3
git -C "$gt_work/source" switch -c codex/reader-inputs FETCH_HEAD
git -C "$gt_work/source" -c user.name='GTDataLoader reader' -c user.email='reader@example.invalid' \
    am "$loader_repo/integrations/gtsimulation/GTsimulation-external-inputs.patch"
git -C "$gt_work/source" apply --check "$loader_repo/docs/integrations/GT-t96-hro.patch"
git -C "$gt_work/source" apply "$loader_repo/docs/integrations/GT-t96-hro.patch"
"$gt_work/env/bin/python" -m pip install --no-cache-dir "$gt_work/source" 'matplotlib>=3.10,<4' \
    --config-settings=cmake.define.BUILD_GEANT4_COMPONENTS=OFF
"$gt_work/env/bin/python" -B -I -c "import importlib.metadata as m, importlib.util as u; import gtsimulation; assert m.version('GTsimulation') == '0.4.1+gtdl.2'; assert u.find_spec('gtdataloader') is None; print('GT_SETUP_PASS', m.version('GTsimulation'), 'LOADER_ABSENT')"
printf 'GT Python: %s\n' "$gt_work/env/bin/python"
