# Draws the litho artwork (traced from the rectified photos) at 36 px/mm.  Coordinates are mm on the real tin surface.
param([string]$out)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$q=36.0
$brown=[Drawing.Color]::FromArgb(62,42,37); $black=[Drawing.Color]::FromArgb(22,22,25); $gold=[Drawing.Color]::FromArgb(214,170,62); $pale=[Drawing.Color]::FromArgb(120,118,115)
function New-Canvas($w,$h,$col){ $b=New-Object Drawing.Bitmap ([int]$w),([int]$h); $g=[Drawing.Graphics]::FromImage($b); $g.SmoothingMode='AntiAlias'; $g.PixelOffsetMode='HighQuality'; $g.Clear($col); @{b=$b;g=$g} }
function Map($pts){ ,([Drawing.PointF[]]@($pts | ForEach-Object { $r=& $script:T $_[0] $_[1]; New-Object Drawing.PointF $r[0],$r[1] })) }
function Stroke($g,$pts,$w,$col,$closed=$false,$join='Miter'){ $p=New-Object Drawing.Pen $col,([single]($w*$q)); $p.LineJoin=$join; if($join -eq 'Round'){$p.StartCap='Round';$p.EndCap='Round'}; $m=Map $pts; if($closed){$g.DrawPolygon($p,$m)}else{$g.DrawLines($p,$m)}; $p.Dispose() }
function Fill($g,$pts,$col){ $s=New-Object Drawing.SolidBrush $col; $g.FillPolygon($s,(Map $pts)); $s.Dispose() }
function Ell($cx,$cy,$rx,$ry,$a0=0,$a1=360,$n=48){ 0..$n | ForEach-Object { $a=($a0+($a1-$a0)*$_/$n)*[math]::PI/180; ,@(($cx+$rx*[math]::Cos($a)),($cy+$ry*[math]::Sin($a))) } }
function Smooth($pts,$n=8){ $r=@(); $c=$pts.Count; for($i=0;$i -lt $c-1;$i++){ $p0=$pts[[math]::Max(0,$i-1)];$p1=$pts[$i];$p2=$pts[$i+1];$p3=$pts[[math]::Min($c-1,$i+2)]
   for($k=0;$k -lt $n;$k++){ $t=$k/$n; $x=0.5*((2*$p1[0])+(-$p0[0]+$p2[0])*$t+(2*$p0[0]-5*$p1[0]+4*$p2[0]-$p3[0])*$t*$t+(-$p0[0]+3*$p1[0]-3*$p2[0]+$p3[0])*$t*$t*$t)
   $y=0.5*((2*$p1[1])+(-$p0[1]+$p2[1])*$t+(2*$p0[1]-5*$p1[1]+4*$p2[1]-$p3[1])*$t*$t+(-$p0[1]+3*$p1[1]-3*$p2[1]+$p3[1])*$t*$t*$t); $r+=,@($x,$y) } }; $r+=,$pts[$c-1]; ,$r }
