Add-Type -AssemblyName PresentationCore, PresentationFramework, WindowsBase

$root = "D:\All Apps Project\Font"

function Render-DirectWrite {
    param(
        [string]$FontDir,
        [string]$FamilyName,
        [string]$TextFile,
        [string]$OutPng
    )
    $uri = New-Object System.Uri($FontDir)
    $ff = New-Object System.Windows.Media.FontFamily($uri, "./#$FamilyName")
    $tf = New-Object System.Windows.Media.Typeface(
        $ff,
        [System.Windows.FontStyles]::Normal,
        [System.Windows.FontWeights]::Normal,
        [System.Windows.FontStretches]::Normal
    )
    $gtf = $null
    $ok = $tf.TryGetGlyphTypeface([ref]$gtf)
    Write-Output "DirectWrite [$FamilyName] loaded=$ok from $FontDir"

    $lines = Get-Content -Path $TextFile -Encoding UTF8
    $width = 1400
    $rowH = 82
    $height = 40 + ($lines.Count * $rowH)

    $dv = New-Object System.Windows.Media.DrawingVisual
    $dc = $dv.RenderOpen()
    $dc.DrawRectangle(
        [System.Windows.Media.Brushes]::White,
        $null,
        (New-Object System.Windows.Rect(0, 0, $width, $height))
    )
    $culture = [System.Globalization.CultureInfo]::GetCultureInfo("bn-BD")
    $y = 20
    foreach ($ln in $lines) {
        $ft = New-Object System.Windows.Media.FormattedText(
            $ln,
            $culture,
            [System.Windows.FlowDirection]::LeftToRight,
            $tf,
            42,
            [System.Windows.Media.Brushes]::Black,
            1.0
        )
        $dc.DrawText($ft, (New-Object System.Windows.Point(20, $y)))
        $y += $rowH
    }
    $dc.Close()

    $rtb = New-Object System.Windows.Media.Imaging.RenderTargetBitmap(
        $width, $height, 96, 96, [System.Windows.Media.PixelFormats]::Pbgra32
    )
    $rtb.Render($dv)

    $enc = New-Object System.Windows.Media.Imaging.PngBitmapEncoder
    $enc.Frames.Add([System.Windows.Media.Imaging.BitmapFrame]::Create($rtb))
    $fs = [System.IO.File]::Create($OutPng)
    $enc.Save($fs)
    $fs.Close()
}

Render-DirectWrite -FontDir "$root\" -FamilyName "SutonnyMJ" -TextFile "$root\audit\_dw_ansi.txt" -OutPng "$root\audit\dw_mj.png"
Render-DirectWrite -FontDir "$root\dist\" -FamilyName "SutonnyPro" -TextFile "$root\audit\_dw_uni.txt" -OutPng "$root\audit\dw_pro.png"
