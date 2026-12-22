# OCR bawaan Windows (Windows.Media.Ocr, luring). Masukan: folder PNG. Keluaran: satu JSON per PNG berisi kata dan kotaknya.
param([string]$Folder)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics,ContentType=WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Wait-Op($op, $t) { $m = $asTask.MakeGenericMethod($t); $k = $m.Invoke($null, @($op)); $k.Wait(-1) | Out-Null; $k.Result }
[void][Windows.Globalization.Language,Windows.Globalization,ContentType=WindowsRuntime]
$eng = $null
try { $lang = [Windows.Globalization.Language]::new('en-US'); $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($lang) } catch { }
if (-not $eng) { $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if (-not $eng) { Write-Output 'OCR_ENGINE_GAGAL'; exit 2 }
Get-ChildItem -LiteralPath $Folder -Filter *.png | Sort-Object Name | ForEach-Object {
  $o = [IO.Path]::ChangeExtension($_.FullName, '.json'); if (Test-Path -LiteralPath $o) { return }
  try {
    $f = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($_.FullName)) ([Windows.Storage.StorageFile])
    $s = Wait-Op ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $d = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $b = Wait-Op ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Wait-Op ($eng.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
    $w = New-Object System.Collections.ArrayList
    foreach ($l in $r.Lines) { foreach ($x in $l.Words) { $q = $x.BoundingRect; [void]$w.Add(@($x.Text, [int]$q.X, [int]$q.Y, [int]$q.Width, [int]$q.Height)) } }
    $s.Dispose()
    [IO.File]::WriteAllText($o, (ConvertTo-Json -InputObject @{ kata = $w } -Compress -Depth 4), (New-Object Text.UTF8Encoding $false))
  } catch { [IO.File]::WriteAllText($o, '{"kata":[],"galat":true}') }
}
