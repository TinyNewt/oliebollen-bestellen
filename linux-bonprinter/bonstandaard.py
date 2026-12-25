"""De ingebouwde bon- en labelontwerpen (SVG): die gebruikt de printer zolang de bestelsite er geen eigen ontwerp voor heeft.

Dit bestand wordt gemaakt door maak_standaard.py uit templates/bon/bon-*.svg. Niet met de hand aanpassen:
pas de SVG-bestanden aan (zie docs/bonnen-svg.md) en draai maak_standaard.py opnieuw.

Copyright (C) Arnolds Fun & Foods. Licentie: AGPL-3.0.
"""
STANDAARD = {
    "kraam": {"svg": r'''<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
   width="184.15mm" height="185.21mm" viewBox="0 0 696 700" version="1.1">
  <sodipodi:namedview pagecolor="#ffffff" bordercolor="#666666" borderopacity="1.0" inkscape:document-units="px" showgrid="false"/>
  <g inkscape:groupmode="layer" id="layer1" inkscape:label="Ontwerp">
<text xml:space="preserve" style="font-size:40px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold';line-height:1.25" x="348" y="60" id="text1" inkscape:label="breed=640"><tspan sodipodi:role="line" x="348" y="60" id="tspan2">{bedrijf}</tspan></text>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="28" y="79" width="640" height="3" rx="0" ry="0" id="rect3"/>
<text xml:space="preserve" style="font-size:36px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="348" y="132" id="text4"><tspan sodipodi:role="line" x="348" y="132" id="tspan5">UW NUMMER</tspan></text>
<text xml:space="preserve" style="font-size:270px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="348" y="350" id="text6" inkscape:label="krimp min=60 breed=640"><tspan sodipodi:role="line" x="348" y="350" id="tspan7">{nr}</tspan></text>
<g inkscape:label="als:betaald" id="g12">
<rect style="fill:none;stroke:none;stroke-width:0" x="68" y="376" width="560" height="83" rx="0" ry="0" id="rect8"/>
<rect style="fill:none;stroke:#000000;stroke-width:6" x="71" y="379" width="554" height="76" rx="22" ry="22" id="rect9"/>
<text xml:space="preserve" style="font-size:58px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="348" y="438" id="text10"><tspan sodipodi:role="line" x="348" y="438" id="tspan11">BETAALD</tspan></text>
</g>
<g inkscape:label="als_niet:betaald" id="g17">
<rect style="fill:none;stroke:none;stroke-width:0" x="68" y="376" width="560" height="85" rx="0" ry="0" id="rect13"/>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="68" y="376" width="560" height="85" rx="22" ry="22" id="rect14"/>
<text xml:space="preserve" style="font-size:58px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#ffffff;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="348" y="438" id="text15"><tspan sodipodi:role="line" x="348" y="438" id="tspan16">NOG AFREKENEN</tspan></text>
</g>
<g inkscape:label="producten" id="g21">
<rect style="fill:none;stroke:none;stroke-width:0" x="28" y="487.5" width="1" height="66" rx="0" ry="0" id="rect18"/>
<text xml:space="preserve" style="font-size:50px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold';line-height:1.2" x="28" y="541" id="text19" inkscape:label="hang breed=640"><tspan sodipodi:role="line" x="28" y="541" id="tspan20">{aantal} x {product}</tspan></text>
</g>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="28" y="565" width="640" height="3" rx="0" ry="0" id="rect22"/>
<text xml:space="preserve" style="font-size:34px;font-family:'DejaVu Sans';font-weight:normal;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Regular';line-height:1.5" x="348" y="614" id="text23" inkscape:label="breed=640"><tspan sodipodi:role="line" x="348" y="614" id="tspan24">Besteld om {tijd}</tspan></text>
<text xml:space="preserve" style="font-size:32px;font-family:'DejaVu Sans';font-weight:normal;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Regular';line-height:1.3125" x="348" y="663" id="text25" inkscape:label="breed=640"><tspan sodipodi:role="line" x="348" y="663" id="tspan26">{voet}</tspan></text>
  </g>
</svg>
'''},
    "sticker": {"svg": r'''<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
   width="184.15mm" height="59.00mm" viewBox="0 0 696 223" version="1.1">
  <sodipodi:namedview pagecolor="#ffffff" bordercolor="#666666" borderopacity="1.0" inkscape:document-units="px" showgrid="false"/>
  <g inkscape:groupmode="layer" id="layer1" inkscape:label="Ontwerp">
<g inkscape:label="als:logo" id="g31">
<rect style="fill:none;stroke:#999999;stroke-width:1;stroke-dasharray:4,4" x="24" y="22" width="230" height="100" rx="0" ry="0" id="rect27" inkscape:label="logo vast midden"/>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="271" y="22" width="3" height="179" rx="0" ry="0" id="rect28"/>
<text xml:space="preserve" style="font-size:105px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="139" y="213" id="text29" inkscape:label="krimp min=50 breed=230 midden"><tspan sodipodi:role="line" x="139" y="213" id="tspan30">{nr}</tspan></text>
</g>
<g inkscape:label="als_niet:logo" id="g36">
<rect style="fill:none;stroke:none;stroke-width:0" x="24" y="179" width="230" height="22" rx="0" ry="0" id="rect32"/>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="271" y="22" width="3" height="157" rx="0" ry="0" id="rect33"/>
<text xml:space="preserve" style="font-size:105px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="139" y="146" id="text34" inkscape:label="krimp min=50 breed=230 midden"><tspan sodipodi:role="line" x="139" y="146" id="tspan35">{nr}</tspan></text>
</g>
<g inkscape:label="als:betaald" id="g41">
<rect style="fill:none;stroke:none;stroke-width:0" x="290" y="22" width="382" height="56" rx="0" ry="0" id="rect37"/>
<rect style="fill:none;stroke:#000000;stroke-width:5" x="292.5" y="24.5" width="377" height="51" rx="14" ry="14" id="rect38"/>
<text xml:space="preserve" style="font-size:40px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="481" y="64" id="text39" inkscape:label="krimp min=20 breed=352"><tspan sodipodi:role="line" x="481" y="64" id="tspan40">BETAALD</tspan></text>
</g>
<g inkscape:label="als_niet:betaald" id="g46">
<rect style="fill:none;stroke:none;stroke-width:0" x="290" y="22" width="382" height="53" rx="0" ry="0" id="rect42"/>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="290" y="22" width="382" height="53" rx="14" ry="14" id="rect43"/>
<text xml:space="preserve" style="font-size:36px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#ffffff;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="481" y="61" id="text44" inkscape:label="krimp min=20 breed=352"><tspan sodipodi:role="line" x="481" y="61" id="tspan45">NOG AFREKENEN</tspan></text>
</g>
<g inkscape:label="producten" id="g50">
<rect style="fill:none;stroke:none;stroke-width:0" x="290" y="93" width="1" height="52" rx="0" ry="0" id="rect47"/>
<text xml:space="preserve" style="font-size:40px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold';line-height:1.2" x="290" y="135" id="text48" inkscape:label="krimpwoord gelijk min=22 hang breed=382"><tspan sodipodi:role="line" x="290" y="135" id="tspan49">{aantal} x {product}</tspan></text>
</g>
<text xml:space="preserve" style="font-size:28px;font-family:'DejaVu Sans';font-weight:normal;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Regular';line-height:1.4" x="290" y="179" id="text51" inkscape:label="breed=382"><tspan sodipodi:role="line" x="290" y="179" id="tspan52">{tijd}</tspan></text>
  </g>
</svg>
'''},
    "label": {"svg": r'''<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
   width="184.15mm" height="464.87mm" viewBox="0 0 696 1757" version="1.1">
  <sodipodi:namedview pagecolor="#ffffff" bordercolor="#666666" borderopacity="1.0" inkscape:document-units="px" showgrid="false"/>
  <g inkscape:groupmode="layer" id="layer1" inkscape:label="Ontwerp">
<rect style="fill:none;stroke:#999999;stroke-width:1;stroke-dasharray:4,4" x="16" y="14" width="664" height="330" rx="0" ry="0" id="rect53" inkscape:label="logo opschalen"/>
<g inkscape:label="als_niet:logo" id="g58">
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="14" width="1" height="1" rx="0" ry="0" id="rect54"/>
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="14" width="664" height="67" rx="0" ry="0" id="rect55"/>
<text xml:space="preserve" style="font-size:56px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.2" x="348" y="67" id="text56" inkscape:label="krimp min=36 breed=664"><tspan sodipodi:role="line" x="348" y="67" id="tspan57">{bedrijf}</tspan></text>
</g>
<text xml:space="preserve" style="font-size:54px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.1481481481481481" x="16" y="407" id="text59"><tspan sodipodi:role="line" x="16" y="407" id="tspan60">Bestelling</tspan></text>
<text xml:space="preserve" style="font-size:112px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.2" x="16" y="524" id="text61" inkscape:label="krimp min=60 breed=400"><tspan sodipodi:role="line" x="16" y="524" id="tspan62">#{id}</tspan></text>
<text xml:space="preserve" style="font-size:50px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.18" x="16" y="600" id="text63" inkscape:label="krimp min=30 breed=400"><tspan sodipodi:role="line" x="16" y="600" id="tspan64">{dag}</tspan></text>
<text xml:space="preserve" style="font-size:50px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.18" x="16" y="659" id="text65" inkscape:label="krimp min=30 breed=400"><tspan sodipodi:role="line" x="16" y="659" id="tspan66">{tijd}</tspan></text>
<text xml:space="preserve" style="font-size:48px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.2083333333333333" x="16" y="717" id="text67" inkscape:label="krimp min=36 max=2 breed=400"><tspan sodipodi:role="line" x="16" y="717" id="tspan68">{naam}</tspan></text>
<rect style="fill:none;stroke:#999999;stroke-width:1;stroke-dasharray:4,4" x="430" y="360" width="250" height="250" rx="0" ry="0" id="rect69" inkscape:label="qr"/>
<rect style="fill:none;stroke:#000000;stroke-width:7" x="19.5" y="754.5" width="658" height="139" rx="0" ry="0" id="rect70"/>
<g inkscape:label="producten" id="g74">
<rect style="fill:none;stroke:none;stroke-width:0" x="32" y="767" width="1" height="66" rx="0" ry="0" id="rect71"/>
<text xml:space="preserve" style="font-size:54px;font-family:'DejaVu Serif Condensed';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Condensed Bold';line-height:1.1481481481481481" x="32" y="818" id="text72" inkscape:label="krimp min=42 breed=632"><tspan sodipodi:role="line" x="32" y="818" id="tspan73">{aantal} x {product}</tspan></text>
</g>
<rect style="fill:none;stroke:none;stroke-width:0" x="32" y="833" width="1" height="4" rx="0" ry="0" id="rect75"/>
<g inkscape:label="als:zakken" id="g79">
<rect style="fill:none;stroke:none;stroke-width:0" x="32" y="837" width="1" height="47" rx="0" ry="0" id="rect76"/>
<text xml:space="preserve" style="font-size:38px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:end;text-align:end;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold';line-height:1.2" x="612" y="873" id="text77"><tspan sodipodi:role="line" x="612" y="873" id="tspan78">{zak}</tspan></text>
</g>
<path style="fill:#ffffff;stroke:none;stroke-width:0;stroke-linecap:butt;stroke-linejoin:round" d="M 626,897 L 681,897 L 681,842 Z" id="path80" inkscape:label="vast onder"/>
<path style="fill:none;stroke:#000000;stroke-width:5;stroke-linecap:butt;stroke-linejoin:round" d="M 626,896.5 V 860 L 680,842.5" id="path81" inkscape:label="vast onder"/>
<path style="fill:none;stroke:#000000;stroke-width:5;stroke-linecap:butt;stroke-linejoin:round" d="M 626,896.5 L 680,842.5" id="path82" inkscape:label="vast onder"/>
<circle inkscape:label="vast" style="fill:#000000;stroke:none;stroke-width:0" cx="654.5" cy="753.5" r="22.5" id="circle83"/>
<path style="fill:none;stroke:#ffffff;stroke-width:4;stroke-linecap:butt;stroke-linejoin:round" d="M 643.7,749.6 A 11.5,11.5 0 0 1 656.5,742.2" id="path84" inkscape:label="vast"/>
<path style="fill:none;stroke:#000000;stroke-width:11;stroke-linecap:butt;stroke-linejoin:round" d="M 636.5,771.5 L 614.5,799.5" id="path85" inkscape:label="vast"/>
<g inkscape:label="als_niet:betaald" id="g90">
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="918" width="1" height="1" rx="0" ry="0" id="rect86"/>
<rect style="fill:#000000;stroke:none;stroke-width:0" x="16" y="918" width="665" height="87" rx="18" ry="18" id="rect87"/>
<text xml:space="preserve" style="font-size:54px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#ffffff;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="348" y="980" id="text88"><tspan sodipodi:role="line" x="348" y="980" id="tspan89">NOG AFREKENEN</tspan></text>
</g>
<g inkscape:label="als:opmerking" id="g97">
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="1026" width="1" height="1" rx="0" ry="0" id="rect91"/>
<rect style="fill:none;stroke:#000000;stroke-width:5" x="18.5" y="1028.5" width="660" height="117" rx="7.5" ry="7.5" id="rect92"/>
<text xml:space="preserve" style="font-size:34px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold';line-height:1.3235294117647058" x="32" y="1070" id="text93"><tspan sodipodi:role="line" x="32" y="1070" id="tspan94">OPMERKING</tspan></text>
<text xml:space="preserve" style="font-size:42px;font-family:'DejaVu Serif Condensed';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Condensed Bold';line-height:1.1428571428571428" x="32" y="1123" id="text95" inkscape:label="breed=632"><tspan sodipodi:role="line" x="32" y="1123" id="tspan96">{opmerking}</tspan></text>
</g>
<g inkscape:label="als:tip_aanwezig" id="g111">
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="1171" width="1" height="1" rx="0" ry="0" id="rect98"/>
<rect style="fill:none;stroke:#000000;stroke-width:4;stroke-dasharray:9,7" x="16" y="1171" width="664" height="198" rx="0" ry="0" id="rect99"/>
<text xml:space="preserve" style="font-size:58px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.1206896551724137" x="32" y="1238" id="text100"><tspan sodipodi:role="line" x="32" y="1238" id="tspan101">TIP!</tspan></text>
<text xml:space="preserve" style="font-size:33px;font-family:'DejaVu Serif Condensed';font-weight:bold;text-anchor:start;text-align:start;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Condensed Bold';line-height:1.0909090909090908" x="32" y="1279" id="text102" inkscape:label="breed=632"><tspan sodipodi:role="line" x="32" y="1279" id="tspan103">{tip}</tspan></text>
<rect style="fill:none;stroke:none;stroke-width:0" x="32" y="1284" width="1" height="8" rx="0" ry="0" id="rect104"/>
<g inkscape:label="als:tip_banner" id="g110">
<rect style="fill:none;stroke:#000000;stroke-width:5" x="34.5" y="1294.5" width="628" height="57" rx="0" ry="0" id="rect105"/>
<text xml:space="preserve" style="font-size:36px;font-family:'DejaVu Serif';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Serif Bold';line-height:1.1388888888888888" x="386" y="1336" id="text106" inkscape:label="breed=522"><tspan sodipodi:role="line" x="386" y="1336" id="tspan107">{tip_banner}</tspan></text>
<path style="fill:#000000;stroke:none;stroke-width:0;stroke-linecap:butt;stroke-linejoin:round" d="M 50,1334 L 58,1340 L 90,1306 L 82,1300 Z" id="path108" inkscape:label="vast midden"/>
<path style="fill:#000000;stroke:none;stroke-width:0;stroke-linecap:butt;stroke-linejoin:round" d="M 50,1334 L 58,1340 L 46,1346 Z" id="path109" inkscape:label="vast midden"/>
</g>
</g>
<g inkscape:label="als:groet1" id="g124">
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="1395" width="1" height="1" rx="0" ry="0" id="rect112"/>
<rect style="fill:none;stroke:#000000;stroke-width:7" x="19.5" y="1398.5" width="658" height="335" rx="22.5" ry="22.5" id="rect113"/>
<rect style="fill:none;stroke:#000000;stroke-width:2" x="28" y="1407" width="641" height="318" rx="17" ry="17" id="rect114"/>
<text xml:space="preserve" style="font-size:74px;font-family:'DejaVu Sans';font-weight:normal;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Regular';line-height:1.0945945945945945" x="348" y="1482" id="text115" inkscape:label="krimp min=40 breed=604"><tspan sodipodi:role="line" x="348" y="1482" id="tspan116">{groet1}</tspan></text>
<text xml:space="preserve" style="font-size:140px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold';line-height:1.1285714285714286" x="348" y="1624" id="text117" inkscape:label="krimp min=70 breed=604"><tspan sodipodi:role="line" x="348" y="1624" id="tspan118">{groet2}</tspan></text>
<g inkscape:label="als:groet3" id="g123">
<path style="fill:none;stroke:#000000;stroke-width:3;stroke-linecap:butt;stroke-linejoin:round" d="M 76,1660.5 H 327 M 370,1660.5 H 621" id="path119"/>
<circle style="fill:none;stroke:#000000;stroke-width:4" cx="348.5" cy="1660.5" r="12.5" id="circle120"/>
<text xml:space="preserve" style="font-size:26px;font-family:'DejaVu Sans';font-weight:bold;text-anchor:middle;text-align:center;fill:#000000;stroke:none;-inkscape-font-specification:'DejaVu Sans Bold'" x="348" y="1711" id="text121" inkscape:label="krimp min=18 spatie max=1 breed=604"><tspan sodipodi:role="line" x="348" y="1711" id="tspan122">{groet3}</tspan></text>
</g>
</g>
<rect style="fill:none;stroke:none;stroke-width:0" x="16" y="1753" width="1" height="1" rx="0" ry="0" id="rect125"/>
  </g>
</svg>
'''},
}
