// Cross-check the catalogue and both public replays before publishing annual
// targets. Tested arithmetic and an authenticated field observation differ.
import assert from 'node:assert/strict'
import {createHash} from 'node:crypto'
import {readFileSync,writeFileSync,readdirSync} from 'node:fs'
import {openSolver} from './solver.mjs'
import {deliverySchedule,annualDeliveryCsv,deliveryMilestones,governmentTemplate,readGovernmentReport} from './delivery.mjs'

const file=path=>readFileSync(new URL('../'+path,import.meta.url))
const json=path=>JSON.parse(file(path))
const equal=(a,b,key)=>assert(Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-6+1e-12*Math.abs(b),key+' '+a+' vs '+b)
const keys=(list,k)=>list.map(r=>r[k])
const sum=(list,k)=>list.reduce((t,r)=>t+r[k],0)
const unique=(list,k)=>assert.equal(new Set(keys(list,k)).size,list.length,k)
const digest=bytes=>createHash('sha256').update(bytes).digest('hex')
const catalogue=json('iraq/manifest.json')
const browser=json('target/browser/data/manifest.json')
const names=Object.keys(catalogue).sort()
assert.deepEqual(readdirSync(new URL('../iraq/',import.meta.url)).sort(),[...names,'manifest.json'].sort())
assert.deepEqual(Object.keys(browser).sort(),names)
for(const name of names){
    assert.equal(digest(file('iraq/'+name)),catalogue[name],name)
    assert.equal(digest(file('target/browser/data/'+name)),browser[name],name)
    if(!name.endsWith('.parquet'))assert.equal(catalogue[name],browser[name],name)
}
const sources=json('iraq/anchors.json'),opening=json('iraq/design.json').opening
// Source references and distinct trade valuations are in GOVERNMENT.md.
assert.equal(sources.census.people,46118793)
equal(sources.census.ages.reduce((s,v)=>s+v,0),sources.census.people,'age bands')
assert.equal(sources.household.monthly_spending_iqd_person,248600)
const imf=sources.imf
assert.equal(imf.reserves_bn,100.3)
assert.equal(imf.gdp_bn,274.6)
assert.equal(opening.gdp,imf.gdp_bn)
equal(opening.i,imf.investment_share*opening.gdp,'opening investment')
assert.equal(opening.oil,98.4)
equal(opening.x,4.4+8.5,'opening non-crude')
equal(opening.imp,82.2+25.7,'opening imports')
equal(opening.imp,imf.bop_bn.goods_imports+imf.bop_bn.services_imports,'opening valuation')
const {cbi}=json('src/supply_evidence.json')
assert.deepEqual([cbi[0].cif,cbi[0].fob,cbi[0].services],[87410,74298.5,30218.6])
const city=json('src/cities.json'),modes=json('src/transit.json'),mix=json('src/import_mix.json')
for(const data of [city,modes,mix])unique(data,'id')
for(const item of mix)equal(['consumers','equipment','parts','materials','mixed'].reduce((n,k)=>n+item[k+'_usd'],0),item.total_usd,item.name)
const designs=json('src/world_design.json'),prices=json('src/world_prices.json')
unique(designs,'hs')
unique(prices,'hs')
assert.deepEqual(keys(designs,'hs').sort(),keys(prices,'hs').sort())
console.log(names.length+' catalogue files in each build, six supplementary catalogues and dated source controls checked.')
const solver=await openSolver(name=>file('target/browser/'+name))
const data=solver.open()
const local=json('evidence/local-services.json')
const byArea=local.rows.filter(r=>r.area!=='Iraq'),national=local.rows.at(-1)
assert.equal(national.area,'Iraq')
assert.equal(local.rows.length,19)
assert.deepEqual(keys(byArea,'area').sort(),keys(data.areas,'id').sort())
assert.equal(new URL(local.source).hostname,'hci.mop.gov.iq')
assert.deepEqual([national.urban,national.rural,national.all],[89.1,68,83.6])
assert.deepEqual([national.doctor,national.professional,national.total],[1385,1529,2914])
for(const k of ['doctor','professional','total'])assert.equal(sum(byArea,k),national[k])
for(const r of local.rows){
    assert.equal(r.doctor+r.professional,r.total)
    assert(r.rural>=0 && r.urban<=100 && r.rural<=r.all && r.all<=r.urban)
}

