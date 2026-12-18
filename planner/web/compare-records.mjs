// Test only. Diagnose the first difference in every column against an
// independently archived run. Never provide solved data to the Wasm module.
import assert from 'node:assert/strict'
import {readFile, writeFile} from 'node:fs/promises'
import {gunzipSync} from 'node:zlib'
import {fieldToken,fingerprints,ledgerMap} from './ledger-contract.mjs'
import {openSolver} from './solver.mjs'

assert(process.argv[2],'Pass the pinned national.json.gz')
const reference=async name=>JSON.parse(await readFile(new URL('../tests/reference/'+name,import.meta.url)))
const inventory=await reference('tables.json')
const digests=await reference('columns.json')
const archive=JSON.parse(gunzipSync(await readFile(process.argv[2])))
const records=Object.entries(inventory)
assert.equal(records.length,51)
for(const [name,{rows,fields}] of records){
    assert.equal(archive[name].length,rows,name)
    assert.deepEqual(fingerprints(archive[name],fields),digests[name],name)
}
const solver=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
const book=solver.replay(solver.open().reference)
const identifiers={
    construction:['id'],trade:['product'],uses:['category'],activities:['activity'],
    opportunities:['resource','category'],processors:['resource'],prices:['usd_basis'],
    regions:['area'],transactions:['item'],retirements:['id','buyer'],firms:['id'],
    applications:['id'],households:['group'],tasks:['task'],supply:['product'],
    statements:['group'],makers:['offer'],maker_sites:['place','asset','use'],
    transit_work:['book'],freight:['book'],gateway_lines:['product'],gateway_skills:['product'],
    gateway_works:['network'],regional_provision:['area'],market_work:['project','purpose'],
    buyer_orders:['buyer_id'],market_attribution:['buyer_id','channel'],market_plans:['project'],
    processor_invoices:['resource','channel','buyer'],visitor_routes:['route'],
    domestic_bids:['line'],machine_tools:['line'],automation:['task'],services:['activity'],
    necessities:['group','category']
}
const keyOf=(name,fields)=>{
    const ledger=name.replace(/^programme_/,'')
    const keys=['year',...fields.includes('month')?['month']:[],...identifiers[ledger]??[]]
    // The supply qualification book has one row per month in calendar
    // order but no explicit month. Number these within each year only.
    const positions=new Map()
    return rows=>{
        const map=new Map()
        positions.clear()
        for(const r of rows){
            const key=keys.map(k=>{assert(Object.hasOwn(r,k),name+' lacks '+k);return r[k]})
            if(ledger==='sourcing'){
                const month=(positions.get(r.year)??0)+1
                assert(month<=12)
                positions.set(r.year,month)
                key.push(month)
            }
            const id=JSON.stringify(key)
            assert(!map.has(id),'Ambiguous record '+name+' '+id)
            map.set(id,r)
        }
        return map
    }
}
const diagnostics={}
for(const [name,{fields}] of records){
    const original=archive[name], replay=book.national?.[name]??book[ledgerMap[name]??name]
    if(!Array.isArray(replay)){diagnostics[name]={absent:true};continue}
    const index=keyOf(name,fields)
    const expected=index(original), actual=index(replay)
    const missing=[...expected.keys()].filter(k=>!actual.has(k))
    const added=[...actual.keys()].filter(k=>!expected.has(k))
    const keys=[...expected.keys()].filter(k=>actual.has(k))
    const first={},counts={}, largest={}
    const align=keys.map(key=>actual.get(key))
    for(const key of keys){
        const a=expected.get(key),b=actual.get(key)
        for(const field of fields){
            const left=a[field],right=b[field]
            if(fieldToken(left,field)===fieldToken(right,field))continue
            const numeric=Number.isFinite(left)&&Number.isFinite(right)
            const delta=numeric?right-left:null
            first[field]??={key:JSON.parse(key),study:left,native:right,delta,
                ...left===undefined?{missing:'study'}:right===undefined?{missing:'native'}:{}}
            counts[field]=(counts[field]??0)+1
            if(numeric && (!largest[field]||Math.abs(delta)>Math.abs(largest[field].delta)))
                largest[field]={key:JSON.parse(key),study:left,native:right,delta}
        }
    }
    const reordered=align.some((r,i)=>r!==replay[i]) && !missing.length && !added.length
    diagnostics[name]={matchedKeys:keys.length,missing:missing.length,additional:added.length,reordered,
        firstMissing:missing.length?JSON.parse(missing[0]):null,
        firstAdditional:added.length?JSON.parse(added[0]):null,first,counts,largest}
}
await writeFile(new URL('../target/record-differences.json',import.meta.url),JSON.stringify(diagnostics,null,2)+'\n')
console.log('Verified the archived columns and inspected all',records.length,'ledgers by record identity. This diagnosis does not change the ordered release comparison.')
