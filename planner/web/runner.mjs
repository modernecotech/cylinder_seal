// Public testing channel. Only pages.mjs can create a verified release.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
import {mkdir,readFile,writeFile} from 'node:fs/promises'
import {join,resolve} from 'node:path'
import {fileURLToPath} from 'node:url'

assert(process.argv[2],'Supply a new preview directory')
const out=resolve(process.argv[2])
const root=fileURLToPath(new URL('../',import.meta.url))
const run=(...args)=>execFileSync(process.execPath,args,{cwd:root,stdio:'inherit'})
run('web/check.mjs')
const report=JSON.parse(await readFile(join(root,'target/native-check.json'),'utf8'))
assert.equal(typeof report.releaseReady,'boolean')
if(report.releaseReady){
    console.log('Reference checks passed. The full planner workflow handles publication.')
    process.exit(0)
}
run('web/preview.mjs')
const local=await readFile(join(root,'target/native-preview.html'),'utf8')
const sha=execFileSync('git',['rev-parse','HEAD'],{cwd:root,encoding:'utf8'}).trim()
assert(/^[0-9a-f]{40}$/.test(sha))
const guide='https://github.com/modernecotech/cylinder_seal/blob/'+sha+'/planner/README.md'
const total=Object.keys(report.coverage).length
const matched=total-report.missingOrIncomplete.length-report.differentValues.length
const page=local.replace('LOCAL TEST','DEVELOPMENT PREVIEW')
    .replace('Native solver verification','Iraq national planner · Preview')
    .replace('Results are for testing only.',()=>`Results are for testing only. <a href="${guide}#national-comparison">Compare with the study</a> (${matched} of ${total} ledgers match).`)
    .replace('</main>',()=>`<footer><a href="${guide}">Guide and assumptions · ${sha.slice(0,7)}</a> · <a href="./THIRD-PARTY-NOTICES.txt">Software and data credits</a></footer></main>`)
for(const marker of ['DEVELOPMENT PREVIEW','Development build.','Results are for testing only.',guide+'#national-comparison','./THIRD-PARTY-NOTICES.txt']){
    assert(page.includes(marker),'Missing preview disclosure '+marker)
}
const notices=execFileSync(process.execPath,['web/notices.mjs','--web'],{cwd:root,maxBuffer:64*1024*1024})
await mkdir(out)
await writeFile(join(out,'THIRD-PARTY-NOTICES.txt'),notices,{flag:'wx'})
await writeFile(join(out,'index.html'),page,{flag:'wx'})
run('web/test-browser.mjs',join(out,'index.html'))
