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
const asset=name=>readFile(new URL(name,import.meta.url),'utf8')
const [template,style,art,navigation]=await Promise.all(['preview.html','atlas.css','river.svg','navigation.mjs'].map(asset))
const [journeys,panel,choices]=await Promise.all(['journeys.mjs','journeys.html','choices.mjs'].map(asset))
const [worldPanel,worldCode,worldPrices]=await Promise.all([asset('world.html'),asset('world.mjs'),asset('../src/world_prices.json')])
const [infraPanel,infraCode]=await Promise.all([asset('infrastructure.html'),asset('infrastructure.mjs')])
const [welcome,visitor]=await Promise.all([asset('welcome.html'),asset('welcome.mjs')])
const living=await asset('living.mjs')
const [roadmap,delivery,government]=await Promise.all(['government.html','delivery.mjs','government.mjs'].map(asset))
const localServices=await asset('../evidence/local-services.json')
const page=template.replace('<!-- GOVERNMENT -->',()=>roadmap).replace('/* GOVERNMENT */',()=>delivery.replace(/^export /gm,'')+'\n'+government.replace('/* LOCAL RECORDS */',()=>localServices)).replace('/* LIVING */',()=>living).replace(/<!-- WELCOME -->([\s\S]*?)<!-- END WELCOME -->/,(_,detail)=>welcome.replace('<!-- NATIONAL DETAIL -->',()=>detail)).replace('/* VISITOR */',()=>visitor).replace('<!-- INFRASTRUCTURE -->',()=>infraPanel).replace('/* INFRASTRUCTURE */',()=>infraCode).replace('<!-- WORLD -->',()=>worldPanel).replace('/* WORLD */',()=>worldCode).replace('/* WORLD PRICES */',()=>worldPrices).replace('<!-- DESTINATIONS -->',()=>panel).replace('/* JOURNEYS */',()=>journeys).replace('/* CHOICES */',()=>choices).replace('/* ATLAS CSS */',()=>style).replace('<!-- RIVER -->',()=>art).replace('/* NAVIGATION */',()=>navigation)
const {loadSolver}=await import(new URL("solver.mjs",base))
const worker=loadSolver.toString()+"\n"+await readFile(new URL("search.mjs",import.meta.url),"utf8")
const experiments=await readFile(new URL("experiments.mjs",import.meta.url),"utf8")
const networks=await readFile(new URL("networks.mjs",import.meta.url),"utf8")
const imports=await readFile(new URL('imports.mjs',import.meta.url),'utf8')
const progress=await readFile(new URL('progress.mjs',import.meta.url),'utf8')
const examples={}
for(const key of ['world','upgrade','rail_delivery','networks','local','sourcing','connected','everyday','visitors','horizons','creative','sharing','partners']){
    const spec=JSON.parse(await readFile(new URL('../experiments/'+key+'.json',import.meta.url)))
    examples[key]=spec.axes
}
const trade=await readFile(new URL('../src/supply_evidence.json',import.meta.url),'utf8')
const prepared=page.replace('/* SOURCES */',()=>trade).replace('/* NETWORKS */',()=>networks).replace('/* IMPORTS */',()=>imports).replace('/* PROGRESS */',()=>progress).replace('/* EXAMPLES */',()=>JSON.stringify(examples)).replace("/* EXPERIMENTS */",()=>experiments).replace("/* WORKER */",()=>JSON.stringify(worker)).replace('/* SOLVER */',()=>source.toString()).replace('/* CATALOGUE */',()=>JSON.stringify(embedded))
await writeFile(new URL('../native-preview.html',base),prepared)
