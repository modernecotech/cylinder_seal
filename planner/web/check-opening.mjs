// Keep the public plan anchored to the national Rust replay. The fixed-invoice
// liquidity test deliberately does *not* re-optimise the underlying economy.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {execFileSync} from 'node:child_process'
import {readFileSync,writeFileSync} from 'node:fs'
import {openSolver} from './solver.mjs'
import {annualDeliveryCsv,deliverySchedule} from './delivery.mjs'

const root=new URL('../',import.meta.url)
const read=name=>readFileSync(new URL(name,root))
const records=JSON.parse(read('opening/records.json'))
const {crude,preliminary,fiscal,rail,road}=records
const sum=(items,key)=>items.reduce((s,r)=>s+r[key],0)
const total=obj=>Object.values(obj).reduce((a,b)=>a+b,0)
function near(a,b,tolerance=1e-6){
    assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=tolerance,a+' vs '+b)
}
// Optional local check against the two exact published workbooks. CI can
// reproduce the calculations without a network connection or office software.
const xlsx=process.argv.indexOf('--workbooks')
if(xlsx>=0){
    for(const [i,source] of [crude,preliminary].entries()){
        const path=process.argv[xlsx+1+i]
        assert.equal(createHash('sha256').update(readFileSync(path)).digest('hex'),source.sha256)
        const xml=execFileSync('unzip',['-p',path,'xl/worksheets/sheet1.xml'],{encoding:'utf8'})
        for(const [cell,value] of Object.entries(source.cells)){
            const match=xml.match(new RegExp('<c r="'+cell+'"[^>]*>([^<]*<f[^>]*>[^<]*</f>)?<v>([^<]+)</v>'))
            assert(match,cell)
            near(Number(match[2]),value)
        }
    }
    console.log('CBI workbooks match the dated files and all six crude export cells.')
}
near(crude.cells.AB10,preliminary.cells.B11)
near(crude.cells.AC10,preliminary.cells.H11)
near(total(fiscal.sectors),fiscal.investment)
near(fiscal.current+fiscal.investment,fiscal.expenditure,0.11) // published rounding
const register=records.loan_register
assert.equal(new URL(register.source).hostname,'financesone.worldbank.org')
assert.equal(new Set([register.road.loan,register.rail.loan]).size,2)
for(const [id,project] of Object.entries({rail,road})){
    const entry=register[id]
    near(total(project.schedule),project.amount)
    near(entry.approved_m,project.amount)
    assert(project.basis.includes(entry.project))
    assert(read('opening/index.html').toString().includes(entry.loan))
    assert.equal(entry.disbursed_m,null,'Review actual releases and eligible uses before changing cash flows')
}
near(total(road.uses),road.amount)
const h125=crude.cells.W10+crude.cells.X10
const h126=total(preliminary.cells)
const oilFactor=h126/h125
const solver=await openSolver(name=>read('target/browser/'+name))
const data=solver.open()
assert.equal(data.reference,991487)
const d=data.grid.economy
assert.equal(d.equipment_financed,1)
assert.equal(d.essential_shortfall_financed,1)
const oil={oil_fraction:d.oil_fraction*oilFactor}
const noKit={equipment_financed:0}
const noEmergency={essential_shortfall_financed:0}
const noLines={...noKit,...noEmergency}
const housing={inherited_ready_m:0,inherited_unfinished_m:0}
const power={evidence:{...d.evidence,require_grid_projects:true}}
const joint={...oil,...housing,...power,...noKit}
const cases={
    ambition:['Published ambition',{}],
    no_equipment:['No equipment loan',noKit],
    oil:['Lower oil, both loans',oil],
    oil_equipment:['Lower oil, equipment only',{...oil,...noEmergency}],
    oil_essential:['Lower oil, essentials only',{...oil,...noKit}],
    oil_no_loans:['Lower oil, neither loan',{...oil,...noLines}],
    housing:['No inherited housing credit',housing],
    power:['Document new power',power],
    combined:['Combined, essentials only',joint],
    combined_no_loans:['Combined, neither loan',{...joint,...noEmergency}]
}
const fmt=n=>Math.round(n).toLocaleString('en-US',{signDisplay:'negative'})
const month=m=>m?String(m.year)+'-'+String(m.month).padStart(2,'0'):'None'
const table=(caption,head,rows)=>'<div class="table-title">'+caption+'</div><div class="scroll" role="region" aria-label="'+caption+'" tabindex="0"><table aria-label="'+caption+'"><thead><tr>'+
    head.map(label=>'<th scope="col">'+label+'</th>').join('')+'</tr></thead><tbody>\n'+rows.map(row=>'<tr><th scope="row">'+row[0]+'</th>'+
    row.slice(1).map(v=>'<td>'+(typeof v==='number'?fmt(v):v)+'</td>').join('')+'</tr>').join('\n')+'\n</tbody></table></div>'
