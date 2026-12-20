// Run complete national response comparisons before either publication route.
// With the desktop binary, also compare the entire JSON tree field by field.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import {decisionYearsCsv} from './delivery.mjs'
import {openSolver} from './solver.mjs'

const root=fileURLToPath(new URL('../',import.meta.url))
const solver=await openSolver(name=>readFileSync(join(root,'target/browser',name)))
const {reference,grid}=solver.open()
const original=solver.score(reference)
const guide=readFileSync(join(root,'DECISIONS.md'),'utf8')
const temp=mkdtempSync(join(tmpdir(),'national-decisions-'))
const near=(a,b,path)=>assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-6+1e-12*Math.abs(b),path+' '+a+' vs '+b)
function same(a,b,path){
    if(typeof a==='number')return near(a,b,path)
    if(a===null||typeof a!=='object')return assert.equal(a,b,path)
    assert.equal(Array.isArray(a),Array.isArray(b),path)
    assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort(),path)
    for(const k in a)same(a[k],b[k],path+'.'+k)
}
const all=process.argv.includes('--native')
const cases=['selected','combined','buyers','oil','projects','unfinanced','no_earmark']
const exportIndex=process.argv.indexOf('--csv')
const output=[]
function collect(name,book){
    if(exportIndex<0)return
    const [header,...rows]=decisionYearsCsv(book).trimEnd().split('\n')
    if(!output.length)output.push('case,'+header)
    assert.equal(output[0],'case,'+header)
    output.push(...rows.map(s=>name+','+s))
}
try{
    for(const stress of cases){
        const study={stress}
        const book=solver.decide(reference,study)
        collect(stress,book)
        const {trials,register}=book
        assert.equal(trials.length,16)
        assert.equal(decisionYearsCsv(book).trim().split('\n').length,385)
        assert.equal(register.area_ids.length,18)
        assert.equal(register.outcomes.length,0)
        for(const [i,t] of trials.entries()){
            assert.equal(t.code,i)
            const m=t.measures,years=t.years
            assert.equal(years.length,24)
            const sum=k=>years.reduce((n,y)=>n+y[k],0)
            assert.equal(sum('basic_misses'),m.missed)
            assert.equal(sum('wider_misses'),m.wider)
            near(sum('unfunded_inputs_m'),m.unfunded_inputs_m,'unfunded imports')
            near(sum('emergency_m'),m.emergency_m,'emergency draws')
            // The public table is a selection from the complete comparisons.
            if(([0,2,8].includes(i)&&stress==='selected')||i===0||
                (i===1&&['oil','combined'].includes(stress))||(i===8&&stress==='buyers')||
                (i===4&&stress==='no_earmark')){
                const numbers=[i,m.missed,m.wider,m.arrears_months,sum('equipment_m'),m.emergency_m,m.debt_left_m]
                const row='| '+stress+' | '+numbers.map(n=>Math.round(n).toLocaleString('en-US')).join(' | ')+' |'
                assert(guide.includes(row),'Refresh DECISIONS.md '+row)
            }
            const s=t.closing_schedule
            near(s.if_arrears_paid.reduce((v,d)=>v+d.principal_m,s.overdue_principal_m),m.debt_left_m,'outstanding principal')
            for(const y of years){
                assert.equal(y.products.length,72)
                assert.equal(y.missing_standards.length,8)
                assert.equal(y.supported_usd,0)
                assert(y.actions.some(a=>a.owner==='Planning'))
                if(y.unfunded_inputs_m>1e-6)assert(y.actions.some(a=>a.need==='Unfunded basic inputs'))
            }
            const e=t.grid.economy
            assert.equal(e.make_local.resident_first,i<8?grid.economy.make_local.resident_first:!grid.economy.make_local.resident_first)
            if(stress==='combined'||stress==='unfinanced')assert.equal(sum('equipment_m')+sum('emergency_m'),0)
            if(stress==='oil'||stress==='combined'){
                const {crude,preliminary}=JSON.parse(readFileSync(join(root,'opening/records.json')))
                const ratio=(preliminary.cells.B11+preliminary.cells.H11)/(crude.cells.W10+crude.cells.X10)
                near(e.oil_fraction,grid.economy.oil_fraction*ratio,'dated oil stress')
            }
        }
        const a=trials[0].measures
        if(stress==='selected'){
            assert.equal(a.missed,original.basic)
            assert.equal(a.wider,original.wider)
            assert.equal(Math.round(a.homes_short_years),6867795)
            assert.equal(Math.round(trials[2].measures.homes_short_years),6555674)
        }
        if(stress==='combined'){
            assert.equal(trials[0].first_miss,'2039-01')
            assert.equal(trials[1].first_miss,'2039-04')
            assert.equal(a.missed,144)
            assert.equal(trials[1].measures.missed,141)
        }
        if(stress==='buyers'){
            assert.equal(a.missed,0)
            assert.equal(a.wider,273)
            near(a.emergency_m,0,stress)
            assert.equal(trials[8].measures.missed,0)
            assert.equal(trials[8].measures.wider,271)
        }
        if(stress==='no_earmark'){
            const shortYears=t=>t.years.filter(y=>y.unstaffed_output_m>1e-6).length
            assert.equal(shortYears(trials[0]),21)
            assert.equal(shortYears(trials[4]),10)
            assert.equal(trials[4].measures.wider,277)
        }
        assert.deepEqual(solver.score(reference),original,'comparison mutated main plan')
        if(all){
            const spec=join(temp,stress+'-study.json'),result=join(temp,stress+'.json')
            writeFileSync(spec,JSON.stringify(study))
            execFileSync('target/release/cylinder-plan',['decide',result,'--study',spec],{cwd:root})
            same(book,JSON.parse(readFileSync(result)),stress)
        }
        console.log(stress,'· 16 full national responses ·',all?'Rust and Wasm agree':'Wasm verified')
    }
    const scenarios=[
        ['recovery',{}],['parts',{domestic_inputs_share:.02}],['buyers',{no_new_buyers:true}],
        ['power',{documented_power:true}],['stack',{domestic_inputs_share:.02,no_new_buyers:true,documented_power:true}],
        ['selected',{}]
    ]
    for(const [tag,edits] of scenarios){
        const study={stress:tag==='selected'?'selected':'combined',continuity:{import_fallback:.25,works_share:.5,works_from:2031,...edits}}
        const book=solver.decide(reference,study)
        assert.equal(book.trials.length,16)
        collect('continuity_'+tag,book)
        const [header,...rows]=decisionYearsCsv(book).trim().split('\n')
        assert.equal(rows.length,384)
        const value=(i,k)=>Number(rows[24*i].split(',')[header.split(',').indexOf(k)])
        for(const [i,t] of book.trials.entries()){
            assert.equal(t.code,i)
            const m=t.measures,e=t.grid.economy,end=t.years.at(-1)
            assert.equal(t.years.length,24)
            assert.equal(value(i,'continuity'),1)
            assert.equal(value(i,'protect_inputs'),0)
            assert.equal(value(i,'import_fallback_bp'),i&1?2500:8500)
            assert.equal(value(i,'allocation_start'),i&2?2031:2034)
            assert.equal(value(i,'works_fulfilled_bp'),i&4?5000:9500)
            assert.equal(value(i,'domestic_inputs_bp'),edits.domestic_inputs_share?200:0)
            assert.equal(e.make_local.resident_first,!!(i&8))
            assert.equal(e.evidence.require_grid_projects,!!edits.documented_power)
            assert.equal(e.new_orders_factor,edits.no_new_buyers?0:grid.economy.new_orders_factor)
            for(const [measure,annual] of [['missed','basic_misses'],['wider','wider_misses'],['arrears_months','arrears_months'],['goods','local_quantity_misses']]){
                assert.equal(m[measure],t.years.reduce((n,y)=>n+y[annual],0))
            }
            for(const y of t.years){
                assert(y.fx_m>=-1e-6 && y.deferred_upkeep_m>=-1e-6 && y.programme_operations_m>=-1e-6)
                if(tag!=='selected')assert.equal(y.emergency_m+y.equipment_m,0)
            }
            if(i===15||(tag==='recovery'&&[0,1,7,9,13,14].includes(i))){
                const values=[i,m.missed,m.wider,m.arrears_months,m.unfunded_inputs_m,end.homes_missing]
                const row='| '+tag+' | '+values.map(v=>Math.round(v).toLocaleString('en-US')).join(' | ')+' |'
                assert(guide.includes(row),'Refresh DECISIONS.md '+row)
            }
        }
        if(all){
            const spec=join(temp,'continuity.json'),out=join(temp,'results-'+tag+'.json')
            writeFileSync(spec,JSON.stringify(study))
            execFileSync('target/release/cylinder-plan',['decide',out,'--study',spec],{cwd:root})
            same(book,JSON.parse(readFileSync(out)),'continuity.'+tag)
        }
        assert.deepEqual(solver.score(reference),original)
        console.log(tag,'· 16 continuity responses ·',all?'Rust and Wasm agree':'Wasm verified')
    }
    assert.throws(()=>solver.decide(reference,{register:{rules:{standards:[{}]}}}))
    if(exportIndex>=0){
        assert.equal(output.length,1+(cases.length+scenarios.length)*16*24)
        writeFileSync(process.argv[exportIndex+1],output.join('\n')+'\n')
    }
}finally{rmSync(temp,{recursive:true,force:true})}
