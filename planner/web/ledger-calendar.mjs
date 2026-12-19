import {studyArchive} from './historical.mjs'
// Test-only diagnostics. Never import a solved ledger into either Rust build.
import {createHash} from 'node:crypto'
import {readFile} from 'node:fs/promises'
import {gunzipSync} from 'node:zlib'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
import {fingerprints} from './ledger-contract.mjs'

function byYear(rows){
    const groups=new Map()
    for(const row of rows) {
        assert(Number.isInteger(row.year),'Undated row in annual ledger check')
        if(!groups.has(row.year))groups.set(row.year,[])
        groups.get(row.year).push(row)
    }
    return groups
}
const digest=(rows,fields)=>createHash('sha256')
    .update(JSON.stringify(fingerprints(rows,fields))).digest('hex')

export function periods(rows,fields){
    const result={}
    for(const [year,items] of byYear(rows))result[year]=[items.length,digest(items,fields)]
    return result
}

export function trace(rows,fields,study){
    const groups=byYear(rows)
    const years=new Set([...Object.keys(study).map(Number),...groups.keys()])
    const different=[]
    let agreed=0
    for(const year of [...years].sort((a,b)=>a-b)){
        const [expected,signature]=study[year]??[0,null]
        const items=groups.get(year)??[]
        const actual=items.length
        const reason=expected!==actual?'row count':digest(items,fields)!==signature?'fields or values':null
        if(reason)different.push({year,expected,actual,reason})
        else agreed++
    }
    return {agreed,periods:years.size,different}
}

// Produce a calendar only from a copy that passes every existing column
// digest. The whole-period contract remains the authority on row order.
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
    assert(process.argv[2],'Pass the archived national.json.gz as the argument')
    const load=async name=>JSON.parse(await readFile(new URL('../tests/reference/'+name,import.meta.url),'utf8'))
    const study=studyArchive(JSON.parse(gunzipSync(await readFile(process.argv[2]))))
    const tables=await load('tables.json')
    const columns=await load('columns.json')
    const outputs={}
    for(const [name,{rows,fields}] of Object.entries(tables)){
        const records=study[name]
        assert.equal(records.length,rows,name)
        assert.deepEqual(fingerprints(records,fields),columns[name],name)
        const calendar=periods(records,fields)
        assert.equal(trace(records,fields,calendar).different.length,0,name)
        if(records.length){
            // Work on copies. A different value and a deleted entry must both
            // be isolated to the original year, without shifting later years.
            const i=Math.floor(records.length/2)
            const changed=records.slice()
            const year=records[i].year
            const key=fields.find(field=>field!=='year')
            changed[i]={...records[i],[key]:'changed for calendar verification'}
            const check=why=>assert.deepEqual(
                trace(changed,fields,calendar).different.map(r=>[r.year,r.reason]),[[year,why]],name
            )
            check('fields or values')
            changed.splice(i,1)
            check('row count')
        }
        outputs[name]=calendar
    }
    console.log(JSON.stringify(outputs))
}