const controls='bank budget cash credit debt energy fx goods government materials population water workers'.split(' ')
const annual=[],liquidity=[],results=[],blocks={}
for(const [id,[label,edit]] of Object.entries(cases)){
    const grid=structuredClone(data.grid)
    Object.assign(grid.economy,edit)
    solver.open(grid)
    const book=solver.replay(data.reference)
    const years=deliverySchedule(book),months=book.monthly
    assert.equal(months.length,288)
    assert.equal(years.length,24)
    const y=years[0]
    for(const [i,m] of months.entries()){
        assert.equal(m.year,2027+Math.floor(i/12))
        assert.equal(m.month,i%12+1)
        for(const key of controls)near(m[key+'_residual'],0)
        near(m.bridge_draw_m,m.equipment_draw_m+m.essential_draw_m)
        near(m.bridge_debt_m,(months[i-1]?.bridge_debt_m??0)+m.bridge_draw_m-m.bridge_principal_m)
        if(edit.equipment_financed===0)near(m.equipment_draw_m,0)
        if(edit.essential_shortfall_financed===0)near(m.essential_draw_m,0)
    }
    for(const row of years){
        const part=months.filter(m=>m.year===row.year)
        near(row.investment_m_usd,row.domestic_capital_bn_iqd*1000/part[0].rate+row.capital_imports_m_usd)
        near(row.basic_gap_months,12-sum(part,'basic'))
        near(row.wider_gap_months,12-sum(part,'provision'))
        annual.push({case:id,year:row.year,oil_m_usd:row.oil_m_usd,other_exports_m_usd:row.non_crude_m_usd,
            investment_m_usd:row.investment_m_usd,domestic_capital_bn_iqd:row.domestic_capital_bn_iqd,
            capital_imports_m_usd:row.capital_imports_m_usd,imports_m_usd:row.imports_m_usd,
            equipment_draw_m_usd:sum(part,'equipment_draw_m'),essential_draw_m_usd:sum(part,'essential_draw_m'),
            bridge_principal_m_usd:row.bridge_principal_m_usd,bridge_interest_m_usd:row.bridge_interest_m_usd,
            bridge_balance_dec_m_usd:row.bridge_balance_dec_m_usd,bridge_overdue_dec_m_usd:part.at(-1).overdue_m,
            fx_close_m_usd:row.fx_close_m_usd,treasury_arrears_dec_bn_iqd:row.treasury_arrears_dec_bn_iqd,
            essential_input_gap_m_usd:sum(part,'essential_gap_m'),basic_gap_months:row.basic_gap_months,
            wider_gap_months:row.wider_gap_months,homes_gap_dec:row.homes_gap_dec,power_commissioned_mw:row.power_commissioned_mw})
    }
    results.push([label,y.investment_m_usd,sum(months,'equipment_draw_m'),sum(months,'essential_draw_m'),
        month(months.find(m=>!m.basic)),sum(years,'basic_gap_months'),sum(years,'wider_gap_months'),months.at(-1).bridge_debt_m])
    console.log(id,results.at(-1).map(v=>typeof v==='number'?fmt(v):v).join(' | '))
    if(id!=='ambition')continue
    assert.equal(annualDeliveryCsv(years),read('delivery-991487.csv').toString())
    let net=0,lost=0
    for(const m of months.slice(0,12)){
        near(m.essential_draw_m,0)
        net+=m.equipment_draw_m-m.bridge_principal_m-m.bridge_interest_m
        // Temporary loss of receipts only in H1. Keep all other cash flows
        // fixed, even if the month-end balance turns negative.
        if(m.month<=6)lost+=m.crude_m*(1-oilFactor)
        liquidity.push({year:m.year,month:m.month,opening_fx_m_usd:m.opening_fx_m,oil_m_usd:m.crude_m,
            equipment_draw_m_usd:m.equipment_draw_m,bridge_interest_m_usd:m.bridge_interest_m,
            close_fx_m_usd:m.reserves_m,no_equipment_fx_m_usd:m.reserves_m-net,
            h1_shock_fx_m_usd:m.reserves_m-lost,both_fx_m_usd:m.reserves_m-net-lost})
    }
    blocks.capital=table('National investment at 2024 prices · modelled',[
        'Year','Local · IQD bn','Imported · $m','Total · $m','Deferred · $m','Homes ready','New MW online'],
        years.slice(0,5).map(r=>[r.year,r.domestic_capital_bn_iqd,r.capital_imports_m_usd,r.investment_m_usd,r.deferred_capital_m_usd,r.homes_ready,r.power_commissioned_mw]))
    blocks.costs=table('Selected uses within 2027 investment · modelled at 2024 prices',[
        'Use','Local · IQD bn','Imported · $m','Total · $m'],[
        ['Power',y.power_local_bn_iqd,y.power_imports_m_usd],
        ['Finishing and repairs',y.housing_local_bn_iqd,y.housing_imports_m_usd],
        ['AI and robotics',y.ai_and_robot_local_bn_iqd,y.ai_and_robot_imports_m_usd]
    ].map(([label,local,fx])=>[label,local,fx,local*1000/months[0].rate+fx]))
    const aids=book.public_services.find(r=>r.year===2027&&r.activity==='care_aids')
    blocks.aids=fmt(aids.ordered)
    blocks.aidRate=fmt(aids.ordered/y.residents)
    blocks.mobilisation=fmt(y.power_installation_hours)
}
blocks.results=table('National replays · 2027 investment and cumulative borrowing in million 2024 USD',[
    'Case','2027 investment','Equipment draws','Essentials draws','First basic miss','Basic misses · months','Wider misses · months','Debt left · Dec 2050'],results)
