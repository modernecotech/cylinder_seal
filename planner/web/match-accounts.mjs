// Replay the reference plan on both platforms. Compare every statement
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
const path=new URL('../target/browser/',import.meta.url)
const solver=await openSolver(name=>readFile(new URL(name,path)))
const {reference}=solver.open()
const book=solver.replay(reference)
const folder=await mkdtemp(join(tmpdir(),'cylinder-accounts-'))
try{
    const directory=join(folder,'accounts')
    execFileSync(resolve(process.argv[2]??'target/release/cylinder-plan'),['replay',String(reference),directory])
    let tables=0,records=0,fields=0
    for(const [name,entries] of Object.entries(book)){
        if(!Array.isArray(entries))continue
        const file=name==='years'?'economic_path':name
        const csv=rows(await readFile(join(directory,file+'.csv'),'utf8'))
        const keys=csv.next().value
        if(entries.length===0){
            const headers = {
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
                // The inherited balance sheet precedes all programme-month fields.
                if(v===undefined && name==='national_accounts' && i===1 && entry.year===2026){
                    assert.equal(text,'',keys[k]+' has no opening value')
                    fields++
                    continue
                }
                const equal=typeof v==='number'?
                    text.trim()!=='' && Number.isFinite(v) && Math.abs(v-Number(text))<=1e-7+1e-12*Math.abs(v):
                    text===(v===null || (v===undefined && name==='firms' && keys[k]==='denied_visits' && entry.id!=='tourism')?'':String(v))
                if(!equal)throw Error(name+' row '+i+' '+keys[k]+' desktop '+text+' browser '+v)
                fields++
            }
        }
        assert.equal(i,entries.length,name)
        tables++
        records+=i
    }
    assert(tables>0)
    console.log('Desktop and browser agree on',tables,'ledgers,',records,'records and',fields,'fields.')
}finally{await rm(folder,{recursive:true,force:true})}
