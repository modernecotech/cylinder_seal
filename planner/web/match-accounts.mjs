// Replay both public plans on both platforms. Compare every statement
// independently of the comparison against the national research study.
import { strict as assert } from 'node:assert'
import { execFileSync } from 'node:child_process'
import { mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join,resolve } from 'node:path'
import { openSolver } from './solver.mjs'

// The Rust CSV writer quotes commas, line breaks and double quotes. Use the
// Wasm value type to distinguish a text identifier from a numeric field.
function* rows(text) {
    let row=[],cell='',quoted=false
    for(let i=0;i<text.length;i++){
        const c=text[i]
        if(c==='"'){
            if(quoted && text[i+1]==='"'){cell+='"';i++}
            else quoted=!quoted
        }else if(!quoted && (c===',' || c==='\n')){
            row.push(cell)
            cell=''
            if(c==='\n'){yield row;row=[]}
        }else if(c!=='\r' || quoted)cell+=c
    }
    assert(!quoted && !cell.length && !row.length,'incomplete statement')
}
// CSV needs one header for all years. JSON omits attributes that do
// not apply to a row. Recognise only those specific cases and require
// an empty CSV cell. Zero and an unknown return remain distinct.
const housing=new Set(['finishing_bn','pipeline_ready','after_december_service','pipeline_unfunded','pipeline_waiting'])
const family=new Set(['further_issue_bn','family_short_bn','family_tooling_bn','forward_tools_bn','released_capacity_bn'])
const market=new Set(['buyer_pool_bn','generic_repeat_bn','unreached_bn','market_collected_bn',
    'market_request_bn','market_paid_units','market_repeat_units','market_repeat_bn','returned_bn'])
const priced=new Set(['unit_price','new_units','repeat_units','paid_units'])
function noAttribute(book,name,row,key){
    switch(name){
    case 'national_accounts':return row.year===2026
    case 'firms':return key==='denied_visits' && row.id!=='tourism'
    case 'construction':return housing.has(key) && (row.year===2026 || row.id!=='homes')
    case 'uses':return family.has(key) && (row.year===2026 || row.payer!=='household')
    case 'gateway_lines':
        if(['network','units_per_bn','reserved_bn'].includes(key))return row.product!=='Logistics & distribution'
        return key==='additional_factory' && ![...book.makers,...book.transit_work].some(r=>r.offer===row.product)
    case 'monthly':
    case 'foreign_account':
        if(['processor_pending_m','processor_returns_m'].includes(key))
            return !book.processor_invoices.some(i=>i.year===row.year)
        if(['local_export_saving_m','local_capital_saving_m'].includes(key))
            return !book.processor_invoices.some(i=>i.year===row.year&&i.month===row.month&&i.channel===(key==='local_export_saving_m'?'export':'asset'))
        return false
    case 'trade':
        if(row.year===2026)return !Object.hasOwn(book.trade[0],key)
        if(priced.has(key))return !Object.hasOwn(row,'unit_price')
        if(market.has(key))return !Object.hasOwn(row,'market_request_bn')
        if(key==='visitor_trips_m')return row.product!=='Tourism & hospitality'
        if(key.startsWith('quote_'))return !Object.hasOwn(row,'quote_fixed')
        if(key==='upstream'||key==='upstream_ready')return ![...book.makers,...book.transit_work].some(r=>r.offer===row.product)
        return false
    default:return false
    }
}
const path=new URL('../target/browser/',import.meta.url)
const solver=await openSolver(name=>readFile(new URL(name,path)))
const {reference}=solver.open()
const folder=await mkdtemp(join(tmpdir(),'cylinder-accounts-'))
async function compare(plan){
    const book=solver.replay(plan)
    const directory=join(folder,String(plan))
    execFileSync(resolve(process.argv[2]??'target/release/cylinder-plan'),['replay',String(plan),directory])
    let tables=0,records=0,fields=0
    for(const [name,entries] of Object.entries(book)){
        if(!Array.isArray(entries))continue
        const file=name==='years'?'economic_path':name
        const csv=rows(await readFile(join(directory,file+'.csv'),'utf8'))
        const keys=csv.next().value
        if(entries.length===0){
            const headers = {
                world_trials:'year,product,hs,annual_units,units_per_staff_hour,direct_cents,operations_cents,capital_cents,shipping_cents,indirect_cents,markup_cents,bid_cents,rival_cents,faster,reliable,preferred,productive,status,eligible,awards_usd,investment_usd,receipts_usd,repeat_usd,net_fx_usd,installed_units,delivered_units,documented_trial_usd,documented_repeat_usd',
                household_sales:'year,month,category,product,unit,share,optional_m,local_wallet_m,import_wallet_m,domestic_units,domestic_issue_iqd_m',
                claims:'year,month,due,group,kind,created_m,paid_m',
                input_orders:'area,year,month,category,suppliers,requested_m,imported_m,delivered_m,unmet_m',
                grid_runoff:'year,infra_available_m,infra_capital_m,infra_grant_m,infra_new_m,infra_opening_m,infra_revaluation_m,infra_paid_m,infra_interest_m,infra_closing_m,infra_unused_grant_m,infra_unused_loan_m',
            }
            assert.ok(Object.hasOwn(headers,name),name)
            assert.deepEqual(keys,headers[name].split(','))
        }else assert.deepEqual([...keys].sort(),[...new Set(entries.flatMap(row=>Object.keys(row)))].sort(),name)
        let i=0
        for(const row of csv){
            const entry=entries[i++]
            assert(entry && row.length===keys.length,name+' row '+i)
            for(let k=0;k<keys.length;k++){
                const v=entry[keys[k]],text=row[k]
                if(v===undefined){
                    assert(noAttribute(book,name,entry,keys[k]),name+' row '+i+' missing '+keys[k])
                    assert.equal(text,'',keys[k]+' has no applicable value')
                    fields++
                    continue
                }
                const equal=typeof v==='number'?
                    text.trim()!=='' && Number.isFinite(v) && Math.abs(v-Number(text))<=1e-7+1e-12*Math.abs(v):
                    text===(v===null?'':String(v))
                if(!equal)throw Error(name+' row '+i+' '+keys[k]+' desktop '+text+' browser '+v)
                fields++
            }
        }
        assert.equal(i,entries.length,name)
        tables++
        records+=i
    }
    assert.equal(tables,75)
    console.log('Plan',plan,'· Desktop and browser agree on',tables,'ledgers,',records,'records and',fields,'fields.')
}
try{
    await compare(reference-31)
    await compare(reference)
}finally{await rm(folder,{recursive:true,force:true})}
