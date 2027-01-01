# Loaded in the caller's scope. The documented examples also use $root and $s.
$root = Get-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'GTDL/active-session.txt') -Encoding UTF8 -Raw -ErrorAction Stop
$s = Get-Content -LiteralPath (Join-Path $root 'session.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
. "$($s.code)\docs\powershell\Invoke-GTDataLoader.ps1"

function Invoke-ModelStep([string[]]$Options) {
    Invoke-GTDataLoader -Python $s.python -LogDirectory "$root\logs" -Arguments $Options
}
function Read-ModelSource([string[]]$Options) {
    Invoke-ModelStep (@('fetch') + $Options + @('--timeout','300','--cache-dir',"$root\cache",'--output-dir',"$root\data"))
}

function Invoke-GTResult {
    param([string]$ExpectedModel, [string]$FilePath)
    $ErrorActionPreference = 'Stop'
    $g = Get-Content -LiteralPath "$root\gt-session.json" -Raw | ConvertFrom-Json
    function WslFile([string]$path) {
        $full = (Get-Item -LiteralPath $path -ErrorAction Stop).FullName
        $value = wsl --distribution Ubuntu --exec wslpath -a -u $full
        if ($LASTEXITCODE -ne 0) { throw "WSL: $full" }
        ($value -join '').Trim()
    }
    if (-not $FilePath) { $FilePath = Read-Host 'Полный путь Windows к gt-input.json' }
    $file = ($FilePath).Trim().Trim('"')
    $inputLinux = WslFile $file
    $id = (Get-Content -LiteralPath $file -Raw | ConvertFrom-Json).identity
    if ($ExpectedModel -and $id.model -ne $ExpectedModel) {
        throw "Выбран паспорт $($id.model). Для этой команды нужен $ExpectedModel."
    }
    "Выбран пакет: $($id.body) / $($id.model) / $($id.component)"
    $reference = '-'
    if ($id.family -eq 'drivers' -and $id.model -ne 'NRLMSIS') {
        $ig = Read-ModelSource @('--source','igrf','--generation','14')
        $ref = Invoke-ModelStep @('prepare-gt','--bundle',$ig.bundle,'--purpose','earth-reference','--output-dir',"$root/handoff")
        $reference = WslFile $ref.gt_input_file
    }
    $out = Join-Path $root ('result-' + [guid]::NewGuid().ToString('N').Substring(0,8))
    New-Item -ItemType Directory -Path $out | Out-Null
    $script = Join-Path $out 'calculate.py'
    @'
import csv
import json
import math
import sys
from datetime import datetime
from pathlib import Path

source = Path(sys.argv[1])
packet = json.loads(source.read_text(encoding="utf-8"))
i, t = packet["identity"], packet["time"]
model, family = i["model"], i["family"]
context_date = "2023-10-15T02:35:00Z"
stamp = t.get("at_utc") or t.get("start_utc") or context_date
date = datetime.fromisoformat(stamp.removesuffix("Z"))
units = "nT"
if family == "gauss":
    from gtsimulation.magnetic_field.magnetosphere import Gauss
    body = i["body"]
    args = {"moon": body} if body == "Ganymede" else {"planet": body}
    if t["kind"] == "native-year":
        args["coefficient_epoch"] = t["epoch"]
    f = Gauss(date, model, i["component"], i["version"], coefficients_file=str(source), **args)
    point = (1100 * i["radius_km"], 0., 0.)
    values = [v * 1e9 for v in f.get_field(*point)]
elif family == "drivers" and model == "NRLMSIS":
    from gtsimulation.medium.magnetosphere import GTnrlmsis
    medium = GTnrlmsis(date, version=0, input_file=str(source), geomagnetic_activity=-1)
    point = (6778137., 0., 0.)
    medium.calculate_model(*point)
    values, units = [float(medium.get_density())], "kg/m3"
elif family == "drivers":
    from gtsimulation.magnetic_field.magnetosphere import Tsyganenko
    f = Tsyganenko(date, model.removeprefix("T"), input_file=str(source), reference_file=sys.argv[2])
    point = (25484800., 1000000., 500000.)
    values = [v * 1e9 for v in f.get_field(*point)]
elif family == "mio":
    from gtsimulation.magnetic_field.magnetosphere import IonosphericMIO
    f = IonosphericMIO(date, str(source), f107=140., component="total", allow_unverified_applicability=True)
    point = (6821200., 0., 0.)
    values = f.calc_field(*(v / 1000 for v in point))
elif family == "jf12":
    from gtsimulation.magnetic_field.galaxy import JF12mod
    point = (2.5e20, 0., 0.)
    values, units = JF12mod(input_file=str(source)).get_field(*point), "T"
else:
    raise ValueError(f"Expected a model packet, got {family}")
if not all(math.isfinite(v) for v in values):
    raise ValueError("Non-finite model result")
names = ["density_kg_m3"] if units == "kg/m3" else [f"B{axis}_{units}" for axis in "xyz"]
with Path(__file__).with_name("result.csv").open("x", newline="", encoding="utf-8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["model", "context_UTC", "x_m", "y_m", "z_m", *names, "packet"])
    writer.writerow([model, stamp, *point, *values, str(source)])
'@ | Set-Content -LiteralPath $script -Encoding UTF8
    $scriptLinux = WslFile $script
    wsl --distribution Ubuntu --exec $g.python -B -I $scriptLinux $inputLinux $reference
    if ($LASTEXITCODE -ne 0) { throw "Расчёт остановлен. Папка попытки: $out" }
    Import-Csv -LiteralPath "$out\result.csv" | Format-List
    Invoke-Item -LiteralPath $out
}

function Complete-ModelRoute {
    param($Bundle, [string[]]$Options = @())
    $ErrorActionPreference = 'Stop'
    $packet = Invoke-ModelStep (@('prepare-gt','--bundle',$Bundle.bundle,'--output-dir',"$root/handoff") + $Options)
    $checked = Invoke-ModelStep @('validate-gt','--input',$packet.gt_input_file)
    $checked.identity | Format-List body,model,component,version
    "Паспорт: $($packet.gt_input_file)"
    Invoke-GTResult -FilePath $packet.gt_input_file
}
