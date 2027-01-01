# Run once from Windows PowerShell 5.1 after installing the Loader and GT.
param([Parameter(Mandatory)][string]$SessionRoot)
$ErrorActionPreference = 'Stop'
$folder = (Get-Item -LiteralPath $SessionRoot).FullName
$session = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $folder 'session.json') | ConvertFrom-Json
foreach ($file in @($session.python, (Join-Path $folder 'gt-session.json'),
                    (Join-Path $folder 'code/docs/powershell/ModelRoutes.ps1'),
                    (Join-Path $session.code 'docs/powershell/Invoke-GTDataLoader.ps1'))) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing installation file: $file" }
}

$configDir = Join-Path $env:LOCALAPPDATA 'GTDL'
$null = [IO.Directory]::CreateDirectory($configDir)
$config = Join-Path $configDir 'active-session.txt'
$hook = 'if (Test-Path -LiteralPath "$env:LOCALAPPDATA/GTDL/active-session.txt") { $gtdlSession = Get-Content -Raw -Encoding UTF8 -LiteralPath "$env:LOCALAPPDATA/GTDL/active-session.txt"; if (Test-Path -LiteralPath "$gtdlSession/code/docs/powershell/ModelRoutes.ps1") { . "$gtdlSession/code/docs/powershell/ModelRoutes.ps1" } } # GTDataLoader-ModelRoutes'
$profileFile = $PROFILE.CurrentUserCurrentHost
$null = [IO.Directory]::CreateDirectory((Split-Path -Parent $profileFile))
if (-not (Test-Path -LiteralPath $profileFile -PathType Leaf) -or
    -not ((Get-Content -LiteralPath $profileFile) -ccontains $hook)) {
    if ((Test-Path -LiteralPath $profileFile) -and
        (Select-String -Quiet -SimpleMatch '# SIG # Begin signature block' -LiteralPath $profileFile)) {
        throw "This profile is signed. Ask its maintainer to add the GTDataLoader hook: $profileFile"
    }
    Add-Content -LiteralPath $profileFile -Value ("`r`n" + $hook)
}

$temp = Join-Path $configDir ([guid]::NewGuid().ToString('N') + '.tmp')
try {
    [IO.File]::WriteAllText($temp, $folder)
    if ([IO.File]::Exists($config)) {
        [IO.File]::Replace($temp, $config, [NullString]::Value)
    } else {
        [IO.File]::Move($temp, $config)
    }
} finally {
    if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
}
"PROFILE READY: $profileFile"