# ---------------- boiler wrap: X -27.6..46.9, girth s -39.8..39.8 (left side = top of image)
$X0=-27.6;$X1=46.9;$HG=39.8
$c=New-Canvas (($X1-$X0)*$q) (2*$HG*$q) $brown; $g=$c.g
foreach($side in 'R','L'){
  if($side -eq 'R'){ $script:T={param($x,$a) @((($x-$X0)*$q),(($HG+$a)*$q))} } else { $script:T={param($x,$a) @((($x-$X0)*$q),(($HG-$a)*$q))} }
  Fill $g @(@(26.0,-.1),@(47,-.1),@(47,40),@(26.0,40)) $black
  Fill $g @(@(25.5,-.1),@(26.75,-.1),@(26.75,40),@(25.5,40)) $black
  Stroke $g @(@(26.75,-.1),@(26.75,40)) .5 $gold; Stroke $g @(@(25.5,-.1),@(25.5,40)) .36 $gold
  foreach($b in ,@(@(12.05,29.3,.28),@(10.95,28.4,.28),@(9.78,27.8,.48),@(8.62,27.0,.28)) + ,@(@(-5.62,26.9,.28),@(-6.68,27.5,.28),@(-7.82,28.2,.48),@(-8.95,29.2,.28))){
    for($i=0;$i -lt 3;$i++){ Fill $g @(@($b[$i][0],-.1),@($b[$i+1][0],-.1),@($b[$i+1][0],$b[$i+1][1]),@($b[$i][0],$b[$i][1])) $black }
    foreach($l in $b){ Stroke $g @(@($l[0],-.1),@($l[0],$l[1])) $l[2] $gold } }
  # hinge line with four strap hinges
  Stroke $g @(@(-26.6,16.6),@(46.4,16.6)) .62 $black; Stroke $g @(@(-26.6,16.6),@(46.4,16.6)) .34 $gold
  foreach($h in 34.85,18.75,1.4,-15.35){ 
    Fill $g (Ell $h 18.05 1.55 .62) $black; Fill $g (Ell $h 16.4 1.4 .8) $black
    Fill $g @(@(($h-.62),16.9),@(($h+.62),16.9),@(($h+.8),17.9),@(($h-.8),17.9)) $gold
    Fill $g (Ell $h 18.05 1.36 .46) $gold; Fill $g (Ell $h 16.4 1.22 .62) $gold
    Stroke $g (Ell $h 16.55 .95 .55 20 160) .1 $black }
  # name plate arch
  $o=Ell 1.0 35.85 14.0 9.35 180 360; $n=Ell 1.0 35.1 12.35 7.45 180 360
  Fill $g ($o+(Ell 1.0 35.1 12.35 7.45 360 180)) $black; Fill $g @(@(-13,35.1),@(15,35.1),@(15,35.85),@(-13,35.85)) $black
  Stroke $g $o .5 $gold; Stroke $g $n .32 $gold; Stroke $g @(@(-11.35,35.1),@(13.35,35.1)) .2 $gold; Stroke $g @(@(-13.1,35.85),@(15.1,35.85)) .2 $gold
  # monogram: traced glyphs, px in mono4.png -> mm
  $U= if($side -eq 'L'){ {param($p) @((8-$p[0]/90.0),(27+$p[1]/90.0))} } else { {param($p) @((-6+$p[0]/90.0),(27+$p[1]/90.0))} }
  function Tr($pts){ ,@($pts | ForEach-Object { ,(& $U $_) }) }
  $poly=@( @(@(365,212),@(412,205),@(416,300),@(410,375),@(362,350)), @(@(360,470),@(411,475),@(412,562),@(440,582),@(590,577),@(592,600),@(480,612),@(361,611)),
    @(@(650,235),@(702,240),@(707,330),@(702,602),@(650,606)), @(@(474,286),@(628,264),@(631,300),@(530,306),@(520,330),@(520,376),@(502,406),@(474,386)),
    @(@(290,505),@(342,520),@(336,552),@(300,534)), @(@(968,335),@(1002,372),@(996,386),@(966,374)), @(@(984,486),@(1004,492),@(998,534),@(976,538)), @(@(712,318),@(748,322),@(762,352),@(736,398),@(712,394)))
  foreach($p in $poly){ Fill $g (Tr $p) $gold }
  $st=@( @(@(@(338,306),@(300,318),@(283,352),@(306,394),@(360,418),@(432,442),@(492,464),@(515,502),@(498,536),@(456,552)),43),
    @(@(@(702,257),@(800,250),@(866,262),@(908,292),@(916,322),@(894,362),@(862,392)),50), @(@(@(862,392),@(900,424),@(926,470),@(922,520),@(890,570),@(820,590),@(702,588)),47),
    @(@(@(852,340),@(806,410),@(836,462),@(858,502)),30), @(@(@(604,306),@(592,350),@(620,392),@(632,432)),26))
  foreach($s in $st){ Stroke $g (Tr (Smooth $s[0])) ($s[1]/90.0) $gold $false 'Round' }
  Stroke $g (Tr (Ell 574 404 32 34)) .32 $gold $true 'Round'
}
$c.b.Save("$out\boiler.png"); $g.Dispose()
# ---------------- cab sides (X -61.7..-27.2, z 17..53.5), traced from cab9.png: X=-68+px/20, z=55-py/20
$oc=Smooth @(@(370,117),@(396,146),@(414,176),@(427,212),@(431,240),@(424,282),@(402,326),@(368,366),@(326,398),@(280,424),@(236,449),@(212,468)) 5
$ic=Smooth @(@(424,141),@(441,170),@(452,204),@(457,240),@(450,290),@(428,336),@(392,378),@(348,412),@(302,440),@(258,465),@(231,487)) 5
$out0=$oc+@(@(190,497),@(190,660),@(214,687),@(732,687),@(757,656),@(748,122),@(728,104))
$inn0=$ic+@(@(215,508),@(212,640),@(236,660),@(706,656),@(727,634),@(714,143),@(698,127))
foreach($side in 'R','L'){
  $c=New-Canvas (34.5*$q) (36.5*$q) $brown; $g=$c.g
  if($side -eq 'R'){ $script:T={param($x,$z) @((($x+61.7)*$q),((53.5-$z)*$q))} } else { $script:T={param($x,$z) @(((-27.2-$x)*$q),((53.5-$z)*$q))} }
  $o=@($out0 | ForEach-Object { ,@((-68+$_[0]/20.0),(55-$_[1]/20.0)) }); $n=@($inn0 | ForEach-Object { ,@((-68+$_[0]/20.0),(55-$_[1]/20.0)) })
  Fill $g $o $black; Fill $g $n $brown; Stroke $g $o .42 $gold $true; Stroke $g $n .46 $gold $true
  $cx=-41.9;$cz=29.5
  Fill $g (Ell $cx $cz 4.55 3.15) $gold; Fill $g (Ell $cx $cz 3.3 2.15) $black
  0..47 | ForEach-Object { $a=$_*7.5*[math]::PI/180; Fill $g (Ell ($cx+3.95*[math]::Cos($a)) ($cz+2.68*[math]::Sin($a)) .075 .075 0 360 8) $black }
  $fam=New-Object Drawing.FontFamily 'Georgia'; $gp=New-Object Drawing.Drawing2D.GraphicsPath; $gp.AddString('37',$fam,3,[single]100,(New-Object Drawing.PointF 0,0),[Drawing.StringFormat]::GenericTypographic)
  $bb=$gp.GetBounds(); $ctr=& $script:T $cx $cz; $mx=New-Object Drawing.Drawing2D.Matrix; $mx.Translate([single]$ctr[0],[single]$ctr[1]); $k=[single](3.3*$q/$bb.Height); $kx=[single](4.5*$q/$bb.Width); $mx.Scale($kx,$k); $mx.Translate([single](-$bb.X-$bb.Width/2),[single](-$bb.Y-$bb.Height/2)); $gp.Transform($mx)
  $s=New-Object Drawing.SolidBrush $gold; $g.FillPath($s,$gp)
  $c.b.Save("$out\cab_$side.png"); $g.Dispose()
}
# ---------------- cab front wall (y -19.3..19.3, z 17..58.5) black with the arched country mark
$c=New-Canvas (38.6*$q) (41.5*$q) $black; $g=$c.g; $g.TextRenderingHint='AntiAlias'
$f=New-Object Drawing.Font 'Arial',([single](1.45*$q)),([Drawing.FontStyle]::Regular),([Drawing.GraphicsUnit]::Pixel); $txt='MADE IN GERMANY'; $s=New-Object Drawing.SolidBrush $pale; $fmt=New-Object Drawing.StringFormat; $fmt.Alignment='Center'; $fmt.LineAlignment='Center'
$R=41.0; $n=$txt.Length
for($i=0;$i -lt $n;$i++){ $a=(-0.30+0.60*$i/($n-1)); $y=0.5+$R*[math]::Sin($a); $z=55.0-$R*(1-[math]::Cos($a)); $g.ResetTransform(); $g.TranslateTransform([single](($y+19.3)*$q),[single]((58.5-$z)*$q)); $g.RotateTransform([single]($a*180/[math]::PI)); $g.DrawString([string]$txt[$i],$f,$s,0,0,$fmt) }
$c.b.Save("$out\cab_front.png"); $g.Dispose()
