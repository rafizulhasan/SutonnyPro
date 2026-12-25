#Requires -RunAsAdministrator
$ErrorActionPreference = "Stop"

$distDir = Join-Path $PSScriptRoot "dist"
$sysFonts = "C:\Windows\Fonts"
$userFonts = Join-Path $env:LOCALAPPDATA "Microsoft\Windows\Fonts"
$hklmPath = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"
$hkcuPath = "HKCU:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts"

# 1. Make sure MS Word is closed so files are not locked
$word = Get-Process -Name "WINWORD" -ErrorAction SilentlyContinue
if ($word) {
    Write-Host "MS Word is currently open. Please save your work and close MS Word, then press Enter..." -ForegroundColor Yellow
    Read-Host
    while (Get-Process -Name "WINWORD" -ErrorAction SilentlyContinue) {
        Write-Host "MS Word is still running. Close all Word windows and press Enter..." -ForegroundColor Red
        Read-Host
    }
}

# 2. Stop Windows Font Cache service briefly so old v1.100 files can be replaced cleanly
Write-Host "Stopping FontCache service..." -ForegroundColor Cyan
Stop-Service -Name "FontCache" -Force -ErrorAction SilentlyContinue

# 3. Remove duplicate per-user (HKCU) SutonnyPro & SutonnyPro BAN entries & files
Write-Host "Cleaning duplicate per-user SutonnyPro / SutonnyPro BAN copies..." -ForegroundColor Cyan
$regNames = @(
    "SutonnyPro (TrueType)",
    "SutonnyPro Bold (TrueType)",
    "SutonnyPro Italic (TrueType)",
    "SutonnyPro Bold Italic (TrueType)",
    "SutonnyPro BAN (TrueType)",
    "SutonnyPro BAN Bold (TrueType)",
    "SutonnyPro BAN Italic (TrueType)",
    "SutonnyPro BAN Bold Italic (TrueType)"
)
foreach ($rn in $regNames) {
    Remove-ItemProperty -Path $hkcuPath -Name $rn -ErrorAction SilentlyContinue
}
Get-ChildItem -Path $userFonts -Filter "*SutonnyPro*" -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue

# 4. Copy latest v1.300 TTFs (SutonnyPro + SutonnyPro BAN) into C:\Windows\Fonts and register in HKLM
Write-Host "Installing latest SutonnyPro & SutonnyPro BAN (v1.300) into C:\Windows\Fonts..." -ForegroundColor Cyan
$fontMap = [ordered]@{
    "SutonnyPro (TrueType)"                 = "SutonnyPro-Regular.ttf"
    "SutonnyPro Bold (TrueType)"            = "SutonnyPro-Bold.ttf"
    "SutonnyPro Italic (TrueType)"          = "SutonnyPro-Italic.ttf"
    "SutonnyPro Bold Italic (TrueType)"     = "SutonnyPro-BoldItalic.ttf"
    "SutonnyPro BAN (TrueType)"             = "SutonnyProBAN-Regular.ttf"
    "SutonnyPro BAN Bold (TrueType)"        = "SutonnyProBAN-Bold.ttf"
    "SutonnyPro BAN Italic (TrueType)"      = "SutonnyProBAN-Italic.ttf"
    "SutonnyPro BAN Bold Italic (TrueType)" = "SutonnyProBAN-BoldItalic.ttf"
}
foreach ($kv in $fontMap.GetEnumerator()) {
    $src = Join-Path $distDir $kv.Value
    $dst = Join-Path $sysFonts $kv.Value
    Copy-Item -Path $src -Destination $dst -Force
    Set-ItemProperty -Path $hklmPath -Name $kv.Key -Value $kv.Value -Type String
    Write-Host "  Installed: $($kv.Value)" -ForegroundColor Green
}

# 5. Restart FontCache service and broadcast WM_FONTCHANGE
Write-Host "Restarting FontCache service..." -ForegroundColor Cyan
Start-Service -Name "FontCache" -ErrorAction SilentlyContinue

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class FontBroadcast {
    [DllImport("gdi32.dll", CharSet = CharSet.Unicode)]
    public static extern int AddFontResourceW(string lpFileName);
    [DllImport("user32.dll")]
    public static extern IntPtr SendMessageTimeout(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam, uint flags, uint timeout, out IntPtr result);
}
"@
foreach ($file in $fontMap.Values) {
    [void][FontBroadcast]::AddFontResourceW((Join-Path $sysFonts $file))
}
$res = [IntPtr]::Zero
[void][FontBroadcast]::SendMessageTimeout([IntPtr]0xFFFF, 0x001D, [IntPtr]::Zero, [IntPtr]::Zero, 2, 1000, [ref]$res)

Write-Host "`nDONE! SutonnyPro & SutonnyPro BAN v1.300 (8 files) cleanly installed system-wide (0 duplicates)." -ForegroundColor Green
Write-Host "You can now open MS Word — use 'SutonnyPro' (standard) or 'SutonnyPro BAN' (Numpad 0-9 -> ০-৯)." -ForegroundColor Green
Read-Host "Press Enter to close"
