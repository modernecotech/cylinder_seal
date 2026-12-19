// Run the offline development page in a clean Chrome profile at two widths.
import assert from 'node:assert/strict'
import {execFileSync} from 'node:child_process'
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
if(!el('freight-summary').textContent.includes('2027 · 0 paid loads')||!el('trip-summary').textContent.includes('2027 · 0 million trips'))throw Error('sales before commissioning')
if(el('grid-orders').children.length!==5||el('grid-payments').children.length!==5||!el('grid-year').textContent.includes('2027'))throw Error('station flows')
if(el('goods').children.length!==2||!el('goods-period').textContent.includes('2027')||!el('goods').textContent.includes('kg of staple mix'))throw Error('physical order reconciliation')
if(!el('commercial-year').textContent.includes('0 of 26')||!el('commercial-sales').textContent.includes('Collected0 USD'))throw Error('unfunded outreach')
if(!el('affordability-year').textContent.includes('2027') || !el('basket-cost').textContent.includes(fmt(result.programme_annual[0].low_margin*result.monthly[0].rate/12,2)) || !el('area-incidence').textContent.includes(result.programme_annual[0].worst_area))throw Error('opening household statement')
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
if(!el('homes-account').textContent.includes('23,678')||!el('homes-account').textContent.includes('976,322')||!el('partnership-year').textContent.includes('0 months'))throw Error('inherited housing and paid contracts')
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
try{
    const file=join(folder,'test.html')
    writeFileSync(file,page.replace('</script>',()=>test+'</script>'))
    for(const width of [500,1320]){
        const rendered=execFileSync(process.env.CHROME??'google-chrome',[
            '--headless','--no-first-run','--disable-background-networking','--disable-gpu',
            '--user-data-dir='+folder+'/profile','--window-size='+width+',1060',
            '--dump-dom','--virtual-time-budget=5000',pathToFileURL(file).href
        ],{encoding:'utf8',maxBuffer:16*1024*1024,stdio:['ignore','pipe','pipe'],timeout:45000})
        const count=Object.keys(report.available).length
        assert(rendered.includes('<body>PASS ledgers '+count+'</body>'),'preview failed at width '+width+' '+(rendered.match(/<body>FAILED [^<]+/)?.[0]??''))
        console.log('Checked import price, calendar, map,',count,'ledgers, validation and reset at width',width)
    }
}finally{rmSync(folder,{recursive:true,force:true})}
