// Figures from the Rust settlement and separately labelled historical tests.
function importReader(){
    const put=(id,s)=>el(id).textContent=s
    const usd=m=>(m<0?'−':'')+compactUSD(Math.abs(m)/1000)
    const sum=(rows,key)=>rows.reduce((t,r)=>t+r[key],0)
    const channels=['household','machines','service','factory','business']
    let previous,comparison
    function tab(key){
        for(const id of ['products','cars','invoices']){
            el('view-'+id).setAttribute('aria-pressed',String(id===key))
            el('import-'+id).hidden=id!==key
        }
    }
    for(const id of ['products','cars','invoices'])el('view-'+id).onclick=()=>tab(id)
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
        el('open-plans').scrollIntoView()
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