blocks.fixed=table('Same invoices · month-end usable FX in million 2024 USD',[
    '2027','Ambition','No equipment loan','Lower H1 oil','Both changes'],
    liquidity.map(r=>[month(r),r.close_fx_m_usd,r.no_equipment_fx_m_usd,r.h1_shock_fx_m_usd,r.both_fx_m_usd]))
for(const [label,key] of [['single','no_equipment_fx_m_usd'],['joint','both_fx_m_usd']]){
    blocks[label+'First']=month(liquidity.find(r=>r[key]<0))
    blocks[label+'Gap']=fmt(Math.max(0,...liquidity.map(r=>-r[key])))
}
blocks.receipts='First-half crude exports fell from $'+fmt(h125)+' million in 2025 to $'+fmt(h126)+' million in 2026, down '+fmt(100*(1-oilFactor))+'%.'
blocks.fiscal='Public revenue was '+fmt(fiscal.revenue)+' billion IQD and spending was '+fmt(fiscal.expenditure)+' billion IQD. Spending exceeded revenue by '+fmt(fiscal.expenditure-fiscal.revenue)+' billion IQD. Public investment was '+fmt(fiscal.investment)+' billion IQD.'
blocks.uses=table('Public investment in 2025 · preliminary, nominal IQD billions',['Sector','Spent'],Object.entries(fiscal.sectors))
blocks.loans=table('Expected disbursements at appraisal · nominal USD millions',['World Bank fiscal year','Rail','Roads'],
    Object.keys(rail.schedule).map(y=>[y,rail.schedule[y],road.schedule[y]??'Outside plan']))
