// Compare the same user-defined choices in the native CLI and the Wasm solver.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdtemp,readFile,rm} from 'node:fs/promises'
import {join} from 'node:path'
import {tmpdir} from 'node:os'
import {openSolver} from './solver.mjs'
import {tourismReport} from './tourism-report.mjs'
import {worldReport} from './world-report.mjs'
import {localReport} from './local-report.mjs'

const dir=await mkdtemp(join(tmpdir(),'iraq-experiments-'))
const wasm=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
const desktop='target/release/cylinder-plan'
try{
    let workshop
    let checked=0
    for(const [name,count] of Object.entries({world:25,upgrade:13,sharing:7,partners:5,networks:33,rail_delivery:81,sourcing:33,local:49,everyday:9,visitors:16,creative:9,horizons:65,connected:129})){
        const path='experiments/'+name+'.json'
        const study=JSON.parse(await readFile(path))
        const output=join(dir,name)
        execFileSync(desktop,['explore',path,output])
        const rows=(await readFile(join(output,'comparison.jsonl'),'utf8')).trim().split('\n').map(JSON.parse)
        assert.equal(rows.length,wasm.countCases(study))
        assert.equal(rows.length,count)
        checked+=rows.length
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
        assert.equal(run.progress.at(-1).improved,rows.at(-1).improved)
        assert.equal(run.progress.at(-1).real_common_iqd,rows.at(-1).real_common_iqd)
        if(name==='world'){
            assert.equal(run.world_trials.length,144)
            assert.deepEqual([8,14,19,20,22,24].map(i=>rows[i].competitive_designs),[0,0,4,5,1,0])
            assert.equal(rows[8].design_sales_m,0)
            assert(rows[20].design_sales_m>rows[22].design_sales_m&&rows[24].design_net_m<0)
            assert(run.world_trials.every(v=>v.documented_trial_usd===0&&v.documented_repeat_usd===0))
            const auto=wasm.selectCase(study,20)
            wasm.open(auto.grid)
            const original=wasm.replay(auto.plan)
            const shocked=wasm.shock(5).grid
            const expensive=wasm.replay(auto.plan)
            wasm.open(shocked)
            assert.deepEqual(expensive.world_trials,wasm.replay(auto.plan).world_trials)
            assert(expensive.world_trials[0].bid_cents>original.world_trials[0].bid_cents)
            workshop={spec:study,rows}
        }
        if(name==='upgrade'){
            assert.deepEqual(study.axes['/grid/economy/world/trials'][0],JSON.parse(await readFile('src/world_design.json')))
            assert.equal(rows[7].design_sales_m,workshop.rows[22].design_sales_m)
            const prices=JSON.parse(await readFile('src/world_prices.json'))
            const digest=worldReport(wasm,workshop,{spec:study,rows},prices)
            assert.equal(digest,await readFile('WORLD_LEDGER.md','utf8'),'Rebuild the world comparison')
        }
        if(name==='sharing'){
            const guide=await readFile(new URL('../PROGRESS.md',import.meta.url),'utf8')
            const whole=v=>Math.round(v).toLocaleString('en-US')
            const start=wasm.selectCase(study,0)
            wasm.open(start.grid)
            const opening=wasm.replay(start.plan)
            assert.equal(opening.progress.length,24)
            assert.equal(opening.outcomes.length,24*12)
            for(const r of opening.progress.filter(r=>r.year===2027||r.year%5===0)){
                const cells=[r.real_basic_iqd,r.real_dividend_iqd,r.real_common_iqd,r.real_extra_iqd,r.real_service_iqd].map(whole)
                assert(guide.includes('| '+r.year+' | '+cells.join(' | ')+' |'),'Update resident progress table')
            }
            const first=opening.monthly.find(m=>m.family_issue_m>1e-6)
            assert.deepEqual([first.year,first.month],[2030,1])
            for(const r of opening.progress.filter(r=>r.year===2027||r.year%5===0)){
                const orders=[r.year,...[r.real_request_iqd,r.real_extra_iqd,r.real_unfilled_iqd].map(whole)]
                assert(guide.includes('| '+orders.join(' | ')+' |'),'Update additional orders')
                if(r.year===2045)continue
                const track=opening.construction.filter(s=>s.year===r.year&&['rail','transit'].includes(s.id))
                const km=track.reduce((sum,s)=>sum+s.operational,0)
                const transit=[r.year,whole(km),r.transit_km.toFixed(1),(r.transit_local_iqd_m/1000).toFixed(2),
                    r.transit_fx_m.toFixed(2),r.transit_power_gwh.toFixed(2)]
                assert(guide.includes('| '+transit.join(' | ')+' |'),'Update public transport table '+r.year)
                assert.equal(r.essentials_30_pct,null)
            }
            function alternative(change){
                const inputs=structuredClone(start.grid)
                Object.assign(inputs.economy,change)
                wasm.open(inputs)
                return wasm.replay(start.plan)
            }
            const protectedChoice=alternative({index_choice:true})
            const checkPair=(title,values)=>{
                const row='| '+title+' | '+values.map(whole).join(' | ')+' |'
                assert(guide.includes(row),'Refresh the provision comparison in PROGRESS.md. Expected '+row)
            }
            for(const [title,key] of [
                ['Basket left after direct provision','real_basket_iqd'],
                ['Choice allowance after inflation','real_choice_iqd'],
                ['Extra needed for minimum quantities','real_floor_topup_iqd'],
                ['Unfilled domestic amount to deduct','real_domestic_gap_iqd'],
                ['Basic order delivered','real_basic_iqd'],
                ['Services supplied directly at cost','real_service_iqd']
            ])checkPair(title,[opening.progress[0][key],opening.progress.at(-1)[key]])
            for(const [title,amount] of [
                ['Basic order and direct services',b=>b.progress.at(-1).real_package_iqd],
                ['Cash dividend',b=>b.progress.at(-1).real_dividend_iqd],
                ['Extra orders filled',b=>b.progress.at(-1).real_extra_iqd],
                ['Closing FX reserves in 2050, million 2024 USD',b=>b.years.at(-1).closing_fx_bn*1000],
                ['Months short of basics over 2027–2050',b=>b.score.basic],
                ['Months with wider gaps over 2027–2050',b=>b.score.wider]
            ])checkPair(title,[amount(opening),amount(protectedChoice)])
            const purchases=book=>whole(book.years.at(-1).household_bn*1000/book.years.at(-1).residents_m)
            const road=alternative({annual_trains_per_route:0}).progress.at(-1)
            const rail=opening.progress.at(-1)
            assert(guide.includes(road.transit_km.toFixed(1)+' place-km per resident'))
            assert(guide.includes('$'+(rail.transit_fx_m-road.transit_fx_m).toFixed(2)+' million'))
            const imported=alternative({local_transit_equipment:false})
            const foreign=imported.progress.at(-1)
            assert(guide.includes('$'+(foreign.transit_fx_m-rail.transit_fx_m).toFixed(2)+' million'))
            assert(guide.includes('| Operating imports, $m | '+foreign.transit_fx_m.toFixed(2)+' | '+rail.transit_fx_m.toFixed(2)+' |'))
            assert(guide.includes('| Annual household purchases per resident, 2024 USD | '+purchases(imported)+' | '+purchases(opening)+' |'))
            for(const amount of [0,100000]){
                const book=alternative({additional_request_iqd:amount})
                assert(guide.includes('$'+purchases(book)+' with '+(amount?'a direct':'no additional')))
                if(!amount)assert(book.monthly.every(m=>m.family_orders_m===0&&m.family_issue_m===0))
            }
            wasm.open(start.grid)
            for(const r of rows){
                const label=r.case?whole(Object.values(r.changes)[0]*100)+'%':'Original study'
                const cells=[label,whole(r.real_common_iqd),whole(r.purchases_per_resident),r.wider_gap_months,r.cash_and_basic_pass?'Pass':'Shortfall']
                assert(guide.includes('| '+cells.join(' | ')+' |'),'Update sharing comparison')
            }
            const total=(rows,key)=>rows.reduce((a,r)=>a+r[key],0).toFixed(2)
            assert.equal(total(opening.partnerships,'margin_after_work_m'),'-52.66')
            assert.equal(total(opening.partnerships.filter(r=>r.year===2050),'repeats_m'),'5.59')
            assert.equal(rows[1].real_dividend_iqd,0)
            assert(rows[5].real_common_iqd>rows[4].real_common_iqd)
            assert(rows[5].purchases_per_resident<rows[4].purchases_per_resident)
        }
        if(name==='rail_delivery'){
            assert.equal(rows[79].wider_gap_months,124)
            assert.equal(Math.round(rows[79].purchases_per_resident),92192)
            assert(rows[79].machinery_fx_bn>rows[29].machinery_fx_bn)
            assert(rows[79].rail_cities===139&&rows[69].wider_gap_months<rows[29].wider_gap_months)
            const guide=await readFile(new URL('../NETWORKS.md',import.meta.url),'utf8')
            for(const i of [0,29,39,69,79,80]){
                const v=rows[i]
                const data=[i,Math.round(v.rail_offer_m).toLocaleString('en-US'),Math.round(v.purchases_per_resident).toLocaleString('en-US'),
                    Math.round(v.real_common_iqd).toLocaleString('en-US'),v.wider_gap_months,v.machinery_fx_bn.toFixed(2),v.trade_net_bn.toFixed(2)]
                assert(guide.includes('| '+data.join(' | ')+' |'),'Update city comparison '+i)
            }
        }
        if(name==='networks'){
            const all=rows.at(-1)
            assert.equal(all.rail_cities,139)
            assert.equal(run.city_rail.length,24*139)
            assert.equal(run.networks.length,24)
            assert.equal(run.networks[0].cities,0)
            assert.equal(run.networks.at(-1).injuries_avoided,null)
            assert.equal(run.networks.at(-1).urban_m_km,all.rail_offer_m)
            assert(all.rail_offer_m>4*rows[0].rail_offer_m)
            assert(all.recovered_t>0&&rows[31].recovered_t===0)
            assert.equal(rows[25].recovered_t,0)
            assert(rows[29].computing_gwh<rows[25].computing_gwh)
            assert(rows[32].purchases_per_resident>rows[16].purchases_per_resident)
            assert(rows[32].purchases_per_resident<rows[0].purchases_per_resident)
        }
        if(name==='sourcing'){
            const guide=await readFile(new URL('../IMPORTS.md',import.meta.url),'utf8')
            const two=x=>x.toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2})
            for(const r of run.import_balance.filter(r=>r.year>=2035&&r.year%5===0)){
                const cells=[r.year,...[r.rail_places_m_km,r.rail_build_fx_m,r.rail_equipment_fx_m].map(two),
                    Math.ceil(r.car_break_even).toLocaleString('en-US'),two(r.cumulative_rail_fx_m/1000)]
                assert(guide.includes('| '+cells.join(' | ')+' |'),'Update import comparison for rail in '+r.year)
            }
            const passed=rows.slice(1).filter(r=>r.cash_and_basic_pass)
            assert.equal(passed.length,8)
            assert(passed.every(r=>['household','machines'].every(k=>r.changes['/grid/economy/local_bids/'+k])))
            assert(rows.every(r=>r.basic_gap_months===0))
            for(const r of [...passed,rows[1],rows[28],rows[30]]){
                const active=Object.keys(r.changes).filter(k=>r.changes[k]).map(k=>k.split('/').at(-1)).sort()
                const data=[r.case,active.join(', ')||'none',r.wider_gap_months,
                    Math.round(r.purchases_per_resident).toLocaleString('en-US'),
                    ...[r.exports_bn,r.imports_bn,r.trade_net_bn].map(x=>x.toFixed(2))]
                assert(guide.includes('| '+data.join(' | ')+' |'),'Update sourcing comparison for case '+r.case)
            }
            assert.equal(run.import_products.length,45)
            assert.equal(run.import_balance.length,24)
            assert.equal(run.import_channels.length,120)
            assert.equal(run.cbi_imports.length,10)
            assert.equal(rows.at(-1).trade_net_bn,rows[0].trade_net_bn)
            assert.equal(rows[1].sourcing_saved_bn,0)
            assert(!rows[1].cash_and_basic_pass)
            assert(rows[1].imports_bn<rows[0].imports_bn)
            assert(rows[1].purchases_per_resident<rows[0].purchases_per_resident)
            assert.equal(new Set(rows.slice(1).map(r=>JSON.stringify(r.changes))).size,32)
            assert.equal(Math.ceil(run.import_balance.at(-1).car_break_even),24709)
        }
        if(name==='partners'){
            assert.equal(rows[1].repeat_partners,0)
            assert.equal(rows[3].joint_partners,4)
            assert.equal(rows[4].exports_bn,rows[0].exports_bn)
            assert.equal(run.partnerships.find(r=>r.year===2050&&r.partner==='Türkiye'&&r.kind==='joint service').matched,300)
        }
        if(name==='local'){
            const observed=JSON.parse(await readFile(new URL('../src/supply_evidence.json',import.meta.url)))
            assert.equal(rows[47].rail_cities,139)
            assert.equal(rows[39].redirected_m,0)
            assert(rows[47].redirected_m>0&&rows[47].fleet_made_m>rows[31].fleet_made_m)
            assert(rows[47].extra_iqd>rows[43].extra_iqd)
            const published=await readFile(new URL('../LOCAL_LEDGER.md',import.meta.url),'utf8')
            assert.equal(localReport(wasm,study,rows,observed),published,'Rebuild local supply tables')
        }
        if(name==='horizons'){
            assert.equal(rows[18].new_offers_bn,0)
            assert(rows[22].new_offers_bn>rows[6].new_offers_bn)
            assert(rows[22].visitor_trips_m>rows[21].visitor_trips_m)
            assert(rows[30].visitor_rooms<rows[22].visitor_rooms)
            const published=await readFile(new URL('../TOURISM_LEDGER.md',import.meta.url),'utf8')
            assert.equal(tourismReport(wasm,study,rows),published,'Rebuild the visitor and industry tables')
        }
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
            assert(Math.abs(rows[8].visitor_trips_m-rows[13].visitor_trips_m)<1e-10)
        }
    }
    console.log('Native and Wasm national experiments agree across '+checked+' runs and the selected replays.')
}finally{
    await rm(dir,{recursive:true,force:true})
}
