// Run with bun from a Fabdesk main checkout, passing the path to open-stream-pad-direct.
// Only the in-memory *analysis* gets 35 um copper definitions. No design files are saved.
import {join} from "node:path"
const dir = join(process.cwd(),"packages/board-workflow/src")
const {parseSexpr} = await import(join(dir,"index.ts"))
const {electricalScreen} = await import(join(dir,"release/electrical-screen.ts"))
let rows=[]
for(const b of ["Direct"]){
  let p=await Bun.file(join(process.argv[2],"board.kicad_pcb")).text()
  const amps={USB5:0.15,IO_PULL:0.010,KEY_3V:0.04,DISPLAY5:0.09,V3V3:0.12,OLED_LOGIC:0.03,VRAW:0.05,VBAT:0.05,VKEEP:0.045,CHARGE:0.045}
  if(/\(stackup\b/.test(p)) throw Error("Check new stackup first")
  const layers=p.includes("In2.Cu")?["F.Cu","In1.Cu","In2.Cu","B.Cu"]:["F.Cu","B.Cu"]
  p=p.replace("(setup","(setup (stackup "+layers.map(x=>'(layer "'+x+'" (type "copper") (thickness '+(x.startsWith("In")?'0.015':'0.035')+'))').join(" ")+")")
  const power=electricalScreen(parseSexpr(p),amps).power.filter(x=>Object.hasOwn(amps,x.net))
  if(power.length!==Object.keys(amps).length) throw Error("missing rails")
  for (const x of power){
    if(!x.layers.length)throw Error("missing layers")
    for(const y of x.layers){
      if(y.fullCurrentWidthMm==null||y.fullCurrentWidthMm>y.minWidthMm)throw Error(JSON.stringify(y))
    }
  }
  rows.push({board:b,analysis:"Fabdesk IPC-2221 screening at 20 C rise assuming 35 um outer copper. A four-layer option assumes 15 um inner reference planes. Model only.",power})
}
console.log(JSON.stringify(rows,null,2))
