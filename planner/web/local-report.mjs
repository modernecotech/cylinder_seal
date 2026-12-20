// Human-readable version of the same national replays used in the browser.
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {openSolver} from './solver.mjs'
const whole=new Intl.NumberFormat('en-US',{maximumFractionDigits:0})
const n=v=>whole.format(v).replace(/^-0$/,'0')
const m=v=>v*1000
const sum=(rows,k)=>rows.reduce((s,x)=>s+x[k],0)
export function localReport(solver,study,cases,observations){
    const {grid,plan}=solver.selectCase(study,47)
    solver.open(grid)
    const book=solver.replay(plan)
    const out=['# From imported products to Iraqi deliveries',
        '[Run Make in Iraq](https://modernecotech.github.io/cylinder_seal/#import-replacement) · [Read the plan and sources](LOCAL_SUPPLY.md) · [Change the experiment](experiments/local.json)',
        'The first two tables show observations. All later tables show national scenarios. Money is in millions of US dollars unless the column specifies another unit. Values round independently. Rebuild with `node web/local-report.mjs` after building the planner in Rust.']
    function table(head,rows){
        out.push([head,head.map((_,i)=>i?'---:':'---'),...rows].map(row=>'| '+row.map(x=>typeof x==='number'?n(x):x).join(' | ')+' |').join('\n'))
    }
    out.push('## What Iraq paid abroad',
        'Nominal USD. The combined column adds FOB goods and services. Private consumption and private capital are parts of FOB goods. Travel is part of services. The two preliminary quarters cover only the first half of 2026.')
    table(['Period','CIF goods','FOB goods','Services','Combined','Private consumption','Private capital','Government goods','Travel'],
        observations.cbi.map(r=>[r.period,r.cif,r.fob,r.services,r.fob+r.services,r.privateConsumer,r.privateCapital,r.government,r.travel]))
    const labels={8703:'Passenger cars',8704:'Goods vehicles',8701:'Tractors incl. road',8705:'Special vehicles',8432:'Soil preparation',8433:'Harvesting and grading',8716:'Trailers and other unpowered vehicles',8708:'Vehicle parts',8429:'Earthmovers',8415:'Air conditioning',8502:'Generating sets',1006:'Rice',3004:'Packaged medicaments',9403:'Other furniture and parts'}
    out.push('## Check both sides of a shipment',
        'Nominal USD millions. Iraqi customs values include freight and insurance. Partner declarations use the exporting side’s FOB value. “Same” uses only reporters present in both years for that product. Each row belongs to a broader chapter. Never add it to that chapter or to a CBI total.')
    table(['HS heading','Iraq 2024','Exporters 2024','2024 count','Exporters 2025','2025 count','Same count','Same 2024','Same 2025'],observations.goods.map(g=>[g.hs+' · '+labels[g.hs],g.iraq/1e6,g.exports24/1e6,g.n24,g.exports25/1e6,g.n25,g.common,g.same24/1e6,g.same25/1e6]))
    out.push('## Test one decision at a time',
        'Constant 2024 prices. Cases 1 to 48 share the expanded rail plans. Compare 47 with 43 for the household rule, 39 for car decisions, 45 for investment, 15 for the fleet order and 48 for imported raw material content. Case 0 retains the original national settings. Full 2027–2050 gap counts accompany 2050 values. Extra orders are conditional on actual supply and separate from the common share.')
    table(['Case','Fleet multiple','Car response','Households first','Later investment %','Raw %','Common IQD¹','Extra IQD¹','Annual purchases $ per person','Imports','Trade balance','Basic gap months','Wider gap months'],cases.map(r=>{
        const input=key=>r.changes['/grid/economy/'+key]
        return [String(r.case),input('make_local/fleet_scale')??0,input('make_local/km_per_car')?'Yes':'No',input('make_local/resident_first')?'Yes':'No',100*(input('mature_investment_share')??study.grid?.economy?.mature_investment_share??0.52),100*(input('tool_raw_share')??0.12),r.real_common_iqd,r.extra_iqd,r.purchases_per_resident,m(r.imports_bn),m(r.trade_net_bn),r.basic_gap_months,r.wider_gap_months]
    }))
    out.push('¹ Monthly average per resident at opening prices. The national model cannot verify household access.',
        '## Annual orders in case 47',
        'Only existing household orders open to supplier bids enter these columns. The domestic amount values Iraqi work after supplier imports. New IQD covers all eligible basic and additional deliveries across the country. It excludes the wallet tender, dividends and fleet invoices.')
    const annual=book.import_balance,chan=i=>book.import_channels.filter(r=>r.year===2027+i)
    table(['Year','Household tenders','Local awards','Foreign orders left','Raw FX','Advanced FX','Domestic IQD bn','New IQD bn','Common IQD¹','Extra IQD¹','Imports nationwide'],book.years.map((y,i)=>{
        const h=chan(i)[0],g=book.progress[i]
        return [String(y.year),h.invoice_m,h.local_awards_m,h.still_imported_m,h.raw_m,h.advanced_m,h.domestic_iqd_bn,m(y.issued_iqd_tn),g.real_common_iqd,g.real_extra_iqd,m(y.imports_bn)]
    }))
    out.push('## Fleet production and urban railway service',
        'The fleet is inside the machinery invoice. Domestic value plus finished, raw and advanced imports pays the order. Shifted car orders return to a local queue with import fallback. Rail FX charges urban and shared intercity construction plus rail operations. Subtracting redirected orders from that bill would overstate savings if the new orders need imports.')
    table(['Year','Fleet orders','Iraqi awards','Domestic IQD bn','Finished FX','Raw FX','Advanced FX','Cities served','Car orders shifted','Shifted value','Rail FX'],annual.map((r,i)=>[String(r.year),r.fleet_order_m,r.fleet_local_m,r.fleet_domestic_iqd_bn,r.fleet_finished_fx_m,r.fleet_raw_fx_m,r.fleet_advanced_fx_m,book.networks[i].cities,r.car_orders_redirected,r.redirected_m,r.rail_equipment_fx_m+r.rail_build_fx_m]))
    out.push('Over 24 years the machinery programme assigns $'+n(sum(annual,'fleet_order_m'))+' million to this fleet, including $'+n(sum(annual,'fleet_local_m'))+' million of Iraqi awards. It buys $'+n(sum(annual,'fleet_finished_fx_m'))+' million of finished imports and $'+n(sum(annual,'fleet_raw_fx_m')+sum(annual,'fleet_advanced_fx_m'))+' million of foreign inputs for those awards. These are gross costs within the national model.',
        '## Which orders still need imports in 2050?',
        'The five tender channels do not include every national payment abroad. Factory and business orders can themselves be inputs. The residual outside the five channels remains unclassified here.')
    const channels=chan(23)
    table(['Channel','Invoice','Locally supplied','Remaining orders','Raw','Advanced','FX after sourcing','Iraqi IQD bn'],channels.map(c=>[c.channel,c.invoice_m,c.local_awards_m,c.still_imported_m,c.raw_m,c.advanced_m,c.after_fx_m,c.domestic_iqd_bn]))
    out.push('Year-end cross-check · $'+n(sum(channels,'after_fx_m'))+' million across the five channels plus $'+n(m(book.years.at(-1).imports_bn)-sum(channels,'after_fx_m'))+' million elsewhere. Total national imports are $'+n(m(book.years.at(-1).imports_bn))+' million.',
        '## Which suppliers have room to grow?',
        'These bids are already in the household and machinery totals. Rows are sorted by unfilled value. Tooling is this year’s spending. The decision describes the following year’s bid and can be affected by the simulation ending.')
    table(['Line in 2050','Request','Award','Unfilled','Tooling','Next bid'],book.domestic_bids.filter(b=>b.year===2050).sort((a,b)=>b.requested_bn-b.filled_bn-(a.requested_bn-a.filled_bn)).map(b=>[b.line,m(b.requested_bn),m(b.filled_bn),m(b.requested_bn-b.filled_bn),m(b.capital_bn),b.decision]))
    return out.join('\n\n')+'\n'
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
    const wasm=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
    const study=JSON.parse(await readFile(new URL('../experiments/local.json',import.meta.url)))
    const observations=JSON.parse(await readFile(new URL('../src/supply_evidence.json',import.meta.url)))
    const cases=Array.from({length:wasm.countCases(study)},(_,i)=>wasm.evaluateCase(study,i))
    await writeFile(new URL('../LOCAL_LEDGER.md',import.meta.url),localReport(wasm,study,cases,observations))
}
