<#
  HyperActive Alien installer for Windows (Steam).

    irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1 | iex

  With options:
    & ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -Uninstall
    & ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -GameDir 'D:\SteamLibrary\steamapps\common\Alien Isolation'

  -GameDir <path>  use this Alien: Isolation folder (the one with AI.exe)
  -Uninstall       put the original game files back (byte for byte, checked by SHA-256)
  -Status          show what is installed, change nothing
  -DryRun          show what would be done, change nothing
  -Ref <ref>       download the patches from this branch or tag (default: main)

  If the game is not found in your Steam libraries, a folder picker opens.
#>
param(
    [string]$GameDir = '',
    [switch]$Uninstall,
    [switch]$Status,
    [switch]$DryRun,
    [string]$Ref = 'main'
)

[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Repo = 'sidnei-almeida/alien-isolation-hyperactivealien'

function Say([string]$m)  { Write-Host "==> $m" -ForegroundColor Green }
function Info([string]$m) { Write-Host "    $m" }
function Ok([string]$m)   { Write-Host "    + $m" -ForegroundColor Green }
function Warn([string]$m) { Write-Host " !! $m" -ForegroundColor Yellow }
function Fail([string]$m) { Write-Host " xx $m" -ForegroundColor Red; throw $m }

function Get-Sha([string]$path) { (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash.ToLowerInvariant() }

# ------------------------------------------------------------------------------------------------
# 1) Find the game
# ------------------------------------------------------------------------------------------------
function Find-GameDir {
    $roots = New-Object System.Collections.Generic.List[string]
    foreach ($key in @('HKCU:\Software\Valve\Steam', 'HKLM:\SOFTWARE\WOW6432Node\Valve\Steam', 'HKLM:\SOFTWARE\Valve\Steam')) {
        $p = Get-ItemProperty -Path $key -ErrorAction SilentlyContinue
        if ($p) {
            if ($p.SteamPath)   { $roots.Add(($p.SteamPath -replace '/', '\')) }
            if ($p.InstallPath) { $roots.Add($p.InstallPath) }
        }
    }
    if (${env:ProgramFiles(x86)}) { $roots.Add((Join-Path ${env:ProgramFiles(x86)} 'Steam')) }

    $libs = New-Object System.Collections.Generic.List[string]
    foreach ($r in ($roots | Select-Object -Unique)) {
        if (-not (Test-Path -LiteralPath $r)) { continue }
        $libs.Add($r)
        $vdf = Join-Path $r 'steamapps\libraryfolders.vdf'
        if (Test-Path -LiteralPath $vdf) {
            foreach ($line in (Get-Content -LiteralPath $vdf)) {
                if ($line -match '^\s*"path"\s+"(.+)"\s*$') { $libs.Add(($Matches[1] -replace '\\\\', '\')) }
            }
        }
    }
    foreach ($l in ($libs | Select-Object -Unique)) {
        $d = Join-Path $l 'steamapps\common\Alien Isolation'
        if (Test-Path -LiteralPath (Join-Path $d 'AI.exe')) { return $d }
    }
    return $null
}

# Accepts the game folder or the AI.exe inside it.
function Resolve-GameDir([string]$p) {
    if (-not $p) { return $null }
    $p = $p.Trim().Trim('"').TrimEnd('\', '/')
    if ($p -match '(?i)[\\/]AI\.exe$') { $p = Split-Path -Parent $p }
    # .NET file calls resolve relative paths against the process folder, not the PowerShell location
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($p)
}

function Select-GameDir {
    $title = 'Select the Alien: Isolation folder (the one with AI.exe)'
    # The folder dialog needs an STA thread: Windows PowerShell 5.1 has one, PowerShell 7 does not,
    # so there the dialog runs in a short-lived Windows PowerShell process.
    $code = @'
Add-Type -AssemblyName System.Windows.Forms
$d = New-Object System.Windows.Forms.FolderBrowserDialog
$d.Description = 'Select the Alien: Isolation folder (the one with AI.exe)'
$d.ShowNewFolderButton = $false
$o = New-Object System.Windows.Forms.Form
$o.TopMost = $true
$o.ShowInTaskbar = $false
if ($d.ShowDialog($o) -eq [System.Windows.Forms.DialogResult]::OK) { $d.SelectedPath }
$o.Dispose(); $d.Dispose()
'@
    $picked = $null
    try {
        if ([Threading.Thread]::CurrentThread.GetApartmentState() -eq [Threading.ApartmentState]::STA) {
            $picked = & ([scriptblock]::Create($code))
        } else {
            $enc = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($code))
            $picked = & powershell.exe -NoProfile -STA -NonInteractive -EncodedCommand $enc
        }
        if (-not $picked) { return $null }   # cancelled
    } catch {
        # No GUI available: ask in the console instead.
        $picked = Read-Host "    $title"
    }
    return (Resolve-GameDir ([string]($picked | Select-Object -Last 1)))
}

# ------------------------------------------------------------------------------------------------
# 2) Patch helpers
# ------------------------------------------------------------------------------------------------
function ConvertFrom-Hex([string]$h) {
    $b = New-Object byte[] ([int]($h.Length / 2))
    for ($i = 0; $i -lt $b.Length; $i++) { $b[$i] = [Convert]::ToByte($h.Substring(2 * $i, 2), 16) }
    return ,$b
}

function Read-Edits([string]$path) {
    $list = New-Object System.Collections.Generic.List[object]
    foreach ($line in (Get-Content -LiteralPath $path)) {
        $t = $line.Trim()
        if (-not $t -or $t.StartsWith('#')) { continue }
        $f = $t -split '\s+'
        $list.Add([pscustomobject]@{ Offset = [int64]$f[0]; Original = (ConvertFrom-Hex $f[1]); New = (ConvertFrom-Hex $f[2]) })
    }
    return ,$list
}

# Writes the edits (New or Original bytes), sets the final length and appends the tail if given.
function Set-PakContent([string]$file, $edits, [string]$which, [int64]$truncateTo, [byte[]]$tail) {
    $fs = [IO.File]::Open($file, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try {
        if ($truncateTo -ge 0) { $fs.SetLength($truncateTo) }
        foreach ($e in $edits) {
            [byte[]]$bytes = $e.Original
            if ($which -eq 'New') { [byte[]]$bytes = $e.New }
            $fs.Position = $e.Offset
            $fs.Write($bytes, 0, $bytes.Length)
        }
        if ($tail -and $tail.Length -gt 0) {
            $fs.Position = $fs.Length
            $fs.Write($tail, 0, $tail.Length)
        }
        $fs.Flush()
    } finally { $fs.Close() }
}

# For a file where everything moves (the behaviour tree). NAME.moves: which original bytes went where; NAME.delta.gz:
# what to add to each of them, or the new byte itself. Subtracting gives the original back.
function Set-DeltaContent($row, [string]$file, [string]$src, [string]$which) {
    $in = New-Object IO.MemoryStream (,[IO.File]::ReadAllBytes((Join-Path $src "$($row.Level).delta.gz")))
    $gz = New-Object IO.Compression.GZipStream $in, ([IO.Compression.CompressionMode]::Decompress)
    $mem = New-Object IO.MemoryStream
    try { $gz.CopyTo($mem) } finally { $gz.Dispose(); $in.Dispose() }
    [byte[]]$d = $mem.ToArray()
    [byte[]]$b = [IO.File]::ReadAllBytes($file)
    if ($which -eq 'New') { [byte[]]$o = $d.Clone(); $want = $row.PatchedSha }
    else { [byte[]]$o = New-Object byte[] $row.VanillaSize; $want = $row.VanillaSha }
    foreach ($line in (Get-Content -LiteralPath (Join-Path $src "$($row.Level).moves"))) {
        if (-not $line.Trim() -or $line.StartsWith('#')) { continue }
        $f = $line.Trim() -split '\s+'
        [int]$to = $f[0]; [int]$from = $f[1]; [int]$len = $f[2]
        if ($which -eq 'New') { for ($k = 0; $k -lt $len; $k++) { $o[$to + $k] = ($d[$to + $k] + $b[$from + $k]) -band 255 } }
        else { for ($k = 0; $k -lt $len; $k++) { $o[$from + $k] = ($b[$to + $k] - $d[$to + $k]) -band 255 } }
    }
    $hasher = [Security.Cryptography.SHA256]::Create()
    try { $got = ([BitConverter]::ToString($hasher.ComputeHash($o)) -replace '-', '').ToLowerInvariant() } finally { $hasher.Dispose() }
    if ($got -ne $want) { return $false }   # nothing is written unless the result is exactly right
    try {
        Write-InPlace $file $o
        if ((Get-Sha $file) -eq $want) { return $true }
    } catch { Warn "$($row.Level): $($_.Exception.Message)" }
    try { Write-InPlace $file $b } catch { }
    return $false
}

# Same file, new content: hardlinks keep working.
function Write-InPlace([string]$file, [byte[]]$bytes) {
    $fs = [IO.File]::Open($file, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
    try { $fs.SetLength($bytes.Length); $fs.Write($bytes, 0, $bytes.Length); $fs.Flush() } finally { $fs.Close() }
}

function Test-Delta($row, [string]$src) { Test-Path -LiteralPath (Join-Path $src "$($row.Level).moves") }

function Install-Level($row, [string]$file, [string]$src) {
    if (Test-Delta $row $src) { return (Set-DeltaContent $row $file $src 'New') }
    $edits = Read-Edits (Join-Path $src "$($row.Level).edits")
    $tail = $null
    if ($row.PatchedSize -gt $row.VanillaSize) { $tail = [IO.File]::ReadAllBytes((Join-Path $src "$($row.Level).tail")) }
    try {
        Set-PakContent $file $edits 'New' -1 $tail
        if ((Get-Sha $file) -eq $row.PatchedSha) { return $true }
    } catch { Warn "$($row.Level): $($_.Exception.Message)" }
    try { [void](Restore-Level $row $file $src) } catch { }
    return $false
}

function Restore-Level($row, [string]$file, [string]$src) {
    if (Test-Delta $row $src) { return (Set-DeltaContent $row $file $src 'Original') }
    $edits = Read-Edits (Join-Path $src "$($row.Level).edits")
    Set-PakContent $file $edits 'Original' $row.VanillaSize $null
    return ((Get-Sha $file) -eq $row.VanillaSha)
}

# ------------------------------------------------------------------------------------------------
# 3) Main
# ------------------------------------------------------------------------------------------------
function Invoke-HyperActiveAlien {
    # Set here, not at the top: with "irm | iex" the script runs in your session, and these stay local to the function.
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'  # Invoke-WebRequest is very slow with the progress bar on PowerShell 5.1
    Say 'HyperActive Alien installer'

    if ($GameDir) {
        $dir = Resolve-GameDir $GameDir
    } else {
        $dir = Find-GameDir
        if (-not $dir) {
            Warn 'Alien: Isolation was not found in your Steam libraries. Please select the game folder.'
            for ($attempt = 1; $attempt -le 3; $attempt++) {
                $dir = Select-GameDir
                if (-not $dir) { Fail 'No folder chosen. Run again with -GameDir "<path to Alien Isolation>".' }
                if (Test-Path -LiteralPath (Join-Path $dir 'AI.exe')) { break }
                Warn "AI.exe is not in: $dir"
                $dir = $null
            }
            if (-not $dir) { Fail 'Could not find the game folder.' }
        }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $dir 'AI.exe'))) { Fail "AI.exe not found in: $dir" }
    Info "game: $dir"

    if (-not $Status -and -not $DryRun -and (Get-Process -Name 'AI' -ErrorAction SilentlyContinue)) {
        Fail 'Alien: Isolation is running. Close the game and run the installer again.'
    }

    # Patches: next to this script (a clone), or downloaded from GitHub.
    $tmp = $null
    $src = $null
    if ($PSScriptRoot -and (Test-Path -LiteralPath ([IO.Path]::Combine($PSScriptRoot, 'patches', 'manifest.tsv')))) {
        $src = Join-Path $PSScriptRoot 'patches'
        Info "patches: $src"
    } else {
        $tmp = Join-Path ([IO.Path]::GetTempPath()) ("hyperactive-alien-" + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $tmp | Out-Null
        $src = $tmp
        $base = "https://raw.githubusercontent.com/$Repo/$Ref/patches"
        Info "patches: $base"
    }

    try {
        if ($tmp) { Invoke-WebRequest -UseBasicParsing -Uri "$base/manifest.tsv" -OutFile (Join-Path $src 'manifest.tsv') }
        $rows = @(foreach ($line in (Get-Content -LiteralPath (Join-Path $src 'manifest.tsv'))) {
            if (-not $line.Trim() -or $line.StartsWith('#')) { continue }
            $f = $line -split "`t"
            [pscustomobject]@{ Level = $f[0]; Path = "DATA/ENV/PRODUCTION/$($f[0])/WORLD/COMMANDS.PAK"; Base = 'game'
                VanillaSize = [int64]$f[1]; VanillaSha = $f[2]; PatchedSize = [int64]$f[3]; PatchedSha = $f[4] }
        })
        if ($tmp) {
            foreach ($r in $rows) {
                Invoke-WebRequest -UseBasicParsing -Uri "$base/$($r.Level).edits" -OutFile (Join-Path $src "$($r.Level).edits")
                if ($r.PatchedSize -gt $r.VanillaSize) {
                    Invoke-WebRequest -UseBasicParsing -Uri "$base/$($r.Level).tail" -OutFile (Join-Path $src "$($r.Level).tail")
                }
            }
            # the Alien's AI files (absent in versions before 0.3.0)
            try { Invoke-WebRequest -UseBasicParsing -Uri "$base/ai.tsv" -OutFile (Join-Path $src 'ai.tsv') } catch { }
            # older versions of the mod, so an update can replace them (absent in early releases: then there are none)
            try { Invoke-WebRequest -UseBasicParsing -Uri "$base/history.tsv" -OutFile (Join-Path $src 'history.tsv') } catch { }
        }
        $aiFile = Join-Path $src 'ai.tsv'
        if (Test-Path -LiteralPath $aiFile) {
            $rows += @(foreach ($line in (Get-Content -LiteralPath $aiFile)) {
                if (-not $line.Trim() -or $line.StartsWith('#')) { continue }
                $f = $line -split "`t"
                $r = [pscustomobject]@{ Level = $f[0]; Path = $f[1]; Base = $f[2]
                    VanillaSize = [int64]$f[3]; VanillaSha = $f[4]; PatchedSize = [int64]$f[5]; PatchedSha = $f[6] }
                if ($tmp) {
                    $parts = if ($r.VanillaSize -eq $r.PatchedSize) { @('edits') } else { @('moves', 'delta.gz') }
                    foreach ($part in $parts) {
                        Invoke-WebRequest -UseBasicParsing -Uri "$base/$($r.Level).$part" -OutFile (Join-Path $src "$($r.Level).$part")
                    }
                }
                $r
            })
        }
        $older = @{}
        $historyFile = Join-Path $src 'history.tsv'
        if (Test-Path -LiteralPath $historyFile) {
            foreach ($line in (Get-Content -LiteralPath $historyFile)) {
                if (-not $line.Trim() -or $line.StartsWith('#')) { continue }
                $f = $line -split "`t"
                $older["$($f[0])`t$($f[2].Trim())"] = $true
            }
        }

        if ($Status) { Say 'Status' } elseif ($Uninstall) { Say 'Restoring the original game files' } else { Say 'Installing' }

        $skipped = 0; $failed = 0
        foreach ($r in $rows) {
            $file = Join-Path $dir ($r.Path -replace '/', [IO.Path]::DirectorySeparatorChar)
            $leaf = Split-Path -Leaf $file
            if (-not (Test-Path -LiteralPath $file)) { Warn "$($r.Level): $leaf not found, skipped"; $skipped++; continue }
            $cur = Get-Sha $file
            # patched = original: no longer part of the mod, there only to remove older versions
            $retired = ($r.PatchedSha -eq $r.VanillaSha)
            $state = if ($cur -eq $r.PatchedSha) { if ($retired) { 'retired' } else { 'installed' } }
                     elseif ($cur -eq $r.VanillaSha) { 'original' }
                     elseif ($older.ContainsKey("$($r.Level)`t$cur")) { 'older' }
                     else { 'other' }

            if ($state -eq 'other' -and $r.Base -eq 'bays') {   # a correction to Bay's Overhaul, which isn't there
                Info "$($r.Level): not needed without Bay's Overhaul"; continue
            }
            if ($state -eq 'other') {
                if ($Status) { Warn "$($r.Level): changed by something else (another mod, or a different game version)" }
                else {
                    Warn "$($r.Level): this $leaf is not the one HyperActive Alien was made for (another mod, or a"
                    Warn "        different game version). Left untouched."
                    $skipped++
                }
                continue
            }
            if ($Status) {
                if ($state -eq 'installed') { Ok "$($r.Level): HyperActive Alien installed" }
                elseif ($state -eq 'older') { Warn "$($r.Level): an older HyperActive Alien version (run the installer to update it)" }
                elseif ($state -eq 'retired') { Info "$($r.Level): original game file (no longer part of HyperActive Alien)" }
                else { Info "$($r.Level): original game file" }
                continue
            }
            if ($state -eq 'retired') { Ok "$($r.Level): original (no longer part of HyperActive Alien)"; continue }
            if ($Uninstall) {
                if ($state -eq 'original') { Ok "$($r.Level): already original"; continue }
                if ($DryRun) { Info "$($r.Level): would be restored (dry-run)"; continue }
                if (Restore-Level $r $file $src) { Ok "$($r.Level): original restored" }
                else { Warn "$($r.Level): restore failed, use Steam > Verify integrity of game files"; $failed++ }
            } else {
                if ($state -eq 'installed') { Ok "$($r.Level): already installed"; continue }
                if ($state -eq 'older') {
                    # back to the original first (checked), then the current version
                    if ($DryRun) { Info "$($r.Level): older version, would be updated (dry-run)"; continue }
                    if (-not (Restore-Level $r $file $src)) {
                        Warn "$($r.Level): could not remove the older version, use Steam > Verify integrity of game files"; $failed++
                    } elseif (Install-Level $r $file $src) {
                        if ($retired) { Ok "$($r.Level): original restored (no longer part of HyperActive Alien)" }
                        else { Ok "$($r.Level): updated" }
                    }
                    else { Warn "$($r.Level): update failed, original restored"; $failed++ }
                    continue
                }
                if ($DryRun) { Info "$($r.Level): would be patched (dry-run)"; continue }
                if (Install-Level $r $file $src) { Ok "$($r.Level): patched" }
                else { Warn "$($r.Level): patch failed, original restored"; $failed++ }
            }
        }

        Write-Host ''
        if ($Status) { return }
        if ($DryRun) { Say 'Dry run: nothing was changed.'; return }
        if ($failed -gt 0) { Fail "$failed file(s) failed. Nothing half-done was left behind; see the messages above." }
        if ($Uninstall) {
            Say 'Done. The game files are original again.'
        } else {
            Say 'Done. The Alien is waiting.'
            Info 'Uninstall any time with:'
            Info "  & ([scriptblock]::Create((irm https://raw.githubusercontent.com/$Repo/main/install.ps1))) -Uninstall"
            Info 'Steam > Verify integrity of game files also removes it.'
            if ($skipped -gt 0) { Info "$skipped file(s) were skipped; the rest of the mod works without them." }
        }
    } finally {
        if ($tmp -and (Test-Path -LiteralPath $tmp)) { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction SilentlyContinue }
    }
}

Invoke-HyperActiveAlien
