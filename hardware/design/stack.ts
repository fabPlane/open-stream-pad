// Run from the pinned Fabdesk root. The native compile path can start with a two-layer empty board.
// Enable the two internal reference layers via Fabdesk's own board session before adding copper.
import {join,resolve} from "node:path"
const here=process.cwd()
const {BoardLayer}=await import(join(here,"node_modules/@fp-pcb/proto"))
const {FpPcbBridgeClient}=await import(join(here,"apps/core/src/fp-pcb-bridge.ts"))
const {FpPcbSessions}=await import(join(here,"apps/core/src/fp-pcb-session.ts"))
const url=process.env.FABDESK_FP_PCB_BRIDGE_URL || 'http://127.0.0.1:4208'
const bridge=new FpPcbBridgeClient({url})
const sessions=new FpPcbSessions(()=>bridge)
const dir=resolve(process.argv[2])
const net=await Bun.file(join(dir,"circuit.netlist.json")).json()
if(net.board.copperLayers!==4 || net.netlist.components.length!==97)throw Error("Wrong design")
if((await Bun.file(join(dir,"board.kicad_pcb")).text()).includes("(segment"))throw Error("Stack selection is only for an unrouted board")
try{
  const board=await sessions.board(dir)
  const old=await board.enabledLayers()
  console.log("Native layer count before",old.copperLayerCount)
  if(old.copperLayerCount!==2 && old.copperLayerCount!==4)throw Error("Unexpected initial stackup")
  const inner=[BoardLayer.BL_In1_Cu,BoardLayer.BL_In2_Cu]
  if(old.copperLayerCount===2){
    const changed=await board.setEnabledLayers([...new Set([...old.layers,...inner])],4)
    if(changed.copperLayerCount!==4)throw Error("Change rejected")
    await board.save()
  }
  const saved=await board.enabledLayers()
  console.log("Native layer count after",saved.copperLayerCount)
  if(saved.copperLayerCount!==4 || !inner.every(x=>saved.layers.includes(x)))throw Error("Inner plane layers missing")
}finally{
  await sessions.release(dir)
}
