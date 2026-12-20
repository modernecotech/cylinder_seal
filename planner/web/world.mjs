// All bids, gates, funding and receipts come from the same Rust replay.
function worldReader(){
    const sources={
        knit:['SHIMA SEIKI · one-piece knitting','https://www.shimaseiki.com/wholegarment/business/'],
        scent:['Givaudan · perfumers, software and robotic sampling','https://www.givaudan.com/fragrance-beauty/perfumery-school/carto-the-future-of-fragrance-formulations'],
        colour:['L’Oréal · sensors and collaborative robots at Lassigny','https://www.loreal.com/en/news/group/industry-40-at-loreal-the-beauty-industry-is-gaining-momentum/'],
        cloth:['ISO 105-X12 · colour transfer testing','https://www.iso.org/standard/65207.html']
    }
    const products={
        '610910':['Jersey tops','Mosul · from a pattern to a repeat order',
            'Train local teams to design patterns, nest cuts, align flexible cloth with cameras and automate repeat seams. Sell short runs to retailers and offer replacement sizes without a new production minimum.',
            'Buy the same weight, fabric and finish. Check fit across sizes, shrinkage, rubbing, seam strength, returns and good tops per staff hour. Include rework and technician time.',
            'Train controls engineers with Turkish and Bangladeshi factories. Manufacture grippers, fixtures and inspection lights in Iraq.','cloth','M8 5 3 8l2 5 3-2v10h12V11l3 2 2-5-5-3c-2 5-10 5-12 0Z'],
        '611020':['Pullovers','Hilla · knit a garment to order',
            'Link Iraqi knit designers with Japanese machine specialists. Turn a digital pattern into a shaped garment on the machine. Develop local programming tools and a repair exchange for needle beds.',
            'Time a whole order including setup, finishing, washing and inspection. Compare pilling, size stability and customer preference with identical yarn and construction.',
            'Keep precision needles and drives available. Test whether Iraqi technicians can restore production as quickly as the overseas service team.','knit','M10 4 5 7 2 18l4 1 3-8v11h10V11l3 8 4-1-3-11-5-3-1 3h-6Z M9 18h10M9 14h10'],
        '330300':['Perfume','Baghdad · an Iraqi fragrance house',
            'Give perfumers a digital scent archive, robotic sample dispensers and access to Iraqi bottle and closure designers. Invite independent houses to compete for repeat orders from Gulf retailers.',
            'Compare unbranded samples at equal concentration and price. Test scent preference over time, safe use, heat stability, leakage, batch consistency and paid repurchases.',
            'Work with Iraqi perfumers abroad and independent safety assessors. Quote specialist aroma materials and atomisers separately from local glass, design and filling.','scent','M10 3h8v4h-8zM12 7v3h4V7M6 10h16v13H6zM10 14h8v5h-8z'],
        '330410':['Lip colour','Baghdad · small runs across shades',
            'Join Iraqi makeup artists with diaspora colour scientists. Use calibrated cameras to catch colour drift, automate filling and develop interchangeable packs and locally made moulds.',
            'Test finish, transfer, shade, heat stability and breakage across independently recruited users. Compare equivalent finishes and verify safe ingredients and destination clearance first.',
            'Qualify specialist pigments and contact materials independently. Check release records, packaging compatibility and repeat demand for each shade.','colour','M10 13V6l8-4v11M8 13h12v10H8zM8 17h12'],
        '330420':['Eye makeup','Erbil · colour matching and inspection',
            'Build a colour reference library with makeup artists and optical engineers. Use vision inspection for packaging, traceable lots and automated changeovers between small export orders.',
            'Require independent eye-area safety and quality checks before consumer testing. Compare colour, application, breakage and returns on matched products. Record every rejected lot.',
            'Bring specialists in Italian contract manufacturing and Iraqi packaging firms together. Audit imported ingredients and product-specific compliance.','colour','M2 13Q14-2 26 13Q14 28 2 13ZM18 13a4 4 0 1 1-8 0 4 4 0 1 1 8 0'],
        '330491':['Face powders','Hilla · compact and refill design',
            'Build compact tooling and refillable cases with local designers. Test shade matching in different light, inspect each pan for damage and feed return reasons into the next design.',
            'Check breakage in transit, finish across skin tones, blind preference and repeat purchases. A cheap compact still loses if customers prefer the alternative.',
            'Seek independent review of ingredients, claims and traceability. Compare replenishment and service costs with an established contract manufacturer.','colour','M14 13a6 6 0 1 1 0-12 6 6 0 1 1 0 12ZM4 18a10 5 0 1 0 20 0 10 5 0 1 0-20 0ZM8 18h12']
    }
    const panel=id=>el('design-'+id)
    const put=(id,s)=>panel(id).textContent=s
    const cash=x=>(x<-.5?'−':'')+'$'+fmt(Math.abs(x))
    const million=x=>cash(Math.round(x/1e6))+'m'
    const cents=x=>fmt(x)+'¢'
    const metrics=(id,rows)=>panel(id).innerHTML=rows.map(r=>moneyRow(...r)).join('')
    const group={trend:'rival_gain_pct',run:'run_pct',shipping:'shipping_pct',reach:'reach_pct'}
    const fields=[
        ['plant_usd','Installed line ($)',1],['hourly_usd','Operating cost ($/hour)',0],
        ['workers','Staff per shift',1],['starts_hour','Starts per hour',1],['yield_pct','Factory yield (%)',1,100],
        ['returns_pct','Returned (%)',0,99],['days','Delivery days',1],['blind_pct','Blind preference (%)',0,100],
        ['local_cents','Iraqi materials (¢)',0],['input_cents','Imported materials (¢)',0],['shipping_cents','Freight (¢)',0],
        ['peer_units_hour','Rival units per staff hour',1],['peer_days','Rival delivery days',1],['peer_returns_pct','Rival returns (%)',0,100]
    ]
    for(const [key,label,min,max] of fields){
        const input=document.createElement('input'),box=document.createElement('label')
        Object.assign(input,{id:'design-'+key,type:'number',required:true,min,step:'any'})
        if(['workers','days','peer_days'].includes(key))input.step=1
        if(max!=null)input.max=max
        box.append(label,input)
        panel('fields').append(box)
    }
    let selected='610910',previous,shown,edited,preceding
    const current=()=>result.grid.economy.world
    const choice=()=>current().trials.find(t=>t.hs===selected)
    const selectMethod=(t,p)=>p.automated?t.automated:t.standard
    const icon=hs=>'<svg width="32" height="28" viewBox="0 0 28 26" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><path d="'+products[hs][6]+'"/></svg>'
    function showProduct(){
        const t=choice()
        const [short,site,process,check,foreign,source]=products[selected]
        put('title',t.name)
        put('site',site)
        put('process',process)
        put('check',check)
        put('foreign',foreign)
        const link=panel('model')
        link.textContent=sources[source][0]+' ↗'
        link.href=sources[source][1]
        const observed=worldPrices.find(s=>s.hs===selected)
        panel('source').href='https://wits.worldbank.org/trade/comtrade/en/country/GBR/year/2025/tradeflow/Imports/partner/ALL/product/'+selected
        put('hs','HS '+selected+' · Per '+observed.unit)
        const peer=observed.leaders
        const scale=Math.max(...peer.map(r=>r.usd))
        panel('leaders').innerHTML=peer.map(r=>'<div class="design-peer"><strong>'+r.origin+'</strong><span>'+million(r.usd)+'</span><i style="width:'+100*r.usd/scale+'%"></i><small>'+fmt(r.quantity)+(r.estimated?' estimated ':' ')+(observed.unit==='article'?'articles':'kg')+' · '+cents(100*r.usd/r.quantity)+' per '+observed.unit+'</small></div>').join('')
        put('gulf','In 2025 the UK reported '+million(observed.uk_usd)+' in this category. '+observed.uae_origin+' was the largest reporting supplier to the UAE at '+million(observed.uae_usd)+'. The UAE comparison adds no sales to the UK trial.')
        put('origin','Iraq reported '+cash(observed.iraq_usd)+' in imports in 2024. Coverage is partial. UK import values include freight. UAE figures come from supplier export declarations.')
        const p=current(),m=selectMethod(t,p)
        put('change','Change the '+ (p.automated?'automated':'conventional')+' line · '+short)
        for(const [key] of fields)panel(key).value=Object.hasOwn(t,key)?t[key]:m[key]
        for(const b of panel('products').children)b.setAttribute('aria-pressed',String(b.value===selected))
    }
    function update(){
        const p=current()
        if(previous!==p){
            previous=p
            if(edited!==result)preceding=null
            for(const [id,k] of Object.entries(group))panel(id).value=p[k]
            if(!choice())selected=p.trials[0].hs
            panel('products').replaceChildren(...p.trials.map(t=>{
                const b=document.createElement('button')
                b.value=t.hs
                b.innerHTML=icon(t.hs)
                b.append(products[t.hs][0])
                b.onclick=()=>{selected=t.hs;showProduct();draw()}
                return b
            }))
            showProduct()
        }
    }
    function run(mode){
        if(!panel('form').reportValidity())return
        const prior=el('grid').value,p=structuredClone(current()),old=result
        const t=p.trials.find(t=>t.hs===selected),m=selectMethod(t,p)
        for(const [k] of fields)(Object.hasOwn(t,k)?t:m)[k]=panel(k).valueAsNumber
        for(const [id,k] of Object.entries(group))p[k]=panel(id).valueAsNumber
        p.enabled=true
        if(mode==='auto'||mode==='standard')p.automated=mode==='auto'
        if(mode)p.assume_checks=mode!=='unknown'
        put('error','')
        changeRegister(e=>{e.world=p})
        if(!result){
            const message=el('status').textContent
            el('grid').value=prior
            solve()
            put('error',message)
            return
        }
        edited=result
        preceding=old.progress
        draw()
    }
    panel('form').onsubmit=event=>{event.preventDefault();run()}
    for(const mode of ['auto','standard','unknown'])panel(mode).onclick=()=>run(mode)
    for(const [id,study] of [['compare','world'],['compare-upgrade','upgrade']]){
        panel(id).onclick=()=>{
            el(study+'-example').click()
            atlas.go('open-plans')
            if(!el('try-cases').textContent.includes('Cancel'))el('try-cases').click()
        }
    }
    panel('upgrade').onclick=()=>{
        const old=result,prior=el('grid').value
        const trials=exampleChoices.upgrade['/grid/economy/world/trials'][1]
        changeRegister(e=>{e.world={...e.world,trials,enabled:true,automated:true,assume_checks:true,run_pct:80,rival_gain_pct:1,shipping_pct:75}})
        if(!result){
            const message=el('status').textContent
            el('grid').value=prior
            solve()
            put('error',message)
            return
        }
        edited=result
        preceding=old.progress
        draw()
    }
    function timeline(year){
        const chart=panel('chart')
        chart.replaceChildren()
        for(const t of current().trials){
            const track=document.createElement('div'),label=document.createElement('button')
            label.className='design-label'
            label.textContent=products[t.hs][0]
            label.onclick=()=>{selected=t.hs;showProduct();draw()}
            track.append(label)
            for(const a of result.world_trials.filter(v=>v.hs===t.hs)){
                const b=document.createElement('button')
                b.className='design-tick'
                b.dataset.state=a.eligible?3:a.status==='Tests unverified'?1:a.status==='Before market entry'?0:2
                b.title=label.textContent+' · '+a.year+' · '+a.status
                b.setAttribute('aria-label',b.title)
                b.setAttribute('aria-pressed',String(a.year===year&&t.hs===selected))
                b.onclick=()=>{selected=t.hs;showProduct();el('year').value=a.year;el('year').dispatchEvent(new Event('input'))}
                track.append(b)
            }
            chart.append(track)
        }
        const ticks=document.createElement('div')
        ticks.className='design-labels'
        for(const y of [2027,2035,2042,2050]){
            const s=document.createElement('span')
            s.textContent=y
            ticks.append(s)
        }
        chart.append(ticks)
    }
    function draw(){
        const year=+el('year').value,p=current()

        if(!p?.trials?.length||p.trials.some(t=>!Object.hasOwn(products,t.hs))){
            put('error','Restore a trial with an international comparison in Assumptions.')
            return
        }
        update()
        const obs=worldPrices.find(v=>v.hs===selected),t=choice(),m=selectMethod(t,p)
        const rows=result.world_trials.filter(v=>v.year===year),r=rows.find(v=>v.hs===selected)
        const leaders=obs.leaders,low=leaders.reduce((a,b)=>a.usd/a.quantity<=b.usd/b.quantity?a:b)
        const peer=low.origin+(low.estimated?'*':'')
        const mark=low.estimated?'* Estimated weight. ':''
        const bars=r?[['Iraqi bid',r.bid_cents],[peer+' benchmark',r.rival_cents]]:
            leaders.map(v=>[v.origin+(v.estimated?'*':''),100*v.usd/v.quantity])
        const max=Math.max(...bars.map(v=>v[1]))
        panel('offers').innerHTML=bars.map(([name,value])=>'<div><span>'+name+'</span><strong>'+cents(value)+'</strong><i style="width:'+100*value/max+'%"></i></div>').join('')
        put('price-note',r?mark+year+' · 2024 US cents. Lowest unit value among three leading suppliers, adjusted for the scenario.':
            '2025 UK imports · US cents. The three largest origins by value.'+(leaders.some(x=>x.estimated)?' * Estimated weight.':''))
        const method=p.automated?'Automated':'Conventional'
        const state=!r?'':!p.assume_checks?'unknown':p.automated?'auto':'standard'
        for(const key of ['auto','standard','unknown'])panel(key).setAttribute('aria-pressed',String(key===state))
        panel('results').hidden=!r
        panel('run-again').hidden=!r
        panel('method').hidden=!r
        if(!r){
            put('status','Start with an automated run. Move the year or change overseas prices to see which workshops stay competitive.')
            return
        }
        const sum=key=>rows.reduce((s,v)=>s+v[key],0)
        put('status',year+' · '+method+' · '+(p.assume_checks?'Hypothetical tests':'Checks pending')+' · '+rows.filter(v=>v.eligible).length+' of '+rows.length+' competitive · '+million(sum('receipts_usd'))+' modelled collections')
        put('period',method+' · '+year)
        put('verdict',products[selected][0]+' · '+r.status)
        const compare=(condition,x,y)=>[condition?'✓':'×',x,y]
        const tests=[
            compare(r.bid_cents<r.rival_cents,'Price to beat',cents(r.bid_cents)+' vs '+cents(r.rival_cents)),
            compare(r.productive,'Good '+(obs.unit==='kg'?'kg':'items')+' per 100 staff hours',fmt(100*r.units_per_staff_hour)+' vs '+fmt(t.peer_units_hour*100)),
            compare(r.faster,'Delivery time',fmt(m.days)+' vs '+fmt(t.peer_days)+' days'),
            compare(r.reliable,'Returns',fmt(m.returns_pct)+'% vs '+fmt(t.peer_returns_pct)+'%'),
            compare(r.preferred,'Blind preference',fmt(m.blind_pct)+'% vs '+fmt(100-m.blind_pct)+'%')
        ]
        metrics('tests',tests.map(([sign,label,value])=>[(p.assume_checks?sign:'?')+' '+label,value]))
        const fixes=[]
        if(!p.assume_checks)fixes.push('Obtain independent product and destination checks.')
        if(!r.preferred)fixes.push('Redesign and repeat the blind comparison.')
        if(!r.productive)fixes.push('Measure stoppages and handling time before buying more lines.')
        if(!r.reliable)fixes.push('Trace return reasons to the lot and correct the process.')
        if(!r.faster)fixes.push('Test shorter changeovers and a faster delivery route.')
        if(r.bid_cents>=r.rival_cents)fixes.push('Aim below '+cents(r.rival_cents)+' per '+obs.unit+'. Check input and dispatch costs.')
        put('retry',fixes.join(' ')||'Try a faster foreign improvement rate. Validate the comparison with equivalent products, independent buyers and repeat collections.')
        put('unit','Cost per '+obs.unit+' kept · 2024 US cents')
        metrics('cost',[
            ['Materials after losses',cents(r.direct_cents)],['Operating cost',cents(r.operations_cents)],['Capital recovery',cents(r.capital_cents)],
            ['Route cost',cents(r.shipping_cents)],['Indirect imports',cents(r.indirect_cents)],['Markup',cents(r.markup_cents)],
            ['Delivered bid',cents(r.bid_cents)],['Annual output per line',fmt(r.annual_units)+' '+(obs.unit==='kg'?'kg':'items')]
        ])
        timeline(year)
        put('order-title',products[selected][0]+' · '+year)
        const unit=obs.unit==='kg'?' kg':' items'
        metrics('sales',[
            ['Installed capacity',fmt(r.installed_units)+unit],['Delivered',fmt(r.delivered_units)+unit],['Investment',cash(r.investment_usd)],
            ['Orders won',cash(r.awards_usd)],['Modelled collections',cash(r.receipts_usd)],['Of which repeat',cash(r.repeat_usd)],['Operating FX',cash(r.net_fx_usd)],
            ['Trial receipts on file',cash(r.documented_trial_usd)],['Repeat receipts on file',cash(r.documented_repeat_usd)]
        ])
        const prog=result.progress.find(v=>v.year===year)
        const prior=preceding?.find(v=>v.year===year)
        put('whole-title','National results · '+year)
        metrics('all',[
            ['All six lines · investment',million(sum('investment_usd'))],
            ['Collections',million(sum('receipts_usd'))],['Of which repeat',million(sum('repeat_usd'))],['Operating FX',million(sum('net_fx_usd'))],
            ['National non-crude exports',million(result.years[year-2027].exports_bn*1e9)],
            ['Monthly common IQD per person',fmt(prog.real_common_iqd)],
            ...(prior?[['Before last run · IQD',fmt(prior.real_common_iqd)]]:[]),
            ['Basic gaps in 288 months',fmt(result.score.basic)]
        ])
    }
    return {draw}
}
