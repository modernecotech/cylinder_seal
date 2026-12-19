// Offline reference-data preparation. No downloads occur when using the planner.
// Run from planner with a new or cached source directory as the argument.
// Only grouped statistics go to stdout. Raw responses stay in the cache.
import {existsSync,mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import {execFileSync} from 'node:child_process'
import {setTimeout as wait} from 'node:timers/promises'
import assert from 'node:assert/strict'

const root=process.argv[2]
assert(root,'Supply a directory outside the repository for raw trade records')
mkdirSync(root,{recursive:true})
const un='https://comtradeapi.un.org'
const revision='de8517e0fa2b6cd0de8c02bcb7ba4583cde76aa7'
let last=0
async function get(file,url,json=true) {
    const dest=join(root,file)
    if(!existsSync(dest)){
        if(url.includes('/preview/')){
            await wait(Math.max(0,last+23000-Date.now()))
            last=Date.now()
        }
        const data=execFileSync('curl',['-fsSL','--max-time','60','--retry','4','--retry-delay','40',url])
        if(json)assert(JSON.parse(data).results||JSON.parse(data).data?.length,'Unexpected response '+file)
        writeFileSync(dest,data)
    }
    const value=readFileSync(dest,'utf8')
    return json?JSON.parse(value):value
}
const ref=(await get('H5.json',un+'/files/v1/app/reference/H5.json')).results
const mapping=await get('mapping.csv','https://raw.githubusercontent.com/insongkim/concordance/'+revision+'/data-raw/HS2017%20to%20BEC%20Conversion%20and%20Correlation%20Tables.csv',false)
const uses=new Map()
for(const line of mapping.trim().split(/\r?\n/).slice(1)){
    const [hs,bec]=line.split(',')
    assert(/^\d{6}$/.test(hs))
    if(!uses.has(hs))uses.set(hs,new Set())
    uses.get(hs).add(bec)
}
function use(hs){
    // Reserve this entire heading once for the alternative journey test.
    if(hs.startsWith('8703'))return 'mixed_usd'
    const options=uses.get(hs)
    if(options?.size!==1)return 'mixed_usd'
    const [b]=options
    if(['112','122','61','62','63','522'].includes(b))return 'consumers_usd'
    if(['41','521'].includes(b))return 'equipment_usd'
    if(['42','53'].includes(b))return 'parts_usd'
    if(['111','121','21','22','31','32','321','322'].includes(b))return 'materials_usd'
    return 'mixed_usd'
}
async function query(file,cmd){
    const r=await get(file,un+'/public/v1/preview/C/A/HS?period=2024&reporterCode=368&flowCode=M&partnerCode=0&partner2Code=0&cmdCode='+cmd+'&customsCode=C00&motCode=0&maxRecords=500')
    assert(r.count===r.data.length&&r.count<500)
    for(const x of r.data){
        assert(x.reporterCode===368&&x.partnerCode===0&&x.partner2Code===0&&x.flowCode==='M'&&x.period==='2024'&&x.classificationCode==='H5'&&x.motCode===0&&x.customsCode==='C00')
        assert(Number.isSafeInteger(x.cifvalue)&&x.cifvalue>=0&&x.cifvalue===x.primaryValue)
    }
    return r.data
}
async function lines(level,name){
    const ids=ref.filter(r=>r.aggrlevel===level).map(r=>r.id).sort(), rows=new Map()
    for(let i=0;i<ids.length;i+=220){
        const codes=ids.slice(i,i+220)
        for(const x of await query(name+'-220-'+i+'.json',codes.join(','))){
            assert(codes.includes(x.cmdCode)&&!rows.has(x.cmdCode))
            if(x.cmdCode==='8703')assert.equal(x.qty,199805,'Review the car benchmark')
            rows.set(x.cmdCode,x.cifvalue)
        }
    }
    return rows
}
const chapters=await query('AG2.json','AG2')
const headings=await lines(4,'heads')
const goods=await lines(6,'goods')
assert.equal(headings.get('8703'),3121801955)
assert.equal(headings.size,1027)
assert.equal(goods.size,3349)
assert.equal(new Set(chapters.map(r=>r.cmdCode)).size,96)
const sum=items=>items.reduce((s,n)=>s+n,0)
const total=sum(chapters.map(r=>r.cifvalue))
assert.equal(total,41886789493,'Review revisions to the 2024 national series')

// Specific headings take precedence over the wider chapter families.
// Every dollar belongs to one family. These are domestic development options.
const groups=[
    ['cars','Passenger cars','8703','Connect city and intercity trains with accessible stations and frequent feeders. Test actual changes in vehicle buying.'],
    ['road','Other road vehicles','8701 8702 8704 8705 8711 8712','Build bus bodies, cargo vehicles, trailers and farm equipment around standard drives.'],
    ['spares','Vehicle parts and bodies','8706 8707 8708 8714','Remanufacture assemblies and supply certified replacement parts.'],
    ['tyres','Tyres and tubes','4011 4012 4013','Retread suitable tyres, test compounds and recover rubber.'],
    ['rail','Rail equipment','86','Build rolling stock, workshops and signalling equipment for open railway interfaces.'],
    ['cooling','Cooling and refrigeration','8415 8418','Design for heat and dust. Make coils, cabinets and controls and recover refrigerant.'],
    ['pumps','Pumps, compressors and valves','8413 8414 8481','Machine pump bodies and impellers with locally serviced motors and seals.'],
    ['farm','Farm and food machinery','8432 8433 8434 8435 8436 8437 8438','Design harvesters, mills, sorters and packing lines with farmers and processors.'],
    ['computing','Computers and data equipment','8471 8473','Assemble repairable workstations, enclosures and power supplies with imported processors.'],
    ['home','Home electrical appliances','8450 8508 8509 8516','Make repairable cookers, washing machines, heaters and appliance housings.'],
    ['comms','Communications and displays','8517 8525 8527 8528','Assemble network terminals and displays. Support upgrades and long-term repairs.'],
    ['power','Power systems and storage','8501 8502 8504 8507 8535 8536 8537 8544','Wind motors and transformers, make cable, assemble switchgear and battery packs.'],
    ['lighting','Lighting','9405 8539','Build efficient fixtures with replaceable power electronics.'],
    ['machines','Industrial and other machinery','84','Develop machine tools, production cells, spares and overhaul workshops.'],
    ['electrical','Other electrical equipment','85','Manufacture electrical assemblies, test instruments and control boards.'],
    ['transport','Other transport','87 88 89','Build river vessels and specialise in certified fleet repair and maintenance.'],
    ['health','Medical and dental equipment','9018 9019 9020 9021 9022 9402','Make clinic furniture, mobility aids and replaceable medical components under quality controls.'],
    ['instruments','Instruments and timepieces','90 91','Develop metrology, calibration, laboratory and optical equipment.'],
    ['furniture','Furniture and bedding','9401 9403 9404','Build modular furniture, seating and locally repairable fittings.'],
    ['rooms','Other fittings and structures','94','Produce prefabricated rooms and building systems with local materials.'],
    ['apparel','Clothing and footwear','61 62 64 65','Connect Iraqi design, cutting, footwear production and retail repair.'],
    ['textile','Textiles and furnishings','50 51 52 53 54 55 56 57 58 59 60 63','Weave fabrics, make carpets and linens and reclaim fibre.'],
    ['medicines','Medicines and pharmaceuticals','30','Qualify pharmaceutical production and testing while protecting access to necessary imports.'],
    ['wash','Hygiene and home supplies','33 34 9619','Formulate soaps and detergents and make reusable packaging.'],
    ['science','Industrial chemicals and fertilisers','28 29 31 32 35 37 38','Produce fertilisers, coatings and industrial inputs with pollution controls.'],
    ['polymer','Plastics and rubber','39 40','Convert feedstocks into pipes, insulation, seals and packaging.'],
    ['jewellery','Jewellery and precious metalwork','71','Develop local design, assay, casting and repair. Charge imported precious metals before counting savings.'],
    ['tableware','Tableware and decorative glass','7013','Combine Iraqi designs with furnace efficiency, quality control and recycled glass. Verify the unusually large reported value.'],
    ['tools','Cutting tools and interchangeable tooling','8207','Supply replaceable tools and reconditioning services to local workshops.'],
    ['pipes','Pipes and fittings','3917 7304 7305 7306 7307','Use approved local resins and steel for pressure-tested pipes and fittings.'],
    ['copper','Copper wire and metal cables','7408 7312','Draw wire and make certified cable systems. Track imported conductor metal separately.'],
    ['machinery_parts','Heavy machinery parts','8431','Rebuild replaceable assemblies for handling and construction equipment.'],
    ['metal','Metals and fabricated products','72 73 74 75 76 78 79 80 81 82 83','Recover scrap and supply rolled sections, castings, tools and fasteners.'],
    ['mineral','Stone, glass and ceramics','25 26 68 69 70','Process minerals into glass, ceramics and tested building products.'],
    ['wood','Wood, paper and print','44 45 46 47 48 49','Use recycled fibre and farm residues for board, paper and printed materials.'],
    ['fuels','Energy and refined products','27','Compare refining, efficiency, electricity and public transport on full system cost.'],
    ['grain','Grain and milling','10 11','Improve storage and milling, growing water-intensive crops only where water costs justify it.'],
    ['produce','Fruit, vegetables and nuts','07 08 20','Fund protected farming, packing, cold storage, canning and refrigerated delivery.'],
    ['oils','Edible oils and fats','15','Test oilseed pressing and refining against imported feedstock and local water use.'],
    ['dairy','Dairy, eggs and honey','04','Develop dairy collection, testing, chilling and local processing.'],
    ['meat','Livestock, meat and fish','01 02 03 05 16','Improve cold chains, food safety, fisheries and feed efficiency.'],
    ['food','Other food and drinks','09 17 18 19 21 22','Make packaged staples, drinks and confectionery. Test local ingredients and imported inputs separately.'],
    ['agriculture','Other agricultural products','06 12 13 14 23','Develop seed supply, nurseries, by-product use and animal feed.'],
    ['culture','Arts, recreation and sport','92 95 97','Manufacture instruments, sports equipment and original toys with Iraqi creators.'],
    ['leather','Leather, travel and accessories','41 42 43 66 67','Make luggage, durable accessories and repair services.'],
    ['other','Remaining merchandise','24 36 71 93 96 99','Assess distinct uses, procurement needs and specialist safety requirements separately.']
].map(([id,name,codes,route])=>({id,name,codes,route,lines:0,consumers_usd:0,equipment_usd:0,parts_usd:0,materials_usd:0,mixed_usd:0,total_usd:0}))
function post(code,amount,field){
    const row=groups.find(g=>g.codes.split(' ').some(p=>code.startsWith(p)))
    assert(row,'unassigned code '+code)
    row[field]+=amount
    row.total_usd+=amount
    if(code.length===6)row.lines++
}
// Some amounts are available only at broader customs levels. Reconcile each
// parent to its children without treating unidentified amounts as final goods.
function children(parent,rows){
    return sum([...rows].filter(([k])=>k.startsWith(parent)).map(([,v])=>v))
}
// UN Comtrade emits one HS6 catch-all for amounts not identified at
// this level. Locate that residual from headings, never count it twice.
const unspecified=goods.get('999999')
goods.delete('999999')
assert.equal(sum([...goods.values()])+unspecified,total)
for(const [code,value] of goods){
    assert(headings.has(code.slice(0,4)),code)
    post(code,value,use(code))
}
for(const [code,value] of headings){
    const residual=value-children(code,goods)
    assert(residual>=0,code+' leaf overlap')
    if(residual)post(code,residual,'mixed_usd')
}
for(const {cmdCode,cifvalue} of chapters){
    const residual=cifvalue-children(cmdCode,headings)
    assert(residual>=0,cmdCode+' heading overlap')
    if(residual)post(cmdCode,residual,'mixed_usd')
}
assert.equal(sum(groups.map(g=>g.total_usd)),total)
console.error(goods.size,'HS6 lines,',headings.size,'headings, value available only at broader levels',total-sum([...goods.values()]))
console.log(JSON.stringify(groups.filter(g=>g.total_usd).sort((a,b)=>b.total_usd-a.total_usd),null,2))
