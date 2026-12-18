// Test harness only. Expected outputs never enter the planner or its input catalogue.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {fingerprints} from './ledger-contract.mjs'
import {openSolver} from './solver.mjs'
const path = new URL('../target/browser/',import.meta.url)
const bytes = name => readFile(new URL(name,path))
const reference = name => readFile(new URL('../tests/reference/'+name,import.meta.url),'utf8')
const wasm = new WebAssembly.Module(await bytes('solver.wasm'))
assert.deepEqual(WebAssembly.Module.imports(wasm),[])
const solver = await openSolver(bytes)
const info = solver.open()
const {reference:id,grid} = info
assert.equal(info.areas.length,18)
assert.equal(info.choices,1048576)
assert.equal(solver.verify().verified,32)
const base = solver.replay(id)
assert.deepEqual(base.score,solver.score(id))
assert.equal(base.monthly.length,288)
assert.equal(base.regional_provision.length,5184)
assert.equal(base.household_deliveries.length,2880)
assert.equal(base.production.length,2880)
assert.equal(base.transition_support.length,288)
assert.equal(base.personal_fx.length,288)
assert.equal(base.treasury.length,288)
assert.equal(base.public_services.length,94*24)
assert.equal(base.tasks.length,7*24)
assert.equal(base.cash_checks.length,288)
assert.equal(new Set(base.transactions.map(t=>t.transaction_id)).size,base.transactions.length)
assert.ok(base.transactions.length>0 && base.transactions.every(t=>t.usd_m>0))
assert.equal(base.monthly[0].opening_wallet_m,3200)
assert.ok(Math.abs(base.treasury[0].debt_m-130185.69421878582)<1e-7)
const [fxHead,...fxRows]=(await reference('personal-fx.csv')).trim().split(/\r?\n/)
assert.equal(fxRows.length,288)
for(const [i,observed] of fxRows.entries()){
    const values=observed.split(',')
    for(const [j,field] of fxHead.split(',').entries()){
        const n=Number(values[j])
        assert(Math.abs(base.personal_fx[i][field]-n)<1e-7+1e-12*Math.abs(n),field+' at '+i)
    }
}
assert.throws(()=>solver.replay(info.choices))
assert.throws(()=>solver.block(1))
assert.throws(()=>solver.block(0,[1,1]))
assert.throws(()=>solver.frontier([]))
assert.equal(solver.block(0,[1,3]).completed,2)
assert.throws(()=>solver.block(1,[2,4]))
for(let i=1;i<info.stresses;i++){
    const result=solver.block(i,[1,3])
    if(i===info.stresses-1)assert.deepEqual(result.policies.map(p=>p.policy),[1,2])
}
for(const [setting,value] of Object.entries({new_orders_factor:0.34, imported_price:1.3,
      automation_efficiency:0.8,oil_fraction:0.33,equipment_financed:0})) {
    solver.open({...grid,economy:{...grid.economy,[setting]:value}})
    assert.notEqual(solver.score(id).household_bn,base.score.household_bn,setting)
}
assert.throws(()=>solver.open({...grid,economy:{...grid.economy,unknown:0}}))
solver.open(grid)
for (const [index] of info.cases.entries()) {
    solver.shock(index)
    assert.equal(solver.verify().verified,32)
}
solver.open(grid)
const expected = (await reference('annual.csv')).trim().split(/\r?\n/).slice(1)
const plans = new Map()
const keys = new Set()
const fields = new Map()
const differences=['pathway,year,field,national,native,absolute_difference']
for (const line of expected){
    const [p,y,field,raw] = line.split(',')
    const key = [p,y,field].join('/')
    assert(!keys.has(key))
    keys.add(key)
    if(!plans.has(p)) plans.set(p,solver.replay(id-31+Number(p)).years)
    const actual=plans.get(p)[Number(y)-2027][field]
    assert(Number.isFinite(actual),key)
    const delta=Math.abs(actual-Number(raw))
    const row=fields.get(field) ?? {matched:0,total:0,largestDifference:0}
    row.total++
    if(delta<=1e-7+Math.abs(Number(raw))*1e-12) row.matched++
    else differences.push([p,y,field,raw,actual,delta].join(','))
    row.largestDifference = Math.max(row.largestDifference,delta)
    fields.set(field,row)
}
assert.equal(plans.size,32)
assert.equal(keys.size,9216)
assert.equal(fields.size,12)
for (const row of fields.values()) assert.equal(row.total,768)
const inventory=JSON.parse(await reference('tables.json'))
assert.equal(Object.keys(inventory).length,51)
const digests=JSON.parse(await reference('columns.json'))
assert.deepEqual(Object.keys(digests),Object.keys(inventory))
const tables=[]
const changed=[]
const available=Object.fromEntries(Object.entries(base).filter(([,v])=>Array.isArray(v)).map(([name,rows])=>[name,rows.length]))
const ledgerMap={programme_foreign_account:'foreign_account',programme_domestic_account:'domestic_account',national:'years',programme_monthly:'monthly',programme_gateway_lines:'production',
    programme_attainment:'services',programme_services:'public_services',programme_tasks:'tasks',programme_transactions:'transactions',programme_transition_support:'transition_support',
    programme_personal_fx:'personal_fx',programme_regional_provision:'regional_provision',
    programme_funding:'industrial_funding',programme_necessities:'household_deliveries'}
const coverage={}
for(const [name,expected] of Object.entries(inventory)){
    const rows=base.national?.[name]??base[ledgerMap[name]??name]
    const keys=new Set((rows??[]).flatMap(r=>Object.keys(r)))
    coverage[name]={expected:expected.rows,available:rows?.length??null,missingFields:expected.fields.filter(k=>!keys.has(k))}
    assert.deepEqual(Object.keys(digests[name]),expected.fields)
    if(rows?.length===expected.rows && !coverage[name].missingFields.length) {
        const actual=fingerprints(rows,expected.fields)
        const failed=expected.fields.filter(k=>actual[k]!==digests[name][k])
        coverage[name].changedColumns=failed
        if(failed.length) changed.push(name)
    }
    if (!Array.isArray(rows) || rows.length!==expected.rows ||
        coverage[name].missingFields.length) tables.push(name)
}
const matches=Array.from(fields.values()).reduce((s,v)=>s+v.matched,0)
const report={available,coverage,records:keys.size,matches,fields:Object.fromEntries(fields),missingOrIncomplete:tables,differentValues:changed,
    referencePlan:id,releaseReady:matches===keys.size&&tables.length===0&&changed.length===0}
await writeFile(new URL('../national-differences.csv',path),differences.join('\n')+'\n')
await writeFile(new URL('../native-check.json',path),JSON.stringify(report,null,2)+'\n')
console.log('Wasm verified all 32 configurations across nine stresses, plus custom inputs.')
console.log(matches,'of',keys.size,'national values matched.',tables.length,'of 51 national tables have missing records or fields.')
console.log(changed.length,'additional ledgers differ in content.')
if(process.argv.includes('--release') && !report.releaseReady) {
    throw new Error('Publication blocked. Inspect target/native-check.json for the outstanding national differences.')
}
