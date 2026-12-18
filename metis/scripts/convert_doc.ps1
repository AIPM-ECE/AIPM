# Convertit les anciens fichiers Word (.doc) en .docx avec Microsoft Word (COM).
# Usage : powershell -ExecutionPolicy Bypass -File scripts\convert_doc.ps1 [dossier]
# Les .docx sont créés à côté des .doc ; les .doc originaux sont conservés.
param([string]$Folder = (Join-Path $PSScriptRoot "..\data\raw"))

$Folder = (Resolve-Path $Folder).Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    Get-ChildItem -Path $Folder -Recurse -Filter *.doc | Where-Object { $_.Extension -eq ".doc" } | ForEach-Object {
        $target = [System.IO.Path]::ChangeExtension($_.FullName, ".docx")
        if (Test-Path $target) { return }
        $doc = $word.Documents.Open($_.FullName, $false, $true)
        $doc.SaveAs2($target, 16)   # 16 = wdFormatDocumentDefault (.docx)
        $doc.Close($false)
        Write-Output "OK  $($_.Name)"
    }
} finally {
    $word.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
