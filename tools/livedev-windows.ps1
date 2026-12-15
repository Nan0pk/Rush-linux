# Windows PowerShell 5.1. Quick is standalone and offline.
[CmdletBinding()]
param([ValidateSet('Menu','Quick','Check','Prepare','Results','Portable','Preview')][string]$Mode = 'Quick')
$ErrorActionPreference = 'Stop'

function Save-WindowsSummary {
    Write-Host "Reading your PC hardware..."
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $pc = Get-CimInstance Win32_ComputerSystem
    $os = Get-CimInstance Win32_OperatingSystem
    if (-not $cpu.Name -or -not $pc.TotalPhysicalMemory -or -not $os.BuildNumber) {
        throw 'Incomplete Windows inventory. Check the Windows Management Instrumentation service.'
    }
    $gpu = @()
    try { $gpu = @(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) }
    catch { Write-Warning 'Graphics inventory unavailable.' }
    $battery = $null
    try { $battery = @(Get-CimInstance Win32_Battery).Count -gt 0 }
    catch { Write-Warning 'Battery presence unknown.' }
    $report = [ordered]@{
        kind = 'rush-windows-inventory-v1'
        linux_evidence = $false
        windows_build = [int]$os.BuildNumber
        cpu = [string]$cpu.Name
        architecture_code = [int]$cpu.Architecture
        logical_processors = [int]$pc.NumberOfLogicalProcessors
        ram_gib = [math]::Round($pc.TotalPhysicalMemory / 1GB, 1)
        graphics = $gpu
        battery_present = $battery
    } | ConvertTo-Json
    $dir = Join-Path $env:LOCALAPPDATA 'Rush\Reports'
    [IO.Directory]::CreateDirectory($dir) | Out-Null
    $path = Join-Path $dir ("Rush-Windows-{0}.json" -f [guid]::NewGuid())
    $file = [IO.File]::Open($path, 'CreateNew', 'Write')
    try {
        $bytes = [Text.Encoding]::UTF8.GetBytes($report)
        $file.Write($bytes, 0, $bytes.Length)
    } finally { $file.Dispose() }
    $graphics = if ($gpu.Count) { $gpu -join ', ' } else { 'Unknown' }
    $power = if ($null -eq $battery) { 'Unknown' } elseif ($battery) { 'Detected' } else { 'None detected' }
    Write-Host "Rush hardware report"
    Write-Host "Processor      $($cpu.Name)"
    Write-Host "Memory         $([math]::Round($pc.TotalPhysicalMemory / 1GB, 1)) GiB"
    Write-Host "Graphics       $graphics"
    Write-Host "Battery        $power"
    Write-Host "Windows build  $($os.BuildNumber)"
    Write-Host "Done. No Linux tests ran. Nothing was uploaded."
    Write-Host "You can close this window. Your report is saved here"
    Write-Host $path
}

function Get-ReleaseBlockers {
    $url = 'https://api.github.com/repos/Nan0pk/Rush-linux/releases?per_page=10'
    $all = Invoke-RestMethod -Uri $url -TimeoutSec 20
    $release = $all | Where-Object { $_.draft -eq $false } | Select-Object -First 1
    if (-not $release) { return 'No published testOS release found.' }
    $names = @($release.assets.name)
    foreach ($name in 'SHA256SUMS','testos-image-commit.txt','testos-version.txt') {
        if ($names -cnotcontains $name) { "Release $($release.tag_name) lacks $name" }
    }
    $images = @($names -cmatch '^testos-.*\.raw(\.zst)?$')
    if (!$images.Count) { 'Missing testOS image.' }
    elseif ($images[0] -match '\.zst$' -and !(Get-Command zstd.exe -ErrorAction SilentlyContinue)) {
        'Install Zstandard (zstd.exe) for the compressed image.'
    }
}

function Get-HostBlockers {
    if (!( [Environment]::Is64BitProcess ) -or (Get-CimInstance Win32_Processor | Select-Object -First 1).Architecture -ne 9) {
        'Requires 64-bit PowerShell on an x86-64 PC.'
    }
    try {
        if ($false -ne (Confirm-SecureBootUEFI -ErrorAction Stop)) {
            'Unsigned testOS needs a compatible UEFI PC. Leave Secure Boot unchanged.'
        }
    } catch { 'Cannot verify UEFI Secure Boot state.' }
    try {
        $vol = @(Get-BitLockerVolume -MountPoint $env:SystemDrive -ErrorAction Stop)
        if ($vol.Count -ne 1 -or $vol[0].VolumeStatus -ne 'FullyDecrypted' -or $vol[0].ProtectionStatus -ne 'Off') {
            'Windows drive encryption detected or unknown. Leave BitLocker unchanged.'
        }
    } catch { 'Cannot verify Windows drive encryption.' }
}

