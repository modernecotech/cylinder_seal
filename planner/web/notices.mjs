// Build-time licence inventory for desktop and browser releases, including build dependencies.
import {execFileSync} from 'node:child_process'
import {readdirSync,readFileSync} from 'node:fs'
import {dirname,join} from 'node:path'
const web=process.argv[2]==='--web'
const host=web?'wasm32-unknown-unknown':execFileSync('rustc',['-vV'],{encoding:'utf8'}).match(/^host: (.+)$/m)[1]
const metadata=JSON.parse(execFileSync('cargo',['metadata','--format-version','1','--locked','--offline','--filter-platform',host,...(web?['--manifest-path','web/Cargo.toml']:[])],{maxBuffer:64*1024*1024}))
console.log('Cylinder Seal • Iraq offline national planner')
console.log('geoBoundaries and Wikimedia Commons, IRQ-ADM1-90741666, CC0 1.0')
console.log('https://www.geoboundaries.org/api/current/gbOpen/IRQ/ADM1/')
console.log('Cargo metadata for',host,'including build and test dependencies')
for(const pkg of metadata.packages){
    console.log(pkg.name,pkg.version,pkg.license??'')
    console.log(pkg.repository??'',pkg.authors.join(', '))
    if(pkg.source){
        console.log('https://crates.io/crates/'+pkg.name+'/'+pkg.version)
        const root=dirname(pkg.manifest_path)
        for(const name of readdirSync(root,{recursive:true}).sort()){
            if(!/(^|\/)(copying|licen[sc]e|notice|copyright|ofl\.)[^/]*$/i.test(name))continue
            if(!/^[^.]+$|\.(txt|md|html|rst)$/i.test(name.split('/').pop()))continue
            const f=join(root,name)
            try {console.log(name,readFileSync(f,'utf8'))}
            catch(err){if(err.code!=='EISDIR')throw err}
        }
    }
    console.log('-'.repeat(72))
}
