param(
    [string]$InputPath='.\output\ppt\AAI590_Team_Draft_Gaurav_Contribution.pptx',
    [string]$RenderPath='.\results\presentation_2026-12-06\render'
)
$ErrorActionPreference='Stop'
$source=(Resolve-Path -LiteralPath $InputPath).Path
$renders=[System.IO.Path]::GetFullPath($RenderPath)
[System.IO.Directory]::CreateDirectory($renders)|Out-Null
$app=$null;$presentation=$null
try {
    $app=New-Object -ComObject PowerPoint.Application
    $app.DisplayAlerts=1
    $presentation=$app.Presentations.Open($source,-1,0,0)
    $presentation.Export($renders,'PNG',1600,900)
    $presentation.SaveAs((Join-Path $renders 'deck.pdf'),32)
    Write-Output "Rendered $($presentation.Slides.Count) slides in native PowerPoint"
}
finally {
    if($null -ne $presentation){$presentation.Close();[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($presentation)|Out-Null}
    if($null -ne $app){$app.Quit();[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($app)|Out-Null}
}
