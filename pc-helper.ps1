# Jed TemPad PC helper. (c) 2026 Jed Tan.
# It sends the status of THIS PC (battery, disk, memory, processor) to your own Jed TemPad, and does only the few things listed in "Invoke-Order".
# It runs in this window only. Close the window to stop it. It cannot read your files, see your screen, or run typed commands.
# Every message is locked with your code (AES-256-CBC and HMAC-SHA256) before it leaves the PC. The relay ntfy.sh cannot read it.
# To remove it: close the window and delete this file and the folder %LOCALAPPDATA%\JedTemPad.
param([switch]$Test)
$ErrorActionPreference = 'Stop'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
$Relay = 'https://ntfy.sh/'
$Base = if ($env:LOCALAPPDATA) { $env:LOCALAPPDATA } else { [IO.Path]::GetTempPath() }
$Folder = Join-Path $Base 'JedTemPad'
$File = Join-Path $Folder 'pc-helper.json'
$Utf8 = New-Object Text.UTF8Encoding $false

function New-Code {
    $b = New-Object byte[] 16; $g = [Security.Cryptography.RandomNumberGenerator]::Create(); $g.GetBytes($b)
    -join ($b | ForEach-Object { 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'[$_ -band 31] })
}
function Get-Hash256([string]$Text) { $h = [Security.Cryptography.SHA256]::Create(); , $h.ComputeHash($Utf8.GetBytes($Text)) }
function Protect-Text([string]$Text) {
    $a = [Security.Cryptography.Aes]::Create(); $a.Key = $script:KeyE; $a.GenerateIV()
    $p = $Utf8.GetBytes($Text); $x = $a.CreateEncryptor().TransformFinalBlock($p, 0, $p.Length)
    [byte[]]$d = $a.IV + $x
    $m = New-Object Security.Cryptography.HMACSHA256 (, $script:KeyM)
    [Convert]::ToBase64String([byte[]]($d + $m.ComputeHash($d)))
}
function Unprotect-Text([string]$Text) {
    try { [byte[]]$b = [Convert]::FromBase64String($Text) } catch { return $null }
    if ($b.Length -lt 64 -or $b.Length -gt 8000) { return $null }
    [byte[]]$d = $b[0..($b.Length - 33)]; $m = New-Object Security.Cryptography.HMACSHA256 (, $script:KeyM); $h = $m.ComputeHash($d)
    $diff = 0; for ($i = 0; $i -lt 32; $i++) { $diff = $diff -bor ($h[$i] -bxor $b[$d.Length + $i]) }
    if ($diff -ne 0) { return $null }
    $a = [Security.Cryptography.Aes]::Create(); $a.Key = $script:KeyE; $a.IV = [byte[]]$d[0..15]
    try { $Utf8.GetString($a.CreateDecryptor().TransformFinalBlock($d, 16, $d.Length - 16)) } catch { $null }
}
function Get-Now { [long]([DateTime]::UtcNow - [DateTime]'1970-01-01').TotalMilliseconds }
function Send-Object($Object) {
    $w = New-Object Net.WebClient
    try { [void]$w.UploadData($Relay + $script:Topic, 'POST', $Utf8.GetBytes((Protect-Text ($Object | ConvertTo-Json -Compress)))); $true } catch { $false } finally { $w.Dispose() }
}
# What Windows and the battery itself tell: power in and out, charge, capacity and cycles. A value that is missing is left out, never guessed
function Get-Power {
    $o = [ordered]@{}
    $sum = { param($c, $p) try { $q = @(Get-CimInstance -Namespace root/wmi -ClassName $c -ErrorAction Stop | ForEach-Object { [double]$_.$p } | Where-Object { $_ -gt 0 -and $_ -lt 1e6 }); if ($q.Count) { [int]($q | Measure-Object -Sum).Sum } } catch { } }
    foreach ($x in @(@('dr', 'BatteryStatus', 'DischargeRate'), @('cr', 'BatteryStatus', 'ChargeRate'), @('rc', 'BatteryStatus', 'RemainingCapacity'), @('fc', 'BatteryFullChargedCapacity', 'FullChargedCapacity'), @('dc', 'BatteryStaticData', 'DesignedCapacity'))) { $v = & $sum $x[1] $x[2]; if ($v) { $o[$x[0]] = $v } }
    try { $v = (Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus -ErrorAction Stop | Select-Object -First 1).Voltage; if ($v -gt 1000 -and $v -lt 60000) { $o.v = [int]$v } } catch { }
    try { $v = (Get-CimInstance -Namespace root/wmi -ClassName BatteryCycleCount -ErrorAction Stop | Select-Object -First 1).CycleCount; if ($v -gt 0 -and $v -lt 20000) { $o.cy = [int]$v } } catch { }
    try { $v = (Get-CimInstance Win32_Battery | Select-Object -First 1).EstimatedRunTime; if ($v -gt 0 -and $v -lt 6000) { $o.et = [int]$v } } catch { }
    if ($script:PowerN -ge 3 -and $o.Contains('dr')) { $o.da = [int]($script:PowerSum / $script:PowerN) }
    $o
}
# One light reading a minute, so that the time left comes from an average and not from one moment. Newer readings count more
$PowerSum = 0.0; $PowerN = 0.0; $PowerAt = [DateTime]::MinValue
function Add-Power {
    $script:PowerAt = Get-Date
    try { $d = [double](Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus -ErrorAction Stop | Measure-Object DischargeRate -Sum).Sum; if ($d -gt 0 -and $d -lt 1e6) { $script:PowerSum = $script:PowerSum * 0.97 + $d; $script:PowerN = $script:PowerN * 0.97 + 1 } else { $script:PowerSum = 0.0; $script:PowerN = 0.0 } } catch { $script:PowerAt = [DateTime]::MaxValue.AddDays(-2) }
}
function Get-Status {
    $s = [ordered]@{ v = 1; k = 'st'; t = (Get-Now); n = $script:Cfg.name; d = 'pc'; os = 'Windows'; lk = 1; pw = [int][bool]$script:Cfg.power }
    try { $o = Get-CimInstance Win32_OperatingSystem; $s.os = $o.Caption -replace '^Microsoft ', ''; $s.rt = [int]($o.TotalVisibleMemorySize / 1024); $s.ru = [int](($o.TotalVisibleMemorySize - $o.FreePhysicalMemory) / 1024); $s.up = [int]((Get-Date) - $o.LastBootUpTime).TotalMinutes } catch { }
    try { $c = Get-CimInstance Win32_ComputerSystem; $s.m = ("$($c.Manufacturer) $($c.Model)").Trim() } catch { }
    try { $s.cpu = [int](Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average } catch { }
    try { $d = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$($env:SystemDrive)'"; $s.dt = [int]($d.Size / 1MB); $s.df = [int]($d.FreeSpace / 1MB) } catch { }
    try { $b = Get-CimInstance Win32_Battery | Select-Object -First 1; if ($b) { $s.b = [Math]::Min(100, [int]$b.EstimatedChargeRemaining); $s.c = [int]($b.BatteryStatus -ne 1) } } catch { }
    if ($s.Contains('b')) { $w = Get-Power; if ($w.Count) { $s.bw = $w } }
    try { $a = Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct; if ($a) { $s.av = [int][bool]($a | Where-Object { ($_.productState -band 0x1000) -ne 0 }) } } catch { }
    try { $s.rb = [int](Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') } catch { }
    $s
}
function Write-Line([string]$Text) { Write-Host ("{0:HH:mm}  {1}" -f (Get-Date), $Text) }
function Show-Note([string]$Title, [string]$Text) { if ($Test) { Write-Line "NOTE $Title | $Text"; return }; try { [void](New-Object -ComObject WScript.Shell).Popup($Text, 25, $Title, 0x1040) } catch { Write-Line $Text } }
# The whole list of what a dashboard may ask for. Anything else is ignored
function Invoke-Order($o) {
    switch ($o.c) {
        'ping' { [void](Send-Object (Get-Status)); return }
        'msg' { $x = [string]$o.x; if ($x.Length -gt 300) { $x = $x.Substring(0, 300) }; Write-Line "Message: $x"; Show-Note 'Message from your Jed TemPad' $x }
        'ring' { Write-Line 'Ringing'; if (-not $Test) { for ($i = 0; $i -lt 12; $i++) { [Console]::Beep(880, 220); [Console]::Beep(1175, 220) } } }
        'stop' { }
        'lock' { Write-Line 'Locked by your dashboard'; if (-not $Test) { rundll32.exe user32.dll,LockWorkStation } }
        'restart' { if ($script:Cfg.power) { Write-Line 'Restart in 60 seconds. To cancel: shutdown /a'; if (-not $Test) { shutdown.exe /r /t 60 /c 'Your Jed TemPad asked for a restart. To cancel, run: shutdown /a' } } }
        'off' { if ($script:Cfg.power) { Write-Line 'Shut down in 60 seconds. To cancel: shutdown /a'; if (-not $Test) { shutdown.exe /s /t 60 /c 'Your Jed TemPad asked for a shutdown. To cancel, run: shutdown /a' } } }
        'cancel' { Write-Line 'Shutdown cancelled'; if (-not $Test) { try { shutdown.exe /a 2>$null } catch { } } }
        default { return }
    }
    [void](Send-Object ([ordered]@{ v = 1; k = 'ack'; i = $o.i; c = $o.c }))
}

$Cfg = $null
if (Test-Path $File) { try { $Cfg = Get-Content $File -Raw | ConvertFrom-Json } catch { } }
if (-not $Cfg -or $Cfg.code -cnotmatch '^[A-Z2-7]{16}$') {
    Write-Host ''; Write-Host 'Jed TemPad PC helper' -ForegroundColor Yellow
    Write-Host 'Use this only on your own PC, or when its owner says yes.'; Write-Host ''
    $name = Read-Host 'Name of this PC (Enter for "My PC")'; if (-not $name) { $name = 'My PC' }; if ($name.Length -gt 30) { $name = $name.Substring(0, 30) }
    $power = (Read-Host 'May your dashboard restart or shut down this PC? (y/n)') -match '^[yY]'
    $Cfg = [pscustomobject]@{ code = (New-Code); name = $name; power = $power }
    [void](New-Item -ItemType Directory -Force $Folder); $Cfg | ConvertTo-Json | Set-Content $File -Encoding UTF8
}
$KeyE = Get-Hash256 ('tempad device enc ' + $Cfg.code); $KeyM = Get-Hash256 ('tempad device mac ' + $Cfg.code)
$Topic = 'td' + (-join ((Get-Hash256 ('tempad device topic ' + $Cfg.code))[0..15] | ForEach-Object { $_.ToString('x2') }))
try { $Host.UI.RawUI.WindowTitle = 'Jed TemPad PC helper: this PC is monitored' } catch { }
Write-Host ''; Write-Host ('This PC is monitored as "{0}".' -f $Cfg.name) -ForegroundColor Yellow
Write-Host ('Code: ' + ($Cfg.code -replace '(.{4})(?=.)', '$1-')) -ForegroundColor Green
Write-Host 'Type this code in Jed TemPad: My devices, Add a device. Give it only to yourself.'
Write-Host 'Close this window to stop.'; Write-Host ''

$Seen = @{}; $Wait = 3; $Last = [DateTime]::MinValue
while ($true) {
    $r = $null
    try {
        $q = [Net.HttpWebRequest]::Create($Relay + $Topic + '/json?since=60s'); $q.Timeout = 30000; $q.ReadWriteTimeout = 150000; $q.UserAgent = 'JedTemPad PC helper'
        $r = $q.GetResponse(); $in = New-Object IO.StreamReader $r.GetResponseStream(), $Utf8
        Write-Line 'Connected'; $Wait = 3; $job = $in.ReadLineAsync()
        while ($true) {
            if (((Get-Date) - $Last).TotalMinutes -ge 30) { if (Send-Object (Get-Status)) { $Last = Get-Date } else { $Last = (Get-Date).AddMinutes(-28) } }
            if (((Get-Date) - $script:PowerAt).TotalSeconds -ge 60) { Add-Power }
            if (-not $job.Wait(1000)) { continue }
            $line = $job.Result; if ($null -eq $line) { throw 'The connection ended' }; $job = $in.ReadLineAsync()
            try { $j = $line | ConvertFrom-Json } catch { continue }
            if ($j.event -ne 'message') { continue }
            $t = Unprotect-Text ([string]$j.message); if (-not $t) { continue }
            try { $o = $t | ConvertFrom-Json } catch { continue }
            if ($o.v -ne 1 -or $o.k -ne 'cmd' -or [string]$o.i -cnotmatch '^[0-9a-f]{12}$' -or $Seen.ContainsKey([string]$o.i)) { continue }
            if ([Math]::Abs((Get-Now) - [long]$o.t) -gt 120000) { continue }
            $Seen[[string]$o.i] = 1; if ($Seen.Count -gt 5000) { $Seen = @{} }
            Invoke-Order $o
        }
    } catch { Write-Line ('No connection. Trying again in {0} s' -f $Wait) } finally { if ($r) { $r.Close() } }
    Start-Sleep -Seconds $Wait; $Wait = [Math]::Min($Wait * 2, 300)
}
