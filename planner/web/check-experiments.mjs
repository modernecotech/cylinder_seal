// Compare the same user-defined choices in the native CLI and the Wasm solver.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtemp,readFile,rm} from 'node:fs/promises'
import {join} from 'node:path'
import {tmpdir} from 'node:os'
import {openSolver} from './solver.mjs'

const dir=await mkdtemp(join(tmpdir(),'iraq-experiments-'))
const wasm=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
const desktop='target/release/cylinder-plan'
try{
    for(const [name,count] of Object.entries({everyday:9,visitors:16,creative:9,connected:129})){
        const path='experiments/'+name+'.json'
        const study=JSON.parse(await readFile(path))
        const output=join(dir,name)
        execFileSync(desktop,['explore',path,output])
        const rows=(await readFile(join(output,'comparison.jsonl'),'utf8')).trim().split('\n').map(JSON.parse)
        assert.equal(rows.length,wasm.countCases(study))
        assert.equal(rows.length,count)
        assert(rows.every(r=>!r.error),name+' contains a failed calculation')
        for(const [i,row] of rows.entries()){
            const browser=wasm.evaluateCase(study,i)
            assert.deepEqual(Object.keys(browser),Object.keys(row))
            for(const [k,x] of Object.entries(browser)){
                if(typeof x==='number')assert(Math.abs(x-row[k])<1e-8+Math.abs(x)*1e-12,name+' case '+i+' '+k)
                else assert.deepEqual(row[k],x)
            }
        }
        const {grid,plan}=wasm.selectCase(study,rows.length-1)
        wasm.open(grid)
        const run=wasm.replay(plan)
        assert.equal(run.monthly.length,288)
        assert.equal(run.regional_provision.length,288*18)
        assert.equal(run.years.at(-1).exports_bn,rows.at(-1).exports_bn)
        if(name==='creative'){
            const sales=run.production.filter(r=>r.product==='Museum licences'&&r.receipts_bn>0)
            assert(sales.length&&sales[0].year>=2033)
            assert(run.public_services.some(r=>r.activity==='outdoor_theatre'&&r.delivered>0))
            assert(run.household_sales.some(r=>r.product==='Iraqi heritage exhibitions'&&r.domestic_units>0))
            const unstaffed=wasm.selectCase(study,6)
            assert.equal(unstaffed.grid.economy.portfolio.sectors[0].opening_mentors,0)
            wasm.open(unstaffed.grid)
            assert(wasm.replay(unstaffed.plan).production.filter(r=>r.product==='Museum licences').every(r=>r.receipts_bn===0))
        }
        if(name==='connected'){
            const variants=rows.slice(1)
            const outcomes=variants.map(({case:i,changes,...r})=>JSON.stringify(r))
            assert.equal(new Set(outcomes).size,128,'A selected national input no longer changes results')
            const gaps=variants.map(r=>r.wider_gap_months)
            const guide=await readFile(new URL('../EXPERIMENTS.md',import.meta.url),'utf8')
            assert(variants.every(r=>r.basic_gap_months===0))
            assert(guide.includes('from '+Math.min(...gaps)+' to '+Math.max(...gaps)+' months'))
        }
        if(name==='visitors'){
            const guide=await readFile(new URL('../EXPERIMENTS.md',import.meta.url),'utf8')
            const dollars=(value,digits=2)=>'$'+value.toLocaleString('en-US',{minimumFractionDigits:digits,maximumFractionDigits:digits})
            for(const index of [3,8,13,9]){
                const r=rows[index]
                const text=[r.visitor_trips_m.toFixed(2)+'m',dollars(r.service_exports_bn)+'bn',dollars(r.exports_bn)+'bn',
                    dollars(r.purchases_per_resident,0),r.wider_gap_months].join(' | ')
                assert(guide.includes('| '+text+' |'),'Stale visitor comparison '+index)
            }
            assert(rows[9].visitor_trips_m>rows[8].visitor_trips_m)
            assert(rows[9].exports_bn<rows[8].exports_bn)
            assert.equal(rows[8].visitor_trips_m,rows[13].visitor_trips_m)
        }
    }
    console.log('Native and Wasm national experiments agree across 163 runs and the selected replays.')
}finally{
    await rm(dir,{recursive:true,force:true})
}
