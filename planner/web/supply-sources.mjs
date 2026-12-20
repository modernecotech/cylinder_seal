// Optional refresh. Read public workbooks and partner declarations outside the solver.
// node web/supply-sources.mjs /path/to/cache > src/supply_evidence.json
import {readFileSync, existsSync, mkdirSync, writeFileSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {join} from 'node:path'
import {setTimeout as wait} from 'node:timers/promises'
import assert from 'node:assert/strict'

const root=process.argv[2]
assert(root,'Supply a cache for the source files')
mkdirSync(root,{recursive:true})
let next=0
async function fetchFile(name,url){
    const file=join(root,name)
    if(!existsSync(file)){
        if(name.endsWith('.json')){
            await wait(Math.max(0,next-Date.now()))
            next=Date.now()+28000
        }
        const bytes=execFileSync('curl',['-fsSL','--retry','3','--retry-delay','40','--max-time','90',url])
        if(bytes.length===0)throw Error(name)
        writeFileSync(file,bytes)
    }
    return file
}
// CBI XLSX files, numeric cells only. Headers and row meanings are checked
// against the published figures before refreshing the evidence snapshot.
async function sheet(id,index){
    const file=await fetchFile(id+'.xlsx','https://cbi.iq/static/uploads/up/file-'+id+'.xlsx')
    const xml=execFileSync('unzip',['-p',file,'xl/worksheets/sheet'+index+'.xml'],{encoding:'utf8'})
    const cells=new Map()
    for(const [,ref,attrs,body] of xml.replace(/<c [^>]*\/>/g,'').matchAll(/<c r="([A-Z]+\d+)"([^>]*)>(.*?)<\/c>/gs)){
        const match=body.match(/<v>(.*?)<\/v>/s)
        if(!match||attrs.includes('t="s"'))continue
        cells.set(ref,Number(match[1]))
    }
    return ref=>{
        const value=cells.get(ref)
        assert(Number.isFinite(value),id+' '+ref)
        return Math.round(value*10)/10
    }
}
const external=await sheet('179429824938570',1)
const q=await sheet('179628158473936',1)
const a=await sheet('174851354846202',5)
const b=await sheet('178108037037889',5)
const periods=[['2024',a,19,'B','C','V'],['2025',b,18,'B','C','AA'],['2026 Q1',q,18,'B','C','AB'],['2026 Q2',q,18,'H','I','AC']]
const cbi=periods.map(([period,cell,i,col,cifCol,ref])=>{
    const cif=cell(cifCol+i),fob=cell(col+i),services=cell(col+(i+13)),travel=external(ref+31)
    assert.equal(fob,external(ref+14))
    assert.equal(services,external(ref+30))
    const privateConsumer=cell(col+(i+8)),privateCapital=cell(col+(i+9)),government=cell(col+(i+1))
    assert(Math.abs(privateCapital+privateConsumer+government-fob)<0.2)
    assert(travel<=services&&fob<cif)
    return {period,cif,fob,services,travel,privateConsumer,privateCapital,government}
})
assert.deepEqual(cbi.map(r=>r.cif),[87410,84179.8,10266.4,16258.6])
const groups=['8703,8704','8701,8705,8432','8433,8716,8429','8415,8502,8708','3004,1006,9403']
const api='https://comtradeapi.un.org/public/v1/preview/C/A/HS?'
async function load(name,url){
    const result=JSON.parse(readFileSync(await fetchFile(name,url)))
    assert(result.count>0&&result.count===result.data.length&&result.count<500)
    const seen=new Set()
    for(const r of result.data){
        const id=r.cmdCode+' '+r.reporterCode
        assert(!seen.has(id)&&r.partner2Code===0&&r.motCode===0&&r.customsCode==='C00')
        seen.add(id)
    }
    return result.data
}
const source=await load('2024-M.json',api+'period=2024&reporterCode=368&flowCode=M&partnerCode=0&partner2Code=0&cmdCode=8701,8703,8704,8705,8716,8432,8433,8415,870120,870190,870191,870192,870193,870194,870195,870121,870129,8702,8708,8429,3004,1006,9403,8502&customsCode=C00&motCode=0&maxRecords=500')
const data=[]
for (const year of [2024,2025]){
    for(const group of groups){
        const rows=await load('w-'+year+'-'+group.slice(0,4)+'.json',api+'period='+year+'&flowCode=X&partnerCode=368&partner2Code=0&cmdCode='+group+'&customsCode=C00&motCode=0&maxRecords=500')
        for (const r of rows){
            assert(r.partnerCode===368&&r.flowCode==='X'&&r.period===String(year)&&r.reporterCode>0&&r.reporterCode!==368)
            assert(group.split(',').includes(r.cmdCode)&&r.fobvalue===r.primaryValue&&Number.isFinite(r.fobvalue)&&r.fobvalue>=0)
        }
        data.push(...rows)
    }
}
const total=rows=>Math.round(rows.reduce((s,r)=>s+r.fobvalue,0))
const goods=groups.flatMap(g=>g.split(',')).map(hs=>{
    const r=source.find(row=>row.cmdCode===hs)
    assert(r?.reporterCode===368&&r.period==='2024'&&r.partnerCode===0&&r.flowCode==='M'&&r.classificationCode==='H5'&&Number.isSafeInteger(r.cifvalue))
    const reported=year=>data.filter(v=>v.cmdCode===hs&&v.period===year)
    const x=reported('2024'),y=reported('2025')
    assert(x.length&&y.length)
    const common=x.filter(i=>y.some(j=>j.reporterCode===i.reporterCode))
    const leaders=y.sort((a,b)=>b.fobvalue-a.fobvalue).slice(0,2).map(v=>[v.reporterCode,Math.round(v.fobvalue)])
    return {hs,iraq:r.cifvalue,units:r.qty>0&&!r.isQtyEstimated&&r.qtyUnitCode===5?r.qty:null,
        exports24:total(x),n24:x.length,exports25:total(y),n25:y.length,
        common:common.length,same24:total(common),same25:total(y.filter(i=>common.some(j=>i.reporterCode===j.reporterCode))),leaders}
})
console.log(JSON.stringify({cbi,goods},null,2))
