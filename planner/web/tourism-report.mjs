// Rebuild the public tables from actual Rust ledgers. No precomputed
// quantities, tourism targets or industry receipts enter a solver run.
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {openSolver} from './solver.mjs'
const whole=new Intl.NumberFormat('en-US',{maximumFractionDigits:0})
const n=v=>whole.format(v).replace(/^-0$/,'0')
const sum=(rows,key)=>rows.reduce((total,r)=>total+r[key],0)
const m=v=>v*1000

export function tourismReport(solver,study,cases){
    const {grid,plan}=solver.selectCase(study,22)
    solver.open(grid)
    const book=solver.replay(plan)
    const last=book.visitor_routes.filter(r=>r.year===2050)
    const p=grid.economy.portfolio
    const headings=['# Iraq’s visitor and new industry accounts',
    'Rebuild with `node web/tourism-report.mjs` in the planner directory after `bash web/build.sh`. Read the [route plan and evidence](TOURISM.md). All figures are conditional scenarios. Money uses constant 2024 prices. Each column rounds separately. The downloadable replay retains full precision.',
    '## How sensitive are the results?',
    'The [national experiment](experiments/horizons.json) has a starting plan and 64 combinations. Each contrast below changes one assumption from case 22, except the opening plan. Opening mentors and improvements refer to the ten new offers only. Trips are delivered visits, including returning travellers. The common share is real IQD per resident per month, averaged across 2050. It combines basic orders and dividends.']
    function table(headers,items){
        headings.push([headers,headers.map((_,i)=>i?'---:':'---'),...items].map(row=>'| '+row.map(x=>typeof x==='number'?n(x):x).join(' | ')+' |').join('\n'))
    }
    const names=[[0,'Opening plan'],[22,'Build and train'],[21,'2% visitor priority'],[54,'60% more buyer budget'],[24,'Reschedule flexible trips'],[30,'50% higher room quote'],[18,'No opening instructors'],[6,'No extra cost gains']]
    table(['2050 case','Visits','Visitor receipts $m','Visitor FX after build $m','New sales $m','New operating FX $m','All non-crude $m','Common IQD','Basic gap months¹','Wider gaps¹'],names.map(([i,label])=>{
        const a=cases[i]
        return [i+' · '+label,a.visitor_trips_m*1e6,m(a.visitor_sales_bn),m(a.visitor_net_bn),m(a.new_offers_bn),m(a.new_offers_net_bn),m(a.exports_bn),a.real_common_iqd,a.basic_gap_months,a.wider_gap_months]
    }))
    headings.push('¹ Gap months cover 2027–2050. National delivery tests cannot establish individual access. New sales and visitor receipts are already in non-crude exports. New operating FX excludes investment. Visitor FX after build also deducts the foreign portion of visitor construction.',
        '## What it takes to host visitors in case 22',
        'This case gives visitor projects first call on 6% of the export budget remaining after early factory purchases. It retains the opening market pool, season and room construction quotes. It proposes '+n(sum(p.sectors,'opening_mentors'))+' opening mentor resources and annual cost improvements on the new offers. A year of opening capacity can support repeat stays. A start adds capacity after the build lag.')
    const sums=keys=>r=>keys.map(k=>r[k])
    table(['Route in 2050','Requested','Peak booked','Other booked','Delivered','Nights','Open rooms','Meals','Transfer legs','Activity places','Support hours'],last.map(r=>[r.route,...sums(['requested_trips','peak_bookings','other_bookings','trips','guest_nights','open_rooms','meals','transfer_legs','activity_places','service_hours'])(r)]))
    table(['Route in 2050','USD per trip','Rooms $m','Food $m','Mobility $m','Culture $m','Retail $m','Total collected $m','Of which repeat $m','Operating FX $m'],last.map(r=>[r.route,r.package_usd,...sums(['lodging_bn','catering_bn','mobility_bn','experiences_bn','retail_bn','sales_bn','repeat_bn','operating_net_fx_bn'])(r).map(m)]))
    headings.push('## Annual tourism programme and household result',
    'National common IQD includes all sectors. Spending by visitors pays for the five package elements above. It never pays a second time for the same meals or tickets. Operating FX subtracts imports and selling fees. FX after building subtracts the pooled import share of capital. Existing tourism outside the programme is excluded.')
    const annual=book.progress.map(y=>{
        const routes=book.visitor_routes.filter(r=>r.year===y.year)
        const s=k=>sum(routes,k)
        return [String(y.year),s('trips'),s('guest_nights'),s('open_rooms'),s('room_starts'),m(s('capital_bn')),s('build_local_iqd_m')/1000,m(s('build_fx_bn')),m(s('sales_bn')),m(s('operating_imports_bn')),m(s('selling_bn')),m(s('operating_net_fx_bn')-s('build_fx_bn')),y.real_common_iqd]
    })
    table(['Year','Trips','Nights','Rooms open','New starts','Build $m','Local IQD bn','Build FX $m','Collected $m','Operating imports $m','Selling $m','FX after build $m','Common IQD'],annual)
    const total=i=>annual.reduce((s,r)=>s+r[i],0)
    headings.push('Over 24 years the programme would invest $'+n(total(5))+' million, collect $'+n(total(8))+' million and retain $'+n(total(11))+' million in FX after construction. This is an undiscounted FX flow. Domestic costs, ownership claims and borrowing costs matter for a business case. The build includes $'+n(1000*sum(book.visitor_routes.filter(v=>v.due_year>2050),'capital_bn'))+' million due to open beyond the simulation.',
    '## Capital and operating requirements',
    'All build columns use millions of USD equivalent. The last four columns are resource requirements to commission locally. Water is in cubic metres and power in MWh. Verify source capacity, peak loads and waste contracts before sales.')
    table(['Year','Hotels','Transfers','Utilities','Sites','Training & sales','Meals','Water m³','Power MWh','Waste t'],book.years.map(y=>{
        const s=k=>sum(book.visitor_routes.filter(r=>r.year===y.year),k)
        return [String(y.year),...['rooms_bn','transfers_bn','water_waste_power_bn','sites_and_access_bn','training_and_booking_bn'].map(k=>m(s(k))),s('meals'),s('water_m3'),s('power_kwh')/1000,s('waste_kg')/1000]
    }))
    headings.push('## Ten proposed export lines',
        'The first table gives illustrative bids and prospective overseas market budgets. A basis point is one hundredth of a percentage point. The next table shows the full national calculation. A licence, test or shipment is counted at the product price. Mentors affect instructor capacity. They are not verified commitments.')
    table(['Offer','Market entry','Mentors','Annual gain bp','Price $','Rival $','Capital per unit $','Input %','Buyer pool $m','Reach %','Renewal %'],p.offers.map(o=>[o.name,String(o.first_market_year),p.sectors.find(s=>s.name===o.industry).opening_mentors,o.annual_cost_gain*1e4,o.price_usd,o.rival_usd,o.capital_per_unit_usd,o.imported_share*100,m(o.market_bn),o.reach*100,o.renewal*100]))
    table(['Offer','First sales','Build 2027–50 $m','2050 capacity $m','Units delivered','Collected $m','Repeat $m','Inputs $m','Selling $m','Operating FX $m'],p.offers.map(o=>{
        const rows=book.production.filter(r=>r.product===o.name)
        const r=rows.at(-1)
        return [o.name,String(rows.find(r=>r.receipts_bn>0)?.year??'None'),m(sum(rows,'investment_bn')),m(r.capacity_bn),r.delivered_bn*1e9/o.price_usd,...sums(['receipts_bn','repeat_bn','imported_inputs_bn','fees_bn','net_fx_bn'])(r).map(m)]
    }))
    return headings.join('\n\n')+'\n'
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
    const wasm=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
    const study=JSON.parse(await readFile(new URL('../experiments/horizons.json',import.meta.url)))
    const rows=Array.from({length:wasm.countCases(study)},(_,i)=>wasm.evaluateCase(study,i))
    if(rows.some(r=>r.error))throw Error('Unresolved national case')
    await writeFile(new URL('../TOURISM_LEDGER.md',import.meta.url),tourismReport(wasm,study,rows))
}
