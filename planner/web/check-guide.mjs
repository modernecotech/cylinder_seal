import {studyGrid} from './historical.mjs'
// Fail if the planner guide quotes an older native calculation or search.
// This check reads comparison files in tests only. It never writes solver inputs.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {comparison} from './report.mjs'
import {openSolver} from './solver.mjs'

const guide=await readFile(new URL('../README.md',import.meta.url),'utf8')
const report=JSON.parse(await readFile(new URL('../target/native-check.json',import.meta.url),'utf8'))
assert.equal(await readFile(new URL('../target/national-check.md',import.meta.url),'utf8'),comparison(report),'Stale national report')
const directory=new URL('../target/browser/',import.meta.url)
const solver=await openSolver(name=>readFile(new URL(name,directory)))
// The table of differences compares the frozen study. The frontier below
// always comes from the current planner and its active input catalogue.
const historical=studyGrid(solver)
const {reference}=solver.open(historical)
const book=solver.replay(reference)
const path=reference%32
const records=(await readFile(new URL('../tests/reference/annual.csv',import.meta.url),'utf8'))
    .trim().split(/\r?\n/).slice(1).map(line=>line.split(',')).filter(([p])=>Number(p)===path)
const final=Object.fromEntries(records.filter(([,year])=>year==='2050').map(([, ,key,n])=>[key,Number(n)]))
const last=book.years.at(-1)
const whole=n=>Math.round(n).toLocaleString('en-US')
const money=n=>'$'+whole(n)+'bn'
function check(text){
    assert(guide.includes(text),'Refresh the national comparison in planner/README.md. Expected '+text)
}
for(const [key,label,format] of [
    ['residents_m','Residents',n=>n.toFixed(2)+' million'],
    ['household_bn','Household purchases',money],
    ['investment_bn','Investment',money],
    ['exports_bn','Non-crude receipts',money],
    ['closing_fx_bn','Closing foreign reserves',money],
    ['dividend_iqd','December dividend per resident',n=>whole(n)+' IQD'],
]){
    check('| '+label+' | '+format(final[key])+' | '+format(last[key])+' |')
}
const gaps=records.filter(([, ,key])=>key==='provision_gaps').reduce((n,[,,,v])=>n+Number(v),0)
check('| Months with wider gaps in provision | '+gaps+' | '+book.score.wider+' |')
check(whole(report.matches)+' of '+whole(report.records)+' values agree')
check('Another '+report.differentValues.length+' have the expected shape and differing values')
const complete=Object.keys(report.coverage).length-report.missingOrIncomplete.length-report.differentValues.length
check(complete+' of '+Object.keys(report.coverage).length+' ledgers match in full')
if(report.missingOrIncomplete.length===1 && report.missingOrIncomplete[0]==='programme_transactions')
    check('One instruction ledger has missing records')
