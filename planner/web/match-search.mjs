// Compare each desktop Parquet score with a fresh Rust/Wasm computation.
// No scenario, policy or reference output enters the solver.
import assert from 'node:assert/strict'
import {readFile} from 'node:fs/promises'
import {Worker,workerData,isMainThread} from 'node:worker_threads'
import {availableParallelism} from 'node:os'
import {join,resolve} from 'node:path'
import {createInterface} from 'node:readline'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {openSolver} from './solver.mjs'

if (isMainThread) {
    const directory=resolve(process.argv[2])
    const receipt=JSON.parse(await readFile(join(directory,'receipt.json')))
    assert.equal(receipt.count,1048576)
    const [header,...data]=(await readFile(join(directory,'policies.csv'),'utf8')).trim().split(/\r?\n/)
    const keys=header.split(',')
    const rows=data.map(line=>Object.fromEntries(line.split(',').map((v,i)=>[keys[i],v])))
    assert.equal(rows.length,8192)
    const count=Math.min(availableParallelism(),Number(process.env.RAYON_NUM_THREADS??8),rows.length)
    assert(Number.isInteger(count)&&count>0)
    await Promise.all(Array.from({length:count},(_,i)=>new Promise((resolve,reject)=>{
        const worker=new Worker(new URL(import.meta.url),{workerData:{
            directory,grid:receipt.grid,rows:rows.slice(Math.floor(i*8192/count),Math.floor((i+1)*8192/count))
        }})
        worker.on('error',reject)
        worker.on('exit',code=>code===0?resolve():reject(Error('Worker exited with '+code)))
    })))
    console.log('All 1,048,576 Wasm scores and 8,192 policy summaries matched the native search.')
} else {
    const solver=await openSolver(name=>readFile(new URL('../target/browser/'+name,import.meta.url)))
    solver.open(workerData.grid)
    const {directory,rows}=workerData
    const fields=Object.keys(solver.score(0))
    const names={basic:'basic_gaps',wider:'wider_gaps'}
    const columns=fields.map(k=>names[k]??k)
    const lowId=Number(rows[0].policy), highId=Number(rows.at(-1).policy)
    assert.equal(highId-lowId+1,rows.length)
    const sql='SELECT '+columns.join(',')+' FROM scenarios WHERE policy BETWEEN '+lowId+' AND '+highId+' ORDER BY policy,stress'
    const child=spawn('target/release/cylinder-plan',['sql','--results',directory,sql],{
        stdio:['ignore','pipe','inherit'],env:{...process.env,TOKIO_WORKER_THREADS:'1'}
    })
    const finished=once(child,'close')
    const reader=createInterface({input:child.stdout,crlfDelay:Infinity})
    const stream=reader[Symbol.asyncIterator]()
    const close=(a,b,key,id)=>{
        if(!(Math.abs(a-b)<=1e-8+Math.abs(a)*1e-12))throw Error('Plan '+id+' '+key+' '+a+' versus '+b)
    }
    try {
        assert.equal((await stream.next()).value,columns.join(','))
        for(const row of rows){
            let low=Infinity,sum=0,fx=Infinity,net=Infinity,purchases=Infinity,wider=0,pass=true
            for(let stress=0;stress<128;stress++){
                const id=stress*8192+Number(row.policy)
                const score=solver.score(id)
                assert.equal(score.id,id)
                const native=(await stream.next()).value.split(',')
                for(const [i,key] of fields.entries())close(+native[i],score[key],key,id)
                low=Math.min(low,score.hdi)
                sum+=score.hdi/128
                wider=Math.max(wider,score.wider)
                fx=Math.min(fx,score.min_fx_bn)
                net=Math.min(net,score.net_fx_bn)
                purchases=Math.min(purchases,score.household_bn)
                pass &&= score.basic===0&&score.min_fx_bn>=-1e-9&&score.peak_arrears_bn<=1e-9&&score.service_fx_gap_bn<=1e-9
            }
            assert.equal(pass,String(row.pass)==='true')
            for(const [key,value] of Object.entries({worst_hdi:low,mean_hdi:sum,wider_gaps:wider,min_fx_bn:fx,net_fx_bn:net,household_bn:purchases})){
                close(+row[key],value,key,row.policy)
            }
        }
        assert((await stream.next()).done)
        assert.equal((await finished)[0],0)
    }finally{reader.close();child.kill()}
}