blocks.roadRisk=fmt(road.upper_cost-road.amount)
// Fail closed if the public narrative, funding instructions or empty form
// would silently drift after a solver or catalogue change.
const opening=annual.filter(r=>r.year===2027)
const path=id=>annual.filter(r=>r.case===id)
assert.equal(Math.round(path('ambition')[0].homes_gap_dec),1603511)
assert.equal(Math.round(path('housing')[0].homes_gap_dec),2621731)
assert.deepEqual([blocks.singleFirst,blocks.singleGap,blocks.jointFirst,blocks.jointGap],['2027-12','759','2027-06','23,594'])
assert.deepEqual(liquidity.slice(4,6).map(r=>Math.round(r.both_fx_m_usd)),[2817,-4287])
assert.equal(Math.round(path('oil').at(-1).bridge_overdue_dec_m_usd),41245)
assert.equal(Math.round(path('oil').at(-1).bridge_balance_dec_m_usd),138172)
assert.equal(sum(path('oil'),'wider_gap_months'),288)
assert.equal(sum(path('oil'),'basic_gap_months'),0)
assert.equal(sum(path('oil_equipment'),'basic_gap_months'),60)
assert.equal(Math.round(path('oil').at(-1).other_exports_m_usd),0)
assert.equal(Math.round(path('oil').at(-1).investment_m_usd),0)
assert.equal(read('opening/packages.csv').toString().trim().split('\n').length,1,'Only the blank register can be published')
blocks.options=table('2027 after reallocation · modelled national totals at 2024 prices',[
    'Case','Local capital · IQD bn','Imported capital · $m','Equipment loan · $m','December usable FX · $m','December Treasury arrears · IQD bn'],
    opening.filter(r=>['ambition','no_equipment','oil','oil_no_loans'].includes(r.case)).map(r=>[
        cases[r.case][0],r.domestic_capital_bn_iqd,r.capital_imports_m_usd,r.equipment_draw_m_usd,
        r.fx_close_m_usd,r.treasury_arrears_dec_bn_iqd]))
const files={
    'cases.csv':caseCsv(annual),
    'liquidity.csv':annualDeliveryCsv(liquidity)
}
function caseCsv(rows){
    const numbers=annualDeliveryCsv(rows.map(({case:_,...row})=>row)).trimEnd().split('\n')
    return numbers.map((s,i)=>(i===0?'case':rows[i-1].case)+','+s).join('\n')+'\n'
}
let page=read('opening/index.html').toString()
for(const [id,body] of Object.entries(blocks)){
    const start='<!-- '+id+' -->',end='<!-- /'+id+' -->'
    assert.equal(page.split(start).length,2,id)
    assert.equal(page.split(end).length,2,id)
    assert(page.indexOf(end)>page.indexOf(start))
    page=page.slice(0,page.indexOf(start)+start.length)+body+page.slice(page.indexOf(end))
}
files['index.html']=page
for(const [name,body] of Object.entries(files)){
    const path='opening/'+name
    if(process.argv.includes('--write'))writeFileSync(new URL(path,root),body)
    else assert(read(path).equals(Buffer.from(body)),'Stale '+path+' · review and run node web/check-opening.mjs --write')
}
console.log(annual.length+' national case-years · '+liquidity.length+' months of fixed invoices · '+controls.length+' balances per replay month')
