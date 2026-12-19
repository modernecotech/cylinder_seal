// Offline preparation only. See NETWORKS.md for the release and source paths.
import {readFileSync} from 'node:fs'
import {join} from 'node:path'
import {gunzipSync} from 'node:zlib'
import assert from 'node:assert/strict'
const [file,root]=process.argv.slice(2)
const names={5080:'Amarah',3303:'Baghdad',3768:'Baqubah',5262:'Basra',4477:'Diwaniyah',854:'Duhok',2345:'Erbil',2957:'Fallujah',3861:'Hillah',3462:'Karbala',2835:'Kirkuk',4735:'Kut',1410:'Mosul',4039:'Najaf',5015:'Nasiriyah',2496:'Ramadi',4699:'Samawah',3907:'Sulaymaniyah'}
const byId=new Map()
for(const raw of gunzipSync(readFileSync(file)).toString().split(/\r?\n/)){
    if(!raw.startsWith('368,Iraq,,IRQ,IQ,'))continue
    const row=raw.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(x=>x.replace(/^"|"$/g,''))
    assert.equal(row.length,34)
    const id=+row[5],year=+row[8]
    if(year<2027||year>2050)continue
    if(!byId.has(id))byId.set(id,{id,name:names[id]||row[6],population:Array(24).fill(null)})
    const city=byId.get(id)
    assert.equal(city.population[year-2027],null)
    city.population[year-2027]=Math.round(+row[20]*1000)
    if(year===2050)Object.assign(city,{area:+row[21],lat:+(+row[9]).toFixed(5),lon:+(+row[10]).toFixed(5)})
}
const cities=[...byId.values()].sort((a,b)=>a.id-b.id)
assert.equal(cities.length,139)
for(const city of cities){
    assert(city.area>0&&city.population.at(-1)>0)
    const slug=names[city.id]
    if(!slug)continue
    const s=JSON.parse(readFileSync(join(root,'cities/catalogue/west-asia/Iraq',slug,'engineering/outline/summary.json')))
    const r=s.network.summary
    assert.equal(s.city.name,slug)
    city.outline={km:r.route_km,lines:r.lines,stations:r.operational_station_complexes,trains:r.total_trainsets,
        annual_train_km:r.annual_train_km,installed_usd:s.costs.installed_capital_usd.base}
}
assert.equal(cities.filter(c=>c.outline).length,18)
console.log('[\n'+cities.map(c=>'  '+JSON.stringify(c)).join(',\n')+'\n]')