else check(report.missingOrIncomplete.length+' ledgers have missing records or fields')
for(const name of report.differentValues){
    const {expected,available,missingFields}=report.coverage[name]
    check('| `'+name+'` | '+whole(expected)+' | '+whole(available)+' | '+missingFields.length+' |')
}
// Public migration status stays tied to the live record and field checks.
for (const name of report.missingOrIncomplete) {
    const {expected,available,missingFields}=report.coverage[name]
    check('| `'+name+'` | '+whole(expected)+' | '+(available===null?'absent':whole(available))
        +' | '+whole(missingFields.length)+' |')
}
const inventory=JSON.parse(await readFile(new URL('../tests/reference/tables.json',import.meta.url),'utf8'))
assert.deepEqual(report.coverage.trade.missingFields,[])
const openingOffers=book.trade.filter(r=>r.year===2026)
assert(openingOffers.every(r=>r.relative_cost>0 && r.sold_bn===0))
check('The opening trade book compares '+openingOffers.length+' offers')
const firstUse=report.coverage.uses.calendar.different[0]?.year ?? 2051
const firstConstruction=report.coverage.construction.calendar.different[0]?.year ?? 2051
assert(firstConstruction>=2033&&firstUse>=2033)
check('Construction matches the study through '+(firstConstruction-1))
check('Consumption matches through '+(firstUse-1))
const serviceDifference = report.coverage.programme_services.calendar.different[0]?.year ?? 2051
const siteDifference = report.coverage.programme_maker_sites.calendar.different[0]?.year ?? 2051
assert(serviceDifference >= 2034 && siteDifference >= 2035)
check('Service contracts match the study through '+(serviceDifference-1))
check('Site allocations match through '+(siteDifference-1))
for (const ledger of ['programme_statements','programme_resident_provision']){
    assert(!report.coverage[ledger].calendar.different.some(r=>r.year<=2032),ledger)
}
check('wider provision count agrees in '+report.fields.provision_gaps.matched+' of '+report.fields.provision_gaps.total)
function compareShifts(label, run){
    const y=run.years.at(-1)
    assert.equal(run.score.basic,0)
    check('| '+[label,(100*y.private_work_share).toFixed(2)+'%',y.paid_fte_m.toFixed(2)+'m',
        money(y.household_bn),money(y.exports_bn),y.care_pct.toFixed(2)+'%',y.provision_gaps].join(' | ')+' |')
}
compareShifts('Iraqi operation and support',book)
compareShifts('Imported systems',solver.replay(reference & ~4))
const extraShifts=solver.open(historical).grid
extraShifts.economy.flexible_shifts=true
solver.open(extraShifts)
compareShifts('Imported systems with voluntary shifts',solver.replay(reference & ~4))
solver.open(historical)
check(whole(book.trade.length)+' product-year records include all '+inventory.trade.fields.length+' fields')
const openingImport=book.monthly.find(r=>r.year===2030 && r.month===1)
check('January 2030 imports agree at $'+openingImport.imports_m.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})+'m')
const firstImportGap=report.monthly.imports_m.firstDifference
if (firstImportGap) {
    const firstChange=Date.UTC(firstImportGap.year,firstImportGap.month-1)
    assert(firstChange>Date.UTC(openingImport.year,openingImport.month-1),'January imports differ')
    const month=new Date(firstChange).toLocaleString('en-US',{month:'long',timeZone:'UTC'})
    const change=Math.abs(firstImportGap.change)
    const bill=change<0.01 ? (change*1e6).toFixed(2) : change.toFixed(2)+'m'
    check('In '+month+' '+firstImportGap.year+' the Rust model pays $'+bill+' '
        +(firstImportGap.change<0?'less':'more')+' for imports')
}
check(Object.keys(report.available).length+' replay ledgers')
const nMonthly=Object.keys(report.monthly).length
check(nMonthly+' comparable fields')
check((12*nMonthly)+' monthly comparisons for 2027')
const monthlyDiff=(await readFile(new URL('../target/monthly-differences.csv',import.meta.url),'utf8')).trim().split(/\r?\n/).slice(1)
check(whole(monthlyDiff.length)+' differences over 2027–2050')
const accounts=book.national_accounts
const end=accounts.at(-1)
assert.equal(accounts.length,25)
assert.equal(accounts[0].year,2026)
assert.equal(report.coverage.national.calendar.different.some(r=>r.year===2026),false)
for(const [key,label] of [['hdi_income_only','Income alone'],['hdi_half_response','Half the service gains'],['hdi_conditional','Service delivery'],['hdi_programme','Funded programme']]){
    check('| '+label+' | '+end[key].toFixed(3)+' |')
}
for(const ledger of ['programme_annual','programme_monthly']){
    const wanted=inventory[ledger].fields.length
    check((wanted-report.coverage[ledger].missingFields.length)+' of '+wanted+' fields')
}
const firstYear=book.programme_annual[0]
check('the lower-income account receives $'+whole(firstYear.low_cash)+' per resident and faces a basket priced at $'+whole(firstYear.low_basket))
check('The difference is $'+whole(firstYear.low_margin)+' using unrounded figures')
const contracts=book.equipment.at(-1)
check('Of '+whole(contracts.required)+' contracts in 2050, domestic providers supply '+whole(contracts.domestic)+' and imported services cover '+whole(contracts.imported))
check(whole(book.processor_invoices.length)+' paid substitutions')
check('net FX saved is $'+book.years.reduce((sum,r)=>sum+r.local_input_saving_bn,0).toFixed(2)+'bn')
check('conditional '+book.attainment.at(-1).hdi.toFixed(3)+' HDI against a '+book.attainment.at(-1).goal.toFixed(3)+' benchmark')
check('pays an overseas partner in '+book.foreign_account.filter(f=>f.partnership_foreign_m>0).length+' months')
check('gap first closes in '+book.years.find(y=>y.housing_gap===0).year)
const inherited=book.construction.find(r=>r.year===2027&&r.id==='homes')
check('pays $'+(inherited.finishing_bn*1000).toFixed(2)+'m to finish '+whole(inherited.pipeline_ready)+' inherited homes')
check(whole(inherited.pipeline_unfunded)+' units still waiting')
const total=(rows,key)=>rows.reduce((sum,row)=>sum+row[key],0)
check('funds its first specialist courses in '+book.gateway_skills.find(q=>q.enrolled>0).year)
check('pays $'+total(book.gateway_skills,'tuition_m').toFixed(2)+'m in tuition for '+whole(total(book.gateway_skills,'enrolled'))+' enrolments and '+whole(total(book.gateway_skills,'qualified_next_year'))+' projected completions')
check((book.gateway_lines.length/24)+' product accounts')
const marketSpend=total(book.market_plans,'work_paid_m')
const retained=total(book.market_plans,'retained_margin_m')
const decimal=value=>value.toFixed(2).replace(/^-0\.00$/,'0.00')
const dollars=value=>'$'+decimal(value)+'m'
check('overseas campaign in this run starts in '+book.market_work.find(w=>w.funded_share>0).year+' and the first collections arrive in '+book.buyer_orders.find(s=>s.collected_bn>0).year)
check('Local work within existing public contracts | '+(total(book.market_work,'domestic_iqd_m')/1e3).toFixed(2)+'bn IQD')
check('Overseas programme costs | '+dollars(total(book.market_work,'foreign_usd_m')))
check('Combined programme cost at the scenario exchange rate | '+dollars(marketSpend))
check('Collected sales attributed to these offers | '+dollars(total(book.buyer_orders,'collected_bn')*1e3))
check('Repeat sales included in those collections | '+dollars(total(book.buyer_orders,'repeat_collected_bn')*1e3))
check('Producer margin after operating provisions and owner share | '+dollars(retained))
check('Margin less programme cost | '+(retained<marketSpend?'−':'')+dollars(Math.abs(retained-marketSpend)))
const importStress=solver.shock(9).grid
assert.equal(importStress.economy.domestic_inputs_share,0.18)
solver.open(importStress)
const stressed=solver.replay(reference)
check('first funded specialist courses move from '+book.gateway_skills.find(s=>s.enrolled>0).year+' to '+stressed.gateway_skills.find(s=>s.enrolled>0).year)
for(const y of stressed.years.filter(y=>[2034,2035,2038,2045,2050].includes(y.year))){
    check('| '+y.year+' | '+[y.exports_bn,y.investment_bn,y.closing_fx_bn].map(n=>'$'+decimal(n)+'bn').join(' | ')+' |')
}
const missed=stressed.monthly.find(m=>m.overdue_m>1e-6)
check('Debt arrears start in '+new Date(Date.UTC(missed.year,missed.month-1)).toLocaleString('en-US',{month:'long',year:'numeric',timeZone:'UTC'}))
const unfunded=stressed.gateway_skills.find(r=>r.awaiting_funds>1e-7)
check(unfunded?'first go unfunded in '+unfunded.year:'No allocated specialist place awaits funding')
check('Specialist tuition in 2050 totals '+dollars(total(stressed.monthly.filter(m=>m.year===2050),'specialist_paid_m')))
check('Closing FX in 2050 is '+dollars(1000*stressed.years.at(-1).closing_fx_bn))
assert(Math.abs(total(stressed.monthly,'specialist_paid_m')-total(stressed.gateway_skills,'tuition_m'))<1e-6)
solver.open(historical)
const direct=solver.open(historical).grid
direct.economy.adult_tutorials=true
solver.open(direct)
const independent=solver.replay(reference)
check('additional '+whole(total(independent.gateway_skills,'supported_completions'))+' completions')
check('from '+money(book.years.at(-1).exports_bn)+' to '+money(independent.years.at(-1).exports_bn))
assert.equal(total(book.gateway_skills,'supported_completions'),0)
assert(total(independent.gateway_skills,'supported_completions')>0)
const fields=new Map(Object.entries(report.monthly).map(([field,info])=>[field,288-info.matched]))
for(const row of monthlyDiff){
    const [year,month,field,reference,native,delta]=row.split(',')
    assert(year>2028 && year<=2050 && month>=1 && month<=12 && fields.has(field))
    assert.equal(+native-Number(reference),Number(delta))
    fields.set(field,fields.get(field)-1)
}
assert([...fields.values()].every(n=>n===0),'Missing, extra or stale monthly differences')

