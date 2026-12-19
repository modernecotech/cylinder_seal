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
console.log('Iraq urban centres, 2027–2050. United Nations DESA, Population Division, World Urbanization Prospects 2025, city population and surface data. https://population.un.org/wup/downloads/?tab=Cities')
console.log('18 city design estimates adapted from OpenSourceRail, Hayder Aziz and contributors, CC BY-SA 4.0. https://github.com/modernecotech/OpenSourceRail/tree/a4767abae4f7a244cc1a6f888c437809e6b84c9b/cities/catalogue/west-asia/Iraq')
console.log('OpenSourceDataCentre, national task and equipment inputs. https://github.com/modernecotech/OpenSourceDataCentre/tree/main/data/ai-ready')
console.log('EcoCollect national material and recovery inputs. https://github.com/modernecotech/EcoCollect/tree/main/national')
console.log('Iraq 2024 import reference data and derived group totals')
console.log('Central Bank of Iraq, imports by SITC · https://cbi.iq/static/uploads/up/file-179430013424782.pdf')
console.log('UN Comtrade, Iraq 2024, HS 2017, world imports · https://comtradeplus.un.org/')
console.log('World Bank WITS, passenger vehicle purchases · https://wits.worldbank.org/trade/comtrade/en/country/IRQ/year/2024/tradeflow/Imports/partner/ALL/product/8703')
console.log('UNSD HS 2017 to BEC concordance via https://github.com/insongkim/concordance/tree/de8517e0fa2b6cd0de8c02bcb7ba4583cde76aa7/data-raw')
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
