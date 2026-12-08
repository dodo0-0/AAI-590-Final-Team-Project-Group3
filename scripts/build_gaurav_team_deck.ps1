param(
    [string]$ContentPath = '.\docs\presentation\gaurav_team_deck_content.json',
    [string]$OutputPath = '.\results\presentation_2026-12-06\candidate.pptx',
    [string]$RenderPath = '.\results\presentation_2026-12-06\render'
)
$ErrorActionPreference = 'Stop'
$deck = Get-Content -LiteralPath $ContentPath -Raw -Encoding UTF8 | ConvertFrom-Json
$out = [System.IO.Path]::GetFullPath($OutputPath)
$renders = [System.IO.Path]::GetFullPath($RenderPath)
[System.IO.Directory]::CreateDirectory([System.IO.Path]::GetDirectoryName($out)) | Out-Null
[System.IO.Directory]::CreateDirectory($renders) | Out-Null
$C = @{Navy='102B46'; Teal='007F82'; Aqua='2AA6A4'; Amber='C77C13'; Red='AE493F';
       Gray='64758A'; Light='E8EDF2'; Pale='F3F6F8'; White='FFFFFF'; Ink='102B46'}

function Rgb([string]$hex) {
    return [Convert]::ToInt32($hex.Substring(0,2),16) +
        256*[Convert]::ToInt32($hex.Substring(2,2),16) +
        65536*[Convert]::ToInt32($hex.Substring(4,2),16)
}
function Text($s,[string]$name,$x,$y,$w,$h,[string]$value,$size=18,[string]$color=$C.Ink,$bold=$false,$align=1) {
    $o=$s.Shapes.AddTextbox(1,[single]$x,[single]$y,[single]$w,[single]$h)
    $o.Name=$name
    $o.TextFrame.MarginLeft=0; $o.TextFrame.MarginRight=0
    $o.TextFrame.MarginTop=0; $o.TextFrame.MarginBottom=0
    $o.TextFrame.WordWrap=-1; $o.TextFrame.AutoSize=0
    $o.TextFrame.TextRange.Text=$value
    $o.TextFrame.TextRange.Font.Name='Arial'; $o.TextFrame.TextRange.Font.Size=[single]$size
    $o.TextFrame.TextRange.Font.Color.RGB=(Rgb $color)
    $o.TextFrame.TextRange.Font.Bold=$(if($bold){-1}else{0})
    $o.TextFrame.TextRange.ParagraphFormat.Alignment=$align
    $o.TextFrame.TextRange.ParagraphFormat.SpaceAfter=0
    $o.TextFrame.TextRange.ParagraphFormat.SpaceBefore=0
    return $o
}
function Rect($s,[string]$name,$x,$y,$w,$h,[string]$fill,[string]$border='',$round=$false) {
    $o=$s.Shapes.AddShape($(if($round){5}else{1}),[single]$x,[single]$y,[single]$w,[single]$h)
    $o.Name=$name; $o.Fill.ForeColor.RGB=(Rgb $fill)
    if($border){$o.Line.ForeColor.RGB=(Rgb $border);$o.Line.Weight=1}else{$o.Line.Visible=0}
    return $o
}
function Edge($s,$x1,$y1,$x2,$y2,[string]$color=$C.Gray,$arrow=$true) {
    $o=$s.Shapes.AddConnector(1,[single]$x1,[single]$y1,[single]$x2,[single]$y2)
    $o.Line.ForeColor.RGB=(Rgb $color);$o.Line.Weight=1.5
    if($arrow){$o.Line.EndArrowheadStyle=3}
    return $o
}
function Node($s,$name,$x,$y,$w,$h,$value,$fill=$C.Pale,$font=18,$ink=$C.Navy) {
    $o=Rect $s $name $x $y $w $h $fill '' $true
    $o.TextFrame.MarginLeft=8;$o.TextFrame.MarginRight=8
    $o.TextFrame.MarginTop=5;$o.TextFrame.MarginBottom=5
    $o.TextFrame.VerticalAnchor=3
    $o.TextFrame.TextRange.Text=$value
    $o.TextFrame.TextRange.Font.Name='Arial';$o.TextFrame.TextRange.Font.Size=$font
    $o.TextFrame.TextRange.Font.Color.RGB=(Rgb $ink)
    $o.TextFrame.TextRange.ParagraphFormat.Alignment=2
    return $o
}
function Common($s,$spec) {
    $s.FollowMasterBackground=0;$s.Background.Fill.ForeColor.RGB=(Rgb $C.White)
    $t=Text $s 'Title' 48 30 864 44 $spec.title 32 $C.Navy $true
    $null=Text $s 'Presenter' 48 84 864 21 $spec.speaker 12 $C.Gray
    if($spec.footer){$o=Text $s 'Source footer' 48 512 850 18 $spec.footer 10.5 $C.Gray; $o.TextFrame.TextRange.Font.Italic=-1}
    if($spec.disclaimer){$null=Text $s 'Qualification' 48 480 864 23 $spec.disclaimer 11 $C.Gray}
}
function Notes($s,$spec) {
    $lines=[System.Collections.Generic.List[string]]::new()
    $lines.Add('Notes')
    foreach($cue in $spec.cues){$lines.Add([string]$cue)}
    $lines.Add('');$lines.Add('');$lines.Add('Sources')
    foreach($source in $spec.sources){$lines.Add([string]$source)}
    $note=$s.NotesPage.Shapes.Placeholders.Item(2).TextFrame.TextRange
    $note.Text=($lines -join "`r")
    $note.Font.Name='Arial';$note.Font.Size=12
    for($i=1;$i -le $lines.Count;$i++) {
        $p=$note.Paragraphs($i)
        if($lines[$i-1] -in @('Notes','Sources')) {
            $p.Font.Bold=-1;$p.ParagraphFormat.Bullet.Visible=0
        } elseif($lines[$i-1]) {
            $p.Font.Bold=0;$p.ParagraphFormat.Bullet.Visible=-1
        } else {$p.Font.Bold=0;$p.ParagraphFormat.Bullet.Visible=0}
    }
    $s.SlideShowTransition.AdvanceOnTime=0
    $s.SlideShowTransition.AdvanceOnClick=-1
}
$ppt=$null;$pres=$null
try {
    $ppt=New-Object -ComObject PowerPoint.Application
    $ppt.DisplayAlerts=1
    $pres=$ppt.Presentations.Add(0)
    $pres.PageSetup.SlideWidth=960;$pres.PageSetup.SlideHeight=540
    # Shared text defaults stay on the master. Slide-specific charts remain native.
    foreach($styleIndex in @(1,2,3)) {
        $pres.SlideMaster.TextStyles.Item($styleIndex).Levels.Item(1).Font.Name='Arial'
    }
    foreach($spec in $deck.slides) {
        Write-Output "Building slide $($spec.number): $($spec.title)"
        $s=$pres.Slides.Add($spec.number,12)
        Common $s $spec
        switch($spec.kind) {
            'cover' {
                $s.Shapes.Item('Title').Delete();$s.Shapes.Item('Presenter').Delete()
                $s.Background.Fill.ForeColor.RGB=(Rgb $C.Navy)
                $null=Text $s 'Cover label' 58 48 840 24 'AAI-590 TEAM PRESENTATION DRAFT' 14 $C.Aqua
                $null=Text $s 'Title' 58 125 850 210 "Intrusion detection`rwith restricted`rO-RAN telemetry" 44 $C.White $true
                $null=Text $s 'Subtitle' 60 355 840 42 'Reliability and abstention under limited visibility' 21 $C.White
                $null=Text $s 'Members' 60 426 850 24 'Gaurav SS, Marco Gonzalez Ortiz, Nitendra Tiwari' 17 $C.White
                $date=Text $s 'Date' 60 468 840 24 'December 6, 2026' 14 $C.White
                $date.TextFrame.TextRange.Font.Italic=-1
            }
            'placeholder' {
                $s.Background.Fill.ForeColor.RGB=(Rgb 'F7F6F2')
                $null=Text $s 'Replacement instruction' 48 142 864 28 'TEAM SECTION TO COMPLETE BEFORE RECORDING' 14 $C.Red $true
                for($i=0;$i -lt $spec.prompts.Count;$i++) {
                    $null=Text $s "Insertion topic $i" 70 (218+62*$i) 810 40 $spec.prompts[$i] 25 $C.Gray
                }
                $null=Text $s 'Owner instruction' 48 476 864 28 'Replace with actual work, measured evidence and your narration' 16 $C.Gray
            }
            'cohort' {
                $null=Rect $s 'OXMLCHART_cohort' 40 128 415 185 $C.White
                $null=Text $s 'Primary count' 64 326 340 42 '43,704 primary' 27 $C.Teal $true
                $null=Text $s 'Secondary count' 64 380 340 42 '1,540 separate' 27 $C.Amber $true
                $null=Text $s 'Full count' 64 441 350 26 '45,244 reports retained in the audit' 15 $C.Gray
                $null=Rect $s 'OXMLCHART_scenarios' 475 128 445 340 $C.White
            }
            'correlation' {
                $null=Rect $s 'OXMLCHART_correlations' 44 128 655 342 $C.White
                $null=Text $s 'Pooled label' 728 156 170 36 '0.9755' 32 $C.Navy $true
                $null=Text $s 'Pooled description' 728 198 170 46 'Pooled correlation' 18 $C.Navy
                $null=Text $s 'Range label' 728 285 180 65 "0.023 to`r0.988" 27 $C.Teal $true
                $null=Text $s 'Range description' 728 360 180 64 "38 defined files`r2 undefined" 17 $C.Gray
                $null=Text $s 'Interpretation' 48 478 864 24 'Association alone does not justify dropping a measurement' 16 $C.Gray
            }
            'threat' {
                $labels=@("Recorded`rradio data","Audited`rwindows","Model`rscores","Quality`rpolicy","Three`routcomes")
                for($i=0;$i -lt 5;$i++) {
                    $null=Node $s "Pipeline node $i" (48+176*$i) 154 152 70 $labels[$i] $C.Pale 18
                    if($i -lt 4){$null=Edge $s (200+176*$i) 189 (224+176*$i) 189}
                }
                $null=Text $s 'Trust qualification' 48 116 864 24 'Collection placement and original clocks remain unverified' 17 $C.Gray
                $null=Text $s 'Structural absence heading' 110 264 320 28 'Unsupported measurement' 19 $C.Navy $true
                $null=Text $s 'Report gap heading' 540 264 320 28 'Missing reports' 19 $C.Navy $true
                for($panel=0;$panel -lt 2;$panel++) {
                    $start=110+430*$panel
                    for($r=0;$r -lt 3;$r++) {
                        for($columnIndex=0;$columnIndex -lt 5;$columnIndex++) {
                            $fill=$C.Teal
                            if($panel -eq 0 -and $columnIndex -eq 2){$fill=$C.Light}
                            if($panel -eq 1 -and (($r -eq 0 -and $columnIndex -eq 1) -or ($r -eq 2 -and $columnIndex -eq 3))){$fill='E7B7AE'}
                            $null=Rect $s "Support pattern $panel $r $columnIndex" ($start+55*$columnIndex) (310+37*$r) 42 25 $fill
                        }
                    }
                }
                $null=Text $s 'Structural explanation' 110 430 300 24 'A metric is unavailable throughout' 15 $C.Gray
                $null=Text $s 'Report gap explanation' 540 430 310 24 'Supported metrics have gaps' 15 $C.Gray
            }
            'evaluation' {
                $xs=@(48,572,746);$widths=@(510,160,166);$colors=@($C.Teal,$C.Navy,$C.Gray)
                $labels=@("Training`r24 groups","Validation`r8 groups","Test`r8 groups")
                for($i=0;$i -lt 3;$i++) {
                    $null=Node $s "Partition $i" $xs[$i] 145 $widths[$i] 97 $labels[$i] $colors[$i] 22 $C.White
                }
                for($i=0;$i -lt 3;$i++){$null=Node $s "Training fold $i" (60+164*$i) 260 150 38 ("CV "+($i+1)) $C.Pale 17}
                $null=Text $s 'Nested CV label' 48 310 510 24 'Three grouped folds inside training only' 16 $C.Gray
                $null=Text $s 'Benign support' 580 267 330 70 "Benign groups`r6 / 2 / 2" 18 $C.Gray
                $null=Text $s 'Window heading' 48 353 850 28 'Ten reports per window, with partial tails retained' 21 $C.Navy $true
                for($i=0;$i -lt 10;$i++){$null=Rect $s "Report $i" (48+43*$i) 405 34 29 $C.Teal}
                for($i=0;$i -lt 3;$i++){$null=Rect $s "Illustrative tail $i" (544+43*$i) 405 34 29 $C.Amber}
                $null=Text $s 'Full window label' 48 444 430 24 '4,332 complete windows' 16 $C.Gray
                $null=Text $s 'Tail label' 544 444 350 24 '74 tails, example shown' 16 $C.Gray
            }
            'policy' {
                $null=Node $s 'Quality gate' 300 132 360 75 "Required evidence`rusable and complete?" $C.Pale 23
                $null=Edge $s 300 170 215 170
                $null=Node $s 'Abstain outcome' 48 136 167 68 'ABSTAIN' $C.Amber 23 $C.White
                $null=Text $s 'No quality' 235 138 55 24 'No' 16 $C.Gray
                $null=Edge $s 480 207 480 272
                $null=Text $s 'Quality passes' 498 226 90 24 'Yes' 16 $C.Gray
                $null=Node $s 'Score gate' 300 272 360 75 "Score at or above`rfrozen threshold?" $C.Pale 23
                $null=Edge $s 300 311 215 311
                $null=Node $s 'Benign outcome' 48 277 167 68 'BENIGN' $C.Teal 23 $C.White
                $null=Text $s 'No score alarm' 235 279 55 24 'No' 16 $C.Gray
                $null=Edge $s 660 311 745 311
                $null=Text $s 'Score alarm' 678 279 55 24 'Yes' 16 $C.Gray
                $null=Node $s 'Attack outcome' 745 277 167 68 'ATTACK' $C.Red 23 $C.White
                $null=Text $s 'Completeness definition' 48 408 864 35 'Completeness = lowest observed-valid fraction across required KPIs' 21 $C.Navy
                $null=Text $s 'Completeness timing' 48 447 864 24 'Count before imputation. Use the actual expected tail length' 16 $C.Gray
            }
            'accounting' {
                $table=$s.Shapes.AddTable(3,4,48,142,864,174).Table
                $values=@(@('Actual scenario','ATTACK','BENIGN','ABSTAIN'),@('Attack','TP','FN','U_A'),@('Benign','FP','TN','U_B'))
                for($r=1;$r -le 3;$r++) {
                    for($columnIndex=1;$columnIndex -le 4;$columnIndex++) {
                        $cell=$table.Cell($r,$columnIndex).Shape
                        $cell.TextFrame.TextRange.Text=$values[$r-1][$columnIndex-1]
                        $cell.TextFrame.TextRange.Font.Name='Arial';$cell.TextFrame.TextRange.Font.Size=22
                        $cell.TextFrame.TextRange.ParagraphFormat.Alignment=2;$cell.TextFrame.VerticalAnchor=3
                        $cell.TextFrame.MarginLeft=5;$cell.TextFrame.MarginRight=5
                        if($r -eq 1){$fill=$C.Navy;$ink=$C.White}
                        elseif($columnIndex -eq 1){$fill=$C.Pale;$ink=$C.Navy}
                        elseif($columnIndex -eq 4){$fill='F6E8CF';$ink=$C.Amber}
                        elseif(($r -eq 2 -and $columnIndex -eq 2) -or ($r -eq 3 -and $columnIndex -eq 3)){$fill='DDEFEA';$ink=$C.Teal}
                        else{$fill='F5DFDB';$ink=$C.Red}
                        $cell.Fill.ForeColor.RGB=(Rgb $fill);$cell.TextFrame.TextRange.Font.Color.RGB=(Rgb $ink)
                    }
                }
                $null=Text $s 'Detection heading' 70 355 370 28 'Attack detection' 21 $C.Navy $true
                $null=Text $s 'Detection formula' 70 394 370 44 'TP / N_A' 32 $C.Teal $true
                $null=Text $s 'Unresolved heading' 525 355 370 28 'Unresolved attacks' 21 $C.Navy $true
                $null=Text $s 'Unresolved formula' 525 394 385 44 '(FN + U_A) / N_A' 32 $C.Amber $true
                $null=Text $s 'Denominator definition' 48 451 864 22 'N_A includes every labeled attack, including abstained attacks' 16 $C.Gray
            }
            'references' {
                $s.Shapes.Item('Presenter').Delete()
                $null=Text $s 'Reference 1' 48 137 864 106 $spec.refs[0] 18 $C.Navy
                $u=Text $s 'Dataset link' 48 245 864 32 $spec.sources[0] 14 $C.Teal
                $u.ActionSettings(1).Hyperlink.Address=$spec.sources[0]
                $null=Text $s 'Reference 2' 48 315 864 76 $spec.refs[1] 18 $C.Navy
                $u=Text $s 'Repository link' 48 401 864 60 $spec.sources[1] 14 $C.Teal
                $u.ActionSettings(1).Hyperlink.Address=$spec.sources[1]
                $null=Text $s 'Reference addition instruction' 48 484 864 24 "Add references for the teammates' final models and figures" 14 $C.Gray
            }
        }
        Notes $s $spec
    }
    $pres.SaveAs($out,24)
    Write-Output "Saved $($pres.Slides.Count) editable slides to $out"
}
finally {
    if($null -ne $pres){$pres.Close();[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($pres)|Out-Null}
    if($null -ne $ppt){$ppt.Quit();[System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($ppt)|Out-Null}
}
