import {studyGrid} from './historical.mjs'
// Test harness only. Expected outputs never enter the planner or its input catalogue.
import {readFile,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import {decision,ledgerReview} from './release.mjs'
import {comparison} from './report.mjs'
import {trace} from './ledger-calendar.mjs'
import {fingerprints,ledgerMap} from './ledger-contract.mjs'
import {openSolver} from './solver.mjs'
const path = new URL('../target/browser/',import.meta.url)
const bytes = name => readFile(new URL(name,path))
const reference = name => readFile(new URL('../tests/reference/'+name,import.meta.url),'utf8')
const wasm = new WebAssembly.Module(await bytes('solver.wasm'))
assert.deepEqual(WebAssembly.Module.imports(wasm),[])
const solver = await openSolver(bytes)
// Freeze the historical replication. Also audit all 32 current paths.
assert.equal(solver.open().grid.economy.replicate_study,false)
assert.equal(solver.verify().verified,32)
const original=studyGrid(solver)
const info = solver.open(original)
const {reference:id,grid} = info
assert.equal(info.areas.length,18)
assert.equal(info.choices,1048576)
assert.equal(solver.verify().verified,32)
const base = solver.replay(id)
assert.deepEqual(base.score,solver.score(id))
assert.equal(base.monthly.length,288)
assert.equal(base.trade.length,25*72)
assert.equal(base.programme_annual.length,24)
assert.equal(base.national_accounts.length,25)
assert.equal(base.national_accounts[0].year,2026)
assert(!Object.hasOwn(base.national_accounts[0],'issued_bn'))
for(const [i,r] of base.national_accounts.slice(1).entries()){
    assert.equal(r.year,base.years[i].year)
    assert.equal(r.hdi_programme,base.attainment[i].hdi)
    assert.equal(r.issue_stock_bn,base.monthly[12*i+11].issue_stock_m/1000)
    assert(Math.abs(r.recorded_h_per_adult-r.paid_h_per_adult-r.voluntary_h_per_adult)<1e-6)
}
assert.equal(base.regional_provision.length,5184)
assert.equal(base.household_deliveries.length,2880)
assert.equal(base.necessities.length,2304)
assert.equal(base.power_stations.length,24)
assert.equal(base.visitor_routes.length,216)
assert.equal(base.freight.length,144)
assert.equal(base.equipment.length,24)
assert.equal(base.transit_work.length,144)
assert.equal(base.production.length,87*24)
assert.equal(base.domestic_bids.length,15*24)
assert.equal(base.machine_tools.length,6*24)
assert.equal(base.programme_regions.length,18*24)
assert.equal(base.statements.length,288*4)
assert.equal(base.households.length,24*4)
assert.equal(base.makers.length,6*24)
assert.equal(base.maker_sites.length,938)
assert.equal(base.gateway_lines.length,72*24)
assert.equal(base.gateway_skills.length,72*24)
assert.equal(base.transition_support.length,288)
assert.equal(base.personal_fx.length,288)
assert.equal(base.treasury.length,288)
assert.equal(base.public_services.length,94*24)
assert.equal(base.tasks.length,7*24)
assert.equal(base.automation.length,12*24)
assert.equal(base.sourcing.length,288)
assert.equal(base.worker_roles.length,288)
assert(Math.abs(base.years[2].retrofit_bn-10.138390596123914)<1e-8)
assert(Math.abs(base.transition_support[36].paid_m-1672.715740929356)<1e-6)
assert(Math.abs(base.power_stations[2].requested_mw-30630.868249730585)<1e-4)
assert(base.trade.some(r=>r.commissioning_ratio>1 && r.prospective_bn>0))
for (const r of base.trade) {
    if(r.commissioning_ratio>1)assert.equal(r.investment_bn,0,r.product)
    assert(r.bids_bn<=r.reached_bn+1e-8 && r.won_bn<=r.bids_bn+1e-8)
}
for (const y of base.years) {
    const rebate=base.households.filter(r=>r.year===y.year).reduce((v,r)=>v+r.rebate_m,0)
    assert(Math.abs(rebate-y.food_rebate_bn*1000)<1e-6)
}
assert.equal(base.resident_provision.length,288)
assert.equal(base.cash_checks.length,288)
assert.equal(base.utilities.length,288)
assert.equal(new Set(base.transactions.map(t=>t.transaction_id)).size,base.transactions.length)
assert.ok(base.transactions.length>0 && base.transactions.every(t=>t.usd_m>0))
assert.equal(base.monthly[0].opening_wallet_m,3200)
assert.ok(Math.abs(base.treasury[0].debt_m-130185.69421878582)<1e-7)
const [exportHead,...exportRows]=(await reference('opening-exporter.csv')).trim().split(/\r?\n/)
const exportFields=exportHead.split(',')
assert.equal(exportRows.length,12)
assert.equal(exportFields.length,32)
for(const [i,row] of exportRows.entries()){
    const values=row.split(',')
    assert.equal(values.length,exportFields.length)
    for(const [j,name] of exportFields.entries()){
        const n=Number(values[j])
        assert(Math.abs(base.foreign_account[i][name]-n)<1e-7+1e-12*Math.abs(n),name+' at '+i)
    }
}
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
solver.open({...grid,economy:{...grid.economy,opening_fte_m:0,care_take_up:0}})
const idle=solver.replay(id).monthly[0]
assert.equal(idle.private_earnings_m,0)
assert.equal(idle.export_payroll_exchange_m,0)
assert(idle.current_issue_m>0 && idle.seller_other_fx_m>0)
// These two ledgers are empty in the reference. Exercise real, nonzero
// transactions in a national run, then remove access to borrowing.
{
    const edited=structuredClone(grid)
    edited.economy.wallet_choice='decline'
    edited.economy.grid_finance={
        request_m:15,grant_share:0.4,grant_line_m:200,loan_line_m:300,depreciation:0.04
    }
    edited.economy.input_plants={Dates:{
        commissioned:2030,life:8,annual_lots:1e6,available_lots:500000,
        yield_fraction:0.8,return_fraction:0.1,local_usd:12,repair_usd:2,
        imported_usd:0,foreign_share:0,accepted_usd:100
    }}
    solver.open(edited)
    const funded=solver.replay(id)
    assert(funded.monthly.some(m=>m.wallet_declined_m>0))
    assert(funded.grid_runoff.length>0)
    assert(funded.grid_runoff.every(p=>p.infra_new_m===0 && p.infra_paid_m>0))
    let debt=0
    for(const p of [...funded.project_funding,...funded.grid_runoff]){
        debt+=p.infra_new_m+p.infra_revaluation_m-p.infra_paid_m
        assert(Math.abs(debt-p.infra_closing_m)<1e-7)
    }
    assert(Math.abs(debt)<1e-7)
    solver.shock(9)
    const {input_orders}=solver.replay(id)
    assert.equal(input_orders.length,288*18)
    assert(input_orders.some(r=>r.delivered_m>0))
    for(const r of input_orders){
        assert(Math.abs(r.requested_m-r.imported_m-r.delivered_m-r.unmet_m)<1e-7)
        if(r.delivered_m>0) assert(r.year>=2030 && r.year<2038 && r.suppliers==='Dates')
    }
    solver.shock(8)
    const noLoans=solver.replay(id)
    assert(noLoans.monthly.every(m=>m.reserves_m>=-1e-6 && m.grid_loan_m===0 && m.grid_grant_m===0))
    assert.equal(noLoans.grid_runoff.length,0)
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
    if (Number(y)===2027) assert(delta<=1e-7+Math.abs(Number(raw))*1e-12,'Opening year '+key)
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
// The annual totals hide the order in which differences begin. Follow
// comparable fields in the integrated reference replay, independently of
// unit tests that supply the same invoices to isolated calculations.
const monthly={}
const monthlyRows=['year,month,field,national,native,native_minus_national']
const statements={
    'income.csv':["private_earnings_m","opening_wallet_m","household_cash_change_m","savings_m","firm_cash_change_m","firm_cash_m","care_hire_pay_m","care_posts_fte","contract_paid_h","direct_service_m","equipment_imports_m","source_household_orders_m","seller_collected_m","seller_inputs_m","seller_fees_m","seller_shortfall_m","seller_net_fx_m","seller_other_fx_m","export_payroll_exchange_m","export_payroll_iqd_m","task_imports_m","task_gwh"],
    'monthly.csv':['ordinary_orders_m','ordinary_filled_m','domestic_capacity_m','idle_m','bridge_draw_m','bridge_interest_m','bridge_principal_m','bridge_debt_m'],
    'domestic-inputs.csv':['private_use_m','consumer_imports_m','public_use_m','service_imports_m','investment_m','capital_imports_m','operating_imports_m','current_issue_m','issued_m','retired_m','issue_stock_m','retail_price'],
    'receipts.csv':['exports_m','imports_m','reserves_m','net_productive_m','dividend_reserved_m','resident_distribution_m']
}
const digests=JSON.parse(await reference('columns.json'))
const pinnedMonthly=digests.programme_monthly
for(const [source,names] of Object.entries(statements)){
    const [head,...lines]=(await reference(source)).trim().split(/\r?\n/)
    const columns=head.split(',')
    assert.equal(lines.length,base.monthly.length)
    if(source==='income.csv'){
        const records=lines.map(line=>Object.fromEntries(line.split(',').map((x,i)=>[columns[i],Number(x)])))
        const actual=fingerprints(records,columns)
        for(const k of columns)assert.equal(actual[k],pinnedMonthly[k],'Unverified national income column '+k)
    }
    for(const name of names){
        assert(columns.includes(name)&&!(name in monthly),name)
        const column=columns.indexOf(name)
        const track=monthly[name]={matched:0,firstDifference:null,largestDifference:0}
        for(const [index,line] of lines.entries()){
            const values=line.split(',')
            const actual=base.monthly[index]
            const {year,month}=actual
            assert.equal(Number(values[0]),year)
            assert.equal(Number(values[1]),month)
            const national=Number(values[column]), native=actual[name]
            assert(values[column].trim() && Number.isFinite(national) && Number.isFinite(native),name)
            const change=native-national
            if(Math.abs(change)<=1e-7+Math.abs(national)*1e-12) track.matched++
            else {
                assert(year>2028,`Opening month ${month} ${name} expected ${national}, got ${native}`)
                track.firstDifference??={year,month,national,native,change}
                track.largestDifference=Math.max(track.largestDifference,Math.abs(change))
                monthlyRows.push([year,month,name,national,native,change].join(','))
            }
        }
    }
}
assert.equal(Object.keys(monthly).length,48)
const inventory=JSON.parse(await reference('tables.json'))
assert.equal(Object.keys(inventory).length,51)
assert.deepEqual(Object.keys(digests),Object.keys(inventory))
const tables=[]
const changed=[]
const available=Object.fromEntries(Object.entries(base).filter(([,v])=>Array.isArray(v)).map(([name,rows])=>[name,rows.length]))
// The first complete operating year must be recomputed from source.
const stationOrders=JSON.parse(await reference('opening-grid.json'))
const sameInvoice=(expected,actual)=>{
    for(const [field,value] of Object.entries(expected)){
        assert(Number.isFinite(actual[field])&&Math.abs(value-actual[field])<1e-7+1e-12*Math.abs(value),'Opening station '+field)
    }
}
sameInvoice(stationOrders.annual,base.power_stations[0])
assert.equal(stationOrders.monthly.length,12)
stationOrders.monthly.forEach((r,i)=>sameInvoice(r,base.monthly[i]))
const transportRecords=JSON.parse(await reference("opening-transport.json"))
for(const name of ["programme_visitor_routes","programme_freight","programme_transit_work"]){
    const expected=transportRecords[name],rows=base[ledgerMap[name]].filter(r=>r.year===2027)
    assert.equal(expected.length,name==="programme_visitor_routes"?9:6)
    assert.equal(rows.length,expected.length)
    expected.forEach((record,i)=>{
        for(const k of inventory[name].fields){
            const value=record[k],actual=rows[i][k]
            assert(Object.hasOwn(record,k)&&Object.hasOwn(rows[i],k),k)
            if(typeof value==="number")assert(Number.isFinite(actual)&&Math.abs(actual-value)<1e-7+1e-12*Math.abs(value),name+'/'+k)
            else assert.equal(actual,value,name+'/'+k)
        }
    })
}
const openingRecords=JSON.parse(await reference("opening-records.json"))
for (const name of ['programme_necessities','programme_worker_roles','programme_resident_provision','programme_automation']){
    const expected=openingRecords[name]
    const computed=base[ledgerMap[name]].filter(r=>r.year===2027)
    assert.equal(expected.length,name==="programme_necessities"?96:12)
    assert.equal(computed.length,expected.length)
    for(const [index,row] of expected.entries()){
        for(const key of inventory[name].fields){
            const observed=row[key],actual=computed[index][key]
            const label=name+'/'+index+'/'+key
            assert(Object.hasOwn(row,key)&&Object.hasOwn(computed[index],key),label)
            if(typeof observed==='number')assert(Math.abs(observed-actual)<=1e-7+1e-12*Math.abs(observed),label)
            else assert.equal(actual,observed,label)
        }
    }
}
// Pin the fields present in each observation, including the opening balance
// sheet. Optional fields enter the comparison when the source supplies them.
const openingDevelopment=JSON.parse(await reference('opening-development.json'))
let openingCells=0
for(const [name,groups] of Object.entries(openingDevelopment)){
    const rows=base[ledgerMap[name]??name].filter(r=>r.year<=2027)
    const indices=groups.flatMap(g=>g.indices).sort((a,b)=>a-b)
    assert.deepEqual(indices,rows.map((_,i)=>i),name)
    for(const group of groups){
        const columns=Object.keys(group.columns)
        assert.deepEqual(fingerprints(group.indices.map(i=>rows[i]),columns),group.columns,'Opening accounts in '+name)
        openingCells+=group.indices.length*columns.length
    }
}
assert.equal(openingCells,5715)
const openingMarkets=JSON.parse(await reference('opening-markets.json'))
let commercialCells=0
for(const [name,{rows,columns}] of Object.entries(openingMarkets)){
    const opening=base[name].filter(r=>r.year===2027)
    assert.equal(opening.length,rows)
    assert.deepEqual(fingerprints(opening,Object.keys(columns)),columns,'Opening offers in '+name)
    commercialCells+=rows*Object.keys(columns).length
}
assert.equal(commercialCells,14446)
// Match each named study course, while retaining the wider catalogue in
// the all-years completeness check below. Additional records still count.
const training=JSON.parse(await reference('opening-skills.json'))
let credentials=0
for(const [name,{key,ids,columns}] of Object.entries(training)){
    const all=base[name].filter(row=>row.year===2027)
    const index=new Map(all.map(row=>[row[key],row]))
    assert.equal(index.size,all.length,'Duplicate '+name)
    assert(ids.every(id=>index.has(id)),name+' missing study line')
    assert.deepEqual(fingerprints(ids.map(id=>index.get(id)),Object.keys(columns)),columns,'Opening '+name)
    credentials+=ids.length*Object.keys(columns).length
}
assert.equal(credentials,1085)
const openingProducts=base.gateway_lines.filter(row=>row.year===2027)
const byName=new Map(openingProducts.map(r=>[r.product,r]))
assert.equal(openingProducts.length,byName.size)
let productChecks=0
for(const {ids,columns} of JSON.parse(await reference('opening-branches.json'))){
    assert(ids.every(id=>byName.has(id)))
    assert.deepEqual(fingerprints(ids.map(id=>byName.get(id)),Object.keys(columns)),columns,'Opening sector accounts')
    productChecks+=ids.length*Object.keys(columns).length
}
assert.equal(productChecks,1527)
const calendar=JSON.parse(await reference('calendar.json'))
assert.deepEqual(Object.keys(calendar),Object.keys(inventory))
const coverage={},exceptions={}
for(const [name,expected] of Object.entries(inventory)){
    const rows=base.national?.[name]??base[ledgerMap[name]??name]
    const keys=new Set((rows??[]).flatMap(r=>Object.keys(r)))
    coverage[name]={expected:expected.rows,available:rows?.length??null,missingFields:expected.fields.filter(k=>!keys.has(k))}
    const years=calendar[name]
    assert.equal(Object.values(years).reduce((n,[count])=>n+count,0),expected.rows,name)
    if(Array.isArray(rows)){
        coverage[name].calendar=trace(rows,expected.fields,years)
        if(['national','trade','construction','uses'].includes(name)){
            const through=['construction','uses'].includes(name)?2030:2026
            assert.deepEqual(coverage[name].calendar.different.filter(x=>x.year<=through),[],name+' through '+through)
        }
        if(name==='programme_statements') assert(!coverage[name].calendar.different.some(x=>x.year<=2029),name+' opening statements')
        if(['programme_regions','programme_households','programme_machine_tools','programme_domestic_bids','programme_maker_sites','programme_applications','programme_firms','programme_supply','programme_funding'].includes(name)){
            assert.deepEqual(coverage[name].calendar.different.filter(x=>x.year<=2028),[],name+' opening years')
        }
    }
    assert.deepEqual(Object.keys(digests[name]),expected.fields)
    if(rows?.length===expected.rows && coverage[name].missingFields.length) {
        // Report mismatches in implemented fields too. This table still
        // counts as incomplete until every required field is available.
        const present=expected.fields.filter(k=>keys.has(k))
        const actual=fingerprints(rows,present)
        coverage[name].changedColumns=present.filter(k=>actual[k]!==digests[name][k])
    }
    if(rows?.length===expected.rows && !coverage[name].missingFields.length) {
        const actual=fingerprints(rows,expected.fields)
        const failed=expected.fields.filter(k=>actual[k]!==digests[name][k])
        coverage[name].changedColumns=failed
        if(failed.length) {
            changed.push(name)
            exceptions[name]=ledgerReview(digests[name],actual,rows.length)
        }
        else assert.equal(coverage[name].calendar.different.length,0,'Stale calendar '+name)
    }
    if (!Array.isArray(rows) || rows.length!==expected.rows ||
        coverage[name].missingFields.length) {
        tables.push(name)
        if(Array.isArray(rows)) {
            exceptions[name]=ledgerReview(digests[name],fingerprints(rows,expected.fields),rows.length)
        }
    }
}
const matches=Array.from(fields.values()).reduce((s,v)=>s+v.matched,0)
const report={available,coverage,monthly,records:keys.size,matches,fields:Object.fromEntries(fields),missingOrIncomplete:tables,differentValues:changed,
    referencePlan:id,...decision({
        annual:matches===keys.size, monthly:monthlyRows.length===1,
        complete:Object.values(coverage).every(r=>r.available!==null && r.missingFields.length===0),
        exceptions
    })}
await writeFile(new URL('../monthly-differences.csv',path),monthlyRows.join('\n')+'\n')
await writeFile(new URL('../national-differences.csv',path),differences.join('\n')+'\n')
await writeFile(new URL('../national-check.md',path),comparison(report))
await writeFile(new URL('../native-check.json',path),JSON.stringify(report,null,2)+'\n')
console.log('Wasm verified all 32 configurations across',info.cases.length,'economic cases, plus custom inputs.')
console.log(matches,'of',keys.size,'national values matched.',tables.length,'of 51 national tables have missing records or fields.')
console.log(changed.length,'additional ledgers differ in content.')
console.log(monthlyRows.length-1,'monthly differences across',Object.keys(monthly).length,'fields for the opening plan (991487).')
assert.equal(differences.length,1,"Annual comparison regressed. First difference "+differences[1])
assert.equal(monthlyRows.length,1,"Monthly comparison regressed. First difference "+monthlyRows[1])
if(report.reviewed) console.log('Publication accepted with the five documented study differences. Strict match remains false.')
if(process.argv.includes('--strict') && !report.strictMatch) {
    throw new Error('Strict study comparison failed. See target/national-check.md.')
}
// Keep regression checks independent of whether this is a release run.
assert(Object.values(coverage).every(r=>r.available!==null && r.missingFields.length===0),
    'A required ledger or column is absent')
assert(tables.length+changed.length<=5,'Fewer than 46 complete ledgers match the study')
assert(Object.values(coverage).reduce((n,r)=>n+Math.abs(r.expected-r.available),0)<=48,
    'Record coverage regressed')
if(process.argv.includes('--release') && !report.releaseReady) {
    throw new Error('Publication blocked. Inspect target/native-check.json for the outstanding national differences.')
}
