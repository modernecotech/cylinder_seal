// Run the offline development page in a clean Chrome profile at two widths.
import assert from 'node:assert/strict'
import {createRequire} from 'node:module'
import {mkdtempSync,readFileSync,writeFileSync,rmSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {pathToFileURL} from 'node:url'

const page=readFileSync(process.argv[2]??new URL('../target/native-preview.html',import.meta.url),'utf8')
const report=JSON.parse(readFileSync(new URL('../target/native-check.json',import.meta.url)))
const test=`
try{
for(const link of document.querySelectorAll('nav a'))if(!document.getElementById(link.hash.slice(1)))throw Error('broken section '+link.hash)
if(!result.instructions.some(p=>p.usd_m===0)||!result.transactions.every(p=>p.usd_m>0))throw Error('instructions and settled payments')
if(ledgerCell('people_m',5.1234567)!=='5,123,457'||ledgerCell('available_specialists',78.7921)!=='79'||ledgerCell('released_fte_m',0.1234567)!=='123,457')throw Error('fractional headcount')
if(fmt(-0,1)!=='0'||fmt(-0.0000001,2)!=='0'||fmt(-0.5,2)!=='-0.5')throw Error('negative zero')
if(result.export_evidence.some(x=>x.stage>0||x.supported_usd>0))throw Error('invented buyer evidence')
if(el('population-rows').rows.length!==3 || el('pipeline').children.length!==6)throw Error('national comparisons')
el('reference').click()
if(result.score.id!==991456 || el('reference').getAttribute('aria-checked')!=='true')throw Error('reference plan')
el('ambition').click()
if(result.score.id!==991487)throw Error('ambition')
el('require-projects').click()
if(result.power_stations.some(x=>x.started_mw!==0||x.running_mw!==0))throw Error('unfunded power projects')
el('reset').click()
const minimum=result.necessities.filter(x=>x.year===2050&&x.month===12&&x.unit==='kg of staple mix')
if(!minimum.length||!el('goods').textContent.includes(fmt(Math.min(...minimum.map(x=>x.local_units)),2)+' / '))throw Error('Rust delivery quantity')
const first=result.years.at(-1).household_bn
const originalPlan=Number(el('plan').value)
el('systems').value='0'
el('systems').dispatchEvent(new Event('change',{bubbles:true}))
el('settings').requestSubmit()
if(result.score.id!==(originalPlan&~4)||!result.years.some(y=>y.system_import_lots_bn>0&&y.staffing_gap_bn>0))throw Error('foreign system lots and shift coverage')
const gap=result.years.find(y=>y.task_unserved_h>0)
el('shifts').value='flexible'
el('shifts').dispatchEvent(new Event('change',{bubbles:true}))
el('settings').requestSubmit()
if(!gap||!(result.years.find(y=>y.year===gap.year).task_unserved_h<gap.task_unserved_h))throw Error('additional voluntary shifts')
if(el('system-funding').children.length!==3||el('shift-coverage').children.length!==3)throw Error('automation funding')
el('reset').click()
if(el('systems').value!=='4'||result.score.id!==originalPlan)throw Error('system reset')
const products=el('product-offer')
if(products.length!==72 || el('food-relief').children.length!==3 || !el('food-example').textContent.includes('7.5'))throw Error('consumer processing and trade')
products.value='Logistics & distribution'
products.dispatchEvent(new Event('change'))
if(el('buyer-offers').children.length!==4 || !el('buyer-offers').textContent.includes('Bids won') || el('product-receipts').children.length!==5)throw Error('specific contracts')
products.selectedIndex=0
products.dispatchEvent(new Event('change'))
if(el('buyer-offers').children.length!==4 || !el('market-comparison').textContent.includes('2050'))throw Error('export bids')
if(el('download').disabled||!el('download').getClientRects().length)throw Error('save control not accessible')
el('price').dispatchEvent(new Event('input',{bubbles:true}))
if(!el('download').disabled)throw Error('can export stale assumptions')
if(el('sold-abroad').children.length!==4||el('paid-locally').children.length!==4||!el('exporter-year').textContent.includes('2050'))throw Error('exporter account')
if(el('visitor-flows').children.length!==9||el('freight-flows').children.length!==9||!el('trip-summary').textContent.includes('2050'))throw Error('route accounts')
if(!result.transit_work.some(r=>r.paid>0))throw Error('missing paid processing')
if(el('task-chart').children.length!==12||el('common-totals').children.length!==7||el('supplier-totals').children.length!==7)throw Error('missing production or household breakdown')
if(el('hdi-paths').children.length!==7||!el('hdi-paths').textContent.includes('Service delivery'))throw Error('HDI comparison')
if(!el('learning-year').textContent.includes('0.992')||el('materials-account').children.length!==7||!el('partnership-year').textContent.includes('2050'))throw Error('outcomes and partnership accounts')
if(el('shared-networks').rows.length!==7||el('courses').children.length!==7||el('skill-bills').children.length!==6||!el('training-year').textContent.includes('72 product accounts'))throw Error('skills and network coverage')
if(el('commercial-partners').rows.length!==11||!el('commercial-year').textContent.includes('2050')||el('commercial-cost').children.length!==5||el('commercial-sales').children.length!==5)throw Error('partner accounts')
if(el('basket-cost').children.length!==3 || el('basket-access').children.length!==3 || !el('affordability-year').textContent.includes('2050') || !el('area-incidence').textContent.includes(result.programme_annual.at(-1).worst_area))throw Error('closing household statement')
if(!el('work-summary').textContent.includes('2050'))throw Error('initial work summary')
if(el('workshops').rows.length!==6||!el('enterprise-year').textContent.includes('6 venture proposals'))throw Error('industrial lines')
el('ventures').value='39'
el('procurement').value='assembly'
el('ventures').dispatchEvent(new Event('change',{bubbles:true}))
el('settings').requestSubmit()
if(!el('training-year').textContent.includes('105 product accounts')||!el('enterprise-year').textContent.includes('39 venture proposals')||result.grid.economy.machines.procurement!=='assembly')throw Error('industry options')
el('reset').click()
if(el('ventures').value!=='6'||el('procurement').value!=='managed')throw Error('reset industry')
el('price').value='1.3'
el('settings').requestSubmit()
if (result.years.at(-1).household_bn===first) throw Error('unchanged economics')
el('year').value=2027
el('year').dispatchEvent(new Event('input'))
if(!el('work-summary').textContent.includes('2027')||!el('common-note').textContent.includes('2027')||[...el('task-chart').querySelectorAll('.saved')].some(n=>n.style.width!=='0%'))throw Error('premature savings')
if(!el('maintenance').textContent.includes('2027')||!el('maintenance').textContent.includes('2,442,303 imported'))throw Error('equipment statement')
if(!el('exporter-year').textContent.includes('2027')||!el('sold-abroad').textContent.includes('12.9 bn'))throw Error('opening exporter receipts')
if(!el('freight-summary').textContent.includes('2027 · 0 paid loads')||!el('trip-summary').textContent.includes('2027 · 0 trips delivered'))throw Error('sales before commissioning')
if(el('grid-orders').children.length!==5||el('grid-payments').children.length!==5||!el('grid-year').textContent.includes('2027'))throw Error('station flows')
if(el('goods').children.length!==2||!el('goods-period').textContent.includes('2027')||!el('goods').textContent.includes('kg of staple mix'))throw Error('physical order reconciliation')
if(!el('commercial-year').textContent.includes('0 of 26')||!el('commercial-sales').textContent.includes('Collected0 USD'))throw Error('unfunded outreach')
if(!el('affordability-year').textContent.includes('2027') || !el('basket-cost').textContent.includes(fmt(result.programme_annual[0].low_margin*result.monthly[0].rate/12)) || !el('area-incidence').textContent.includes(result.programme_annual[0].worst_area))throw Error('opening household statement')
if(el('selected').textContent!=='2027')throw Error('date field')
if(el('dispatch-chart').children.length!==12||!el('dispatch-text').textContent.includes('2027'))throw Error('utility dispatch')
if(el('receipts').children.length!==9 || el('finances').children.length!==8)throw Error('funding summaries')
el('test').value=8
el('settings').requestSubmit()
if(el('finance-warning').hidden||!el('finance-warning').textContent.includes('Unpaid public'))throw Error('missing public arrears')
const stress=JSON.parse(el('grid').value)
stress.economy.annual_wage_usd=16000
el('grid').value=JSON.stringify(stress)
el('settings').requestSubmit()
if(el('finance-warning').hidden||!el('finance-warning').textContent.includes('Producer cash'))throw Error('missing funding gap')
el('reset').click()
el('year').value=2027
draw()
if(!el('homes-account').textContent.includes('23,720')||!el('homes-account').textContent.includes('976,280')||!el('partnership-year').textContent.includes('0 months'))throw Error('inherited housing and paid contracts')
el('map').querySelector('polygon[data-index="2"]').dispatchEvent(new Event('click',{bubbles:true}))
if(el('area').value!=='2')throw Error('map')
for(let i of el('ledger').options){
    el('ledger').value=i.value
    draw()
    if(el('rows').rows.length<2)throw Error(i.textContent)
    if(i.textContent==='processor invoices'){
        if(!el('rows').textContent.includes('No entries in 2027'))throw Error('early invoice')
        el('year').value=2040
        draw()
        if(!el('rows').textContent.includes('Cement'))throw Error('missing local invoice')
        el('year').value=2027
        draw()
    }
}
el('grid').value='{"unexpected": 1}'
el('settings').requestSubmit()
if(!el('output').hidden || result)throw Error('invalid grid did not clear stale results')
el('reset').click()
if(result.years.at(-1).household_bn!==first)throw Error('reset')
if(document.documentElement.scrollWidth>innerWidth)throw Error('page overflow')
document.body.textContent='PASS ledgers '+el('ledger').options.length
}catch(err){document.body.textContent='FAILED '+err.message}
`
const folder=mkdtempSync(join(tmpdir(),'test-cylinder-'))
const {chromium}=createRequire(new URL('../target/browser-tests/package.json',import.meta.url))('playwright-core')
const chrome=await chromium.launch({
    executablePath:process.env.CHROME??'/usr/bin/google-chrome',chromiumSandbox:true,
    args:['--disable-background-networking','--disable-gpu']
})
const local=new URL('../target/native-preview.html',import.meta.url)
const publication=process.argv[2]?pathToFileURL(process.argv[2]):null
const count=Object.keys(report.available).length

async function choose(tab,selector,value){
    const field=tab.locator(selector)
    assert(await field.isHidden())
    const group=tab.locator(selector+' + .choices')
    if(await group.locator('[value=find]').count()){
        await group.locator('[value=find]').click()
        const option=tab.locator('#catalogue-list button[value="'+value+'"]')
        await tab.fill('#catalogue-search',await option.innerText())
        await option.click()
    }else await group.locator('button[value="'+value+'"]').click()
    assert.equal(await field.inputValue(),value)
}
async function topic(tab,id){
    await tab.click('#topics-button')
    await tab.click('#topic-list a[href="#'+id+'"]')
    await tab.locator('[data-page="'+id+'"]').waitFor()
}

async function exerciseInfrastructure(tab){
    await topic(tab,'infrastructure')
    const layer=key=>tab.click('[data-layer="'+key+'"]')
    const label=id=>tab.textContent('#infra-'+id)
    const download=async()=>{
        const file=tab.waitForEvent('download')
        await tab.click('#infra-save')
        const data=JSON.parse(readFileSync(await (await file).path()))
        assert.equal(data.rows.length,18*24)
        assert.equal(new Set(data.rows.map(r=>r.area+' / '+r.year)).size,432)
        return data
    }
    await tab.click('#reset')
    await tab.locator('#year').press('End')
    await layer('theme-0')
    assert.equal(await tab.locator('#infra-map polygon[role=button]').count(),18)
    assert.equal(await tab.locator('#infra-options button').count(),131)
    assert.equal(await tab.locator('#infra-history button').count(),24)
    assert.equal(await tab.locator('#infra-rank button').count(),18)
    const pop=await download()
    assert.equal(Math.round(pop.rows.filter(r=>r.year===2050).reduce((s,r)=>s+r.value,0)),71928750)
    await tab.locator('#infra-map polygon[data-index="7"]').press('Enter')
    assert.equal(await label('area'),'Baghdad')
    await layer('access')
    assert.equal(await label('value'),'No record')
    assert((await download()).rows.every(r=>r.value===null))
    // Stress a missed service commitment, an immediate appointment and
    // an unknown wait on the same map. None can stand in for another.
    await tab.evaluate(()=>{
        const box=document.getElementById('grid'),g=JSON.parse(box.value)
        g.economy.local={
            Duhok:{price:1.3,wait_days:8,agreed_days:3,access:0.72,quality:true},
            Nineveh:{price:1.1,wait_days:0,agreed_days:3,access:1,quality:true}
        }
        box.value=JSON.stringify(g)
        box.dispatchEvent(new Event('input',{bubbles:true}))
        document.getElementById('settings').requestSubmit()
    })
    assert.deepEqual((await tab.locator('#infra-rank button span').allTextContents()).slice(0,3),['8','0','No record'])
    await layer('basics')
    assert.equal(await tab.locator('#infra-rank button span').first().textContent(),'12')
    await tab.click('#reset')
    await layer('access')
    assert.equal(await tab.locator('#infra-rank button span').first().textContent(),'No record')
    await layer('rail')
    assert.equal(await tab.locator('#infra-map circle').count(),140) // 139 city positions and one area selection
    await layer('theme-1')
    assert.match(await label('facts'),/Baghdad and Mosul/)
    await layer('theme-2')
    await layer('project-college')
    const places=await download()
    assert.equal(Math.round(places.rows.filter(r=>r.year===2050).reduce((s,r)=>s+r.value,0)),6349)
    await layer('visits')
    assert.equal(await tab.locator('#infra-map polyline').count(),9)
    await layer('theme-3')
    await layer('land')
    await tab.locator('#infra-rank button').filter({hasText:'Najaf'}).click()
    assert.match(await label('facts'),/Najaf and Karbala/)
    await tab.locator('#infra-history button').first().click()
    assert.equal(await label('date'),'2027')
    assert.equal(await label('area'),'Najaf')
    assert.equal(await label('value'),'No record')
    await tab.locator('#year').press('End')
    await tab.click('#infra-picker summary')
    await tab.fill('#infra-query','complaints')
    await tab.press('#infra-query','Enter')
    assert.equal(await label('scope'),'If shared by population')
    assert.match(await label('facts'),/Local delivery\s*Unknown/)
    await tab.click('#infra-sectors summary')
    const total=await tab.evaluate(()=>{
        const ids=[...document.querySelectorAll('#infra-works button')]
        const lines=ids.flatMap(b=>{
            b.click()
            return [...document.querySelectorAll('#infra-lines tr')].map(r=>r.cells[1].textContent)
        })
        return [lines.length,new Set(lines).size]
    })
    assert.deepEqual(total,[87,87])
    await tab.click('#infra-works button[value="digital"]')
    await tab.click('#infra-work-show')
    assert.equal(await label('title'),'Local digital access and shared computing')
    assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await tab.click('#infra-sectors summary')
    await layer('theme-0')
    await tab.click('#reference')
    assert.equal((await download()).plan,991456)
    await tab.click('#ambition')
}

async function exerciseWelcome(tab){
    const one=tab.locator('#single-report')
    assert(await tab.isHidden('#full-overview'))
    assert.equal(await tab.locator('#entry-routes a').count(),4)
    await tab.click('#entry-routes a[href="#idea"]')
    await tab.locator('#idea p').first().waitFor()
    for(const stage of await tab.locator('#order-steps button').all()){
        await stage.click()
        assert.match(await tab.innerText('#stage-copy'),/Modelled · 2050/i)
        assert(!/undefined|NaN/.test(await tab.innerText('#stage-copy')))
    }
    await tab.click('#idea summary')
    await tab.click('.explain details:first-child summary')
    assert.match(await tab.innerText('#price-basis'),/200,000 IQD.*271,940 IQD.*200,000 IQD/)
    await tab.click('#full-view')
    await tab.locator('#national-growth').waitFor()
    await tab.click('#simple-view')
    await tab.click('.questions a[href="#public-finance"]')
    await tab.locator('#finances').waitFor()
    for(const [step,ledger] of [[3,'transition support'],[4,'personal fx']]){
        await tab.evaluate(n=>{location.hash='guide-work-'+n},step)
        await tab.waitForFunction(n=>document.getElementById('step-position').textContent.endsWith(n+' of 4'),step)
        await tab.click('#work-account')
        await tab.locator('#accounts').waitFor()
        assert.equal(await tab.locator('#ledger option:checked').textContent(),ledger)
    }
    await tab.click('.wordmark')
    await tab.press('#ambition','ArrowRight')
    assert.equal(await tab.getAttribute('#reference','aria-checked'),'true')
    await tab.click('#earlier')
    await tab.click('.next-action a[href="#change-one"]')
    await tab.click('[data-test="suppliers-low"]')
    await tab.click('#single-run')
    await one.waitFor()
    const values=await one.innerText()
    assert(!/undefined|NaN/.test(values))
    assert.match(values,/2049.*Iraqi suppliers/)
    await tab.click('#single-share')
    const url=await tab.inputValue('#single-link')
    assert.equal(new URL(url).hash,'#change-one?plan=reference&case=suppliers-low&year=2049')
    await tab.goto('about:blank')
    await tab.goto(url)
    await one.waitFor()
    assert.equal(await one.innerText(),values)
    await tab.click('#later')
    assert.match(await one.innerText(),/2050.*Iraqi suppliers/)
    await tab.click('#ambition')
    assert(await one.isHidden())
    await tab.evaluate(()=>{
        const input=document.getElementById('year')
        input.value=2040
        input.dispatchEvent(new Event('input'))
    })
    await tab.click('[data-test="household-high"]')
    await tab.click('#single-run')
    await one.waitFor()
    assert.match(await tab.innerText('#family-balance'),/Requests changed.*868,512.*245,551.*622,960/)
    await tab.locator('#year').press('End')
    await tab.click('#single-reset')
    assert(await one.isHidden())
    assert.equal(await tab.inputValue('#single-link'),'')
    await tab.click('#reset')
    await tab.click('.wordmark')
    await tab.locator('#entry-routes').waitFor()
}
async function exerciseNavigation(tab){
    const home=tab.locator('#pathways')
    assert.equal(await home.locator('a').count(),8)
    assert.equal(await tab.locator('#topic-list a').count(),35)
    await tab.click('#earlier')
    await tab.click('#topics-button')
    await tab.fill('#topic-query','unmatchedword')
    assert(await tab.isVisible('#no-matches'))
    await tab.fill('#topic-query','housing')
    await tab.press('#topic-query','Enter')
    await tab.locator('#development').waitFor()
    assert.equal(await tab.innerText('#selected'),'2049')
    await tab.goBack()
    await home.waitFor()
    await tab.click('#later')
    for(const tour of ['life','work','visit','invent','delivery','produce']){
        await tab.click('#choose-tour')
        await tab.click('#tour-list a[href="#guide-'+tour+'-1"]')
        for(let step=1;step<=4;step++){
            await tab.waitForFunction(n=>document.getElementById('step-position').textContent.endsWith(n+' of 4'),step)
            if(tour==='work'){
                assert.equal(await tab.locator('#work-stops button[aria-pressed=true]').innerText(),['Everyone','Changing work','Lost pay','Foreign income'][step-1])
                assert(!/undefined|NaN/.test(await tab.innerText('#work-amounts')))
            }
            assert.equal(await tab.locator('[data-page]:visible').count(),1)
            assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
            await tab.click('#guide-nav a:last-child')
        }
        await home.waitFor()
    }
    await tab.click('#edit-plan')
    await tab.fill('#price','1.01')
    assert(await tab.isDisabled('#download'))
    await tab.click('#settings button[type=submit]')
    await home.waitFor()
    assert(await tab.isEnabled('#download'))
    assert.equal(await tab.innerText('#edit-plan'),'Edited inputs')
    await tab.click('.next-action a[href="#change-one"]')
    await tab.click('[data-test="buyers-low"]')
    await tab.click('#single-run')
    await tab.locator('#single-report').waitFor()
    assert(await tab.isDisabled('#single-share'))
    assert.equal(await tab.inputValue('#single-link'),'')
    await tab.click('.wordmark')
    await tab.click('#reset')
}

async function exerciseRegister(tab) {
    await topic(tab,'customer-evidence')
    // Test identifiers stay outside the downloadable page and the input pack.
    const product='Robotics & automation'
    const records={
        facilities:[{id:'test',product,unit:'system',annual_units:2,
            funding:{year:2040,reference:'test allocation'},commissioning:{year:2044,reference:'test inspection'},
            reservations:{2050:{reference:'test parts',units:1}}}],
        buyers:[{buyer_id:'test buyer',destination:'test route',product,unit:'system',facility_id:'test',
            contact:{year:2040,reference:'test approach'},
            comparison:{year:2041,route:'test transport',reference:'test quote',competitor:'test rival',landed_unit_usd:100,rival_unit_usd:105},
            payments:[1,2].map(i=>({year:2044+i,invoice:'bill'+i,delivery:'ship'+i,receipt:'paid'+i,
                accepted_units:1,collected_usd:100})),
            contracts:[{year:2050,order_id:'order',units:3,unit_usd:100}]}]
    }
    const load=async (name,prefix)=>{
        await tab.locator('#proof-file').setInputFiles({name,mimeType:'application/json',buffer:Buffer.from(JSON.stringify(records))})
        await tab.waitForFunction(text=>document.querySelector('#proof-message').textContent.startsWith(text),prefix,{timeout:60000})
    }
    await tab.locator('.register summary').click()
    await load('valid.json','Loaded valid.json')
    await choose(tab,'#proof-product',product)
    assert.equal(await tab.locator('#pipeline .done').count(),6)
    assert.match(await tab.locator('#documented-market').textContent(),/Supported portion\$100/)
    records.buyers[0].payments[1].receipt='paid1'
    await load('duplicate.json','Register rejected.')
    assert.match(await tab.locator('#documented-market').textContent(),/Supported portion\$100/)
}

async function exerciseDestinations(tab){
    await topic(tab,'visitors')
    assert.equal(await tab.locator('select:visible').count(),0)
    assert.equal(await tab.locator('#visitor-years button').count(),24)
    assert.equal(await tab.locator('#visitor-flows button').count(),9)
    await tab.click('#try-horizons')
    assert.match(await tab.innerText('#trip-change'),/53,989,109/)
    await tab.click('#reset')
    await topic(tab,'visitors')
    await tab.click('#visitor-flows button:nth-child(2)')
    assert.match(await tab.innerText('#itinerary'),/Babylon.*Uruk/)
    await tab.click('#siblings a[href="#visitor-money"]')
    assert.match(await tab.innerText('#package-math'),/Archaeology.*5 nights.*215/)
    assert.equal(await tab.locator('#itinerary-ledger tbody tr').count(),24)
    await tab.click('#siblings a[href="#visitor-build"]')
    await tab.click('#tour-policy button:nth-child(2)')
    assert.match(await tab.innerText('#visitor-change'),/Build for growth.*Shared real IQD/)
    await tab.click('#reset')
    await topic(tab,'new-industries')
    await tab.click('#try-pilot')
    assert.match(await tab.innerText('#pilot-state'),/units delivered/)
    await tab.click('#siblings a[href="#diaspora"]')
    await tab.click('#diaspora-policy button:first-child')
    assert.match(await tab.innerText('#pilot-totals'),/10 . 10/)
    assert.equal(await tab.locator('#pilot-table tr td:first-child button').count(),10)
    await tab.click('#diaspora-policy button:nth-child(2)')
    assert.match(await tab.innerText('#pilot-totals'),/Collected\s*\$0/)
    await tab.click('#reset')
    await topic(tab,'population')
    assert.equal(await tab.locator('#population-rows tr').count(),3)
    for(const v of await tab.locator('#population-rows td:nth-child(2)').allInnerTexts())assert.match(v,/^[0-9,]+$/)
    await topic(tab,'accounts')
    const ledger=await tab.locator('#ledger option').evaluateAll(nodes=>nodes.find(n=>n.textContent.includes('regional provision')).value)
    await choose(tab,'#ledger',ledger)
    const people=await tab.locator('#rows thead th').allTextContents()
    assert(people.includes('people'))
    for(const v of await tab.locator('#rows tbody td:nth-child('+(people.indexOf('people')+1)+')').allTextContents())assert.match(v,/^[0-9,]+$/)
    await tab.click('#reset')
}

async function exerciseNetworks(tab){
    await topic(tab,'city-networks')
    await tab.click('#net-view-cities')
    assert.equal(await tab.locator('#network-city option').count(),139)
    assert.equal(await tab.locator('#city-layer circle').count(),139)
    await tab.click('#network-launch')
    assert.match(await tab.innerText('#network-count'),/139 of 139/)
    assert.match(await tab.innerText('#interval'),/66 minutes/)
    assert.match(await tab.innerText('#interval-explain'),/9.1%/)
    assert.match(await tab.innerText('#network-impact'),/79,629.*78,359/)
    await choose(tab,'#network-city','3303')
    assert.match(await tab.innerText('#network-place'),/OpenSourceRail outline/)
    await choose(tab,'#network-city','593')
    assert.match(await tab.innerText('#network-place'),/Estimated corridor/)
    await tab.click('#journey-controls summary')
    for(const [key,value] of Object.entries({load:40,road_share:60,facility_share:25,road_cost_usd:1.25,road_minutes:45,rail_minutes:30})){
        await tab.fill('#network-'+key,String(value))
    }
    await tab.click('#ride-apply')
    assert.match(await tab.innerText('#ride-count'),/850,592,993/)
    assert.match(await tab.innerText('#ride-benefit'),/425.3 million/)
    assert.match(await tab.innerText('#ride-benefit'),/127.6 million hours/)
    assert.match(await tab.innerText('#ride-benefit'),/Unknown/)
    await tab.locator('#network-year').press('Home')
    assert.match(await tab.innerText('#network-count'),/^0 of 139/)
    assert.match(await tab.innerText('#interval'),/No urban rail service/)
    await tab.locator('#network-year').press('End')
    await tab.click('#net-view-systems')
    assert.match(await tab.innerText('#resin-summary'),/10,408/)
    assert.equal(await tab.locator('#net-tasks tr').count(),12)
    await tab.click('#net-view-industry')
    assert.match(await tab.innerText('#net-products'),/15 industries.*87 products/)
    await choose(tab,'#net-sector','Agriculture and fishing')
    assert.match(await tab.innerText('#net-offers'),/farming/)
    await tab.click('#network-undo')
    await tab.click('#net-view-cities')
    await tab.click('#reset')
    await tab.click('#network-compare')
    await tab.locator('#case-report:visible').waitFor({timeout:120000})
    assert.equal(await tab.locator('#case-rows button').count(),33)
    assert.equal(await tab.inputValue('#indicator'),'rail_offer_m')
    await tab.click('#reset')
}

async function exerciseDesigns(tab){
    await tab.click('#reset')
    await topic(tab,'world-standards')
    await tab.locator('#year').press('End')
    assert.equal(await tab.locator('#design-products button').count(),6)
    assert.match(await tab.innerText('#design-offers'),/Bangladesh[\s\S]*246¢/)
    await tab.click('#design-auto')
    assert.match(await tab.innerText('#design-status'),/1 of 6 competitive.*444m/)
    assert.match(await tab.innerText('#design-verdict'),/Price behind/)
    await tab.click('#design-products button[value="330300"]')
    assert.match(await tab.innerText('#design-price-note'),/Estimated weight/)
    await tab.fill('#design-trend','0')
    await tab.click('#design-run-again')
    assert.match(await tab.innerText('#design-status'),/5 of 6 competitive.*1,471m/)
    assert.equal(await tab.locator('.design-tick').count(),144)
    await tab.click('#design-products button[value="330491"]')
    assert.match(await tab.innerText('#design-verdict'),/Redesign/)
    await tab.click('#design-method summary')
    await tab.fill('#design-blind_pct','55')
    await tab.click('#design-run-again')
    assert.match(await tab.innerText('#design-status'),/6 of 6 competitive/)
    await tab.click('#design-method summary')
    await tab.click('#design-unknown')
    assert.match(await tab.innerText('#design-status'),/Checks pending.*0 of 6 competitive/)
    await tab.click('#design-invest summary')
    await tab.click('#design-upgrade')
    assert.match(await tab.innerText('#design-status'),/3 of 6 competitive.*811m/)
    await tab.locator('.design-tick').first().click()
    assert.match(await tab.innerText('#design-status'),/^2027/)
    assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await tab.locator('#year').press('End')
    await tab.click('#reset')
    await topic(tab,'world-standards')
    await tab.click('#design-compare')
    await tab.locator('#case-report:visible').waitFor({timeout:120000})
    assert.equal(await tab.locator('#case-rows button').count(),25)
    await tab.click('#reset')
}
async function exerciseLocalSupply(tab){
    await topic(tab,'import-replacement')
    await tab.click('#view-evidence')
    assert.match(await tab.innerText('#local-observed'),/33,077m/)
    assert.equal(await tab.locator('#local-products button').count(),14)
    await tab.click('#local-period button[value="1"]')
    assert.match(await tab.innerText('#local-observed'),/98,439m/)
    await tab.click('#local-products button[value="8703"]')
    assert.match(await tab.innerText('#local-shipments'),/199,805/)
    await tab.click('#view-local')
    await tab.click('#local-launch')
    assert.match(await tab.innerText('#local-change'),/2,507,319/)
    assert.match(await tab.innerText('#local-rail'),/139 \/ 139[\s\S]*41,935/)
    assert.equal(await tab.locator('#local-lines tr').count(),5)
    assert.match(await tab.innerText('#local-fleet'),/2,911m/)
    await tab.click('#local-gaps button[value="Panel assembly and inverters"]')
    assert.match(await tab.innerText('#local-action'),/inverter servicing/)
    await tab.locator('#year').press('Home')
    assert.match(await tab.innerText('#local-fleet'),/Finished imports\s+\$1,977m/)
    await tab.locator('#year').press('End')
    await tab.click('#local-settings summary')
    await tab.fill('#local-load','0')
    await tab.click('#local-run')
    assert.match(await tab.innerText('#local-rail'),/Car orders redirected\s+0/)
    await tab.click('#local-settings summary')
    await tab.click('#reset')
    await topic(tab,'import-replacement')
    await tab.click('#local-compare')
    await tab.locator('#case-report:visible').waitFor({timeout:120000})
    assert.equal(await tab.locator('#case-rows button').count(),49)
    await tab.click('#reset')
}
async function exerciseImports(tab){
    await exerciseLocalSupply(tab)
    await topic(tab,'import-replacement')
    await tab.click('#view-products')
    assert.equal(await tab.locator('#import-family option').count(),45)
    assert.equal(await tab.locator('#cbi-bars .route-row').count(),10)
    assert.match(await tab.innerText('#import-observed'),/87.41bn.*41.89bn/)
    await choose(tab,'#import-family','apparel')
    await tab.fill('#import-won','50')
    await tab.fill('#import-content','25')
    await tab.fill('#import-extra','5')
    await tab.click('#import-apply')
    assert.match(await tab.innerText('#import-count'),/1 product offer.*139.11 million/)
    await choose(tab,'#import-family','tyres')
    assert(await tab.locator('#import-offer').isHidden())
    await tab.click('#view-cars')
    assert.match(await tab.innerText('#rail-threshold'),/24,709/)
    assert.match(await tab.innerText('#rail-lifetime'),/2,325,641/)
    await tab.fill('#car-rate','1')
    await tab.click('#car-recalculate')
    assert.match(await tab.innerText('#car-results'),/9,310/)
    await tab.locator('#year').press('Home')
    assert.match(await tab.innerText('#rail-threshold'),/No passenger/)
    await tab.locator('#year').press('End')
    await tab.click('#view-invoices')
    assert.equal(await tab.locator('#import-suppliers tr').count(),15)
    await tab.uncheck('#bid-service')
    await tab.click('#invoice-run')
    assert.match(await tab.innerText('#invoice-change'),/615.39bn.*621.16bn/)
    await tab.click('#reset')
    assert(await tab.isChecked('#bid-service'))
    await tab.click('#invoice-compare')
    await tab.locator('#case-report:visible').waitFor({timeout:120000})
    assert.equal(await tab.locator('#case-rows button').count(),33)
    assert.equal(await tab.inputValue('#indicator'),'trade_net_bn')
    await topic(tab,'import-replacement')
    await tab.click('#view-products')
    await tab.click('#reset')
}

async function exerciseProgress(tab) {
    assert.equal(await tab.innerText('#breadth'),'3 of 6 improved')
    assert.equal(await tab.locator('#wellbeing-grid .indicator').count(),6)
    assert.equal(await tab.locator('#activity-grid .indicator').count(),6)
    assert.equal(await tab.locator('#transit-modes .route-row').count(),6)
    assert.match(await tab.innerText('#transit-modes'),/OpenSourceRail/)
    assert.match(await tab.innerText('#transit-access'),/Unknown/)
    await topic(tab,'public-transport')
    await tab.click('#public-transport summary')
    await choose(tab,'#transit-source','imports')
    await tab.fill('#rail-frequency','0')
    await tab.click('#transit-run')
    assert.match(await tab.innerText('#transit-status'),/Previous/)
    assert.match(await tab.innerText('#transit-supply'),/Iraqi awards within it\s*\$0 million/)
    assert.equal(await tab.locator('#transit-modes .route-row b').nth(3).textContent(),'0')
    await tab.click('#reset')
    assert.match(await tab.innerText('#shared-value'),/2,222,368/)
    await tab.click('.wordmark')
    await tab.click('#view-income')
    await tab.click('#family-orders summary')
    await tab.fill('#order-bid','0')
    await tab.click('#order-set')
    assert.match(await tab.innerText('#order-months'),/0 \/ 12/)
    await tab.click('#order-reset')
    assert.match(await tab.innerText('#order-values'),/3,452,084/)
    await tab.locator('#year').press('Home')
    assert.match(await tab.innerText('#order-values'),/99,344/)
    assert.match(await tab.innerText('#order-months'),/12 \/ 12/)
    await tab.locator('#year').press('End')
    await tab.fill('#resident-rate','75')
    await tab.click('#share-now')
    assert.match(await tab.innerText('#matched-change'),/2,439,635/)
    assert.match(await tab.innerText('#allocation-rule'),/75%/)
    await tab.locator('#year').press('Home')
    assert.match(await tab.innerText('#matched-change'),/2027/)
    await tab.locator('#year').press('End')
    await tab.fill('#resident-rate','100')
    await tab.click('#share-now')
    assert(await tab.locator('#unfunded-path').isVisible())
    await tab.click('#restore-rule')
    assert(await tab.locator('#unfunded-path').isHidden())
    assert.match(await tab.innerText('#shared-value'),/2,222,368/)
    await tab.click('.wordmark')
    await tab.click('#view-relations')
    assert.match(await tab.innerText('#world-margin'),/52,657,587/)
    await choose(tab,'#partner-country','Türkiye')
    await tab.fill('#joint-request','120')
    await tab.fill('#joint-offer','90')
    await tab.click('#add-agreement')
    assert.match(await tab.innerText('#joint-results'),/90 paired units/)
    assert.match(await tab.innerText('#exchange-count'),/1 partner/)
    assert.equal(await tab.locator('#wellbeing-grid .indicator').count(),6)
    assert.equal(await tab.locator('#activity-grid .indicator').count(),7)
    assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await tab.click('#joint-results button')
    assert.equal(await tab.locator('#joint-results button').count(),0)
    await tab.click('.wordmark')
    await tab.click('#view-outcomes')
    await tab.click('#reset')
}
async function exerciseOpenPlans(tab) {
    await topic(tab,'open-plans')
    const ready=async n=>{
        await tab.locator('#case-report:visible').waitFor({timeout:120000})
        assert.equal(await tab.locator('#case-rows button').count(),n)
        assert.equal(await tab.locator('#changes-chart .mark').count(),n)
    }
    await tab.click('#creative-example')
    await tab.click('#try-cases')
    await ready(9)
    await tab.locator('#case-rows button').last().click()
    await tab.locator('#pathways').waitFor()
    await topic(tab,'open-plans')
    const additions=await tab.locator('#added-lines').innerText()
    for(const item of ['Museum licences','Public performances','Iraqi heritage exhibitions'])assert(additions.includes(item))
    await tab.click('#add-activity summary')
    await tab.click('#reset')
    await tab.click('#connected-example')
    assert.equal(await tab.locator('.axis').count(),7)
    assert.match(await tab.locator('.axis').nth(4).locator('.hint').innerText(),/Automation investment share/)
    await tab.click('#everyday-example')
    assert.equal(await tab.locator('.axis').count(),3)
    await tab.click('#try-cases')
    await ready(9)
    await choose(tab,'#indicator','purchases_per_resident')
    const download=tab.waitForEvent('download')
    await tab.click('#save-cases')
    const report=JSON.parse(readFileSync(await (await download).path()))
    assert.equal(report.rows.length,9)
    assert.notEqual(report.rows[0].hdi,report.rows[1].hdi)
    await tab.locator('#case-rows button').nth(1).click()
    await tab.locator('#pathways').waitFor()
    await topic(tab,'open-plans')
    assert.equal(await tab.locator('#case-rows tr[aria-current=true]').count(),1)
    assert.match(await tab.locator('#plan-description').innerText(),/Custom national inputs/)
    await tab.click('#add-activity summary')
    for(const [key,v] of Object.entries({name:'Test upholstery',unit:'set',price_usd:120,first_year:2040,weight:0.02})){
        await tab.fill('#new-'+key,String(v))
    }
    await choose(tab,'#new-category','Appliances, furniture and home systems')
    await tab.click('#add-proposal')
    assert.match(await tab.locator('#added-lines').innerText(),/Test upholstery.*domestic/)
    assert(await tab.locator('#case-report').isHidden())
    assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    await tab.click('#reset')
    assert.equal(await tab.locator('#added-lines button').count(),0)
    await tab.click('#add-activity summary')
    const path='/grid/economy/portfolio/service_weights'
    const study={axes:{[path]:[{learning:2},{mobility:2}]}}
    await tab.setInputFiles('#load-experiment',{name:'priorities.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(study))})
    await ready(3)
    assert.deepEqual(JSON.parse(await tab.inputValue('#structured-axes')),study.axes)
    await tab.click('#try-cases')
    await ready(3)
    await tab.click('#visitors-example')
    assert.equal(await tab.inputValue('#structured-axes'),'')
    assert.equal(await tab.locator('.axis').count(),2)
    await tab.click('#try-cases')
    await tab.click('#try-cases')
    assert.match(await tab.locator('#case-note').innerText(),/cancelled/)
    await tab.click('#reset')
}

// Open both unmodified files using real viewport sizes. Loading the HTML is
// insufficient: the asynchronous Wasm replay must have produced the accounts.
async function inspect(url,width) {
    const tab=await chrome.newPage({viewport:{width,height:1060},offline:true})
    const errors=[]
    tab.on('pageerror',err=>errors.push(err.message))
    tab.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())})
    try{
        await tab.goto(url.href,{waitUntil:'commit'})
        await tab.locator('#output:visible').waitFor({timeout:120000})
        const signature=await tab.evaluate(()=>{
            const read=id=>document.getElementById(id).textContent
            return {width:innerWidth,scroll:document.documentElement.scrollWidth,
                plan:read('status'),year:read('selected'),floor:read('floor-value'),market:read('potential-value'),
                build:read('build-value'),accounts:read('ledger'),pipeline:read('pipeline'),
                paths:read('population-rows'),access:read('note')}
        })
        assert.equal(signature.width,width)
        assert(signature.scroll<=width,'Overflow at '+width+' on '+url.href)
        assert.match(signature.plan,/991487/)
        assert.equal(signature.year,'2050')
        assert.match(signature.pipeline,/Opportunity identified/)
        assert.equal(await tab.locator('#ledger option').count(),count)
        if(width===500 && url===publication){
            await exerciseWelcome(tab)
            await exerciseNavigation(tab)
            await exerciseInfrastructure(tab)
            await exerciseDesigns(tab)
            await exerciseDestinations(tab)
            await exerciseRegister(tab)
            await tab.click('#reset')
            await exerciseProgress(tab);await exerciseOpenPlans(tab);await exerciseImports(tab);await exerciseNetworks(tab)
        }
        await tab.locator('#year').press('Home')
        assert.equal(await tab.locator('#selected').innerText(),'2027')
        assert.notEqual(await tab.locator('#population-rows').textContent(),signature.paths)
        assert.deepEqual(errors,[])
        return signature
    } catch(err) {
        throw new Error(url.href+' at '+width+'px: '+err.message+' '+errors.join(' '),{cause:err})
    } finally { await tab.context().close() }
}
try {
    const file=join(folder,'test.html')
    writeFileSync(file,page.replace('</script>',()=>test+'</script>'))
    if(publication){
        const script=html=>html.slice(html.indexOf('<script type="module">'),html.indexOf('</script>'))
        assert(script(page).length>1000)
        assert(script(page)===script(readFileSync(local,'utf8')),'Published and offline solver bundles differ')
    }
    for(const width of [500,1320]){
        const baseline=await inspect(local,width)
        if(publication) {
            const candidate=await inspect(publication,width)
            assert.deepEqual(candidate,baseline,'Local and published page disagree at '+width)
            console.log('Offline and publication files agree at',width,'pixels')
        }
        const tab=await chrome.newPage({viewport:{width,height:1060},offline:true})
        const errors=[]
        tab.on('pageerror',err=>errors.push(err.message))
        try {
            await tab.goto(pathToFileURL(file).href,{waitUntil:'commit'})
            await tab.waitForFunction(()=>/^(PASS ledgers|FAILED )/.test(document.body?.textContent??''),null,{timeout:240000})
            const message=await tab.locator('body').textContent()
            assert.equal(message,'PASS ledgers '+count)
            assert.deepEqual(errors,[])
        } catch(err){
            throw new Error('Browser test at '+width+'px: '+err.message+' '+errors.join(' '),{cause:err})
        } finally {await tab.context().close()}
        console.log('Checked assumptions, calendar, map,',count,'ledgers, evidence and reset at width',width)
    }
}finally{await chrome.close();rmSync(folder,{recursive:true,force:true})}
