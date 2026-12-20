// Refresh only on request. The solver reads a reviewed, versioned snapshot.
import {readFileSync,writeFileSync,existsSync,mkdirSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
import {join} from 'node:path'
import {setTimeout as wait} from 'node:timers/promises'
import assert from 'node:assert/strict'
const root=process.argv[2]
assert(root,'Pass a fresh source cache directory')
mkdirSync(root,{recursive:true})
const names={50:'Bangladesh',156:'China',251:'France',276:'Germany',380:'Italy',699:'India',724:'Spain',792:'Türkiye',842:'United States'}
let next=0
async function rows(file,query,hs){
 const path=join(root,file+'.json')
 if(!existsSync(path)){
    await wait(Math.max(0,next-Date.now()))
    const url='https://comtradeapi.un.org/public/v1/preview/C/A/HS?'+query+'&partner2Code=0&cmdCode='+hs+'&customsCode=C00&motCode=0&maxRecords=500'
    writeFileSync(path,execFileSync('curl',['-fsSL','--retry','3','--retry-delay','35','--max-time','90',url]))
    next=Date.now()+28000
 }
 const {data,count}=JSON.parse(readFileSync(path))
 assert(count>0&&count<500&&count===data.length)
 const seen=new Set()
 for(const r of data){
    const id=[r.reporterCode,r.partnerCode,r.cmdCode].join('/')
    assert(!seen.has(id)&&hs.split(',').includes(r.cmdCode)&&r.motCode===0&&r.customsCode==='C00'&&r.partner2Code===0)
    seen.add(id)
    if(file==='iraq')assert(r.reporterCode===368&&r.partnerCode===0&&r.flowCode==='M'&&r.period==='2024')
    else if(file.startsWith('uk'))assert(r.reporterCode===826&&r.flowCode==='M'&&r.period==='2025'&&r.primaryValue===r.cifvalue)
    else assert(r.partnerCode===784&&r.flowCode==='X'&&r.period==='2025'&&r.primaryValue===r.fobvalue)
 }
 return data
}
const iraq=await rows('iraq','period=2024&reporterCode=368&flowCode=M&partnerCode=0','610910,611020,330300,330410,330420,330491,3304,33,61,62')
const uk=[],gulf=[]
for(const hs of ['610910,611020','330300,330410','330420,330491'])
 uk.push(...await rows('uk-'+hs.slice(0,6),'period=2025&reporterCode=826&flowCode=M',hs))
for(const hs of ['610910,611020,330300','330410,330420,330491'])
 gulf.push(...await rows('gulf-'+hs.slice(0,6),'period=2025&flowCode=X&partnerCode=784',hs))
const output=iraq.filter(r=>r.cmdCode.length===6).map(row=>{
 const hs=row.cmdCode,article=hs.startsWith('6')
 const ranked=list=>list.filter(r=>r.cmdCode===hs&&r.partnerCode>0).sort((a,b)=>b.primaryValue-a.primaryValue)
 const leaders=ranked(uk).slice(0,3).map(r=>{
   assert(names[r.partnerCode]&&r.qtyUnitCode===(article?5:8)&&r.qty>0)
   return {origin:names[r.partnerCode],usd:Math.round(r.primaryValue),quantity:r.qty,estimated:r.isQtyEstimated}
 })
 const mirror=ranked(gulf)
 assert(mirror.length>0&&names[mirror[0].reporterCode]&&leaders.length===3)
 return {hs,unit:article?'article':'kg',iraq_usd:row.cifvalue,uk_usd:Math.round(uk.find(r=>r.cmdCode===hs&&!r.partnerCode).primaryValue),
    leaders,uae_origin:names[mirror[0].reporterCode],uae_usd:Math.round(mirror[0].primaryValue)}
})
assert.equal(output.length,6)
console.log(JSON.stringify(output.sort((a,b)=>b.hs.localeCompare(a.hs)),null,2))
