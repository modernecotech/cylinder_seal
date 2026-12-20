// Only reuse the completed 1,048,576-plan cross-check for the same code and
// inputs. Any runtime change goes through the full national planner workflow.
import {execFileSync} from 'node:child_process'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {digest} from './release.mjs'

export function testedRuntime() {
    const cwd=fileURLToPath(new URL('../',import.meta.url))
    const review=JSON.parse(readFileSync(new URL('../tests/release-review.json',import.meta.url)))
    const files=['src','iraq','experiments','Cargo.toml','Cargo.lock','web/Cargo.toml','web/Cargo.lock',
        'web/src','web/solver.mjs','web/search.mjs','web/preview.mjs','web/preview.html','web/experiments.mjs','web/progress.mjs','web/imports.mjs','web/networks.mjs','web/navigation.mjs','web/atlas.css','web/river.svg','web/journeys.mjs','web/journeys.html','web/world.html','web/world.mjs','web/infrastructure.html','web/infrastructure.mjs','web/welcome.html','web/welcome.mjs','web/living.mjs','web/choices.mjs','web/government.html','web/government.mjs','evidence/local-services.json','web/delivery.mjs','web/build.sh']
    const git=(...args)=>execFileSync('git',args,{cwd})
    return digest(git('ls-tree','HEAD','--',...files))===review.runtime &&
        !git('status','--porcelain','--untracked-files=all','--',...files).length
}
