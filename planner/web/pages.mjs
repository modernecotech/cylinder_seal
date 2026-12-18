// Create a fresh, static Pages directory only after a live comparison of
// this exact Wasm binary and input pack. Never trust an old ready flag.
import {execFileSync} from 'node:child_process'
import {mkdir,readFile,writeFile} from 'node:fs/promises'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'

const dest=process.argv[2]
assert(dest,'Pass a new directory for the GitHub Pages artifact')
const root=fileURLToPath(new URL('../',import.meta.url))
const run=(...args)=>execFileSync(process.execPath,args,{cwd:root,stdio:'inherit'})
run('web/check.mjs','--release')
run('web/match-accounts.mjs')
run('web/preview.mjs')
const source=await readFile(join(root,'target/native-preview.html'),'utf8')
const warning='<p class="warning"><strong>Development build.</strong> The native solver still differs from the national study. Results are for testing only.</p>'
assert(source.includes(warning),'Review the release disclosure after a template change')
const page=source.replace(warning,
    '<p class="warning"><strong>National simulation.</strong> Buyer demand, delivery capacity and future prices depend on assumptions. Outcomes are scenarios. Individual access remains unverified. <a href="./THIRD-PARTY-NOTICES.txt">Software and data credits</a></p>')
    .replace('LOCAL TEST','NATIONAL SIMULATION')
    .replace('Native solver verification','Iraq national planner')
const notices=execFileSync(process.execPath,['web/notices.mjs','--web'],{cwd:root,maxBuffer:64*1024*1024})
await mkdir(dest)
await writeFile(join(dest,'index.html'),page,{flag:'wx'})
await writeFile(join(dest,'THIRD-PARTY-NOTICES.txt'),notices,{flag:'wx'})
