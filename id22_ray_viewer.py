#!/usr/bin/env python3
"""Generate the offline ID22 LaB6 ray viewer. Run with --help for options."""
import argparse
import html
import json
import math
import re
import sys
import webbrowser
from pathlib import Path


def parse_geometry(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    def number(token):
        value = float(token.replace("D", "E").replace("d", "e"))
        if not math.isfinite(value):
            raise ValueError(f"Non-finite calibration value: {token}")
        return value

    def scalar(label):
        matches = [m for line in lines if
                   (m := re.fullmatch(label + r"\s*=\s*([^\s(]+)(?:\s*\(.*\))?", line, re.I))]
        if len(matches) != 1:
            raise ValueError(f"Expected one calibration field matching {label}")
        return number(matches[0][1])

    def block(header):
        for index, line in enumerate(lines[:-1]):
            if line.lower().split() == header.split():
                return lines[index + 1:]
        raise ValueError(f"Missing calibration table: {header}")

    wave = scalar("Wavelength")
    zero = scalar(r"Zero\s*\[MA6\]")
    manom, mantth, _, _ = map(number, block("manom mantth dh wg")[0].split("(")[0].split())
    l1, l2 = map(number, block("l1 l2")[0].split())
    if not (0.165 <= wave <= 2.067 and 0 < manom < math.pi/2 and min(l1, l2) > 0):
        raise ValueError("Check wavelength (0.165–2.067 Å), manom (radians), and positive L1/L2 (mm)")
    channels = {}
    for line in block("centre rollx rolly offset scale"):
        fields = line.split()
        match = re.fullmatch(r"MA(\d+)", fields[-1], re.I)
        if not match:
            continue
        index = int(match[1])
        if index in channels or len(fields) != 6:
            raise ValueError(f"Duplicate or malformed MA{index} row")
        centre, rollx, rolly, offset, _ = map(number, fields[:-1])
        channels[index] = [centre, rollx, rolly, offset]
    if set(channels) != set(range(13)):
        raise ValueError("Expected exactly one row for every channel MA0 through MA12")
    return dict(wave=wave, zero=zero, manom=manom, mantth=mantth, l1=l1, l2=l2,
                channels=[channels[i] for i in range(13)])


def render(pars=None):
    text = DEFAULT_PARS if pars is None else pars.read_text(encoding="utf-8-sig")
    geometry = parse_geometry(text)
    values = {key: json.dumps(value, allow_nan=False) for key, value in geometry.items()}
    values["source"] = html.escape(pars.name) if pars else "built-in ID22 LaB₆ calibration"
    return re.sub(r"@@(\w+)@@", lambda m: values[m[1]], TEMPLATE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pars", nargs="?", type=Path, help="TOPAS out7.pars (default: built-in calibration)")
    parser.add_argument("-o", "--output", type=Path, default=Path("ID22_ray_trace.html"),
                        help="destination HTML file (default: %(default)s)")
    parser.add_argument("--no-open", action="store_true", help="save without launching a browser")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.suffix.lower() not in (".html", ".htm") or (args.pars and args.pars.resolve() == output):
        parser.error("Choose a separate .html output file")
    try:
        page = render(args.pars)
        output.write_text(page, encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(output)
    if not args.no_open and not webbrowser.open_new_tab(output.as_uri()):
        print("Browser launch unavailable. Open the saved HTML file directly.", file=sys.stderr)




DEFAULT_PARS = """Wavelength = 0.3543033059 (0.0000000039) 
Zero [MA6] =   0.00055701 (  0.00000035) 
    manom       mantth          dh        wg  
 0.05652516  0.11305031     1.0000     0.6329   (manom =   3.238653  mantth =   6.477306 )
       L1            L2 
     442.5000     233.6893
   centre       rollx      rolly         offset      scale    
  241.6076  0.009868115  0.000000000 -0.209192095   0.86116531    MA0
  241.7849  0.005244508  0.000000000 -0.173231199   0.90283169    MA1
  241.9622  0.008296726  0.000000000 -0.138167921   0.97673089    MA2
  242.1395  0.005121548  0.000000000 -0.106042763   0.89710114    MA3
  242.3168  0.007080371  0.000000000 -0.070818815   1.23628357    MA4
  242.4941  0.002117328  0.000000000 -0.036379041   1.02344907    MA5
  242.6714  0.003105630  0.000000000  0.000000000   0.93968810    MA6
  242.8487  0.011140553  0.000000000  0.034559384   0.95854880    MA7
  243.0260  0.009336434  0.000000000  0.071020731   1.02919418    MA8
  243.2033  0.011337239  0.000000000  0.103157056   1.16765292    MA9
  243.3806  0.004122248  0.000000000  0.139623166   1.12264884    MA10
  243.5579  0.010696237  0.000000000  0.174817503   1.00845003    MA11
  243.7352  0.011329318  0.000000000  0.210098075   0.87625545    MA12
"""

TEMPLATE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LaB6 analyser simulation</title><style>
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body {
  margin: 0;
  padding: 8px;
  height: 100vh;
  height: 100dvh;
  min-height: 440px;
  display: grid;
  grid-template-rows: auto minmax(0, 1fr);
  gap: 7px;
  font: 14px/1.35 'Segoe UI', sans-serif;
  color: #193548;
  background: #fff;
}
header {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 6px 16px;
}
h1 { font-size: clamp(18px, 1.65vw, 23px); margin: 0; }
header p { margin: 0; text-align: right; color: #526775; font-size: 13px; overflow-wrap: anywhere; }
button, select, input[type=number] {
  font: inherit;
  padding: 5px 8px;
  border: 1px solid #b9c9cf;
  border-radius: 4px;
  color: inherit;
  background: white;
}
button { cursor: pointer; min-height: 30px; }
button:hover { background: #eaf2f7; border-color: #839dab; }
button:focus-visible, summary:focus-visible { outline: 2px solid #087ab8; outline-offset: 2px; }
#settingsToggle { white-space: nowrap; font-weight: 600; }
main {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) clamp(300px, 24vw, 370px);
  gap: 8px;
  min-width: 0;
  min-height: 0;
}
main.settings-hidden { grid-template-columns: minmax(0, 1fr); }
.views {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) minmax(0, min(34%, 310px));
  gap: 6px;
  min-width: 0;
  min-height: 0;
}
output {
  display: flex;
  gap: 3px 16px;
  flex-wrap: wrap;
  align-items: center;
  min-width: 0;
  background: #f4f7f9;
  border-radius: 6px;
  padding: 6px 10px;
}
output span { font-size: 12px; color: #49616d; white-space: nowrap; }
output b { display: inline-block; margin-left: 5px; font-size: 15px; color: #193548; font-variant-numeric: tabular-nums; }
output .matchCount b, output .probeStatus b { min-width: 14ch; }
output .scanAngle b { min-width: 8ch; }
canvas {
  display: block;
  width: 100%;
  height: 100%;
  min-height: 0;
  min-width: 0;
  background: #f4f7f9;
  border-radius: 6px;
  touch-action: none;
  cursor: grab;
}
.minis {
  display: grid;
  grid-template-columns: repeat(3, minmax(210px, 1fr));
  gap: 6px;
  min-height: 0;
  min-width: 0;
  overflow-x: auto;
}
figure {
  display: grid;
  grid-template-rows: auto minmax(0, 1fr) auto;
  min-width: 0;
  min-height: 0;
  margin: 0;
  padding: 6px 8px;
  background: #f4f7f9;
  border-radius: 6px;
}
figcaption { font-weight: 650; }
figure svg { width: 100%; height: 100%; min-height: 0; display: block; }
figure text { font: 15px 'Segoe UI', sans-serif; fill: #193548; }
figure p { margin: 0; color: #526775; font-size: 12px; }
#settingsPanel {
  min-height: 0;
  min-width: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-gutter: stable;
  border: 1px solid #ccd7dc;
  border-radius: 6px;
  background: #fafcfd;
  padding: 8px;
}
.settings, .layers {
  min-inline-size: 0;
  border: 1px solid #ccd7dc;
  border-radius: 6px;
  padding: 6px 9px;
  margin: 0;
}
legend, summary { font-weight: 650; }
.settings {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: end;
  gap: 8px 10px;
}
.settings label { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-content: end; gap: 2px; }
.settings label input, .settings label select { grid-row: 2; grid-column: 1 / -1; width: 100%; min-width: 0; margin: 0; }
.settings label b { grid-column: 2; grid-row: 1; font-variant-numeric: tabular-nums; }
.settings .full { grid-column: 1 / -1; }
.settings button { padding: 5px 4px; }
#settingsPanel > details:first-child { margin-top: 0; }
.scanTransport { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 5px; }
.scanTransport button { display: grid; place-items: center; min-height: 32px; }
.scanTransport button:not(:disabled) { border-color: #08775c; color: #155e49; background: #e2f2eb; }
.scanTransport button:not(:disabled):hover { background: #cce9da; }
.scanTransport button:disabled { opacity: .5; cursor: default; }
.playIcon { width: 0; height: 0; border-top: 7px solid transparent; border-bottom: 7px solid transparent; border-left: 11px solid currentColor; margin-left: 2px; }
.pauseIcon { width: 12px; height: 14px; border-left: 4px solid currentColor; border-right: 4px solid currentColor; }
details { margin: 9px 0 0; }
summary { cursor: pointer; }
.displayGroups { display: grid; gap: 6px; margin-top: 7px; }
.layers { display: grid; gap: 5px; }
.layers label { display: flex; align-items: flex-start; gap: 6px; cursor: pointer; }
.layers input { flex: none; margin: 3px 0 0; }
.vectorNote, details p { font-size: 12px; color: #526775; margin: 6px 0; overflow-wrap: anywhere; }
a { color: #10688a; }
@media (max-width: 1000px) {
  main { grid-template-columns: minmax(0, 1fr); }
  #settingsPanel {
    position: absolute;
    inset: 0 0 0 auto;
    width: min(340px, 92%);
    z-index: 2;
    box-shadow: -4px 0 16px #19354820;
  }
}
@media (max-width: 650px) {
  body { padding: 5px; gap: 5px; }
  header { grid-template-columns: minmax(0, 1fr) auto; gap: 3px 7px; }
  header p { grid-column: 1 / -1; grid-row: 2; text-align: left; }
  #settingsToggle { grid-column: 2; grid-row: 1; }
  .views { grid-template-rows: auto minmax(0, 1fr) minmax(0, 37%); }
  output { gap: 3px 9px; padding: 5px 6px; }
}
</style><header><h1>LaB&#8326; analyser simulation</h1><p>@@source@@ · Left-drag to rotate. Middle-drag to pan. Scroll to zoom.</p><button id="settingsToggle" type="button" aria-controls="settingsPanel" aria-expanded="true">Hide settings ▸</button></header>
<main id="workspace"><section class="views" aria-label="Ray tracing views"><output id="result"></output><canvas id="scene" aria-label="Three-dimensional ray tracing"></canvas><section class="minis" aria-label="Diagnostic views"><figure><figcaption>Laboratory side view</figcaption><svg role="img" aria-label="Laboratory side view" viewBox="0 0 360 240"><g id="sidePlot"></g></svg><p>Dashed arc: arm encoder 2&Theta; (&deg;).</p></figure><figure><figcaption>Detector face</figcaption><svg role="img" aria-label="Detector face" viewBox="0 330 360 205"><g id="facePlot"></g></svg><p>75 × 75 µm pixels. Magnified rows. Magenta: mirrored powder cone. Green: acceptance. Grey dashes: outside crystal. Gold: crossings.</p></figure><figure><figcaption>Peak position by column</figcaption><svg role="img" aria-label="Peak position by column" viewBox="0 548 360 190"><g id="scanPlot"></g></svg><p>Gold dashed: encoder. Grey dashed: outside crystal.</p></figure></section></section>
<aside id="settingsPanel" aria-label="Settings"><details open><summary>Sample and scan</summary><div class="displayGroups">
<fieldset class="settings"><legend>Sample</legend><label>LaB&#8326; reflection <select id="hkl"><option>100</option><option>110</option><option>111</option><option>200</option><option>210</option><option>211</option><option>220</option><option>221</option><option>310</option><option>311</option><option>222</option></select></label><label>Wavelength (&#197;) <input id="wave" type="number" step="any" min="0.165" max="2.067" value="@@wave@@"></label></fieldset>
<fieldset class="settings"><legend>Analyser and detector</legend><label class="full">Channel <select id="channel"><option value="0">0</option><option value="1">1</option><option value="2">2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option><option value="6" selected>6</option><option value="7">7</option><option value="8">8</option><option value="9">9</option><option value="10">10</option><option value="11">11</option><option value="12">12</option></select></label><label class="full">Crystal roll (mrad) <input type="range" id="roll" min="-15" max="15" step="0.01" value="0"><b id="rollValue">0.00</b></label><label class="full">Column <input type="range" id="col" min="0" max="511" step="1" value="244"><b id="cv"></b></label></fieldset>
<fieldset class="settings"><legend>Scan</legend><label class="full">Arm 2&#920; <input type="range" id="arm" min="-12" max="160" value="4.85" step="any"><b id="av"></b></label><label class="full">Fine scan about peak (&deg;) <input id="fine" type="range" min="-1" max=".1" step=".001" value="0"><b id="fineValue">0.000&deg;</b></label><label>Scan speed (&deg;/min) <input id="scanSpeed" type="number" min="0.2" max="2" step="0.1" value="1"></label><div class="scanTransport" role="group" aria-label="Fine scan playback"><button id="scanPlay" type="button" aria-label="Play fine scan" title="Repeat a fine scan from the current angle"><span class="playIcon" aria-hidden="true"></span></button><button id="scanPause" type="button" aria-label="Pause fine scan" title="Pause fine scan" disabled><span class="pauseIcon" aria-hidden="true"></span></button></div><button id="centre" class="full">Centre on peak</button></fieldset>
<fieldset class="settings"><legend>Instrument distances</legend><label>MA6 sample to analyser L₁ (mm)<input type="number" step="any" min="0" id="sampleDist" value="@@l1@@"></label><label>MA6 analyser to detector L₂ (mm)<input type="number" step="any" min="0" id="detDist" value="@@l2@@"></label></fieldset>
<fieldset class="settings"><legend>View controls</legend><button id="reset">Reset view</button><button id="perpendicular">Circle side view</button><button id="resetAnalyser" class="full" title="Restore the selected analyser calibrated roll">Reset analyser</button></fieldset></div></details>
<details open><summary>Display settings</summary><div class="displayGroups"><fieldset class="layers"><legend>Reference frames</legend><label><input type="checkbox" id="beamAxes" checked> Show beamline axes x, y, z</label><label><input type="checkbox" id="armAxes"> Arm axes xₐ, yₐ, zₐ</label><label><input type="checkbox" id="labels" checked> Point labels</label></fieldset><fieldset class="layers"><legend>Ray paths</legend><label><input type="checkbox" id="bank" checked> Analyser bank and rays</label><label><input type="checkbox" id="ray" checked> Selected-column probe and matching rays</label><label><input type="checkbox" id="rayVectors"> Ray direction arrows b, bₒᵤₜ</label><label><input type="checkbox" id="virtual" checked> Virtual column and ray</label></fieldset><fieldset class="layers"><legend>Normals and unit vectors</legend><label><input type="checkbox" id="normals"> Normals n, m, k</label><label><input type="checkbox" id="unitVectors"> Unit basis u, v and beam e</label></fieldset><fieldset class="layers"><legend>Cones</legend><label><input type="checkbox" id="cone" checked> Bragg cone to analyser</label><label><input type="checkbox" id="outCone"> Si(111) outgoing acceptance cone</label><label><input type="checkbox" id="powder3d"> LaB₆ powder cone in 3D</label></fieldset><fieldset class="layers"><legend>Ray planes</legend><label><input type="checkbox" id="incident" checked> Incident ray plane</label><label><input type="checkbox" id="reflected" checked> Reflected ray plane</label></fieldset><fieldset class="layers"><legend>Intersection traces</legend><label><input type="checkbox" id="planeTrace" checked> Plane on crystal</label><label><input type="checkbox" id="arcTrace" checked> Bragg arc on crystal</label><label><input type="checkbox" id="detTrace" checked> Plane on detector</label><label><input type="checkbox" id="powder" checked> Powder cone on detector</label></fieldset></div><p class="vectorNote">The beamline axes form a right-handed coordinate system. +x follows the incident beam. Beamline axes stay fixed as the arm rotates. Arrows use the selected channel and column. b and bₒᵤₜ follow the ray. n is the analyser normal, m the incident ray-plane normal, and k the detector normal. u and v form the unit basis in that plane. e follows the incident beam. Vector lengths are enlarged for visibility.</p></details><details><summary>Geometry and assumptions</summary><p>The amber cone outline bounds rays satisfying the analyser Bragg angle. The magenta outline shows the selected powder cone and its reflection at the analyser. Gold rays satisfy both conditions. The blue ray probes the selected column.</p><p>The model uses a point sample, a zero-width powder line and the <a href="https://www.nist.gov/publications/certification-standard-reference-material-660c-powder-diffraction">NIST SRM 660c lattice parameter</a> of 4.156826 &#197; at 22.5 &#176;C.</p><p>Geometry source: @@source@@. MA6 is the reference channel. L₁ is its sample-to-analyser distance. L₂ is measured from its analyser centre along the nominal reflected ray to the detector plane. Channel changes load the refined angular offset, centre column and roll. Adjusting roll overrides that channel for this session. The encoder zero is @@zero@@°. Columns 0–511 span 38.40 mm at 75 µm per pixel. Detector rows are relative to each channel’s nominal central ray. Each analyser is 60 mm long along its longitudinal axis (nominal beamline x) and 25 mm wide along its axial direction (nominal beamline y). The rectangle follows the analyser inclination and roll. Dashed grey curves indicate the geometrical extension outside the crystal aperture. The detector row windows remain schematic.</p></details></aside></main><script>
const $=id=>document.getElementById(id),c=$('scene'),ctx=c.getContext('2d'),rad=Math.PI/180;
const add=(a,b)=>a.map((v,i)=>v+b[i]),mul=(a,k)=>a.map(v=>v*k),sub=(a,b)=>add(a,mul(b,-1)),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),unit=a=>mul(a,1/Math.hypot(...a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const S=[0,0,0],spacing=@@wave@@/(2*Math.sin(@@manom@@));
const crystalLengthMM=60,crystalWidthMM=25;
const columnCount=512,lastColumn=columnCount-1;
const columnTicks=[0,128,256,384,lastColumn];
const turn=(p,a)=>[p[0]*Math.cos(a)-p[2]*Math.sin(a),p[1],p[0]*Math.sin(a)+p[2]*Math.cos(a)];
let yaw=2.1,pitch=.65,zoom=1,panX=0,panY=0;
// out7.pars: centre (columns), rollx and rolly (rad), offset (rad).
const calibration=@@channels@@;
const zeroDeg=@@zero@@;
const channelRoll=calibration.map(row=>1000*row[1]);
function peakAngle(){
 const norm=Math.hypot(...String($('hkl').value).split('').map(Number));
 return 2*Math.asin(Number($('wave').value)*norm/(2*4.156826));
}
function alignScan(){
 const centre=peakAngle()/rad-offsetForScan()+zeroDeg;
 if(Number.isFinite(centre)) $('arm').value=String(centre+Number($('fine').value));
 draw();
}
function draw(){
 $('fineValue').textContent=Number($('fine').value).toFixed(3)+'°';
 try{renderGeometry()}catch(error){
   if(!error.message.startsWith('No accepted ray'))throw error;
   clearGeometry('The selected geometry misses the simulated aperture. '+error.message+'.');
 }
}
function clearGeometry(message){
 ctx.clearRect(0,0,c.width,c.height);
 for(const id of ['sidePlot','facePlot','scanPlot'])$(id).innerHTML='';
 $('result').textContent=message;
}
function renderGeometry(){
 const sampleMM=Number($('sampleDist').value),detectorMM=Number($('detDist').value);
 if(!(sampleMM>0&&detectorMM>0&&Number.isFinite(sampleMM+detectorMM))){
   clearGeometry('Enter a positive distance in millimetres for both instrument arms.');return;
 }
 const mmPerUnit=442.5/4,l1=sampleMM/mmPerUnit;
 const crystalHalfLength=crystalLengthMM/(2*mmPerUnit);
 const crystalHalfWidth=crystalWidthMM/(2*mmPerUnit);
 const show=id=>$(id).checked;
 const encoder=(Number($('arm').value)-zeroDeg)*rad,col=Number($('col').value);
 const pixelSizeMM=0.075; // Square 75 by 75 micrometre pixels on both detector axes.
 const pitchPixel=pixelSizeMM/mmPerUnit,halfWidth=columnCount*pitchPixel/2;
 const selected=Number($('channel').value),centreColumn=calibration[selected][0];
 const columnY=(column,i=selected)=>(column-calibration[i][0])*pitchPixel;
 const y=columnY(col);
 const wavelength=Number($('wave').value);
 if(wavelength<.165||wavelength>2.067||!Number.isFinite(wavelength)){
   $('result').textContent='Enter a wavelength between 0.165 and 2.067 angstrom.';
   ctx.clearRect(0,0,c.width,c.height);$('sidePlot').innerHTML='';$('facePlot').innerHTML='';$('scanPlot').innerHTML='';return;
 }
 const tilt=Math.asin(wavelength/(2*spacing)),nominalNormal=[-Math.sin(tilt),0,-Math.cos(tilt)];

 const detectorAngle=@@mantth@@+2*(tilt-@@manom@@);
 const offset=i=>calibration[i][3],detectorX=l1*Math.cos(detectorAngle)+detectorMM/mmPerUnit;
 const radiusAt=i=>l1*(Math.sin(offset(i))-Math.sin(offset(i)-tilt))/Math.sin(tilt);
 const C=[radiusAt(selected),0,0];
 const tangent=[Math.cos(tilt),0,-Math.sin(tilt)];
 function rotateAbout(v,axis,angle){
   const cs=Math.cos(angle);
   return add(add(mul(v,cs),mul(cross(axis,v),Math.sin(angle))),mul(axis,dot(axis,v)*(1-cs)));
 }
 function rolled(v,i){
   return rotateAbout(rotateAbout(v,tangent,-channelRoll[i]/1000),nominalNormal,-calibration[i][2]);
 }
 // Each crystal is a 60 mm by 25 mm rectangle in its own inclined, rolled plane.
 const frames=Array.from({length:13},(_,i)=>({
   centre:[radiusAt(i),0,0],
   along:rolled(tangent,i),
   axial:rolled([0,1,0],i),
   normal:rolled(nominalNormal,i)
 }));
 function face(s,h,i){
   const {centre,along,axial}=frames[i];
   return add(centre,add(mul(along,s),mul(axial,h)));
 }
 function insideCrystal(p,i){
   const {centre,along,axial}=frames[i],displacement=sub(p,centre);
   return Math.abs(dot(displacement,along))<=crystalHalfLength+1e-10
       && Math.abs(dot(displacement,axial))<=crystalHalfWidth+1e-10;
 }
 function trace(i,axialPosition=columnY(col,i)){
   const {centre:C,normal:n}=frames[i],mirror=p=>sub(p,mul(n,2*dot(sub(p,C),n)));
   const delta=offset(i),detAngle=delta+detectorAngle,centre=turn(C,detAngle),out0=turn([1,0,0],detAngle-2*tilt);
   const height=centre[2]+(detectorX-centre[0])*out0[2]/out0[0];
   const local=(yy,h)=>turn([detectorX,yy,height+h],-detAngle);
   const lo=local(axialPosition,-.065),hi=local(axialPosition,.065),L=mirror(lo),H=mirror(hi);
   const m=unit(cross(L,H)),u=sub(n,mul(m,dot(n,m))),U=unit(u),V=cross(m,U),x=-Math.sin(tilt)/Math.hypot(...u);
   let planeRay;
   for(const sign of [-1,1]){
     const b=add(mul(U,x),mul(V,sign*Math.sqrt(1-x*x))),t=dot(n,C)/dot(n,b),A=mul(b,t);
     const outgoing=sub(b,mul(n,2*dot(b,n))),qa=turn(A,detAngle),qo=turn(outgoing,detAngle),distance=(detectorX-qa[0])/qo[0];
     const D=add(A,mul(outgoing,distance)),hit=turn(D,detAngle);
     if(t>0&&distance>0&&Math.abs(hit[2]-height)<.065){
       const ray={A,D,b,m,n,mirror,lo,hi,L,H,height,local,onCrystal:insideCrystal(A,i)};
       if(ray.onCrystal)return ray;
       planeRay??=ray;
     }
   }
   // Keep the geometrical inverse available across the detector, even beyond the crystal edge.
   if(planeRay)return planeRay;
   throw Error('No accepted ray in channel '+i);
 }
 const channels=Array.from({length:13},(_,i)=>trace(i));
 const {A,D,b,m,n,mirror,lo,hi,L,H,height,local}=channels[selected],delta=offset(selected),detAngle=delta+detectorAngle,angle=encoder+delta;
 $('roll').min=Math.min(-15,...calibration.map(row=>1000*row[1]));$('roll').max=Math.max(15,...calibration.map(row=>1000*row[1]));
 $('roll').value=String(channelRoll[selected]);$('rollValue').textContent=channelRoll[selected].toFixed(2);
 const P=mirror(D),rot=p=>turn(p,angle),lab=rot(b);
 $('av').textContent=((encoder/rad+zeroDeg)).toFixed(3)+'\u00b0';$('cv').textContent=col;
 if(Math.hypot(...cross(b,P))>1e-8||Math.abs(D[1]-y)>1e-8)throw Error('Ray closure');


 // Orthographic side elevation in laboratory x,z; detector inset uses local y,z.

 // Use one physical scale for both axes so the swept locus stays circular.
 const armMin=Number($('arm').min),armMax=Number($('arm').max);
 const detectorAtEncoder=degrees=>turn(D,(degrees-zeroDeg)*rad+delta);
 const sweepWorld=Array.from({length:Math.ceil(armMax-armMin)+1},(_,i)=>
   detectorAtEncoder(armMin+(armMax-armMin)*i/Math.ceil(armMax-armMin)));
 const radiusD=Math.hypot(D[0],D[2]);
 const upper=Math.max(0,...sweepWorld.map(p=>p[2])),lower=Math.min(0,...sweepWorld.map(p=>p[2]));
 const sideScale=Math.min(139/radiusD,186/(upper-lower||radiusD));
 const sideOriginY=120+(upper+lower)*sideScale/2;
 const elevation=p=>[180-sideScale*p[0],sideOriginY-sideScale*p[2]];
 const poly=(points,color,width,dashed='')=>'<polyline points="'+points.map(p=>p.join(',')).join(' ')+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+dashed+'"/>';
 const dotAt=([x,y],color)=>'<circle cx="'+x+'" cy="'+y+'" r="4.3" fill="'+color+'" stroke="white"/>';
 const note=([x,y],value,dx,dy)=>'<text x="'+(x+dx)+'" y="'+(y+dy)+'">'+value+'</text>';
 const sideArm=p=>elevation(rot(p));
 const sweep=sweepWorld.map(elevation),sideOrigin=elevation(S);
 let arcTicks='';
 for(let degrees=Math.ceil(armMin/10)*10;degrees<=armMax;degrees+=10){
   const tickPoint=elevation(detectorAtEncoder(degrees));
   const dx=tickPoint[0]-sideOrigin[0],dy=tickPoint[1]-sideOrigin[1],r=Math.hypot(dx,dy);
   const radial=distance=>[tickPoint[0]+distance*dx/r,tickPoint[1]+distance*dy/r];
   const major=degrees%20===0;
   arcTicks+=poly([radial(-2),radial(major?7:4)],'#835291',major?1.5:1);
   if(major){
     const [tx,ty]=radial(17);
     arcTicks+='<text x="'+tx+'" y="'+ty+'" style="font-size:12px" text-anchor="middle" dominant-baseline="middle">'+degrees+'</text>';
   }
 }
 const sideHit=sideArm(D);
 $('sidePlot').innerHTML=poly([elevation([-radiusD*.18,0,0]),elevation([radiusD*1.08,0,0])],'#85949a',1,'4 4')+
 poly(sweep,'#835291',1.8,'4 4')+arcTicks+poly([sideArm(lo),sideArm(hi)],'#455a69',5)+
 poly([sideArm(face(-crystalHalfLength,0,selected)),sideArm(face(crystalHalfLength,0,selected))],'#929da0',5)+
 poly([S,A,D].map(sideArm),'#116592',2,channels[selected].onCrystal?'':'5 3')+dotAt(sideHit,'#974d20')+
 note(sideArm(S),'S',-12,-6)+note(sideArm(A),'A',-10,15)+note(sideHit,'D',8,-4);
 // The same flat detector rotates about the lab axial direction. Use a fixed oblique camera.
 const bottom=channels[0].height-.11,top=channels[12].height+.11;
 // Plot continuous row offsets in units of the detector pixel pitch.
 const points=[],peakCurve=[],matches=[],accepted=[];
 const target=peakAngle(),cosTarget=Math.cos(target);


 for(let column=0;column<columnCount;column++){
   const ray=trace(selected,columnY(column));
   accepted[column]=ray.onCrystal;
   const detectorHit=turn(ray.D,detAngle);
   points.push([column,(height-detectorHit[2])/pitchPixel]);
   const ratio=cosTarget/Math.hypot(ray.b[0],ray.b[2]);
   if(Math.abs(ratio)<=1) peakCurve.push([column,(Math.acos(ratio)-Math.atan2(ray.b[2],ray.b[0])-delta)/rad+zeroDeg]);

 }
 // Keep disconnected in-aperture portions separate when drawing paths.
 function acceptedRuns(items,isAccepted){
   const groups=[];
   let group=[];
   for(const item of items){
     if(isAccepted(item))group.push(item);
     else if(group.length){groups.push(group);group=[];}
   }
   if(group.length)groups.push(group);
   return groups;
 }
 const acceptedPoints=acceptedRuns(points,p=>accepted[p[0]]);
 const acceptedPeaks=acceptedRuns(peakCurve,p=>accepted[p[0]]);
 const anyMiss=accepted.some(value=>!value);
 // The sample and analyser each fix one component of the unit ray.
 const beam=turn([1,0,0],-angle);
 const normalAlongBeam=dot(n,beam),transverse=sub(n,mul(beam,normalAlongBeam));
 const length=Math.hypot(...transverse);
 if(length>1e-12){
   const lateral=mul(transverse,1/length),orth=cross(beam,lateral);
   const v=(-Math.sin(tilt)-cosTarget*normalAlongBeam)/length;
   const square=Math.sin(target)**2-v*v;
   if(square>=-1e-13){
     const root=Math.sqrt(Math.max(0,square));
     for(const w of (root<1e-7?[0]:[-root,root])){
       const direction=add(add(mul(beam,cosTarget),mul(lateral,v)),mul(orth,w));
       const impact=mul(direction,dot(n,C)/dot(n,direction));
       const reflected=turn(sub(direction,mul(n,2*dot(n,direction))),detAngle),q=turn(impact,detAngle);
       const distance=(detectorX-q[0])/reflected[0],column=centreColumn+(q[1]+distance*reflected[1])/pitchPixel;
       if(distance>0&&column>=-.5&&column<=lastColumn+.5){
         const ray=trace(selected,columnY(column));
         if(ray.onCrystal&&dot(ray.b,direction)>1-1e-11)matches.push({column,ray});
       }
     }
   }
 }
 matches.sort((a,b)=>a.column-b.column);
 // Intersect the mirrored powder cone with each detector column.
 const curves=[[],[]],pink='#bc336c';
 if(show('powder') || show('powder3d')){
   const axis=sub(beam,mul(n,2*dot(beam,n))),source=mirror(S);
   const vertical=turn([0,0,1],-detAngle);
   const bilinear=(v,w)=>dot(axis,v)*dot(axis,w)-cosTarget*cosTarget*dot(v,w);
   const aa=bilinear(vertical,vertical);
   for(let i=0;i<=columnCount*8;i++){
     const column=i/8-.5,base=sub(local(columnY(column),0),source);
     const bb=bilinear(base,vertical),cc=bilinear(base,base),disc=bb*bb-aa*cc;
     const roots=Math.abs(aa)<1e-12?[-cc/(2*bb)]:disc<0?[]:[(-bb+Math.sqrt(disc))/aa,(-bb-Math.sqrt(disc))/aa];
     curves.forEach((segments,k)=>{
       const dz=roots[k];
       if(!Number.isFinite(dz)||Math.abs(dz)>.065)return;
       const vector=add(base,mul(vertical,dz));
       if(Math.abs(dot(axis,unit(vector))-cosTarget)>1e-8)return;
       const t=dot(n,sub(C,source))/dot(n,vector);
       if(!(t>0&&t<1))return;
       const impact=add(source,mul(vector,t));
       if(!insideCrystal(impact,selected))return;
       let segment=segments.at(-1);
       if(!segment||column-segment.at(-1)[0]>.126){segment=[];segments.push(segment)}
       segment.push([column,-dz/pitchPixel]);
     });
   }
 }
 const extent=Math.max(.001,...points.map(point=>Math.abs(point[1])));
 const rowExtent=show('powder')?.065/pitchPixel:extent*1.05;
 const xPos=column=>63+268*(column+.5)/columnCount;
 const columnLabel=(column,y)=>'<text x="'+xPos(column)+'" y="'+y+'" text-anchor="middle">'+column+'</text>';
 const rowMin=-rowExtent,rowMax=rowExtent;
 const yPos=row=>469-93*(row-rowMin)/(rowMax-rowMin||1);
 const coord=point=>[xPos(point[0]),yPos(point[1])];
 let plot=note([12,351],'Channel '+selected+'   |   Relative row (75 um / pixel)',0,0);
 for(const column of columnTicks){
   plot+=poly([[xPos(column),367],[xPos(column),480]],'#d5dfe2',1);
   plot+=columnLabel(column,498);
 }
 for(let i=0;i<=2;i++){
   const row=rowMin+(rowMax-rowMin)*i/2;
   plot+=poly([[59,yPos(row)],[334,yPos(row)]],'#bdcdd2',1);
   plot+=note([5,yPos(row)+4],Number(row.toPrecision(3)),0,0);
 }
 if(show("powder")) for(const segment of curves.flat())plot+=poly(segment.map(coord),pink,2.5);
 const faceHit=coord(points[col]);
 if(anyMiss)plot+=poly(points.map(coord),'#82949b',1.8,'4 3');
 for(const segment of acceptedPoints)plot+=poly(segment.map(coord),'#08775c',2.6);
 plot+=dotAt(faceHit,channels[selected].onCrystal?'#974d20':'#82949b');
 plot+=note([110,524],'Detector column (75 um / pixel)',0,0);
 for(const hit of matches){
   const row=(height-turn(hit.ray.D,detAngle)[2])/pitchPixel;
   plot+=dotAt(coord([hit.column,row]),'#db9300');
 }
 $('facePlot').innerHTML=plot;
 const angles=peakCurve.map(p=>p[1]),central=(target-delta)/rad+zeroDeg;
 const floor=Math.min(central-.05,...angles),ceil=Math.max(central+.05,...angles);
 const chartY=v=>677-(v-floor)/(ceil-floor)*75;
 let graph=note([12,582],'Arm encoder (deg)',0,0);
 for(const v of [floor,(floor+ceil)/2,ceil])graph+=poly([[63,chartY(v)],[331,chartY(v)]],'#cfdae0',1)+note([5,chartY(v)+4],v.toFixed(2),0,0);
 const peakCoord=([x,v])=>[xPos(x),chartY(v)];
 if(anyMiss)graph+=poly(peakCurve.map(peakCoord),'#82949b',1.8,'4 3');
 for(const segment of acceptedPeaks)graph+=poly(segment.map(peakCoord),'#08775c',2.4);
 if((encoder/rad+zeroDeg)>=floor && (encoder/rad+zeroDeg)<=ceil)graph+=poly([[63,chartY((encoder/rad+zeroDeg))],[331,chartY((encoder/rad+zeroDeg))]],'#ad6216',1.8,'5 3');
 for(const hit of matches)if((encoder/rad+zeroDeg)>=floor&&(encoder/rad+zeroDeg)<=ceil)graph+=dotAt([xPos(hit.column),chartY((encoder/rad+zeroDeg))],'#db9300');
 graph+=note([110,725],'Detector column',0,0)+columnTicks.map(column=>columnLabel(column,702)).join('');
 $('scanPlot').innerHTML=graph;
 const measurements=[
   ['MA'+selected+' centre',centreColumn.toFixed(4)+' px'],
   ['Channel offset',(delta/rad).toFixed(5)+'&deg;'],
   ['Detector pixel','75 &times; 75 &micro;m'],
   ['Detector axial width',(columnCount*pixelSizeMM).toFixed(2)+' mm'],
   ['Crystal L × W',crystalLengthMM+' × '+crystalWidthMM+' mm'],
   ['Probe',channels[selected].onCrystal?'On crystal':'Outside crystal','probeStatus'],
   ['LaB&#8326; ('+$('hkl').value+') 2&theta;', (target/rad).toFixed(4)+'&deg;'],
   ['Matching columns',matches.map(h=>h.column.toFixed(2)).join(', ')||'None','matchCount'],
   ['Si(111) Bragg angle',(tilt/rad).toFixed(4)+'&deg;'],
   ['Arm encoder 2&Theta;',((encoder/rad+zeroDeg)).toFixed(3)+'&deg;','scanAngle'],
   ['Probe ray 2&theta;',(Math.atan2(Math.hypot(lab[1],lab[2]),lab[0])/rad).toFixed(3)+'&deg;','scanAngle']
 ];
 $('result').innerHTML=measurements.map(([key,value,type=''])=>'<span class="'+type+'">'+key+'<b>'+value+'</b></span>').join('');
 const w=c.clientWidth,h=c.clientHeight,k=zoom*Math.min(w/10,h/10.8),ratio=devicePixelRatio||1;c.width=w*ratio;c.height=h*ratio;ctx.scale(ratio,ratio);
 function screen(p){const [X,Y,Z]=sub(p,[2.8,0,0]),q=X*Math.cos(yaw)+Y*Math.sin(yaw);return [w*.48+panX+k*(-X*Math.sin(yaw)+Y*Math.cos(yaw)),h*.64+panY-k*(Z*Math.cos(pitch)-q*Math.sin(pitch))]}
 function path(pts,color,width=2,fill='',dash=[]){ctx.beginPath();pts.map(screen).forEach(([a,b],i)=>i?ctx.lineTo(a,b):ctx.moveTo(a,b));ctx.setLineDash(dash);if(fill){ctx.closePath();ctx.fillStyle=fill;ctx.fill()}ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();ctx.setLineDash([])}
 const armPath=(p,...args)=>path(p.map(rot),...args);
 function label(p,t,color,dx=5,dy=-8){if(!show("labels"))return;const [a,b]=screen(rot(p));ctx.font='bold 14px Segoe UI, sans-serif';ctx.lineWidth=4;ctx.strokeStyle='#f5f8fa';ctx.strokeText(t,a+dx,b+dy);ctx.fillStyle=color;ctx.fillText(t,a+dx,b+dy)}
 const teal='#08775c',blue='#116592',gold='#ab5126';path([[-1,0,0],[3.3,0,0]],'#758492',1.8,'',[6,4]);label(S,'S - sample','#263e50',-57,21);
 const cornersA=i=>[
   [-crystalHalfLength,-crystalHalfWidth],[crystalHalfLength,-crystalHalfWidth],
   [crystalHalfLength,crystalHalfWidth],[-crystalHalfLength,crystalHalfWidth]
 ].map(([s,h])=>face(s,h,i));
 if(show('bank'))channels.forEach((ch,i)=>{
   if(i===selected)return;
   const world=p=>turn(p,encoder+offset(i));
   path(cornersA(i).map(world),'#929fa7',.8,'#cbd2d930');
   if(show('ray')&&ch.onCrystal)path([S,ch.A,ch.D].map(world),'#9bb2bb',1);
 });
 armPath(cornersA(selected),'#637888',1.5,'#cbd2d999');
 const panel=(yy,zz)=>turn([detectorX,yy,zz],encoder-detectorAngle);
 path([panel(columnY(-.5),bottom),panel(columnY(lastColumn+.5),bottom),panel(columnY(lastColumn+.5),top),panel(columnY(-.5),top)],'#557d90',1,'#bcdde155');
 for(let i=64;i<columnCount;i+=64){
   const yy=columnY(i-.5);
   path([panel(yy,bottom),panel(yy,top)],'#8babb8',.8);
 }
 for(const ch of channels)path([panel(columnY(-.5),ch.height),panel(columnY(lastColumn+.5),ch.height)],'#8babb8',.8);
 if(show('outCone')){
   // Connect paired reflection and detector points along the outgoing generators.
   const strip=Array.from({length:129},(_,i)=>trace(selected,columnY(-.5+i*columnCount/128)));
   for(const rays of acceptedRuns(strip,r=>r.onCrystal)){
     if(rays.length<2)continue;
     const edge=rays.map(r=>r.A),rim=rays.map(r=>r.D);
     armPath([...edge,...rim.slice().reverse(),edge[0]],gold,1.3,'#eca06c38');
   }
 }
 if(show('powder3d')){
   const virtualSample=mirror(S);
   for(const segment of curves.flat()){
     if(segment.length<2)continue;
     const rays=segment.map(([column,row])=>{
       const D=local(columnY(column),-row*pitchPixel),direction=sub(D,virtualSample);
       const t=dot(n,sub(C,virtualSample))/dot(n,direction);
       return {A:add(virtualSample,mul(direction,t)),D};
     });
     const edge=rays.map(ray=>ray.A),rim=rays.map(ray=>ray.D);
     armPath([S,...edge,S],pink,1.3,'#bc336c25');
     armPath([...edge,...rim.slice().reverse(),edge[0]],pink,1.3,'#bc336c25');
   }
 }
 const purple='#7143a4';
 if(show('incident')) armPath([S,L,H],teal,1,'#57b99d44');
 if(show('virtual')){
   armPath([L,H],teal,3);armPath([A,P],gold,2,'',[6,4]);label(P,"D\u2032",gold,7,18);
 }
 // Intersect the boundary rays from the virtual source with the extended analyser plane.
 const sourceImage=mirror(S);
 function crystalCrossing(target){
   const direction=sub(target,sourceImage);
   const t=dot(n,sub(C,sourceImage))/dot(n,direction);
   return add(sourceImage,mul(direction,t));
 }
 if(show('reflected')){
   armPath([crystalCrossing(lo),lo,hi,crystalCrossing(hi)],purple,1.3,'#9768cf45');
 }
 if(show('detTrace')) armPath([lo,hi],purple,5);
 if(show('ray')) for(const hit of matches)armPath([S,hit.ray.A,hit.ray.D],'#db9300',3);
 if(show('ray')) armPath([S,A,D],blue,2,'',channels[selected].onCrystal?[]:[5,3]);
 label(A,channels[selected].onCrystal?'A - analyser':'A - plane extension',blue,-35,23);
 label(D,'D',blue,10,-10);

 // Crystal-face coordinates: longitudinal distance along the tilted face and axial distance.
 const {along,axial}=frames[selected];
 const facePoint=(s,y)=>add(C,add(mul(along,s),mul(axial,y)));
 const foot=sub(mul(n,dot(n,C)),C), radius=Math.abs(dot(n,C))/Math.tan(tilt);
 const circle=[],lineTrace=[];
 for(let i=0;i<=120;i++){
   const h=crystalHalfWidth*(2*i/120-1),arcS=dot(foot,along)+Math.sqrt(radius*radius-(h-dot(foot,axial))**2);
   if(Math.abs(arcS)<=crystalHalfLength)circle.push(facePoint(arcS,h));
   const s=-crystalHalfLength+2*crystalHalfLength*i/120;
   const yy=-dot(m,facePoint(s,0))/dot(m,axial);
   if(Math.abs(yy)<=crystalHalfWidth)lineTrace.push(facePoint(s,yy));
 }
 if(show('cone')&&circle.length>=2){
   // The cone boundary is the actual, aperture-limited intersection with the rolled crystal.
   armPath([S,...circle,S],gold,1.3,'#eca06c38');
 }
 if(show("planeTrace")&&lineTrace.length>=2)armPath(lineTrace,teal,4);
 if(show("arcTrace")&&circle.length>=2)armPath(circle,gold,4);
 if(show('ray')){
   const hitPoints=matches.map(hit=>hit.ray.A);
   if(channels[selected].onCrystal)hitPoints.push(A);
   ctx.fillStyle='#e48419';
   for(const hitPoint of hitPoints){
     const [px,py]=screen(rot(hitPoint));
     ctx.beginPath();ctx.arc(px,py,4,0,2*Math.PI);ctx.fill();
   }
 }
 if(show('powder')){
   const project=([column,row])=>panel(columnY(column),height-row*pitchPixel);
   for(const segment of acceptedPoints)path(segment.map(project),'#08775c',2);
   for(const segment of curves.flat())armPath(segment.map(([column,row])=>local(columnY(column),-row*pitchPixel)),pink,2.5);
   for(const hit of matches){
     const [x,y]=screen(rot(hit.ray.D));ctx.beginPath();ctx.arc(x,y,4,0,2*Math.PI);ctx.fillStyle='#db9300';ctx.fill();
   }
 }

 // Arrow inputs are laboratory positions, so beamline axes stay fixed as the arm moves.
 function arrow(origin,direction,length,text,color,axisMarker=false){
   const directionUnit=unit(direction),end=add(origin,mul(directionUnit,length));
   const start2=screen(origin),end2=screen(end);
   path([origin,end],color,2);
   const dx=end2[0]-start2[0],dy=end2[1]-start2[1],size=Math.hypot(dx,dy);
   if(size>1e-8){
     const ux=dx/size,uy=dy/size,head=Math.min(9,size*.65),halfWidth=head*4/9;
     ctx.beginPath();ctx.moveTo(...end2);
     ctx.lineTo(end2[0]-head*ux+halfWidth*uy,end2[1]-head*uy-halfWidth*ux);
     ctx.lineTo(end2[0]-head*ux-halfWidth*uy,end2[1]-head*uy+halfWidth*ux);
     ctx.closePath();ctx.fillStyle=color;ctx.fill();
   }
   if(axisMarker&&size<9){
     const viewNormal=[Math.cos(yaw)*Math.cos(pitch),Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch)];
     const toward=dot(directionUnit,viewNormal)>0;
     const [x,y]=start2;
     ctx.save();
     ctx.globalAlpha=1-size/9;
     ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=1.5;
     ctx.beginPath();ctx.arc(x,y,4.5,0,2*Math.PI);ctx.stroke();
     ctx.beginPath();
     if(toward){ctx.arc(x,y,1.5,0,2*Math.PI);ctx.fill();}
     else{
       ctx.moveTo(x-2,y-2);ctx.lineTo(x+2,y+2);
       ctx.moveTo(x+2,y-2);ctx.lineTo(x-2,y+2);ctx.stroke();
     }
     ctx.restore();
   }
   ctx.font='bold 15px Cambria,serif';ctx.lineWidth=3;ctx.strokeStyle='#f4f7f9';
   ctx.strokeText(text,end2[0]+6,end2[1]-6);ctx.fillStyle=color;ctx.fillText(text,end2[0]+6,end2[1]-6);
 }
 const vectorLength=.9;
 arrow([-1.1,0,0],[1,0,0],.9,'incident beam','#758492');
 const beamAxesVisible=show('beamAxes'),armAxesVisible=show('armAxes');
 if(beamAxesVisible){
   arrow(S,[1,0,0],2.1,'x','#b34139',true);
   arrow(S,[0,0,1],2.1,'z','#315ba7',true);
 }
 if(armAxesVisible){
   arrow(S,turn([1,0,0],encoder),1.15,'xₐ','#b34139',true);
   arrow(S,turn([0,0,1],encoder),1.15,'zₐ','#315ba7',true);
 }
 // Arm rotation is about the shared y axis. Draw it once if both frames are enabled.
 if(beamAxesVisible||armAxesVisible)
   arrow(S,[0,-1,0],beamAxesVisible?2.1:1.15,beamAxesVisible?(armAxesVisible?'y / yₐ':'y'):'yₐ','#287955',true);
 if(show('rayVectors')){
   arrow(rot(mul(A,.5)),rot(b),vectorLength,'b',blue);
   arrow(rot(add(A,mul(sub(D,A),.35))),rot(unit(sub(D,A))),vectorLength,'bₒᵤₜ',blue);
 }
 if(show('normals')){
   arrow(rot(A),rot(n),vectorLength,'n','#a24672');
   arrow(rot(mul(A,.35)),rot(m),vectorLength,'m',purple);
   arrow(rot(D),turn([1,0,0],encoder-detectorAngle),vectorLength,'k','#5b6978');
 }
 if(show('unitVectors')){
   const u=unit(sub(n,mul(m,dot(n,m)))),v=unit(cross(m,u)),origin=rot(mul(A,.6));
   arrow(origin,rot(u),vectorLength,'u',teal);arrow(origin,rot(v),vectorLength,'v','#8a682b');
   arrow([-1.1,0,0],[1,0,0],vectorLength,'e','#4f5863');
 }



}
c.addEventListener('wheel',event=>{
  event.preventDefault();
  const unit=event.deltaMode===1?16:event.deltaMode===2?c.clientHeight:1;
  zoom=Math.max(.35,Math.min(8,zoom*Math.exp(-event.deltaY*unit*.0015)));
  draw();
},{passive:false});
let drag;
c.onpointerdown=e=>{
 if(drag || (e.button!==0 && e.button!==1))return;
 e.preventDefault();
 drag={id:e.pointerId,pan:e.button===1,x:e.clientX,y:e.clientY};
 c.setPointerCapture(e.pointerId);
 c.style.cursor=drag.pan?'move':'grabbing';
};
c.onpointermove=e=>{
 if(!drag || e.pointerId!==drag.id)return;
 const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
 if(drag.pan){panX+=dx;panY+=dy}
 else{yaw+=dx*.009;pitch=Math.max(-1.4,Math.min(1.4,pitch-dy*.009))}
 drag.x=e.clientX;drag.y=e.clientY;
 draw();
};
c.onpointerup=c.onpointercancel=c.onlostpointercapture=e=>{
 if(drag && e.pointerId===drag.id){drag=null;c.style.cursor=''}
};
c.onmousedown=c.onauxclick=e=>{if(e.button===1)e.preventDefault()};
$('perpendicular').onclick=()=>{yaw=Math.PI/2;pitch=0;zoom=1;panX=0;panY=0;draw()};
$('reset').onclick=()=>{yaw=2.1;pitch=.65;zoom=1;panX=0;panY=0;draw()};
$('resetAnalyser').onclick=()=>{
  const i=Number($('channel').value);
  channelRoll[i]=1000*calibration[i][1];
  draw();
};
for(const id of ['powder','sampleDist','detDist','wave','channel','bank','ray', 'incident', 'virtual', 'cone', 'planeTrace', 'arcTrace', 'reflected', 'detTrace', 'labels', 'col', 'arm'])$(id).oninput=draw;for(const id of ['wave','channel','hkl'])$(id).oninput=alignScan;
// Repeat a scan from the angle selected when Play is pressed, at the selected degrees per minute.
const fine=$('fine'),scanSpeedInput=$('scanSpeed'),scanPlay=$('scanPlay'),scanPause=$('scanPause');
let scanFrame=null,lastScanTime=null,scanStart=0,scanSpan=0,scanDirection=1,scanPhase=0,scanSpeed=1;
function updateScanSpeed(){
  const entered=scanSpeedInput.valueAsNumber;
  if(Number.isFinite(entered))scanSpeed=Math.max(.2,Math.min(2,entered));
  scanSpeedInput.value=String(scanSpeed);
}
scanSpeedInput.onchange=updateScanSpeed;
function scanStep(now){
  if(lastScanTime!==null){
    const advance=Math.max(0,now-lastScanTime)*scanSpeed/60000;
    // Display the endpoint before restarting at the captured angle.
    scanPhase=scanSpan-scanPhase<=1e-12?0:Math.min(scanSpan,scanPhase+advance);
    const position=scanStart+scanDirection*scanPhase;
    const rounded=Math.round(position*1000)/1000;
    if(Number(fine.value)!==rounded){
      fine.value=String(rounded);
      alignScan();
    }
  }
  lastScanTime=now;
  scanFrame=requestAnimationFrame(scanStep);
}
function pauseScan(){
  if(scanFrame!==null)cancelAnimationFrame(scanFrame);
  scanFrame=null;
  lastScanTime=null;
  scanPlay.disabled=false;
  scanPause.disabled=true;
}
function startScan(){
  if(scanFrame!==null)return;
  updateScanSpeed();
  const min=Number(fine.min),max=Number(fine.max);
  scanStart=Number(fine.value);
  // A scan started exactly at the upper limit sweeps downward instead.
  scanDirection=scanStart<max?1:-1;
  scanSpan=Math.abs((scanDirection>0?max:min)-scanStart);
  scanPhase=0;
  lastScanTime=performance.now();
  scanPlay.disabled=true;
  scanPause.disabled=false;
  scanFrame=requestAnimationFrame(scanStep);
}
scanPlay.onclick=startScan;
scanPause.onclick=pauseScan;
fine.oninput=()=>{pauseScan();alignScan()};
$('centre').onclick=()=>{pauseScan();fine.value=0;alignScan()};
$('arm').oninput=()=>{pauseScan();fine.value=Number($('arm').value)-(peakAngle()/rad-offsetForScan()+zeroDeg);draw()};
function offsetForScan(){return calibration[Number($('channel').value)][3]/rad;}
$('roll').oninput=()=>{channelRoll[Number($('channel').value)]=Number($('roll').value);draw();};
for(const id of ['beamAxes','armAxes','rayVectors','normals','unitVectors'])$(id).oninput=draw;
$('outCone').oninput=draw;$('powder3d').oninput=draw;
const settingsPanel=$('settingsPanel'),settingsToggle=$('settingsToggle'),workspace=$('workspace');
function setSettingsVisible(visible){
  settingsPanel.hidden=!visible;
  workspace.classList.toggle('settings-hidden',!visible);
  settingsToggle.setAttribute('aria-expanded',String(visible));
  settingsToggle.textContent=visible?'Hide settings ▸':'◂ Show settings';
}
settingsToggle.onclick=()=>{
  setSettingsVisible(settingsPanel.hidden);
  draw();
};
setSettingsVisible(!window.matchMedia('(max-width: 1000px)').matches);
if(window.ResizeObserver){
  const sceneObserver=new ResizeObserver(draw);
  sceneObserver.observe(c);
}else{
  window.onresize=draw;
}
alignScan();
</script>
</html>
"""

if __name__ == "__main__":
    main()
