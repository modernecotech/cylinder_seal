// Build an isolated local test page. No network or file server is needed.
import {readFile,writeFile} from 'node:fs/promises'
const base=new URL('../target/browser/',import.meta.url)
const read=path=>readFile(new URL(path,base))
const source=await read('solver.mjs')
const data=JSON.parse(await read('data/manifest.json'))
const embedded={}
for(const name of ['solver.wasm','data/manifest.json',...Object.keys(data).map(k=>'data/'+k)]){
    embedded[name]=(await read(name)).toString('base64')
}
const page=await readFile(new URL('preview.html',import.meta.url),'utf8')
const {loadSolver}=await import(new URL("solver.mjs",base))
const worker=loadSolver.toString()+"\n"+await readFile(new URL("search.mjs",import.meta.url),"utf8")
const prepared=page.replace("/* WORKER */",()=>JSON.stringify(worker)).replace('/* SOLVER */',()=>source.toString()).replace('/* CATALOGUE */',()=>JSON.stringify(embedded))
await writeFile(new URL('../native-preview.html',base),prepared)
