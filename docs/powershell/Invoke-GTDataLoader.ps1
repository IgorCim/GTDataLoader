# Windows PowerShell 5.1 / PowerShell 7 helpers for the documented recipes.
# Both process streams are read directly, avoiding NativeCommandError for
# ordinary CLI diagnostics. The real exit code and complete streams are saved.

function Invoke-GTProgram {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory=$true)][string] $Executable,
        [Parameter(Mandatory=$true)][AllowEmptyString()][string[]] $Arguments,
        [Parameter(Mandatory=$true)][string] $LogDirectory,
        [string] $Label = 'command'
    )
    $executablePath = (Get-Command $Executable -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
    $safeLabel = ([regex]::Replace($Label, '[^A-Za-z0-9_-]', '-')).Substring(0, [Math]::Min(48, $Label.Length))
    if (-not $safeLabel) { $safeLabel = 'command' }
    $log = Join-Path $LogDirectory ($safeLabel + '-' + [guid]::NewGuid().ToString('N').Substring(0,8))
    New-Item -ItemType Directory -Path $log -ErrorAction Stop | Out-Null
    $quoted = foreach ($argument in $Arguments) {
        $value = [string]$argument
        # wsl.exe parses its leading options before the Linux command. Keep
        # simple tokens unquoted; quote only when Windows argument rules need it.
        if ($value -and $value -notmatch '[\s"]') { $value; continue }
        $value = [regex]::Replace($value, '(\\*)"', '$1$1\"')
        $value = [regex]::Replace($value, '(\\+)$', '$1$1')
        '"' + $value + '"'
    }
    $encoding = New-Object Text.UTF8Encoding($false)
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $executablePath
    $info.Arguments = $quoted -join ' '
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.RedirectStandardInput = $true
    $info.StandardOutputEncoding = $encoding
    $info.StandardErrorEncoding = $encoding
    $info.EnvironmentVariables['PYTHONIOENCODING'] = 'utf-8'
    $info.EnvironmentVariables['PYTHONUTF8'] = '1'
    $process = New-Object Diagnostics.Process
    $process.StartInfo = $info
    $stdoutPath = Join-Path $log 'stdout.txt'
    $stderrPath = Join-Path $log 'stderr.txt'
    $stdoutFile = $null
    $stderrFile = $null
    Write-Host ("RUN {0}; logs: {1}" -f $Label, $log)
    try {
        # Disable buffering so logs can be opened during a long installation.
        $stdoutFile = [IO.FileStream]::new($stdoutPath, [IO.FileMode]::CreateNew,
            [IO.FileAccess]::Write, [IO.FileShare]::ReadWrite, 1, [IO.FileOptions]::Asynchronous)
        $stderrFile = [IO.FileStream]::new($stderrPath, [IO.FileMode]::CreateNew,
            [IO.FileAccess]::Write, [IO.FileShare]::ReadWrite, 1, [IO.FileOptions]::Asynchronous)
        if (-not $process.Start()) { throw 'Could not start the requested program' }
        $process.StandardInput.Close()
        $stdoutTask = $process.StandardOutput.BaseStream.CopyToAsync($stdoutFile)
        $stderrTask = $process.StandardError.BaseStream.CopyToAsync($stderrFile)
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $nextTick = 30
        while (-not $process.WaitForExit(1000)) {
            if ($timer.Elapsed.TotalSeconds -ge $nextTick) {
                Write-Host ("STILL_RUNNING {0}: {1} seconds" -f $Label, [int]$timer.Elapsed.TotalSeconds)
                $nextTick = [int]$timer.Elapsed.TotalSeconds + 30
            }
        }
        $stdoutTask.GetAwaiter().GetResult()
        $stderrTask.GetAwaiter().GetResult()
        $code = $process.ExitCode
    } finally {
        $process.Dispose()
        if ($stdoutFile) { $stdoutFile.Dispose() }
        if ($stderrFile) { $stderrFile.Dispose() }
    }
    $stdout = [IO.File]::ReadAllText($stdoutPath, $encoding)
    $stderr = [IO.File]::ReadAllText($stderrPath, $encoding)
    @{ executable=$executablePath; arguments=$Arguments; exit_code=$code } |
        ConvertTo-Json -Depth 6 |
        Set-Content -LiteralPath (Join-Path $log 'process.json') -Encoding UTF8
    $global:LASTEXITCODE = $code
    [pscustomobject]@{ ExitCode=$code; StdOut=$stdout; StdErr=$stderr; LogDirectory=$log }
}

function Invoke-GTDataLoader {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory=$true)][string] $Python,
        [Parameter(Mandatory=$true)][string[]] $Arguments,
        [Parameter(Mandatory=$true)][string] $LogDirectory,
        [string] $Label = 'loader'
    )
    $call = Invoke-GTProgram -Executable $Python -Arguments (@('-B','-I','-X','utf8','-m','gtdataloader') + $Arguments + @('--json')) `
        -LogDirectory $LogDirectory -Label $Label
    if ($call.ExitCode -ne 0) {
        throw ("GTDataLoader exit={0}. Logs: {1}`n{2}`n{3}" -f $call.ExitCode, $call.LogDirectory, $call.StdOut.Trim(), $call.StdErr.Trim())
    }
    try { $reply = $call.StdOut | ConvertFrom-Json -ErrorAction Stop }
    catch { throw ("Expected CLI JSON. Use --help/--version directly. Logs: " + $call.LogDirectory) }
    if ($reply.ok -ne $true) { throw ("CLI did not confirm success. Logs: " + $call.LogDirectory) }
    if ($call.StdErr.Trim()) { Write-Host $call.StdErr.Trim() }
    $reply.result
}
