param(
    [Parameter(Mandatory=$true)][string]$InputDocx,
    [Parameter(Mandatory=$true)][string]$OutputPdf
)
$ErrorActionPreference = 'Stop'
$sourcePath = (Resolve-Path -LiteralPath $InputDocx).Path
$destinationPath = [System.IO.Path]::GetFullPath($OutputPdf)
if ([System.IO.Path]::GetExtension($sourcePath) -ne '.docx') { throw 'Expected a DOCX input' }
if ([System.IO.Path]::GetExtension($destinationPath) -ne '.pdf') { throw 'Expected a PDF output' }
$destinationFolder = [System.IO.Path]::GetDirectoryName($destinationPath)
[System.IO.Directory]::CreateDirectory($destinationFolder) | Out-Null
$wordInstance = $null
$documentInstance = $null
try {
    $wordInstance = New-Object -ComObject Word.Application
    $wordInstance.Visible = $false
    $wordInstance.DisplayAlerts = 0
    $wordInstance.AutomationSecurity = 3
    $documentInstance = $wordInstance.Documents.Open($sourcePath, $false, $true)
    $documentInstance.Repaginate()
    $pageCount = $documentInstance.ComputeStatistics(2)
    $documentInstance.ExportAsFixedFormat($destinationPath, 17)
    Write-Output "Exported $pageCount Word pages to $destinationPath"
}
finally {
    if ($null -ne $documentInstance) {
        $documentInstance.Close(0)
        [System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($documentInstance) | Out-Null
    }
    if ($null -ne $wordInstance) {
        $wordInstance.Quit()
        [System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($wordInstance) | Out-Null
    }
}
