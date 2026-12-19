import {studyGrid,studyArchive} from './historical.mjs'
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
const archive=studyArchive(JSON.parse(gunzipSync(await readFile(process.argv[2]))))
const records=Object.entries(inventory)
assert.equal(records.length,51)
for(const [name,{rows,fields}] of records){
    assert.equal(archive[name].length,rows,name)
    assert.deepEqual(fingerprints(archive[name],fields),digests[name],name)
}
const solver=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
const book=solver.replay(solver.open(studyGrid(solver)).reference)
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
// Supply an auditable list alongside the per-field summary. Count missing
// instructions once, without treating them as a zero payment by the other side.
const differences=[['ledger','year','month','record','difference','field','study','rust','rust_minus_study']]
const describe=(name,row)=>[
    name,row.year,row.month??'',
    (identifiers[name.replace(/^programme_/,'')]??[]).map(k=>row[k]).join(' / ')
]
function unpaired(name,row,reason){
    const field=row.currency==='IQD'?'iqd_m':row.currency==='USD'?'usd_m':''
    const value=field?row[field]:''
    differences.push([...describe(name,row),reason,field,
        reason==='study only'?value:'',reason==='Rust only'?value:'',''])
}
let compared=0, unequal=0
const diagnostics={}
for(const [name,{fields}] of records){
    const original=archive[name], replay=book.national?.[name]??book[ledgerMap[name]??name]
    if(!Array.isArray(replay)){
        diagnostics[name]={absent:true}
        for(const row of original)unpaired(name,row,'study only')
        continue
    }
    const index=keyOf(name,fields)
    const expected=index(original), actual=index(replay)
    const missing=[...expected.keys()].filter(k=>!actual.has(k))
    const added=[...actual.keys()].filter(k=>!expected.has(k))
    const keys=[...expected.keys()].filter(k=>actual.has(k))
    for(const key of missing)unpaired(name,expected.get(key),'study only')
    for(const key of added)unpaired(name,actual.get(key),'Rust only')
    compared+=keys.length*fields.length
    const first={},counts={}, largest={}
    const align=keys.map(key=>actual.get(key))
    for(const key of keys){
        const a=expected.get(key),b=actual.get(key)
        for(const field of fields){
            const left=a[field],right=b[field]
            if(fieldToken(left,field)===fieldToken(right,field))continue
            const numeric=Number.isFinite(left)&&Number.isFinite(right)
            const delta=numeric?right-left:null
            unequal++
            differences.push([...describe(name,a),'value',field,left,right,delta??''])
            first[field]??={key:JSON.parse(key),study:left,native:right,delta,
                ...left===undefined?{missing:'study'}:right===undefined?{missing:'native'}:{}}
            counts[field]=(counts[field]??0)+1
            if(numeric && (!largest[field]||Math.abs(delta)>Math.abs(largest[field].delta)))
                largest[field]={key:JSON.parse(key),study:left,native:right,delta}
        }
    }
    // Preserve the reference register and the positive cash journal as
    // published. Classify unmatched instructions by payer, currency and
    // item to expose both real transfers and no-cash instructions.
    const breakdown=(index,unmatched)=>{
        const groups=new Map()
        let zero=0
        for(const key of unmatched){
            const {item,payer,recipient,currency,usd_m,iqd_m}=index.get(key)
            assert(Number.isFinite(usd_m)&&Number.isFinite(iqd_m))
            const id=JSON.stringify([item,payer,recipient,currency])
            let g=groups.get(id)
            if(!g){
                g={item,payer,recipient,currency,count:0,zero:0,amount_m:0}
                groups.set(id,g)
            }
            assert(['USD','IQD'].includes(currency))
            g.count++
            if(usd_m===0 && iqd_m===0){g.zero++;zero++}
            g.amount_m+=currency==='USD'?usd_m:iqd_m
        }
        return {zero,withValue:unmatched.length-zero,groups:[...groups.values()]}
    }
    const reordered=align.some((r,i)=>r!==replay[i]) && !missing.length && !added.length
    diagnostics[name]={matchedKeys:keys.length,missing:missing.length,additional:added.length,reordered,
        firstMissing:missing.length?JSON.parse(missing[0]):null,
        firstAdditional:added.length?JSON.parse(added[0]):null,first,counts,largest}
    if(name==='programme_transactions'){
        const studyOnly=breakdown(expected,missing)
        const nativeOnly=breakdown(actual,added)
        diagnostics[name].unmatchedInstructions={studyOnly,nativeOnly}
        // The study combines overseas sales fees with input costs. Compare
        // external outflows by month without treating payroll exchange as
        // a second sale or silently rewriting either journal.
        const months=new Map()
        for(const [side,rows] of [['study',original],['native',replay]]){
            for(const {year,month,item,payer,recipient,currency,usd_m} of rows){
                if(item!=='export costs' && item!=='overseas sales and support')continue
                assert(payer==='firms'&&recipient==='external'&&currency==='USD')
                assert(Number.isFinite(usd_m))
                const time=year*12+month
                if(!months.has(time))months.set(time,{year,month,study:0,native:0})
                months.get(time)[side]+=usd_m
            }
        }
        diagnostics[name].exportCostsUsdM=[...months.values()]
            .sort((a,b)=>a.year-b.year||a.month-b.month)
            .map(row=>({...row,delta:row.native-row.study}))
        console.log('Unmatched study instructions include',studyOnly.zero,'zero-value records and',
            studyOnly.withValue,'with value. Unmatched native payments total',nativeOnly.withValue,'records.')
    }
}
const cell=x=>{
    const s=x===null?'null':x===undefined?'missing':String(x)
    return /[",\r\n]/.test(s)?'"'+s.replaceAll('"','""')+'"':s
}
const csv=differences.map(row=>row.map(cell).join(',')).join('\n')+'\n'
await writeFile(new URL('../target/record-differences.csv',import.meta.url),csv)
console.log('Compared',compared,'fields by record identity.',unequal,'values differ and',
    differences.length-1-unequal,'records occur on one side only.')
await writeFile(new URL('../target/record-differences.json',import.meta.url),JSON.stringify(diagnostics,null,2)+'\n')
console.log('Verified the archived columns and inspected all',records.length,'ledgers by record identity. This diagnosis does not change the ordered release comparison.')
