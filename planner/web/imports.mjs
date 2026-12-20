// Figures from the Rust settlement and separately labelled historical tests.
function importReader(){
    const put=(id,s)=>el(id).textContent=s
    const usd=m=>(m<0?'−':'')+compactUSD(Math.abs(m)/1000)
    const sum=(rows,key)=>rows.reduce((t,r)=>t+r[key],0)
    const channels=['household','machines','service','factory','business']
    let previous,comparison
    function tab(key){
        for(const id of ['local','evidence','products','cars','invoices']){
            el('view-'+id).setAttribute('aria-pressed',String(id===key))
            el('import-'+id).hidden=id!==key
        }
    }
    for(const id of ['local','evidence','products','cars','invoices'])el('view-'+id).onclick=()=>tab(id)
    // Observations are references only. Replays read paid national orders.
    const lines={
        8703:['Cars','Frequent urban and intercity rail, integrated tickets and accessible stations give households a travel alternative.'],
        8704:['Trucks','Start with local refrigerated boxes, tippers and distribution bodies. Develop frames, axles and electric drive integration.'],
        8701:['Tractors','Separate farm tractors from road hauliers. Make implements, cabs and hitch systems, then qualify gearboxes and power units.'],
        8705:['Special vehicles','Fit service bodies, municipal recovery equipment and workshop cranes to shared chassis. Test each application.'],
        8432:['Field implements','Develop local seed drills, cultivators and field preparation tools with replaceable wear parts.'],
        8433:['Harvesting','Repair harvesters and build crop-specific headers and graders. Retain precision controls where needed.'],
        8716:['Trailers','Fabricate flatbeds, tank frames and refrigerated trailers near logistics hubs. Verify brakes and axle ratings.'],
        8708:['Vehicle parts','Supply wiring looms, filters, seals and remanufactured components. Track warranties before taking on safety-critical systems.'],
        8429:['Earthmovers','Make buckets and structural parts, rebuild hydraulic systems and share workshops with road and rail contractors.'],
        8415:['Air conditioning','Build coils, cabinets and drives. Test hot-weather performance and retain imported compressors until replacements qualify.'],
        8502:['Generators','Compare Iraqi generation, storage and reliable distribution with stand-alone units. Maintain essential backup.'],
        1006:['Rice','Improve milling, storage and packing. Compare domestic water needs with imported grain before expanding cultivation.'],
        3004:['Medicines','Protect continuity of proven treatments. Qualify local finished products and packaging independently, retaining specialist inputs.'],
        9403:['Furniture','Make modular fittings for schools, apartments, hotels and workshops. Buy timber or specialised fittings where needed.']
    }
    const origins={156:'China',251:'France',276:'Germany',392:'Japan',410:'South Korea',414:'Kuwait',616:'Poland',699:'India',752:'Sweden',764:'Thailand',792:'Türkiye',826:'United Kingdom'}
    const {cbi:periods,goods}=observedTrade
    const fleetKeys=['trucks_m','tractors_m','special_m','implements_m','harvesting_m']
    const fleet=goods.filter(g=>['8704','8701','8705','8432','8433'].includes(g.hs)).sort((a,b)=>['8704','8701','8705','8432','8433'].indexOf(a.hs)-['8704','8701','8705','8432','8433'].indexOf(b.hs))
    const dollars=x=>'$'+fmt(x)+'m'
    function mark(id,key){
        for(const b of el(id).querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.value===String(key)))
    }
    function observe(i){
        mark('local-period',i)
        const rows=i===2?periods.slice(2):[periods[i]]
        const m=k=>sum(rows,k)
        el('local-observed').innerHTML=moneyRow('Goods delivered · CIF',dollars(m('cif')))+
            moneyRow('Less freight and insurance',dollars(m('cif')-m('fob')))+
            moneyRow('Goods · FOB',dollars(m('fob')))+moneyRow('Services paid abroad',dollars(m('services')))+
            moneyRow('Combined imports',dollars(m('fob')+m('services')))
        el('local-use').innerHTML=moneyRow('Private consumption goods · FOB',dollars(m('privateConsumer')))+
            moneyRow('Private capital goods · FOB',dollars(m('privateCapital')))+
            moneyRow('Government goods · FOB',dollars(m('government')))+
            moneyRow('Travel within service payments',dollars(m('travel')))
        put('local-basis',(i===2?'Preliminary first half only. No annual projection. ':'Full calendar year. ')+'Nominal USD millions. Components round independently. Consumption in this table refers to the private sector.')
    }
    function shipment(hs){
        const p=goods.find(g=>g.hs===hs)
        mark('local-products',hs)
        const money=n=>'$'+fmt(n)
        put('local-product','HS '+hs+' · '+lines[hs][0])
        put('local-route',lines[hs][1])
        el('local-shipments').innerHTML=moneyRow('Iraq · 2024 CIF',money(p.iraq))+
            (p.units?moneyRow('Reported units',fmt(p.units)):'')+
            moneyRow('2024 FOB · '+p.n24+' exporters',money(p.exports24))+
            moneyRow('2025 FOB · '+p.n25+' exporters',money(p.exports25))+
            moneyRow('Same '+p.common+' reporters · 2024',money(p.same24))+
            moneyRow('Same reporters · 2025',money(p.same25))
        put('local-partner','Largest 2025 declarations · '+p.leaders.map(([id,v])=>(origins[id]||'Reporter '+id)+' '+money(v)).join(' and ')+'.')
    }
    for(const b of el('local-period').querySelectorAll('button'))b.onclick=()=>observe(+b.value)
    for(const p of goods){
        const b=document.createElement('button')
        b.textContent=lines[p.hs][0]
        b.value=p.hs
        b.onclick=()=>shipment(p.hs)
        el('local-products').append(b)
    }
    observe(2)
    shipment('8704')
    let selected=0,base,focusLine
    const nextStep={
        'Advanced processor fabrication':'Import leading chips where needed. Test board assembly, diagnostics and thermal management before a fabrication proposal.',
        'Panel assembly and inverters':'Seek joint bids for frames, glass, mounting and inverter servicing. Test output in dust and heat before placing orders.',
        'Precision machine tools':'Start with fixtures, calibration and rebuilds. Invite binding orders from the vehicle and rail workshops.',
        'Electrical drives and cooling':'Pool orders for motors, wound coils and repair across workshops and cold stores. Check controller imports.',
        'Food sorting and packing lines':'Contract shared graders and packing services with grower groups and hotel kitchens.',
        'Pumps and irrigation controls':'Test locally cast housings, seals and controls on farms. Measure water per harvest.',
        'Locally designed garments':'Link cutting, stitching, uniforms and retail orders. Retain imported fibres where they offer better performance.',
        'Cooling and appliance repair':'Open spare-part depots. Compare local heat exchangers and appliance assembly on energy and warranty costs.',
        'Protected vegetables':'Check seasonal deficits, cold storage and water use before adding growing area.',
        'Dates and cold storage':'Offer orchard cooling and reusable packaging against paid harvest contracts.',
        'Irrigated rice':'Compare local milling and imported grain against the water required by additional planting.',
        'Pulses and flour':'Check harvest losses and shared milling before choosing additional land.',
        'Insulating glass and interiors':'Qualify double glazing and modular fittings for homes and hotels.',
        'Business software and support':'Offer locally hosted software, open migration tools and contracted maintenance.',
        'Learning media in local languages':'Commission accessible lessons with teachers and evaluate learner access.'
    }
    function updateLocal(change){
        const old=result
        if(apply(change)){
            base={progress:old.progress,years:old.years}
            draw(result.years[+el('year').value-2027])
        }
    }
    el('local-launch').onclick=()=>updateLocal(e=>{
        e.make_local={resident_first:true,fleet_scale:4,km_per_car:150000}
        Object.assign(e.networks,{city_rail:true,rail_weight:5})
        Object.assign(e.networks.travel,{load:0.6,road_share:0.5})
        e.annual_trains_per_route=236520
        e.mature_investment_share=0.56
        e.tool_raw_share=0.12
    })
    el('local-run').onclick=()=>{
        const fields=['scale','load','road','km','raw','complex'].map(k=>el('local-'+k))
        if(!fields.every(f=>f.reportValidity()))return
        const [fleet_scale,load,road,km,raw,parts]=fields.map(f=>f.valueAsNumber)
        if(raw+parts>=100){el('local-raw').setCustomValidity('Leave some of the order for Iraqi work.');el('local-raw').reportValidity();el('local-raw').setCustomValidity('');return}
        updateLocal(e=>{
            e.make_local={resident_first:el('local-home').checked,fleet_scale,km_per_car:Number.isNaN(km)?null:km}
            e.networks.city_rail=el('local-cities').checked
            e.tool_raw_share=raw/100
            e.tool_advanced_share=parts/100
            Object.assign(e.networks.travel,{load:load/100,road_share:road/100})
        })
    }
    el('local-compare').onclick=()=>{
        el('local-example').click()
        atlas.go('open-plans')
        if(!el('try-cases').textContent.includes('Cancel'))el('try-cases').click()
    }
    for(const b of el('local-pick').querySelectorAll('button'))b.onclick=()=>{
        selected=+b.value
        draw(result.years[+el('year').value-2027])
    }
    function settings(){
        const e=result.grid.economy,n=e.networks
        base=null
        el('local-home').checked=e.make_local.resident_first
        el('local-cities').checked=n.city_rail
        el('local-scale').value=e.make_local.fleet_scale
        el('local-load').value=+(100*n.travel.load).toFixed(6)
        el('local-road').value=+(100*n.travel.road_share).toFixed(6)
        el('local-km').value=e.make_local.km_per_car??''
        el('local-raw').value=+(e.tool_raw_share*100).toFixed(6)
        el('local-complex').value=+(e.tool_advanced_share*100).toFixed(6)
        const c=result.cbi_imports,largest=Math.max(...c.map(r=>r.cif_2025_m))
        el('local-sections').innerHTML=c.slice().sort((a,b)=>b.cif_2025_m-a.cif_2025_m).map(r=>
            '<div class="route-row"><span>'+r.description+'</span><i style="width:'+100*r.cif_2025_m/largest+'%"></i><b>'+dollars(r.cif_2025_m)+'</b></div>').join('')
    }
    function local(y,t,r){
        const g=result.progress[t],n=result.networks[t],e=result.grid.economy
        const channels=result.import_channels.filter(c=>c.year===y.year),c=channels[selected]
        const iqd=v=>fmt(v)+' IQD'
        put('local-label','Household orders · '+y.year)
        el('local-person').innerHTML=moneyRow('Basic order',iqd(g.real_basic_iqd))+moneyRow('Dividend',iqd(g.real_dividend_iqd))+
            moneyRow('Common share',iqd(g.real_common_iqd))+moneyRow('Additional delivered orders',iqd(g.real_extra_iqd))+
            moneyRow('Additional requests unfilled',iqd(g.real_unfilled_iqd))
        el('local-change').hidden=!base
        if(base){
            const old=base.progress[t]
            put('local-change',y.year+' · Before → after · Common monthly IQD '+fmt(old.real_common_iqd)+' → '+fmt(g.real_common_iqd)+
                '. Extra orders '+fmt(old.real_extra_iqd)+' → '+fmt(g.real_extra_iqd)+' IQD. Total imports '+dollars(1000*base.years[t].imports_bn)+' → '+dollars(1000*y.imports_bn)+'.')
        }
        mark('local-pick',selected)
        put('local-flow-title','Where each order goes · '+y.year)
        const parts=[['Iraqi value',c.avoided_fx_m,'#0e7068'],['Raw materials',c.raw_m,'#b4742b'],['Advanced parts',c.advanced_m,'#4b78a6'],['Remaining foreign orders',c.still_imported_m,'#8a5865']]
        el('local-stack').replaceChildren()
        el('local-keys').replaceChildren()
        for(const [label,value,color] of parts){
            const band=document.createElement('i'),entry=document.createElement('div')
            band.style.width=(c.invoice_m?100*value/c.invoice_m:0)+'%'
            band.style.background=color
            el('local-stack').append(band)
            entry.style.borderLeft='4px solid '+color
            entry.textContent=label+' · '+dollars(value)
            el('local-keys').append(entry)
        }
        const share=c.invoice_m?fmt(100*c.local_awards_m/c.invoice_m)+'%':'No orders'
        put('local-reading',c.channel+' · '+dollars(c.invoice_m)+' offered. '+share+' supplied locally, including imported inputs. Iraq retains '+fmt(c.domestic_iqd_bn)+' billion IQD of invoice value. Remaining FX '+dollars(c.after_fx_m)+'. This covers just the orders open to replacement. It creates no second payment.')
        el('local-rail').innerHTML=moneyRow('Cities with urban service',e.networks.city_rail?fmt(n.cities)+' / 139':'National offer')+
            moneyRow('Urban passenger-km from road',fmt(n.urban_m_km*1e6*e.networks.travel.load*e.networks.travel.road_share))+
            moneyRow('Car orders redirected',fmt(r.car_orders_redirected))+
            moneyRow('Wallet demand redirected',dollars(r.redirected_m))+
            moneyRow('Rail FX including construction',dollars(r.rail_equipment_fx_m+r.rail_build_fx_m))
        el('local-fleet').innerHTML=moneyRow('Inside the machinery budget',dollars(r.fleet_order_m))+moneyRow('Finished imports',dollars(r.fleet_finished_fx_m))+
            moneyRow('Raw materials',dollars(r.fleet_raw_fx_m))+moneyRow('Specialist inputs',dollars(r.fleet_advanced_fx_m))+
            moneyRow('Iraqi work and content',fmt(r.fleet_domestic_iqd_bn)+' bn IQD')
        const table=el('local-lines')
        table.replaceChildren()
        const total=sum(fleet,'iraq')
        for(const [i,p] of fleet.entries()){
            const made=r[fleetKeys[i]],order=r.fleet_order_m*p.iraq/total
            const row=table.insertRow()
            for(const v of [lines[p.hs][0],fmt(order),fmt(made),fmt(Math.max(0,order-made)),p.units?fmt(made*1e6*p.units/p.iraq):'—'])row.insertCell().textContent=v
        }
        const after=sum(channels,'after_fx_m'),raw=sum(channels,'raw_m'),advanced=sum(channels,'advanced_m')
        put('local-residual',y.year+' · '+dollars(after)+' of national imports are in these five channels. Other costs include equipment, operations and services. Orders outside the channels have no assumed local substitute.')
        el('local-remaining').innerHTML=moneyRow('Raw inputs to Iraqi awards',dollars(raw))+
            moneyRow('Advanced inputs to Iraqi awards',dollars(advanced))+
            moneyRow('Orders still placed abroad',dollars(sum(channels,'still_imported_m')))+
            moneyRow('Outside these five channels',dollars(y.imports_bn*1000-after))
        const gaps=result.domestic_bids.filter(x=>x.year===y.year&&x.requested_bn>x.filled_bn+1e-8)
            .sort((a,b)=>(b.requested_bn-b.filled_bn)-(a.requested_bn-a.filled_bn))
        const host=el('local-gaps')
        host.replaceChildren()
        put('local-action','No shortfall on the named bids this year. Check the remaining foreign orders above.')
        const showGap=bid=>{
            mark('local-gaps',bid.line)
            put('local-action',bid.area+' · '+dollars(1000*bid.filled_bn)+' of '+dollars(1000*bid.requested_bn)+' supplied. Tooling '+dollars(1000*bid.capital_bn)+'. Next bid · '+bid.decision+'. '+(nextStep[bid.line]||''))
        }
        for(const bid of gaps){
            const button=document.createElement('button')
            button.value=bid.line
            button.textContent=bid.line+' · '+dollars((bid.requested_bn-bid.filled_bn)*1000)
            button.onclick=()=>{focusLine=bid.line;showGap(bid)}
            host.append(button)
        }
        if(gaps.length)showGap(gaps.find(b=>b.line===focusLine)||gaps[0])
        el('local-country').innerHTML=moneyRow('All imports · constant 2024 USD',dollars(1000*y.imports_bn))+
            moneyRow('All exports including oil',dollars(1000*(y.exports_bn+y.oil_bn)))+
            moneyRow('Trade balance',dollars(1000*r.trade_net_bn))+
            moneyRow('Months short of basics · full period',fmt(result.score.basic)+' / 288')+
            moneyRow('Months with wider gaps',fmt(result.score.wider)+' / 288')
    }
    const field=el('import-family')
    function current(){
        return result.import_products.find(p=>p.id===field.value)
    }
    function select(){
        const p=current()
        const spec=result.grid.economy.replacement_test.products[p.id]
        put('import-route',p.route)
        el('import-split').innerHTML=moneyRow('Total reported',usd(p.total_usd/1e6))+
            moneyRow('Consumer purchases',usd(p.consumers_usd/1e6))+
            moneyRow('Complete equipment',usd(p.equipment_usd/1e6))+
            moneyRow('Parts and materials',usd((p.parts_usd+p.materials_usd)/1e6))+
            moneyRow('Other or mixed',usd(p.mixed_usd/1e6))
        el('import-offer').hidden=!p.eligible_m||p.id==='cars'
        el('import-won').value=spec?+(100*spec.delivered_share).toFixed(8):''
        el('import-content').value=spec?+(100*spec.foreign_per_dollar).toFixed(8):''
        el('import-extra').value=spec?.fixed_fx_m??''
        put('import-message',p.id==='cars'?'Open Rail and car imports to test vehicles displaced.':!p.eligible_m?
            'No unambiguous finished purchases in this family. Check its role as an input.':
            (spec?'Offer applied. ':'')+'Finished purchases available for this test · '+usd(p.eligible_m))
        el('import-savings').innerHTML=spec?moneyRow('Imported goods displaced',usd(p.won_m))+
            moneyRow('Replacement FX cost',usd(p.foreign_m))+moneyRow('Net annual FX',usd(p.net_m)):''
    }
    field.onchange=select
    function apply(edit){
        const prior=el('grid').value
        if(!result||el('download').disabled){put('import-error','Recalculate the national settings first.');return false}
        changeRegister(edit)
        if(result)return true
        const message=el('status').textContent
        el('grid').value=prior
        solve()
        put('import-error',message)
        return false
    }
    el('import-apply').onclick=()=>{
        if(!['import-won','import-content','import-extra'].every(id=>el(id).reportValidity()))return
        const key=field.value
        apply(e=>{
            e.replacement_test.products[key]={delivered_share:el('import-won').valueAsNumber/100,
                foreign_per_dollar:el('import-content').valueAsNumber/100,fixed_fx_m:el('import-extra').valueAsNumber}
        })
    }
    el('import-clear').onclick=()=>apply(e=>{e.replacement_test.products={}})
    el('car-recalculate').onclick=()=>{
        if(el('car-rate').reportValidity())apply(e=>{e.replacement_test.cars_per_million=el('car-rate').valueAsNumber})
    }
    el('invoice-run').onclick=()=>{
        const before=result
        if(apply(e=>{for(const key of channels)e.local_bids[key]=el('bid-'+key).checked})){
            comparison=before.import_balance
            draw(result.years[+el('year').value-2027])
        }
    }
    el('invoice-compare').onclick=()=>{
        el('sourcing-example').click()
        atlas.go('open-plans')
        if(!el('try-cases').textContent.includes('Cancel'))el('try-cases').click()
    }
    function products(){
        const cbi=result.cbi_imports,rows=result.import_products
        const total=sum(rows,'total_usd')
        put('import-observed','In 2024 Iraq imported '+usd(sum(cbi,'cif_2024_m'))+' of goods on the CBI measure. A separate UN Comtrade series identifies '+usd(total/1e6)+' across '+rows.length+' product families. The chart uses only the second series. Its customs coverage excludes Kurdistan border points. The gap between sources remains unallocated.')
        const car=rows.find(p=>p.id==='cars').total_usd
        const categories=[['consumers_usd','Consumer goods','#086b61'],['equipment_usd','Equipment','#487fc0'],
            ['parts_usd','Parts','#c26b22'],['materials_usd','Materials and fuels','#775393'],['cars','Passenger vehicles','#953752'],['mixed_usd','Mixed or other','#697670']]
        el('import-bands').replaceChildren()
        el('import-legend').replaceChildren()
        for(const [key,title,color] of categories){
            const amount=key==='cars'?car:sum(rows,key)-(key==='mixed_usd'?car:0)
            const block=document.createElement('span'),label=document.createElement('span')
            block.style.width=100*amount/total+'%'
            block.style.background=color
            label.innerHTML='<i style="background:'+color+'"></i>'+title+' · '+usd(amount/1e6)
            el('import-bands').append(block)
            el('import-legend').append(label)
        }
        const top=Math.max(...cbi.map(r=>r.cif_2024_m))
        el('cbi-bars').innerHTML=cbi.slice().sort((a,b)=>b.cif_2024_m-a.cif_2024_m).map(r=>
            '<div class="route-row"><span>'+r.description+'</span><i style="width:'+100*r.cif_2024_m/top+'%"></i><b>'+usd(r.cif_2024_m)+'</b></div>').join('')
        const keep=field.value||'cooling'
        const ranked=rows.slice().sort((a,b)=>b.eligible_m-a.eligible_m)
        field.replaceChildren(...ranked.map(p=>new Option(p.name,p.id)))
        if(rows.some(p=>p.id===keep))field.value=keep
        select()
        const table=el('import-ranking')
        table.replaceChildren()
        for(const p of ranked){
            const tr=table.insertRow(),b=document.createElement('button')
            b.textContent=p.name
            b.className='product'
            b.onclick=()=>{field.value=p.id;select();field.focus();if(p.id==='cars')tab('cars')}
            tr.insertCell().append(b)
            for(const key of ['total_usd',...categories.filter(c=>c[0]!=='cars').map(c=>c[0])])tr.insertCell().textContent=fmt(p[key]/1e6,2)
            tr.insertCell().textContent=fmt(p.net_m,2)
        }
        put('import-count',Object.keys(result.grid.economy.replacement_test.products).length+' product offer'+(Object.keys(result.grid.economy.replacement_test.products).length===1?'':'s')+' · annual net FX '+usd(result.import_balance[0].products_net_m))
    }
    function draw(y){
        const t=y.year-2027,r=result.import_balance[t]
        if(previous!==result){
            previous=result
            comparison=null
            put('import-error','')
            settings()
            products()
            el('car-rate').value=result.grid.economy.replacement_test.cars_per_million
            const table=el('invoice-rows')
            table.replaceChildren()
            for(const key of channels){
                const check=document.createElement('input'),label=document.createElement('label')
                check.type='checkbox'
                check.id='bid-'+key
                check.checked=result.grid.economy.local_bids[key]
                label.className='check'
                label.append(check,document.createElement('span'))
                table.insertRow().insertCell().append(label)
            }
        }
        local(y,t,r)
        el('car-bill').innerHTML=moneyRow('Cars imported in 2024',fmt(r.car_reference_units))+
            moneyRow('Passenger vehicle bill',usd(r.car_reference_m))+
            moneyRow('Average import value','$'+fmt(r.car_reference_m*1e6/r.car_reference_units))
        el('rail-bill').innerHTML=moneyRow('Rail offer · '+y.year,fmt(r.rail_places_m_km,1)+'m place-km')+
            moneyRow('Rail construction FX',usd(r.rail_build_fx_m))+
            moneyRow('Rail operating imports',usd(r.rail_equipment_fx_m))
        put('rail-threshold',r.rail_places_m_km>0?'In '+y.year+' avoiding '+fmt(Math.ceil(r.car_break_even))+' vehicle imports at the 2024 average price would cover this rail FX bill. That is '+fmt(r.car_break_even/r.car_reference_units*100,1)+'% of the 2024 volume.':
            'No passenger rail service in '+y.year+'. Track spending can precede any avoided purchases.')
        put('rail-lifetime','From 2027 through '+y.year+' rail uses '+usd(r.cumulative_rail_fx_m)+' of FX. '+(r.years_with_trains?
            'Covering that from cars alone takes '+fmt(Math.ceil(r.cumulative_car_break_even))+' avoided purchases across '+r.years_with_trains+' years of passenger service, equivalent to '+fmt(100*r.cumulative_car_break_even/(r.car_reference_units*r.years_with_trains),1)+'% of the repeated annual basket.':'No purchases can shift before service starts.'))
        el('car-results').innerHTML=moneyRow('Purchases displaced · '+y.year,fmt(r.car_imports_avoided))+
            moneyRow('Vehicle imports avoided',usd(r.cars_avoided_m))+
            moneyRow('After rail FX · '+y.year,usd(r.rail_net_m))+
            moneyRow('After rail FX · 2027–'+y.year,usd(r.cumulative_rail_net_m))
        el('combined-results').innerHTML=moneyRow('Finished goods · annual net',usd(r.products_net_m))+
            moneyRow('Combined annual net',usd(r.combined_net_m))+
            moneyRow('Combined net · 2027–'+y.year,usd(r.cumulative_net_m))
        put('invoice-heading',y.year+' · Modelled procurement in billions of 2024 USD')
        for(const [i,row] of result.import_channels.filter(x=>x.year===y.year).entries()){
            const tr=el('invoice-rows').rows[i]
            tr.querySelector('span').textContent=row.channel
            while(tr.cells.length>1)tr.deleteCell(1)
            const headers=tr.closest('table').tHead.rows[0].cells
            for(const k of ['invoice_m','local_awards_m','raw_m','advanced_m','after_fx_m','avoided_fx_m']){
                const cell=tr.insertCell()
                cell.dataset.title=headers[cell.cellIndex].textContent
                cell.textContent=fmt(row[k]/1000,2)
            }
        }
        const suppliers=el('import-suppliers')
        suppliers.replaceChildren()
        for(const bid of result.domestic_bids.filter(s=>s.year===y.year)){
            const tr=suppliers.insertRow()
            tr.insertCell().textContent=bid.line
            tr.insertCell().textContent=bid.area
            for(const key of ['requested_bn','filled_bn','saved_fx_bn','capital_bn'])tr.insertCell().textContent=fmt(1000*bid[key],2)
        }
        el('invoice-net').innerHTML=moneyRow('Oil and other receipts',usd((y.oil_bn+y.exports_bn)*1000))+
            moneyRow('Total imports',usd(y.imports_bn*1000))+moneyRow('Trade balance',usd(r.trade_net_bn*1000))
        el('invoice-welfare').innerHTML=moneyRow('FX avoided on these orders',usd(r.avoided_fx_m))+
            moneyRow('Purchases per resident','$'+fmt(y.purchases_per_person))+moneyRow('Months short of basics',fmt(y.short_months)+' / 12')+moneyRow('Wider gaps · whole plan',fmt(result.score.wider)+' / 288')
        el('invoice-change').hidden=!comparison
        if(comparison)put('invoice-change','Trade balance in '+y.year+' · '+usd(comparison[t].trade_net_bn*1000)+' → '+usd(r.trade_net_bn*1000)+' after the change. Check household purchases and supply before judging the result.')
    }
    return {draw}
}
