// Fixed editorial material. Solver results are always read from the active replay.
function journeyReader(){
    const places={
        Najaf:[44.34,32],Karbala:[44.02,32.61],Kufa:[44.4,32.03],Baghdad:[44.37,33.31],
        Babylon:[44.42,32.54],Uruk:[45.64,31.32],Ur:[46.1,30.96],Nasiriyah:[46.26,31.04],
        Mosul:[43.13,36.34],Erbil:[44.01,36.19],Hatra:[42.72,35.59],Samarra:[43.88,34.2],
        Hilla:[44.43,32.47],Basra:[47.78,30.51],Chibayish:[47.01,30.95],Amarah:[47.14,31.84],
        Duhok:[42.99,36.86],Rawanduz:[44.53,36.61],Sulaymaniyah:[45.44,35.56],
        Kirkuk:[44.39,35.47],Ramadi:[43.3,33.43],Kut:[45.82,32.51]
    }
    // Route, stops, operator programme, link to a supplier trial.
    const circuits=[
        ['Pilgrimage','Najaf Kufa Karbala','Offer step-free rooms, shaded rest points, multilingual help and bookable return transport. Contract meals separately from volunteer hospitality. Keep worship and donated services free.',5],
        ['Archaeology','Babylon Uruk Ur Nasiriyah','Pair timed visits with evening projection shows away from monuments. Train local guides and pay conservators. Run family cabins and museum workshops between visits.',3],
        ['Architecture and crafts','Mosul Hatra Erbil','Build an artisan hotel circuit. Book courtyard stays, restoration apprenticeships, textile studios and modern design exhibitions. Require local permission before opening any site.',1],
        ['Food and fashion','Baghdad Hilla Basra','Link tasting markets, date orchards, independent designers and seasonal runway shows. Deliver purchases to hotels and test refrigerated parcels for repeat customers abroad.',7],
        ['Marsh ecology','Nasiriyah Chibayish Amarah','Offer locally operated electric boats, reed architecture and birding. Check water levels and habitat access first. Offer town workshops when water routes close.',2],
        ['Mountain and family holidays','Duhok Rawanduz Sulaymaniyah','Combine accessible lodges, bookable trails and summer arts camps with winter craft schools. Fund ranger shifts, waste return and weather alternatives with local operators.',9],
        ['Diaspora visits','Ramadi Baghdad Kirkuk Basra','Rent family apartments with kitchens, trace family history with permission and run bilingual summer schools. Pair visits with short paid placements in Iraqi firms.',4],
        ['Music, sport and festivals','Basra Kut Baghdad','Sell evening concert and stadium packages with reserved late departures, fan areas, captioning and broadcast studios. Keep a separate ticket inventory for local families.',8],
        ['Business and learning','Basra Baghdad Samarra Erbil','Pair engineering fairs with university courses, equipment trials and buyer visits. Contract simultaneous interpretation, hotel workrooms and onward connections.',6]
    ]
    const ideas=[
        ['Solar robotics','Anbar · solar operators','Invite mechatronics engineers from Gulf solar farms.','Prove dry panel cleaning with less abrasion and water.','Sell serviceable robots to arid-region utilities.','robot'],
        ['Palm materials','Basra · date growers','Pair European acoustic engineers with growers and joiners.','Fit a hotel room with fire-tested fibre panels.','Sell certified interiors to hotels and music venues.','panel'],
        ['Wetland sensors','Maysan · marsh hosts','Bring Dutch water engineers into a local field school.','Compare a repairable salinity station with independent readings.','Supply delta authorities with instruments and spares.','instrument'],
        ['Living archives','Dhi Qar · museums','Link diaspora curators and game designers with rights holders.','Build an accessible, multilingual tablet reading room.','License the exhibit system to museums overseas.','museum licence'],
        ['Dry cooling','Baghdad · data centres','Match thermal engineers abroad with Iraqi heat-exchanger shops.','Measure safe output, fan power and maintenance on hot days.','Supply cooling modules to computing facilities in dry climates.','module'],
        ['Accessible venues','Najaf · visitor services','Invite accessibility designers and transit operators from major festivals abroad.','Test offline route guidance with disabled residents in several languages.','License navigation to stations and event operators worldwide.','venue licence'],
        ['Desert testing','Western Iraq · test sites','Recruit automotive and aerospace test engineers through open placements.','Run an independently witnessed dust and heat campaign.','Sell accredited test time to equipment manufacturers.','campaign'],
        ['Solar kitchens','Babil · food networks','Pair refrigeration specialists abroad with Iraqi processors.','Run a monitored solar cold room for a market and hotel kitchen.','Ship modular cold rooms with local servicing and training.','pod'],
        ['Immersive sport','Basra · live venues','Pair diaspora broadcast teams with local musicians and leagues.','Trial a multilingual live performance with licensed camera feeds.','Sell venue software rights separately from visitor tickets.','venue licence'],
        ['Space & water','Nineveh · farm cooperatives','Partner with Iraqi remote-sensing experts in overseas space programmes.','Validate irrigation advice against metered fields and farmer records.','Sell crop intelligence to dryland cooperatives abroad.','annual contract']
    ]
    const axes=exampleChoices.horizons
    const [fixed,improving]=axes['/grid/economy/portfolio/offers']
    const [local,mentored]=axes['/grid/economy/portfolio/sectors']
    const text=(id,t)=>el(id).textContent=t
    const cash=bn=>(bn*1e9<=-0.5?'−':'')+'$'+fmt(Math.abs(bn)*1e9)
    const rows=(id,items)=>el(id).innerHTML=items.map(([k,v])=>moneyRow(k,v)).join('')
    const tile=(heading,main,sub)=>'<div><small>'+heading+'</small><b>'+main+'</b><span>'+sub+'</span></div>'
    const action=(label,click,active=false)=>{
        const b=document.createElement('button')
        b.type='button'
        b.textContent=label
        b.setAttribute('aria-pressed',String(active))
        b.onclick=click
        return b
    }
    let route=-1,idea=0,year=2050,previous
    function itinerary(i){
        route=i
        showRoutes()
    }
    function pickIdea(i){
        idea=i
        showIdea()
        atlas.go('new-industries')
    }
    const activeRows=(y)=>result.visitor_routes.filter(r=>r.year===y&&(route<0||r.route===circuits[route][0]))
    const summary=y=>{
        const selected=activeRows(y)
        const sum=k=>totalOf(selected,k)
        return {...Object.fromEntries(Object.keys(selected[0]).filter(k=>typeof selected[0][k]==='number').map(k=>[k,sum(k)])),
            year:y,due_year:selected[0].due_year,net:sum('operating_net_fx_bn')-sum('build_fx_bn')}
    }
    function map(){
        const svg=el('trip-map')
        svg.replaceChildren()
        function mark(tag,attrs){
            const n=document.createElementNS('http://www.w3.org/2000/svg',tag)
            for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v)
            svg.append(n)
            return n
        }
        const xy=([lon,lat])=>[(lon-38)*32,(37.6-lat)*36]
        for(const ring of data.boundaries)mark('polygon',{points:ring.map(p=>xy(p).join(',')).join(' '),fill:'#e4e9d7',stroke:'#fff'})
        const focus=route<0?circuits: [circuits[route]]
        for(const [,stops] of focus)mark('polyline',{points:stops.split(' ').map(name=>xy(places[name]).join(',')).join(' '),fill:'none',stroke:route<0?'#55958e':'#bc532e','stroke-width':route<0?1.6:3,'stroke-dasharray':'5 3'})
        const names=route<0?['Duhok','Erbil','Mosul','Kirkuk','Sulaymaniyah','Ramadi','Baghdad','Karbala','Najaf','Ur','Chibayish','Basra']:focus[0][1].split(' ')
        const left=['Mosul','Ramadi','Najaf','Ur','Karbala','Duhok','Kirkuk','Babylon','Nasiriyah','Hatra','Uruk']
        for(const name of names){
            const [cx,cy]=xy(places[name])
            const sign=left.includes(name)?-1:1
            const dot=mark('circle',{cx,cy,r:5,fill:'#b34726',stroke:'#fff'})
            const label=mark('text',{x:cx+8*sign,y:cy+4,'text-anchor':sign<0?'end':'start','font-size':12,fill:'#143646','font-weight':650})
            label.textContent=name
            const indices=circuits.flatMap(([,s],i)=>s.split(' ').includes(name)?[i]:[])
            const index=indices[(indices.indexOf(route)+1)%indices.length]
            const visit=()=>itinerary(index)
            dot.onclick=label.onclick=visit
            label.setAttribute('role','button')
            label.setAttribute('aria-label',name+' · '+circuits[index][0])
            label.setAttribute('tabindex','0')
            label.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();visit()}}
        }
    }
    function showRoutes(){
        const entries=result.visitor_routes.filter(r=>r.year===year)
        const all=totalOf(entries,'trips')
        const series=result.years.map(y=>summary(y.year))
        const r=series[year-2027]
        const title=route<0?'All routes':circuits[route][0]
        const first=series.find(v=>v.trips>0)
        text('voyage-date',year)
        text('trip-summary',year+' · '+fmt(all)+' trips delivered across Iraq · '+fmt(totalOf(entries,'open_rooms'))+' programme rooms · '+cash(totalOf(entries,'sales_bn'))+' collected.')
        el('all-trails').setAttribute('aria-pressed',String(route===-1))
        el('visitor-flows').replaceChildren(...circuits.map(([name],i)=>{
            const n=entries.find(t=>t.route===name).trips
            const b=action(name,()=>itinerary(i),route===i)
            const value=document.createElement('b')
            value.textContent=fmt(n)
            b.style.setProperty('--fill',(all?100*n/all:0)+'%')
            b.append(value)
            return b
        }))
        map()
        for(const host of document.querySelectorAll('.trip-switch')){
            host.replaceChildren(...['All routes',...circuits.map(c=>c[0])].map((name,i)=>action(name,()=>itinerary(i-1),route===i-1)))
        }
        const box=el('itinerary')
        if(route<0){
            box.innerHTML='<h3>Nine routes, one national account</h3><p>Start with the purpose of the trip. Use the map to explore places, then check the beds, kitchens and connections a local operator would need.</p>'
        }else{
            const [,stops,brief,j]=circuits[route]
            box.innerHTML='<h3>'+stops.split(' ').join(' → ')+'</h3><p>'+brief+'</p>'
            box.append(action('Supplier idea · '+ideas[j][0]+' →',()=>pickIdea(j)))
        }
        const peak=Math.max(1,...series.map(v=>v.trips))
        el('visitor-years').replaceChildren(...series.map(v=>{
            const b=action('',()=>{el('year').value=v.year;draw()},v.year===year)
            b.title=v.year+' · '+fmt(v.trips)+' delivered trips'
            b.setAttribute('aria-label',b.title)
            b.innerHTML='<i style="height:'+Math.max(1,100*v.trips/peak)+'%"></i><span>'+(v.year===2027||v.year%5===0?v.year:'')+'</span>'
            return b
        }))
        text('trip-timing',title+' · '+fmt(r.trips)+' delivered trips in '+year+'. '+(first?'First modelled deliveries in '+first.year+'. ':'No trips delivered on this path. ')+'Select a bar to change year across Iraq.')
        const booked=r.peak_bookings+r.other_bookings
        el('capacity-flow').innerHTML=tile('Requests',fmt(r.requested_trips),'prospective trips')+tile('Booked',fmt(booked),'after seasonal slots')+tile('Delivered',fmt(r.trips),'after operating limits')+tile('Guest nights',fmt(r.guest_nights),'across '+fmt(r.open_rooms)+' open rooms')
        text('season-note',title+' · '+year+' · Peak weeks booked '+fmt(r.peak_bookings)+' of '+fmt(r.peak_slots)+' visitor places. Other weeks booked '+fmt(r.other_bookings)+' of '+fmt(r.off_peak_slots)+'. '+fmt(Math.max(0,r.requested_trips-booked))+' requests had no slot. '+fmt(Math.max(0,booked-r.trips))+' bookings went unserved.')
        rows('host-needs',[['Occupied room nights',fmt(r.room_nights)],['Meals',fmt(r.meals)],['Arrival and departure legs',fmt(r.transfer_legs)],['Activities and shows',fmt(r.activity_places)+' places'],['Hospitality and transfer work',fmt(r.service_hours)+' h'],['Water',fmt(r.water_m3)+' m³'],['Power',fmt(r.power_kwh/1000)+' MWh'],['Waste to collect',fmt(r.waste_kg/1000)+' tonnes']])
        text('build-date',fmt(r.room_starts)+' room starts · due '+r.due_year)
        rows('build-needs',[['Accommodation',cash(r.rooms_bn)],['Transfer links',cash(r.transfers_bn)],['Water, waste and power',cash(r.water_waste_power_bn)],['Sites and accessibility',cash(r.sites_and_access_bn)],['Training and reservations',cash(r.training_and_booking_bn)],['Total capital',cash(r.capital_bn)],['Domestic portion',fmt(r.build_local_iqd_m/1000)+' bn IQD'],['Imported portion',cash(r.build_fx_bn)]])
        const value=activeRows(year).reduce((sum,v)=>sum+v.trips*v.package_usd,0)
        const bill=route<0?'Sum each route’s trips × its package price':fmt(r.trips)+' trips × '+fmt(r.nights_per_trip)+' nights × $'+fmt(r.package_usd/r.nights_per_trip)
        text('package-math',title+' · '+year+' · '+bill+' = $'+fmt(value)+' delivered before collection losses. '+cash(r.sales_bn)+' collected, including '+cash(r.repeat_bn)+' from repeat orders. Displayed quantities are rounded.')
        const split=[['Lodging',r.lodging_bn],['Catering',r.catering_bn],['Local travel',r.mobility_bn],['Culture and events',r.experiences_bn],['Retail and craft',r.retail_bn]]
        el('spend-band').replaceChildren(...split.map(([name,n])=>{
            const b=document.createElement('span')
            b.style.width=(r.sales_bn?100*n/r.sales_bn:0)+'%'
            b.title=name+' · '+cash(n)
            return b
        }))
        rows('spend-parts',split.map(([name,n])=>[name+(r.sales_bn?' · '+fmt(100*n/r.sales_bn)+'%':''),cash(n)]))
        rows('spend-net',[['Collected',cash(r.sales_bn)],['Less operating imports',cash(r.operating_imports_bn)],['Less selling costs',cash(r.selling_bn)],['Operating FX',cash(r.operating_net_fx_bn)],['Less imported construction',cash(r.build_fx_bn)],['FX after build',cash(r.net)]])
        const tb=el('itinerary-ledger').tBodies[0]
        tb.replaceChildren()
        for(const v of series){
            const tr=tb.insertRow()
            if(v.year===year)tr.setAttribute('aria-current','true')
            tr.insertCell().append(action(v.year,()=>{el('year').value=v.year;draw()},v.year===year))
            for(const n of [v.trips,v.guest_nights,v.open_rooms,v.room_starts,v.sales_bn*1000,v.operating_net_fx_bn*1000,v.build_local_iqd_m/1000,v.build_fx_bn*1000,v.net*1000])tr.insertCell().textContent=fmt(n)
        }
        const future=series.filter(v=>v.due_year>2050)
        text('future-build','Of that investment, '+cash(totalOf(future,'capital_bn'))+' is for '+fmt(totalOf(future,'room_starts'))+' rooms and supporting infrastructure due after 2050. Costs are included now. These rooms cannot host visitors during the simulation.')
        text('visitor-sum','2027–2050 · '+cash(totalOf(series,'capital_bn'))+' invested, '+cash(totalOf(series,'sales_bn'))+' collected and '+cash(totalOf(series,'net'))+' cumulative FX after building. This includes work due after 2050.')
    }
    function activePilots(){
        const names=new Set(result.grid.economy.portfolio.offers.filter(p=>fixed.some(o=>o.name===p.name&&o.industry===p.industry)).map(p=>p.name))
        return result.production.filter(x=>x.year===year&&names.has(x.product))
    }
    function showIdea(){
        const [,origin,transfer,trial,customer,unit]=ideas[idea]
        const proposal=improving[idea]
        const portfolio=result.grid.economy.portfolio
        const offered=portfolio.offers.find(o=>o.name===proposal.name&&o.industry===proposal.industry)
        const terms=offered??proposal
        const p=activePilots().find(x=>x.product===proposal.name)
        el('venture-index').replaceChildren(...ideas.map(([name],i)=>action(name,()=>pickIdea(i),i===idea)))
        el('venture-network').innerHTML='<h3>'+proposal.name+'</h3><div class="chain">'+[['Iraqi base',origin],['Knowledge transfer',transfer],['First trial',trial],['Export offer',customer]].map(([a,b])=>'<div><strong>'+a+'</strong>'+b+'</div>').join('')+'</div>'
        rows('venture-bid',[
            ['First market year · build time',terms.first_market_year+' · '+terms.build_years+' years'],
            ['Proposed price per '+unit,'$'+fmt(terms.price_usd)+' vs $'+fmt(terms.rival_usd)+' rival'],
            ['Capital per annual unit','$'+fmt(terms.capital_per_unit_usd)],
            ['Imported input share',fmt(terms.imported_share*100)+'%'],
            ['Assumed annual improvement',fmt(terms.annual_cost_gain*10000)+' basis points'],
            ['2050 buyer budget · reachable',cash(terms.market_bn)+' · '+fmt(terms.reach*100)+'%'],
            ['Repeat assumption',fmt(100*terms.renewal)+'%'],
            ['Opening mentor pool',fmt(offered?portfolio.sectors.find(o=>o.name===proposal.industry)?.opening_mentors??0:mentored[idea].opening_mentors)]
        ])
        el('try-pilot').disabled=!!p
        el('try-pilot').textContent=p?'Included in this plan':'Test this industry'
        text('pilot-state',p?year+' · '+fmt(p.delivered_bn*1e9/terms.price_usd)+' units delivered · '+cash(p.receipts_bn)+' collected · '+cash(p.net_fx_bn)+' operating FX.':'Test the proposed mentor pool and annual learning assumption in Iraq’s full economic model. A hundred basis points is one percent.')
    }
    // Update only catalogue proposals. Preserve independent offers and sectors.
    function install(portfolio,indices,withMentors,withLearning){
        for(const i of indices){
            const sector=(withMentors?mentored:local)[i]
            const offer=(withLearning?improving:fixed)[i]
            for(const [list,item,options] of [
                [portfolio.sectors,sector,[mentored[i],local[i]]],
                [portfolio.offers,offer,[improving[i],fixed[i]]]
            ]){
                const index=list.findIndex(r=>r.name===item.name)
                if(index<0)list.push(item)
                else if(options.some(v=>Object.keys(v).every(k=>list[index][k]===v[k])&&
                    (v.annual_cost_gain??0)===(list[index].annual_cost_gain??0))){
                    list[index]=item
                }else throw Error('Custom settings for '+item.name+' were preserved. Rename the custom entry before testing the catalogue.')
            }
        }
    }
    function change(status,name,mutate){
        const old=el('grid').value
        try{
            if(!result||el('download').disabled)throw Error('Recalculate the starting plan first.')
            const before=result
            const g=JSON.parse(old)
            mutate(g.economy)
            el('grid').value=JSON.stringify(g,null,2)
            solve()
            if(!result){
                const message=el('status').textContent
                el('grid').value=old
                solve()
                throw Error(message)
            }
            previous={status,name,current:result,old:before.progress.map((v,i)=>[v.real_common_iqd,before.years[i].visitor_trips_m,before.years[i].exports_bn])}
            compare()
        }catch(error){text(status,error.message)}
    }
    function compare(){
        if(previous?.current!==result)previous=null
        for(const b of document.querySelectorAll('.policy-tiles button'))b.setAttribute('aria-pressed',String(b.dataset.label===previous?.name))
        for(const id of ['visitor-change','diaspora-change','trip-change']){
            if(previous?.status!==id){text(id,'');continue}
            const i=year-2027,y=result.years[i]
            const [iqd,trips,exports]=previous.old[i]
            text(id,previous.name+' · '+year+' · Before → after across Iraq. Trips '+fmt(trips*1e6)+' → '+fmt(y.visitor_trips_m*1e6)+'. Basic order and dividend per resident per month in 2024 IQD '+fmt(iqd)+' → '+fmt(result.progress[i].real_common_iqd)+'. Annual non-crude receipts across Iraq in 2024 USD '+cash(exports)+' → '+cash(y.exports_bn)+'.')
        }
    }
    function showPilots(){
        const pilots=activePilots(),portfolio=result.grid.economy.portfolio
        const body=el('pilot-table').tBodies[0]
        body.replaceChildren()
        const sum=k=>totalOf(pilots,k)
        el('pilot-totals').innerHTML=tile('Products in plan',pilots.length+' / '+ideas.length,'in '+year)+tile('Capital',cash(sum('investment_bn')),'new investment')+tile('Collected',cash(sum('receipts_bn')),'overseas receipts')+tile('Operating FX',cash(sum('net_fx_bn')),'after inputs and fees')
        for(const [i,offer] of fixed.entries()){
            const p=pilots.find(x=>x.product===offer.name)
            const skill=result.gateway_skills.find(x=>x.year===year&&x.product===offer.name)
            const t=body.insertRow()
            t.insertCell().append(action(offer.name,()=>pickIdea(i),idea===i))
            if(!p){
                const cell=t.insertCell()
                cell.colSpan=8
                cell.textContent='Choose a trial above to add this proposal.'
                continue
            }
            const pool=portfolio.sectors.find(x=>x.name===p.industry)?.opening_mentors
            const terms=portfolio.offers.find(x=>x.name===p.product)
            for(const value of [pool,skill?.available_specialists,p.eligible_orders_bn*1000,p.capacity_bn*1000,p.delivered_bn*1e9/terms.price_usd,p.investment_bn*1000,p.receipts_bn*1000,p.repeat_bn*1000,p.net_fx_bn*1000]){
                t.insertCell().textContent=value==null?'—':fmt(value)
            }
        }
        text('pilot-context',year+' · These receipts are already included in Iraq’s '+cash(result.years[year-2027].exports_bn)+' of non-crude exports. '+cash(sum('skills_gap_bn'))+' of deliveries await skills and '+cash(sum('network_gap_bn'))+' await network capacity. Under $500,000 rounds to zero in the $m columns.')
    }
    function preset(id,title,label,edit){
        const b=document.createElement('button')
        b.type='button'
        b.innerHTML='<b>'+title+'</b><span>'+label+'</span>'
        b.onclick=()=>change(id==='tour-policy'?'visitor-change':'diaspora-change',title,edit)
        b.dataset.label=title
        el(id).append(b)
    }
    const visitorPresets=[
        ['Starting terms','2% priority · original demand',0.02,1,0,0],
        ['Build for growth','6% priority · original demand',0.06,1,0,0],
        ['Extend the season','6% priority · move 25% of flexible peak requests',0.06,1,0.25,0],
        ['Win more customers','6% priority · grow the buyer pool by 60%',0.06,1.6,0,0],
        ['Cost pressure','6% priority · rooms cost 50% more',0.06,1,0,0.5]
    ]
    for(const [title,label,priority,market,shift,cost] of visitorPresets)preset('tour-policy',title,label,e=>{
        e.visitor_priority=priority
        e.portfolio.market_factors['Tourism & hospitality']=market
        e.portfolio.visitor_rescheduling=shift
        e.portfolio.room_cost_change=cost
    })
    for(const [title,label,mentors,gain] of [
        ['Build the teams','Opening mentors · improving costs',true,true],
        ['Without mentors','No opening instructors · improving costs',false,true],
        ['Without learning gains','Opening mentors · fixed extra cost gain of zero',true,false],
        ['Neither','No opening instructors or extra gains',false,false]
    ])preset('diaspora-policy',title,label,e=>install(e.portfolio,ideas.map((_,i)=>i),mentors,gain))
    el('try-horizons').onclick=()=>change('trip-change','Build and train',e=>{
        e.visitor_priority=0.06
        e.portfolio.market_factors['Tourism & hospitality']=1
        e.portfolio.visitor_rescheduling=e.portfolio.room_cost_change=0
        install(e.portfolio,ideas.map((_,i)=>i),true,true)
    })
    el('all-trails').onclick=()=>itinerary(-1)
    el('try-pilot').onclick=()=>change('pilot-state',ideas[idea][0],e=>install(e.portfolio,[idea],true,true))
    el('hotel-source').href='https://cosit.gov.iq/documents/trade/tourism/%D9%85%D8%B3%D8%AD%20%D8%A7%D9%84%D9%81%D9%86%D8%A7%D8%AF%D9%82%20%D9%88%D9%85%D8%AC%D9%85%D8%B9%D8%A7%D8%AA%20%D8%A7%D9%84%D8%A7%D9%8A%D9%88%D8%A7%D8%A1%20%D8%A7%D9%84%D8%B3%D9%8A%D8%A7%D8%AD%D9%8A2024%20.pdf#page=22'
    document.querySelector('.study-link').href='https://github.com/modernecotech/cylinder_seal/blob/main/planner/TOURISM.md'
    return {places,circuits,draw(y){
        year=y.year
        showRoutes()
        showIdea()
        showPilots()
        compare()
    }}
}
