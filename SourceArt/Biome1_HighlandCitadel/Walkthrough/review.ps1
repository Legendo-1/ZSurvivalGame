# Compact sheets for inspecting the camera exports next to the supplied paintings
Add-Type -AssemblyName System.Drawing
$root=(Resolve-Path "$PSScriptRoot/../../..").Path
$dest="$root/Saved/HighCitadel"
$shots=Get-ChildItem "$dest/Views/*.png" | Sort-Object Name
for($i=0;$i -lt $shots.Count;$i+=4){
    $n=[math]::Min(4, $shots.Count-$i)
    $sheet=New-Object System.Drawing.Bitmap 1152,(324*$n)
    $gfx=[System.Drawing.Graphics]::FromImage($sheet)
    $gfx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    for($j=0;$j -lt $n;$j++){
        $shot=$shots[$i+$j]
        $k=$shot.BaseName
        $ref=Get-ChildItem "$root/Docs/Biomes/Biome1_HighlandCitadel/ConceptArt/Walkthrough/${k}_*.jpg"
        foreach($pic in @($ref,$shot)){
            $a=[System.Drawing.Image]::FromFile($pic.FullName)
            $gfx.DrawImage($a,576*[int]($pic.Extension -eq '.png'),324*$j,576,324)
            $a.Dispose()
        }
    }
    $sheet.Save("$dest/Pair$i.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $sheet.Dispose()
    $gfx.Dispose()
}
function New-WalkthroughSheet($start,$previous,$outputName,$places){
    if(!(Test-Path "$dest/$previous/$($start.ToString('00')).png")){return}
    $w=720
    $h=405
    $font=New-Object System.Drawing.Font 'Segoe UI',15
    $small=New-Object System.Drawing.Font 'Segoe UI',12
    $sheet=New-Object System.Drawing.Bitmap (3*$w+48),(3*$h+182)
    $gfx=[System.Drawing.Graphics]::FromImage($sheet)
    $gfx.Clear([System.Drawing.Color]::FromArgb(20,27,33))
    $gfx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $gfx.TextRenderingHint=[System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $titles=@('Walkthrough painting','Previous pass','Revised terrain')
    for($j=0;$j -lt 3;$j++){
        $k=($j+$start).ToString('00')
        $ref=Get-ChildItem "$root/Docs/Biomes/Biome1_HighlandCitadel/ConceptArt/Walkthrough/${k}_*.jpg"
        $paths=@($ref.FullName,"$dest/$previous/$k.png","$dest/Views/$k.png")
        $y=83+$j*($h+43)
        $gfx.DrawString($places[$j],$small,[System.Drawing.Brushes]::LightSteelBlue,12,($y-30))
        for($i=0;$i -lt 3;$i++){
            $x=12+$i*($w+12)
            if($j -eq 0){$gfx.DrawString($titles[$i],$font,[System.Drawing.Brushes]::White,$x,12)}
            $a=[System.Drawing.Image]::FromFile($paths[$i])
            $gfx.DrawImage($a,$x,$y,$w,$h)
            $a.Dispose()
        }
    }
    $sheet.Save("$dest/$outputName.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $sheet.Dispose()
    $gfx.Dispose()
    $font.Dispose()
    $small.Dispose()
}
New-WalkthroughSheet 1 '_Archive/Before04' 'Lakeshore' @('01    Glacial lake and peat fens','02    Shoreline ascent','03    Looking back from the highlands')
New-WalkthroughSheet 4 '_Archive/BeforeGorgeFinish' 'RiverGate' @('04    Snowy river valley','05    Gorge road','06    Outer gate and gorge')
New-WalkthroughSheet 13 '_Archive/BeforePass02' 'Chasm' @('13    The ravine','14    Waterfall and crossing','15    Ascent to the cathedral')
New-WalkthroughSheet 16 '_Archive/BeforeCitadel' 'Citadel' @('16    Top of the alpine stairs, chasm bridge revealed','17    Chasm bridge to the citadel main gate','18    Through the gate to the upper terrace steps')
New-WalkthroughSheet 19 '_Archive/BeforeThrone' 'Throne' @('19    Upper terrace overlook','20    Cloister to the throne room doors','21    Throne room safe hub')
New-WalkthroughSheet 10 '_Archive/BeforeChasm' 'UpperVillage' @('10    Inside the outpost','11    Under the covered arch','12    Out to the cliff road')
New-WalkthroughSheet 7 '_Archive/BeforeChasm' 'LowerVillage' @('07    Through the river gate','08    Market street','09    Turn to the bonfire outpost')
if(Test-Path "$dest/_Archive/BeforeGorgeFinish/06.png"){
    $reference=Get-ChildItem "$root/Docs/Biomes/Biome1_HighlandCitadel/ConceptArt/Walkthrough/06_*.jpg"
    $sheet=New-Object System.Drawing.Bitmap 1184,2104
    $gfx=[System.Drawing.Graphics]::FromImage($sheet)
    $gfx.Clear([System.Drawing.Color]::FromArgb(20,27,33))
    $gfx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    $font=New-Object System.Drawing.Font 'Segoe UI',15
    $titles=@('06    Outer gate and gorge    /    Walkthrough painting','Revised approach    /    Unreal','Previous approach    /    Unreal')
    $paths=@($reference.FullName,"$dest/Views/06.png","$dest/_Archive/BeforeGorgeFinish/06.png")
    for($i=0;$i -lt 3;$i++){
        $y=$i*696
        $gfx.DrawString($titles[$i],$font,[System.Drawing.Brushes]::White,16,($y+11))
        $img=[System.Drawing.Image]::FromFile($paths[$i])
        $gfx.DrawImage($img,16,($y+48),1152,648)
        $img.Dispose()
    }
    $sheet.Save("$dest/OuterGate06.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $font.Dispose()
    $gfx.Dispose()
    $sheet.Dispose()
}

# Use the same camera twice, only excluding the actual cathedral components
# on the second exposure. Measure the change inside the skyline region.
if (Test-Path "$dest/Cathedral/10_hidden.png") {
    $visibility=foreach($key in '07','GateEye','GateExit','10','15'){
        if (!(Test-Path "$dest/Cathedral/$($key)_hidden.png")){continue}
        $a=[System.Drawing.Bitmap]::FromFile("$dest/Cathedral/$key.png")
        $b=[System.Drawing.Bitmap]::FromFile("$dest/Cathedral/$($key)_hidden.png")
        $changed=0
        $x0=1152
        $x1=0
        $y0=648
        $y1=0
        $left=if($key -eq '10'){745}elseif($key -eq '15'){540}else{694}
        for($y=30;$y -lt 232;$y++){
            for($x=$left;$x -lt 904;$x++){
                $p=$a.GetPixel($x,$y)
                $q=$b.GetPixel($x,$y)
                if([Math]::Abs([int]$p.G-$q.G) -le 16){continue}
                $changed++
                $x0=[Math]::Min($x0,$x)
                $x1=[Math]::Max($x1,$x)
                $y0=[Math]::Min($y0,$y)
                $y1=[Math]::Max($y1,$y)
            }
        }
        $a.Dispose()
        $b.Dispose()
        $bounds=if($changed){"$x0,$y0 to $x1,$y1"}else{'none'}
        [PSCustomObject]@{Camera=$key;ChangedPixels=$changed;Bounds=$bounds}
    }
    $visibility | Export-Csv -LiteralPath "$dest/Cathedral/Visibility.csv" -NoTypeInformation
    $visibility | Format-Table
}

if (Test-Path "$dest/Citadel/18c_Courtyard.png") {
    # Eye-height captures from check.py between views 15 and 18.
    $eyeViews=Get-ChildItem "$dest/Citadel/*.png" | Sort-Object Name
    $labels=@('15a   Top of the alpine stairs','15b   Along the landing','16a   Approach to the bridge',
              '17a   Middle of the chasm bridge','17b   Gate stair','17c   Gate passage into the porch',
              '18a   Top of the porch stair','18b   Upper terrace','18c   Courtyard and cathedral front')
    $sheet=New-Object System.Drawing.Bitmap 2172,1330
    $gfx=[System.Drawing.Graphics]::FromImage($sheet)
    $gfx.Clear([System.Drawing.Color]::FromArgb(20,28,32))
    $font=New-Object System.Drawing.Font 'Segoe UI',14
    $gfx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    for($j=0;$j -lt [math]::Min(9,$eyeViews.Count);$j++) {
        $left=12+720*($j%3)
        $top=8+440*[math]::Floor($j/3)
        $gfx.DrawString($labels[$j],$font,[System.Drawing.Brushes]::White,[single]$left,[single]$top)
        $img=[System.Drawing.Image]::FromFile($eyeViews[$j].FullName)
        $gfx.DrawImage($img,[int]$left,[int]($top+34),708,398)
        $img.Dispose()
    }
    $sheet.Save("$dest/CitadelWalk.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $font.Dispose()
    $gfx.Dispose()
    $sheet.Dispose()
}

if (Test-Path "$dest/Crossing/04_Climb.png") {
    $eyeViews=Get-ChildItem "$dest/Crossing/*.png" | Sort-Object Name
    $labels=@('01   Round the west ledge','02   Approach the falls',
              '03   Enter the watchtower','04   Cross the arch toward the east gate',
              '05   Turn onto the east shelf','06   Climb toward the cathedral')
    $sheet=New-Object System.Drawing.Bitmap 1956,1806
    $gfx=[System.Drawing.Graphics]::FromImage($sheet)
    $gfx.Clear([System.Drawing.Color]::FromArgb(20,28,32))
    $font=New-Object System.Drawing.Font 'Segoe UI',16
    $gfx.InterpolationMode=[System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
    for($j=0;$j -lt $eyeViews.Count;$j++) {
        $left=12+972*($j%2)
        $top=10+598*[math]::Floor($j/2)
        $gfx.DrawString($labels[$j],$font,[System.Drawing.Brushes]::White,[single]$left,[single]$top)
        $img=[System.Drawing.Image]::FromFile($eyeViews[$j].FullName)
        $gfx.DrawImage($img,[int]$left,[int]($top+40),960,540)
        $img.Dispose()
    }
    $sheet.Save("$dest/Crossing.jpg",[System.Drawing.Imaging.ImageFormat]::Jpeg)
    $font.Dispose()
    $gfx.Dispose()
    $sheet.Dispose()
}