function Get-TestDisk {
    $usb = @(Get-Disk -ErrorAction Stop | Where-Object { $_.BusType -eq 'USB' })
    if ($usb.Count -ne 1) { throw 'Connect exactly one expendable USB drive.' }
    $disk = $usb[0]
    if ($false -ne $disk.IsBoot -or $false -ne $disk.IsSystem -or $false -ne $disk.IsOffline -or
        $false -ne $disk.IsReadOnly -or !$disk.UniqueId -or "$($disk.Number)" -notmatch '^\d+$') {
        throw 'Cannot establish a writable, non-system USB target.'
    }
    return $disk
}

function Start-WindowsTest([string]$Action) {
    if ($Action -eq 'Menu') {
        Write-Host '1  Quick Windows inventory (offline, default)'
        Write-Host '2  Check USB readiness (GitHub release lookup only, no disk writes)'
        Write-Host '3  Prepare a spare USB (downloads tools and image, erases after confirmation)'
        Write-Host '4  Validate returned USB and save a ZIP (downloads validation tools)'
        Write-Host '5  Recover on a fresh PC from a trusted testOS USB (downloads validation tools)'
        Write-Host '6  Preview baseline and pending hardware tests (downloads tools, no USB)'
        Write-Host 'Enter Q to quit. Options 2-5 require Administrator for full access.'
        $Action = switch (Read-Host 'Choose') {
            '' {'Quick'} '1' {'Quick'} '2' {'Check'} '3' {'Prepare'} '4' {'Results'} '5' {'Portable'} '6' {'Preview'} default {'Quit'}
        }
    }
    if ($Action -eq 'Quit') { return }
    if ($Action -eq 'Quick') { Save-WindowsSummary; return }
    $problems = @()
    $user = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
    $admin = $user.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (!$admin -and $Action -ne 'Preview') { $problems += 'Run as administrator for USB access.' }
    if (!(Get-Command git.exe -ErrorAction SilentlyContinue)) { $problems += 'Install Git for Windows.' }
    if (!(Get-Command python.exe,py.exe,python3.exe -ErrorAction SilentlyContinue)) { $problems += 'Install Python 3.11 or newer.' }
    if ($Action -notin @('Results','Portable','Preview')) {
        try { $problems += @(Get-ReleaseBlockers) } catch { $problems += 'GitHub release lookup failed. Try again later.' }
        if ($admin) {
            $problems += @(Get-HostBlockers)
            try { $disk = Get-TestDisk } catch { $problems += $_.Exception.Message }
        }
    }
    if ($problems.Count) {
        foreach ($problem in $problems) { Write-Host "Blocked - $problem" }
        throw 'Stopped before USB access by the installer.'
    }
    if ($Action -eq 'Check') {
        Write-Host "Candidate USB disk $($disk.Number) - $($disk.FriendlyName). No changes made."
        Write-Host 'Preparation still verifies Python, image checksums, disk identity and size.'
        return
    }
    $env:RUSH_LIVEDEV_SOURCE_REPO = $null
    $env:RUSH_LIVEDEV_REPO_DIR = Join-Path $env:LOCALAPPDATA ("Rush\kit-{0}" -f [guid]::NewGuid())
    $bootstrap = Join-Path $PSScriptRoot 'livedev-bootstrap.ps1'
    if ($Action -eq 'Preview') {
        & $bootstrap -Preview
        if ($LASTEXITCODE -ne 0) { throw "Preview failed." }
    } elseif ($Action -eq 'Portable') {
        & $bootstrap -Portable
        if ($LASTEXITCODE -ne 0) { throw "Portable recovery failed." }
    } elseif ($Action -eq 'Results') {
        & $bootstrap -Resume -LocalZip
        if ($LASTEXITCODE -ne 0) { throw "Results collection failed." }
    } elseif ($Action -eq 'Prepare') {
        & $bootstrap -Auto -Device ("\\.\PhysicalDrive{0}" -f $disk.Number)
        if ($LASTEXITCODE -ne 0) { throw "USB preparation did not complete." }
    }
}

if ($MyInvocation.InvocationName -ne '.') {
    try { Start-WindowsTest $Mode } catch { Write-Host $_.Exception.Message -ForegroundColor Red; exit 1 }
}
