// Read the actual published Parquet data via the planner's embedded SQL engine.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {readFileSync,mkdtempSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {resolve,join} from 'node:path'
const [exe,root]=process.argv.slice(2).map(x=>resolve(x))
const read = file => readFileSync(file,'utf8')
const run = args =>execFileSync(exe,args,{encoding:'utf8',maxBuffer:32*1024*1024})
// Only numeric columns and Boolean flags are projected.
function numeric(text){
    const [header,...rows]=text.trim().split(/\r?\n/)
    const names=header.split(',')
    return rows.map(line=>Object.fromEntries(line.split(',').map((value,i)=>[names[i],value])))
}
const sql=q=>numeric(run(['sql','--results',root,q]))
const receipt=JSON.parse(read(join(root,'receipt.json')))
const [c]=sql('SELECT count(*) n,count(distinct id) ids,min(id) first_id,max(id) last_id,sum(cash_and_basic_pass) passed,min(health_years_m) health,min(completed_m) completed,min(unassigned_bn) unassigned FROM scenarios')
assert.equal(+c.n,1048576)
assert.equal(+c.ids,1048576)
assert.equal(+c.first_id,0)
assert.equal(+c.last_id,1048575)
assert.equal(+c.passed,receipt.feasible)
for (const field of ['health','completed','unassigned']) assert(+c[field]>=0)
const policies=sql('SELECT policy,min(hdi) low,avg(hdi) average,min(cash_and_basic_pass) cleared,min(household_bn) household_bn,min(net_fx_bn) net_fx_bn,min(min_fx_bn) min_fx_bn,max(wider_gaps) wider_gaps,count(distinct stress) stresses FROM scenarios GROUP BY policy ORDER BY policy')
const summary=numeric(read(join(root,'policies.csv')))
const frontier=numeric(read(join(root,'frontier.csv')))
assert.equal(frontier.length,receipt.frontier)
assert.equal(summary.length,8192)
assert.equal(policies.length,8192)
const close=(a,b)=>assert(Math.abs(a-b)<1e-8+Math.abs(a)*1e-12,[a,b])
for(const [i,p] of policies.entries()){
    assert.equal(+p.stresses,128)
    for(const key of ['policy','household_bn','net_fx_bn','min_fx_bn','wider_gaps'])close(p[key],summary[i][key])
    assert.equal(summary[i].pass==='true',p.cleared==='1')
}
for(const r of frontier){
    const p=policies[+r.policy]
    assert.equal(p.cleared,'1')
    close(r.worst_hdi,p.low)
    close(r.mean_hdi,p.average)
}
const dir=mkdtempSync(join(tmpdir(),'national-'))
try{
    for(const n of new Set([0,2048,991487,1048575,+frontier[0].weakest_case,991423])){
        const out=join(dir,String(n))
        run(['--grid',join(root,'grid.json'),'replay',String(n),out])
        const score=JSON.parse(read(join(out,'score.json')))
        const [row]=sql('select * from scenarios where id='+n)
        for(const key of ['hdi','net_fx_bn','min_fx_bn','completed_m','health_years_m','logistics_bn','household_bn','exports_bn','deferred_capital_bn','peak_arrears_bn','service_fx_gap_bn'])close(score[key],row[key])
        const months=numeric(read(join(out,'settlement.csv')))
        assert.equal(months.length,288)
        close(Math.min(...months.map(r=>+r.closing_fx_m))/1000,score.min_fx_bn)
    }
}finally{rmSync(dir,{recursive:true,force:true})}
console.log('Verified all scenario IDs, 8192 policies,',frontier.length,'frontier entries and six replays')
