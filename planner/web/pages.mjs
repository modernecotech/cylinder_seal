// Always rerun the comparison on the actual Wasm module and input pack.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdir,readFile,writeFile} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'
import {testedRuntime} from './runner.mjs'

assert(process.argv[2],'Pass a new directory for the GitHub Pages artifact')
const dest=resolve(process.argv[2])
const root=fileURLToPath(new URL('../',import.meta.url))
const run=(...args)=>execFileSync(process.execPath,args,{cwd:root,stdio:'inherit'})
const reuse=process.argv.includes('--tested-runtime')
if(reuse && !testedRuntime()){
    console.log('Runtime changed. The full national planner workflow handles publication.')
    process.exit(0)
}
run('web/check.mjs','--release')
run('web/check-delivery.mjs')
const report=JSON.parse(await readFile(join(root,'target/native-check.json'),'utf8'))
assert.equal(report.releaseReady,true)
if(!reuse)run('web/match-accounts.mjs')
run('web/preview.mjs')
const source=await readFile(join(root,'target/native-preview.html'),'utf8')
const warning='<p class="warning"><strong>Development build.</strong> The native solver still differs from the national study. Results are for testing only.</p>'
assert(source.includes(warning),'Review the release disclosure after a template change')
const sha=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim()
assert(/^[0-9a-f]{40}$/.test(sha))
const repo='https://github.com/modernecotech/cylinder_seal/blob/'+sha+'/planner/'
const total=Object.keys(report.coverage).length
const matched=total-report.missingOrIncomplete.length-report.differentValues.length
const detail=report.reviewed?' <a href="'+repo+'record-differences.csv">See the differences</a>.':''
const note='<p class="warning"><strong>National simulation.</strong> Results depend on assumptions about buyers, prices and delivery capacity. Individual access remains unverified. '+
    '<a href="'+repo+'README.md#national-comparison">'+matched+' of '+total+' ledgers match in a separate replication of the historical study</a>.'+detail+'</p>'
const page=source.replace(warning,note)
    .replace('LOCAL TEST','NATIONAL SIMULATION')
    .replace('Native solver verification','Iraq national planner')
    .replace('</main>','<footer><a href="'+repo+'README.md">Guide and assumptions · '+sha.slice(0,7)+'</a> · <a href="./THIRD-PARTY-NOTICES.txt">Software and data credits</a></footer></main>')
for(const marker of ['NATIONAL SIMULATION','Iraq national planner',note,'./THIRD-PARTY-NOTICES.txt'])
    assert(page.includes(marker),'Missing publication detail '+marker)
const notices=execFileSync(process.execPath,['web/notices.mjs','--web'],{cwd:root,maxBuffer:64*1024*1024})
await mkdir(dest)
await writeFile(join(dest,'index.html'),page,{flag:'wx'})
await writeFile(join(dest,'THIRD-PARTY-NOTICES.txt'),notices,{flag:'wx'})
run('web/test-browser.mjs',join(dest,'index.html'))