const station=book.power_stations[0]
const bn=m=>'$'+(m/1000).toFixed(2)+'bn'
check('starts '+(station.started_mw/1000).toFixed(2)+' GW with a '+bn(station.capital_m)+' first payment, including '+bn(station.imported_m)+' of imports')
check('second invoice totals '+bn(station.outstanding_m))
check('Only '+bn(book.power_stations[1].prior_paid_m)+' clears during 2028')
check('first new stations supply power in '+book.power_stations.find(r=>r.supply_gwh>0).year)
const [, ...front]=(await readFile(join(process.argv[2],'frontier.csv'),'utf8')).trim().split(/\r?\n/)
const outcomes=new Set(front.map(line=>JSON.stringify(line.split(',').slice(2,8).map(Number))))
check(front.length+' frontier policies share '+outcomes.size+' distinct combinations')


// Rebuild the four public sensitivity rows from this same replay.
const displayCases={lower:'Lower population',central:'Central population',higher:'Higher population','project backed':'Named power projects required'}
solver.open()
const livePlan=solver.replay(reference)
const comparisonCases=livePlan.national_comparisons.filter(r=>r.year===2050)
assert.deepEqual(comparisonCases.map(r=>r.case),Object.keys(displayCases))
for(const r of comparisonCases) {
    const sales=r.exports_bn.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
    check('| '+[displayCases[r.case],r.residents_m.toFixed(2)+'m',money(r.household_bn),
        '$'+whole(r.purchases_per_person),'$'+sales+'bn',whole(r.housing_gap),r.provision_gaps+' months'].join(' | ')+' |')
}
check('assumes '+(comparisonCases[1].running_mw/1000).toFixed(2)+' GW')
// The public guide describes the current browser plan. Historical comparison
// inputs above would give a different answer for additional orders.
const documentText=path=>readFile(new URL('../../'+path,import.meta.url),'utf8')
const publicGuide=await documentText('GUIDE.md')
const year=livePlan.progress.at(-1)
const example=publicGuide.split('## Read the money correctly')[1].split('## Choose a route')[0]
assert(example.includes('Additional orders in '+year.year+' | Monthly average per resident, IQD at 2024 prices'))
for(const [label,amount] of [['Requested',year.real_request_iqd],['Supplied',year.real_extra_iqd],['Unfilled',year.real_unfilled_iqd]]){
    assert(example.includes('| '+label+' | '+whole(amount)+' |'),'Update '+label+' in GUIDE.md')
}
assert(example.includes(whole(year.real_basic_iqd)+' IQD at 2024 prices'))
assert(example.includes(whole(livePlan.monthly.at(-1).base_iqd)+' IQD at December prices'))
const intro=(await documentText('EDITORIAL.md')).match(/^> (Cylinder Seal .+)$/m)[1]
for(const name of ['README.md','GUIDE.md','EXECUTIVE_SUMMARY.md','planner/web/preview.html']){
    assert((await documentText(name)).includes(intro),'Update the project introduction in '+name)
}
console.log('Verified the public example and technical guide against the current plan, reference, replay and search.')