const controls=['bank','budget','cash','credit','debt','energy','fx','goods','government','materials','population','water','workers']
const reports=[]
for(const plan of [data.reference-31,data.reference]){
    const b=solver.replay(plan),annual=deliverySchedule(b)
    const lists=Object.entries(b).filter(([,v])=>Array.isArray(v))
    const audit=[]
    for(const [name,rows] of lists){
        let nulls=0,values=0
        const columns=new Set(),present=new Set()
        for(const row of rows)for(const [k,v] of Object.entries(row)){
            columns.add(k)
            values++
            if(v===null){nulls++;continue}
            present.add(k)
            if(typeof v==='number')assert(Number.isFinite(v),name+' '+k)
        }
        audit.push([plan,name,rows.length,columns.size,values,nulls,columns.size*rows.length-values,
            [...columns].filter(k=>!present.has(k)).join(' ')].join(','))
    }
    reports.push(...audit)
    assert.equal(lists.length,75)
    assert.equal(annual.length,24)
    assert.equal(b.monthly.length,288)
    assert.equal(b.regional_provision.length,288*data.areas.length)
    assert.equal(b.household_deliveries.length,288*10)
    assert.equal(b.power_stations.length,24)
    assert.equal(b.city_rail.length,city.length*24)
    assert.equal(b.transit_work.length,modes.length*24)
    assert.equal(b.import_products.length,mix.length)
    unique(b.transactions,'transaction_id')
    unique(b.cbi_imports,'section')
    // CBI merchandise imports by SITC, 2023, 2024, preliminary 2025, USD million.
    const sections=[[3555,4720,4546],[856,1136,1094],[1185,1573,1515],[6451,8566,8250],
        [4213,5594,5388],[4410,5857,5640],[7504,9965,9597],[25343,33653,32409],
        [10400,13811,13300],[1909,2535,2441]]
    const fields=['cif_2023_m','cif_2024_m','cif_2025_m']
    for(const r of b.cbi_imports)assert.deepEqual(fields.map(k=>r[k]),sections[r.section])
    assert.deepEqual(fields.map(k=>sum(b.cbi_imports,k)),[65826,87410,84180])
    for(const [i,m] of b.monthly.entries()){
        const date=[2027+Math.floor(i/12),1+i%12],tag=date.join('-')
        assert.deepEqual([m.year,m.month],date)
        for(const k of controls)equal(m[k+'_residual'],0,tag+' '+k)
        const areas=b.regional_provision.slice(i*18,(i+1)*18),goods=b.household_deliveries.slice(i*10,(i+1)*10)
        unique(areas,'area')
        unique(goods,'category')
        for(const v of [...areas,...goods,b.transition_support[i],b.treasury[i],b.resident_provision[i]])
            assert.deepEqual([v.year,v.month],date)
        equal(sum(areas,'census_people'),sources.census.people,'census '+tag)
        equal(sum(areas,'people'),b.resident_provision[i].people,'area population '+tag)
        equal(sum(goods,'issue_iqd_m'),m.issued_m*m.rate,'single issue '+tag)
        equal(m.issue_open_m+m.issued_m-m.retired_m,m.issue_stock_m,'money stock '+tag)
        if(i){
            equal(m.opening_fx_m,b.monthly[i-1].reserves_m,'FX carry '+tag)
            equal(m.issue_open_m,b.monthly[i-1].issue_stock_m,'currency carry '+tag)
            equal(b.transition_support[i].opening_reserve_m,b.transition_support[i-1].closing_reserve_m,'insurance '+tag)
        }
    }
    for(const [i,d] of annual.entries()){
        const y=b.years[i],yr=2027+i,mm=b.monthly.slice(12*i,12*i+12),rows=k=>b[k].filter(r=>r.year===yr)
        assert.equal(d.year,yr)
        assert.equal(d.areas,18)
        assert.equal(d.household_categories,10)
        assert.equal(d.physical_minima,2)
        assert.equal(d.trade_lines,72)
        assert.equal(d.pipeline_lines,87)
        assert.equal(d.projects,32)
        unique(rows('trade'),'product')
        unique(rows('construction'),'id')
        unique(rows('public_services'),'activity')
        assert.equal(d.basic_gap_months,12-sum(mm,'basic'))
        assert.equal(d.wider_gap_months,12-sum(mm,'provision'))
        equal(d.residents,rows('programme_annual')[0].population,'annual population')
        equal(d.homes_gap_dec,Math.max(0,b.progress[i].homes_required-y.adequate_homes_stock),'housing')
        equal(d.domestic_capital_bn_iqd*1000/mm[0].rate+d.capital_imports_m_usd,d.investment_m_usd,'capital')
        equal(d.capital_imports_m_usd,sum(mm,'capital_imports_m'),'capital imports')
        equal(d.housing_local_bn_iqd*1000/mm[0].rate+d.housing_imports_m_usd,y.housing_paid_bn*1000,'homes and repairs')
        equal(d.imports_m_usd,sum(mm,'imports_m'),'imports')
        equal(d.investment_m_usd,sum(mm,'investment_m'),'investment')
        equal(d.fx_open_m_usd+d.oil_m_usd+d.non_crude_m_usd-d.imports_m_usd-d.foreign_returns_m_usd+
            d.net_financing_m_usd+d.private_conversion_m_usd+d.outward_income_m_usd,d.fx_close_m_usd,'annual FX')
        equal((annual[i-1]?.bridge_balance_dec_m_usd??0)+d.bridge_draw_m_usd-d.bridge_principal_m_usd,
            d.bridge_balance_dec_m_usd,'equipment loan')
        equal(d.treasury_revenue_bn_iqd,sum(rows('treasury'),'revenue_m')*mm[0].rate/1000,'Treasury')
        equal(y.household_bn+y.public_bn+y.investment_bn+y.exports_bn+y.oil_bn-y.imports_bn+
            b.national_accounts[i+1].inventory_bn,y.real_gdp_bn,'expenditure')
        equal(sum(rows('trade'),'sold_bn'),sum(rows('production'),'receipts_bn'),'routes counted once')
        equal(sum(rows('trade'),'sold_bn')+y.legacy_bn+sum(mm,'programme_exports_m')/1000,y.exports_bn,'export bridge')
        equal(d.power_local_bn_iqd*1000/mm[0].rate+d.power_imports_m_usd,b.power_stations[i].capital_m,'power')
        for(const c of rows('construction'))equal(c.capital_iqd_tn*1000/mm[0].rate+c.capital_fx_bn,c.investment_bn,'lot '+c.id)
        equal(d.extra_requested_monthly_iqd_per_resident-d.extra_supplied_monthly_iqd_per_resident,b.progress[i].real_unfilled_iqd,'requests')
    }
    const check=(name,text)=>{
        const dest=new URL('../'+name,import.meta.url)
        if(process.argv.includes('--write'))writeFileSync(dest,text)
        else assert(file(name).equals(Buffer.from(text)),name+' changed. Inspect and regenerate with --write.')
    }
    check('delivery-'+plan+'.csv',annualDeliveryCsv(annual))
    if(plan===data.reference){
        check('coverage.csv',['plan,ledger,rows,columns,recorded_fields,explicit_nulls,omitted_fields,always_null_or_omitted',...reports].join('\n')+'\n')
        assert.deepEqual(deliveryMilestones(annual).map(r=>r[1]),[2027,2032,2031,2038,null,null])
        const low=annual.reduce((a,b)=>a.fx_low_m_usd<b.fx_low_m_usd?a:b)
        assert.deepEqual([low.year,low.fx_low_month,Math.round(low.fx_low_m_usd)],[2034,10,4483])
        const last=structuredClone(annual)
        last.at(-1).wider_gap_months=1
        assert.equal(deliveryMilestones(last)[3][1],null)
        last[5].investment_m_usd=null
        assert.throws(()=>annualDeliveryCsv(last),/Missing value/)
    }
    console.log(plan+' · '+lists.length+' ledgers · '+b.monthly.length+' months · '+controls.length+' monthly balance checks · '+annual.length+' annual reconciliations')
}

