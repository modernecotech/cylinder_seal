// Use only settled national results and the two network ledgers from Rust.
function networkReader(){
    const put=(id,text)=>el(id).textContent=text
    const money=m=>m==null?'Unknown':(m<0?'−':'')+compactUSD(Math.abs(m)/1000)
    const metric=(v,u,d=1)=>v==null?'Unknown':fmt(v,d)+' '+u
    const pair=(id,rows)=>el(id).innerHTML=rows.map(a=>moneyRow(...a)).join('')
    const travel=[
        ['load','Occupied share of places · %',100],['trip_km','Average urban trip · km',1],
        ['road_share','Trips shifted from road · %',100],['facility_share','Trips to schools, clinics or other facilities · %',100],
        ['fare_usd','Rail journey incl. connections · $',1],['road_cost_usd','Comparable road journey · $',0],
        ['road_minutes','Road door to door · minutes',0],['rail_minutes','Rail door to door · minutes',0],
        ['road_injuries_per_million','Road injuries per million trips',0],['rail_injuries_per_million','Rail injuries per million trips',0]
    ]
    const options=[
        ['city_rail','Allocate urban rail to named cities','flag'],['extension_scale','Length multiplier outside 18 designs',1],
        ['rail_weight','Train service budget weight',1],['annual_trains_per_route','Annual train-km per route-km',1],
        ['mature_investment_share','Later investment share · %',100],['pue','Power usage effectiveness · PUE',1],
        ['resin_share','PET and HDPE in collections · %',100],['local_service_tools','Local digital and recycling equipment bids','flag'],
        ['local_transit_equipment','Local fleet bids','flag'],['local_technology_share','Local control of eligible systems · %',100],
        ['public_service_scale','Public service budget multiplier',1],['tool_raw_share','Raw imports in local awards · %',100],
        ['tool_advanced_share','Advanced imports in local awards · %',100]
    ]
    function fields(parent,specs){
        for(const [key,title,scale] of specs){
            const label=document.createElement('label'),input=document.createElement(scale==='flag'?'select':'input')
            input.id='network-'+key
            if(scale==='flag')input.append(new Option('Yes','true'),new Option('No','false'))
            else{
                input.type='number'
                input.min=key==='pue'?1:0
                if(scale===100)input.max=100
                input.step='any'
                input.required=scale!==0
                if(!scale)input.placeholder='Unknown'
            }
            label.append(title,input)
            el(parent).append(label)
        }
    }
    fields('network-fields',options)
    fields('trip-fields',travel)
    const target=(e,key)=>travel.some(x=>x[0]===key)?e.networks.travel:Object.hasOwn(e.networks,key)?e.networks:e
    let previous,undo,now
    function apply(edit){
        if(!result||el('download').disabled)return put('network-message','Recalculate the edited national inputs first.')
        const before={economy:structuredClone(result.grid.economy),years:result.years,score:result.score,net:result.networks}
        const old=el('grid').value
        changeRegister(edit)
        if(!result){
            const error=el('status').textContent
            el('grid').value=old
            solve()
            put('network-message',error)
            return
        }
        undo=before
        draw(result.years[+el('year').value-2027])
    }
    function read(specs){
        const values={}
        for(const [key,,scale] of specs){
            const input=el('network-'+key)
            if(!input.reportValidity())return
            values[key]=scale==='flag'?input.value==='true':input.value===''?null:input.valueAsNumber/(scale||1)
        }
        if((values.trip_km??1)<=0||(values.extension_scale??1)<=0)return put('network-message','Enter a positive trip length and route multiplier.')
        if((values.tool_raw_share??0)+(values.tool_advanced_share??0)>=1)return put('network-message','A local award requires some domestic content.')
        apply(e=>{for(const [key,v] of Object.entries(values))target(e,key)[key]=v})
    }
    el('ride-apply').onclick=()=>read(travel)
    el('net-apply').onclick=()=>read(options)
    el('journey-try').onclick=()=>apply(e=>Object.assign(e.networks.travel,{load:0.4,trip_km:10,road_share:0.6,facility_share:0.25,road_cost_usd:1.25,fare_usd:0.25,road_minutes:45,rail_minutes:30}))
    function programme(fast){apply(e=>{
        if(fast){
            e.annual_trains_per_route=236520
            e.mature_investment_share=0.56
        }else{
            e.annual_trains_per_route=data.grid.economy.annual_trains_per_route
            e.mature_investment_share=data.grid.economy.mature_investment_share
        }
        Object.assign(e.networks,{city_rail:true,extension_scale:1,rail_weight:5,pue:1.15,resin_share:0.03,local_service_tools:true})
        e.local_transit_equipment=true
        e.local_technology_share=1
    })}
    el('network-launch').onclick=()=>programme(false)
    el('network-fast').onclick=()=>programme(true)
    el('network-undo').onclick=()=>{
        if(!undo)return
        const restore=undo.economy
        apply(e=>Object.assign(e,restore))
        undo=null
        el('network-undo').disabled=true
        put('network-impact','')
    }
    el('network-compare').onclick=()=>{
        el('networks-example').click()
        atlas.go('open-plans')
        if(!el('try-cases').textContent.includes('Cancel'))el('try-cases').click()
    }
    function setYear(y){
        el('year').value=y
        el('year').dispatchEvent(new Event('input'))
    }
    el('network-year').oninput=e=>setYear(e.target.value)
    for(const name of ['cities','systems','industry'])el('net-view-'+name).onclick=()=>{
        for(const tab of ['cities','systems','industry']){
            el('net-view-'+tab).setAttribute('aria-pressed',String(name===tab))
            el('net-'+tab).hidden=name!==tab
        }
    }
    const svg=el('city-layer')
    const ns='http://www.w3.org/2000/svg'
    function mark(kind,attrs){
        const item=document.createElementNS(ns,kind)
        for(const [key,v] of Object.entries(attrs))item.setAttribute(key,v)
        svg.append(item)
        return item
    }
    const x=v=>(v-38)*32,y=v=>(37.6-v)*36
    // Uniform interval diagnostic only. Seat-km cannot be treated as train-km.
    function frequency(){
        const terms=result.grid.economy
        const modes=new Map(terms.transit.filter(m=>m.network==='urban_rail').map(m=>['transit_'+m.id,m.places]))
        const km=result.public_services.reduce((total,line)=>line.year===now.year&&modes.has(line.activity)
            ?total+line.delivered/modes.get(line.activity):total,0)
        const offered=terms.annual_trains_per_route*now.active_km
        const funded=km>0&&offered>0
        put('interval',funded?'About '+fmt(2*18*60*365*now.active_km/km,1)+' minutes between trains':'No urban rail service this year')
        put('interval-explain',funded?fmt(km/1e6,2)+' million train-km funded in '+now.year+' · '+fmt(100*km/offered,1)+'% of the proposed timetable.':
            now.active_km?'Track is available. Check the timetable and service budget.':'No completed urban track is available for service.')
    }
    function cities(){
        const rows=result.city_rail.filter(r=>r.year===now.year)
        const r=rows.find(r=>r.code===+el('network-city').value)
        const active=result.grid.economy.networks.city_rail
        svg.replaceChildren()
        for(const ring of data.boundaries)mark('polygon',{fill:'#d7e5df',stroke:'#fff',points:ring.map(([a,b])=>x(a)+','+y(b)).join(' ')})
        for(const a of [...rows.filter(c=>c!==r),r]){
            const dot=mark('circle',{cx:x(a.longitude),cy:y(a.latitude),r:a===r?6:a.outline?4:2.9,
                fill:a===r?'#eca620':a.offered_m_km?'#00675c':'white',stroke:a===r?'#673e00':'#00675c','stroke-width':1})
            const tip=document.createElementNS(ns,'title')
            tip.textContent=a.name
            dot.append(tip)
            dot.onclick=()=>{el('network-city').value=a.code;cities()}
        }
        put('network-count',active?now.cities+' of '+rows.length+' cities with allocated service':'National track · cities unassigned')
        pair('network-stages',[
            ['Proposed urban programme',metric(now.proposed_km,'km')],
            ['Funded starts to date',metric(now.funded_km,'km')],
            ['Commissioned',metric(now.commissioned_km,'km')],
            ['Available for service',metric(now.active_km,'km')],
            ['Urban offer',metric(now.urban_m_km,'million place-km')],
            ['Intercity and regional offer',metric(now.intercity_m_km,'million place-km')]
        ])
        pair('network-place',[
            ['Basis',r.outline?'OpenSourceRail outline':'Estimated corridor'],
            ['UN city population · '+r.year,r.un_population==null?'Outside series':fmt(r.un_population)],
            ['Proposed track',metric(r.planned_km,'km')],
            ['Lines open',active?r.open_lines+' / '+r.lines:'Unassigned'],
            ['Urban offer',active?metric(r.offered_m_km,'million place-km'):'Unassigned'],
            ...(r.outline?[['Outline stations',fmt(r.reference_stations)],['Outline trainsets',fmt(r.reference_trainsets)]]:[])
        ])
    }
    el('network-city').onchange=cities
    function table(id,list){
        const body=el(id)
        body.replaceChildren()
        for(const values of list){
            const row=body.insertRow()
            for(const value of values){
                const cell=row.insertCell()
                cell.textContent=value
                if(cell.cellIndex)cell.dataset.title=body.closest('table').tHead.rows[0].cells[cell.cellIndex].textContent
            }
        }
    }
    function industry(){
        const year=now.year,sector=el('net-sector').value
        const lines=result.production.filter(l=>l.year===year&&l.industry===sector)
        const tasks=result.gateway_skills.filter(l=>l.year===year)
        const activity={
            'Manufacturing':'Machine vision, precision assembly, welding and reconditioning',
            'Electricity, gas and cooling':'Forecast demand and inspect grid equipment and cooling systems',
            'Agriculture and fishing':'Meter irrigation, sort crops and monitor cold stores',
            'Health and social work':'Prepare supplies and support mobility under clinical supervision',
            'Construction':'Fabricate standard components and inspect completed work',
            'Accommodation and food':'Plan kitchens, manage bookings and reduce food waste',
            'Information and communication':'Operate Iraqi compute facilities and deploy language tools',
            'Professional, scientific and technical':'Run experiments, assist engineering design and calibrate equipment',
            'Transport and storage':'Inspect trains, schedule transfers and automate warehouses',
            'Education':'Translate materials and offer accessible tutoring with teacher review',
            'Finance and insurance':'Reconcile payments and check service claims with human appeals',
            'Wholesale, retail and repair':'Find spare parts, predict failures and support local repair shops',
            'Water, waste and remediation':'Detect leaks, identify material grades and control sorting lines',
            'Mining and quarrying':'Monitor hazardous work remotely and grade mineral outputs',
            'Arts and recreation':'Support Iraqi animation, localisation, venue access and rights management'
        }
        put('net-process','Possible uses · '+(Object.hasOwn(activity,sector)?activity[sector]:'Review task requirements with the operator')+'.')
        table('net-offers',lines.map(l=>{
            const q=tasks.find(a=>a.product===l.product&&a.industry===l.industry)
            return [l.product,q?.task??'Parent route',q?fmt(q.saved_fraction*100,1)+'%':'—',fmt(l.delivered_bn*1000,2),fmt(l.imported_inputs_bn*1000,2)]
        }))
    }
    el('net-sector').onchange=industry
    function draw(year){
        const i=year.year-2027
        const e=result.grid.economy
        now=result.networks[i]
        if(previous!==result){
            previous=result
            undo=null
            put('network-message','')
            for(const [key,,scale] of [...options,...travel]){
                const value=target(e,key)[key]
                el('network-'+key).value=scale==='flag'?String(value):value==null?'':+(value*(scale||1)).toFixed(9)
            }
            const city=el('network-city'),keep=city.value||'3303'
            city.replaceChildren(...result.city_rail.filter(r=>r.year===2050).sort((a,b)=>a.name.localeCompare(b.name)).map(r=>new Option(r.name,r.code)))
            city.value=keep
            const sectors=el('net-sector'),selected=sectors.value||'Manufacturing'
            const list=[...new Set(result.production.map(l=>l.industry))].sort()
            sectors.replaceChildren(...list.map(s=>new Option(s,s)))
            if(list.includes(selected))sectors.value=selected
            put('net-products',list.length+' industries · '+result.production.filter(l=>l.year===2050).length+' products and routes')
        }
        put('network-date',year.year)
        el('network-year').value=year.year
        el('network-undo').disabled=!undo
        put('network-impact',undo?'Before → after · '+year.year+' household purchases per person $'+fmt(undo.years[i].purchases_per_person)+' → $'+fmt(year.purchases_per_person)+
            ' · Months with wider gaps over the whole transition '+undo.score.wider+' → '+result.score.wider+
            ' · Machinery FX '+money(undo.net[i].machines_fx_m)+' → '+money(now.machines_fx_m):'')
        cities()
        frequency()
        const v=now
        pair('ride-count',[
            ['Urban trips',metric(v.trips_m,'million')],['Shifted from road',metric(v.shifted_m,'million')],
            ['Trips to facilities',metric(v.facility_trips_m,'million trips')],['Actual access within 30 minutes',result.progress[i].essentials_30_pct==null?'Unknown':fmt(result.progress[i].essentials_30_pct,1)+'%']
        ])
        pair('ride-benefit',[
            ['Net household savings',money(v.net_travel_m)],['Time saved on shifted trips',metric(v.time_saved_m_h,'million hours')],
            ['Net injuries avoided',v.injuries_avoided==null?'Unknown':fmt(v.injuries_avoided,1)],
            ['Travel assumption',e.networks.travel.load?fmt(100*e.networks.travel.load,1)+'% occupancy':'No uptake assumed']
        ])
        put('network-safety',v.trips_m>0?'For fewer total injuries in this comparison, the rail injury rate per million trips must be below '+fmt(100*e.networks.travel.road_share,1)+'% of the comparable road rate. Local rates and station access still need measurement.':'')
        pair('compute-summary',[
            ['Digital hubs commissioned',fmt(v.digital_hubs)],['Computing and cooling',metric(v.compute_gwh,'GWh')],
            ['Robot drives',metric(v.drive_gwh,'GWh')],['Cooling water',metric(v.cooling_mm3,'million m³',3)],
            ['Digital service contracts',money(v.digital_cost_m)],['Of which imports',money(v.digital_imports_m)]
        ])
        pair('resin-summary',[
            ['Public collection',metric(v.collected_t,'t')],['Resin sent to processing',metric(v.processed_t,'t')],
            ['Qualified material',metric(v.qualified_t,'t')],['Rejects and losses',metric(v.rejected_t,'t')],
            ['Processing electricity',metric(v.processing_gwh,'GWh',2)],['Washing water',metric(v.washing_mm3*1e6,'m³',0)],
            ['Items repaired',fmt(v.repairs)],['Circular service contracts',money(v.circular_cost_m)],['Of which imports',money(v.circular_imports_m)]
        ])
        pair('systems-totals',[
            ['AI capital · foreign portion',money(v.ai_capital_m)+' · '+money(v.ai_fx_m)],
            ['Robot capital · foreign portion',money(v.robot_capital_m)+' · '+money(v.robot_fx_m)],
            ['Finished foreign systems',money(v.system_finished_m)],['Imported components',money(v.system_parts_m)],
            ['Imported support',money(v.support_fx_m)],['Domestic repairs',money(v.local_repair_m)]
        ])
        table('net-tasks',result.automation.filter(a=>a.year===year.year).map(a=>[a.task,a.family==='ai'?'AI':'Robotics',a.installed_h?fmt(100*a.managed_h/a.installed_h,1)+'%':'—',fmt(a.review_h/1e6,1),fmt(a.system_fx_m,1)]))
        el('net-bars').replaceChildren()
        for(const row of result.networks.filter(r=>r.year===2027||r.year%5===0||r.year===year.year)){
            const button=document.createElement('button')
            const ratio=x=>row.machines_m?100*x/row.machines_m:0
            button.innerHTML=row.year+'<span>'+[row.avoided_m,row.components_m,row.finished_m].map((n,j)=>'<i style="width:'+ratio(n)+'%;background:'+['#00675c','#df9328','#627997'][j]+'"></i>').join('')+'</span>'+(row.machines_m?'$'+fmt(ratio(row.machines_fx_m),1):'—')
            button.setAttribute('aria-pressed',String(year.year===row.year))
            button.onclick=()=>setYear(row.year)
            el('net-bars').append(button)
        }
        pair('machine-orders',[['Orders',money(v.machines_m)],['Finished imports',money(v.finished_m)],['Imported inputs',money(v.components_m)],['Total machinery FX',money(v.machines_fx_m)]])
        pair('machine-results',[['Rail construction FX',money(v.works_fx_m)],['Rail operating imports',money(v.rail_imports_m)],['Iraqi fleet awards',money(v.rail_local_m)],['Trade balance incl. services',money(result.import_balance[i].trade_net_bn*1000)]])
        industry()
    }
    return {draw}
}