// Recompute the specific one-change tests quoted in the government guide.
// Compare both near-term deliveries and the full path before drawing conclusions.
for(const [edit,expected] of [
    [{equipment_financed:0},[21354,42247,157,2041,1265710]],
    [{inherited_unfinished_m:2},[23720,52810,129,2038,1517839]],
    [{index_choice:true},[23157,50295,129,2038,1480051]],
    [{evidence:{...data.grid.economy.evidence,require_grid_projects:true}},[469958,0,288,null,1363]]
]){
    const grid=structuredClone(data.grid)
    Object.assign(grid.economy,edit)
    solver.open(grid)
    const series=deliverySchedule(solver.replay(data.reference))
    const first=series[0],last=series.at(-1)
    const actual=[Math.round(first.homes_ready),Math.round(first.power_starts_mw),sum(series,'wider_gap_months'),
        deliveryMilestones(series)[3][1],Math.round(last.non_crude_m_usd)]
    assert.deepEqual(actual,expected,JSON.stringify(edit))
    if(edit.index_choice)assert.equal(Math.round(last.basic_monthly_iqd_per_resident),204323)
}
console.log('Four full-country government sensitivities checked.')

const form=governmentTemplate(2027)
assert.throws(()=>readGovernmentReport(form),/No reported/)
Object.assign(form.values.homes_ready,{value:0,source:'unit test',published:'2028-01-01'})
assert.equal(readGovernmentReport(form).values.homes_ready.value,0)
for(const invalid of [{unit:'units'},{source:' '},{published:'2027-02-30'},{value:-1},{value:0.5},{value:'0'}]){
    const bad=structuredClone(form)
    Object.assign(bad.values.homes_ready,invalid)
    assert.throws(()=>readGovernmentReport(bad))
}
for(const invalid of [{year:2051},{prices:2027},{scope:'Baghdad'}])assert.throws(()=>readGovernmentReport({...form,...invalid}))
