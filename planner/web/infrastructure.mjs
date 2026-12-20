// Read-only spatial views of the active replay. No map operation posts to a ledger.
function infraReader(){
    const {areas,boundaries}=data
    const node=id=>el('infra-'+id)
    const put=(id,s)=>node(id).textContent=s
    const sum=(rows,key)=>rows.reduce((s,r)=>s+r[key],0)
    const units=(v,u)=>v==null?'No record':fmt(v)+' '+u
    const usd=n=>'$'+fmt(n)
    const millions=n=>usd(n*1e6)
    const bn=n=>usd(n*1e9)
    const action=(label,run,selected)=>{
        const b=document.createElement('button')
        b.type='button'
        b.textContent=label
        b.onclick=run
        if(selected!=null)b.setAttribute('aria-pressed',String(selected))
        return b
    }
    const index=new Map()
    areas.forEach((a,i)=>{index.set(a.id,i);index.set(a.centre,i)})
    for(const [name,region] of Object.entries({Hilla:'Babil',Trebil:'Anbar',Safwan:'Basra','Umm Qasr':'Basra','Ibrahim Khalil':'Duhok'}))
        index.set(name,index.get(region))
    // Use the same boundary rings for joins and display. Never snap an
    // ambiguous location to a nearby city or divide a joint order in half.
    const located=new Map()
    function locate([x,y]){
        const key=x+','+y
        if(!located.has(key)){
            const matches=[]
            boundaries.forEach((ring,i)=>{
                let hit=false
                for(let j=0,k=ring.length-1;j<ring.length;k=j++){
                    const [a,b]=ring[j],[c,d]=ring[k]
                    if((b>y)!==(d>y)&&x<a+(y-b)*(c-a)/(d-b))hit=!hit
                }
                if(hit)matches.push(i)
            })
            located.set(key,matches.length===1?matches[0]:null)
        }
        return located.get(key)
    }
    const named=s=>s.split(' · ')[0].split(' and ').map(n=>index.get(n)).filter(i=>i!=null)
    const centres=areas.map(a=>[a.longitude,a.latitude])
    const itineraries=new Map(journeys.circuits.map(([id,names])=>[id,names.split(' ').map(n=>journeys.places[n])]))
    function frames(book){
        const group=key=>Object.groupBy(book[key],r=>r.year)
        const rows=Object.fromEntries(['programme_regions','regional_provision','applications','firms','domestic_bids','machine_tools','maker_sites',
            'freight','visitor_routes','city_rail','construction','public_services','networks','utilities','production','gateway_works'].map(k=>[k,group(k)]))
        const hub=data.networks[book.choice.hubs]
        return book.years.map(({year})=>{
            const r=Object.fromEntries(Object.entries(rows).map(([k,all])=>[k,all[year]||[]]))
            const iraq=sum(r.programme_regions,'model_people')
            const local=areas.map((a,i)=>{
                const months=r.regional_provision.filter(row=>row.area===a.id)
                const p=r.programme_regions.find(row=>row.area===a.id)
                return {i,p,months,dec:months.find(row=>row.month===12),share:p.model_people/iraq,
                    hub:hub.hub[i],km:hub.km[i],sites:[],cities:[],suppliers:[],tools:[],trails:[],freight:[]}
            })
            function attach(key,items,find){
                for(const item of items)for(const i of new Set(find(item)))if(i!=null)local[i][key].push(item)
            }
            attach('cities',r.city_rail,c=>[locate([c.longitude,c.latitude])])
            attach('suppliers',r.domestic_bids,s=>named(s.area))
            attach('tools',r.machine_tools,s=>named(s.area))
            attach('sites',r.maker_sites,s=>named(s.place))
            attach('trails',r.visitor_routes,t=>itineraries.get(t.route)?.map(locate)??[])
            attach('freight',r.freight,t=>t.via.split(' – ').map(n=>index.get(n)))
            return {year,iraq,local,...r}
        })
    }

    const themes=['People','Industry','Society','Environment']
    const layer=(theme,id,label,title,unit,read,explain,link,extra={})=>
        ({theme,id,label,title,unit,read,explain,link,scope:'Regional model',...extra})
    const hubNote='Straight-line distance between reporting centres. Zero means the centre hosts a hub. Local travel time remains unknown.'
    const joint='Two areas can share a line. A connecting stroke marks a joint bid. National figures count each line once.'
    const serviceNote='Based on public service transfers and regional own revenue allocated by the simulation. Funding alone cannot establish access.'
    const layers=[
        layer(0,'people','Residents','Where do residents live?', 'people',a=>a.p.model_people,
            'National population follows the selected path. Area shares use the 2024 register throughout the simulation.','population'),
        layer(0,'homes','Households','Households to plan for','households',a=>a.p.model_households,
            'The model applies each area’s population weight to Iraqi households. Vacancies, suitability and tenure need local records.','development'),
        layer(0,'basics','Essential orders','Months below the basic entitlement','months',a=>a.months.filter(m=>!m.financial_coverage).length,
            'A missed financial or supply test counts once per month. A funded order cannot verify physical access.','goods-panel'),
        layer(0,'budget','Living costs','Basic needs per resident in December','IQD',a=>a.dec.need_iqd,
            'Includes the local price assumption and direct services. The default uses national prices unless an area price is supplied.','households'),
        layer(0,'income','Household gains','Annual change from local projects','USD per resident',
            a=>a.p.household_change_m*1e6/a.p.residents_2024,
            'Project income, relief and employment effects per resident of the 2024 register. This is one part of household resources.','resident-gains'),
        layer(0,'rail','Urban rail','Urban centres with allocated train service','centres',a=>a.cities.filter(c=>c.offered_m_km>0).length,
            'Open dots show city proposals. Solid dots have modelled service. Only the 139-city option assigns the national timetable to cities.','city-networks',{scope:'City proposals'}),
        layer(0,'access','Local access','Reported waiting time in December','days',a=>a.dec.wait_days,
            'Areas without waiting-time inputs stay blank. Any entered wait, quality or access value is a scenario assumption.','regions',{scope:'Scenario input'}),
        layer(1,'suppliers','Local suppliers','Iraqi supply lines with deliveries','lines',a=>a.suppliers.filter(s=>s.filled_bn>0).length,
            joint,'import-replacement',{scope:'Named bids'}),
        layer(1,'tools','Machine tools','Workshop lines delivering equipment','lines',a=>a.tools.filter(s=>s.delivered_bn>0).length,
            joint,'suppliers',{scope:'Proposed workshops'}),
        layer(1,'capital','Investment','Annual project commitments','USD',a=>a.p.allocation_m*1e6,
            'Project weights distribute the national programme’s investment. The map excludes spending outside that programme.','materials'),
        layer(1,'jobs','Paid work','Change in jobs from programme projects','job equivalents',a=>a.p.net_jobs,
            'Installation and production work less displaced work. This measure cannot establish how much free time people gain.','work-panel'),
        layer(1,'freight','Trade routes','Named trade corridors with paid loads','corridors',a=>a.freight.filter(f=>f.paid_loads>0).length,
            'Only explicit Iraqi stops are mapped. Corridors can cross several areas and some name Iraq alone. No local revenue is inferred.','freight',{scope:'Named stops'}),
        layer(1,'workshops','Repair & logistics','Land in workshops and cold depots','ha',a=>land(a,['workshops','depots']),
            'Desert proposals only. Shared sites show their entire area in both places. The Iraq total counts the site once.','new-industries',{scope:'Proposed sites'}),
        layer(1,'farm','Food & farming','Irrigated growing trials on desert sites','ha',a=>land(a,['growing']),
            'Reported hectares are subject to land and water availability in the scenario. This excludes existing farmland.','utility-panel',{scope:'Proposed sites'}),
        layer(2,'services','Public funding','Annual service funds per resident','USD',a=>a.p.service_usd_person,serviceNote,'development'),
        layer(2,'hubs','Service hubs','Distance to the assigned service hub','km',a=>a.km,hubNote,'assumptions',{scope:'Centre links'}),
        layer(2,'contract','Public contracts','Annual programme contracts','USD',a=>a.p.contract_m*1e6,
            'Public programme contracts attributed by project weights. A paid contract leaves the quality of service to be checked.','accounts'),
        layer(2,'visits','Heritage & tourism','Visitor circuits receiving guests','circuits',a=>a.trails.filter(v=>v.trips>0).length,
            'Dots and connections follow the nine proposed itineraries. A trip belongs to one circuit. The map does not assign its receipts to each stop.','visitors',{scope:'Proposed journeys'}),
        layer(2,'culture','Arts & events','Desert land for culture and performance','ha',a=>land(a,['culture']),
            'The six desert proposals include outdoor performance spaces. Confirm access, resident booking and ecological conditions locally.','visitor-build',{scope:'Proposed sites'}),
        layer(2,'training','Education & labs','Desert land for field laboratories','ha',a=>land(a,['training']),
            'Selected project land for shared teaching labs. The facilities catalogue also covers schools, institutes and learning services nationally.','skills',{scope:'Proposed sites'}),
        layer(2,'participation','Volunteering','Voluntary work at desert sites','hours',a=>land(a,null,'voluntary_h'),
            'Time offered to the site programmes. It cannot establish personal choice, social connection or satisfaction.','work-panel',{scope:'Proposed sites'}),
        layer(3,'water','Water demand','Project change in annual water demand','m³',a=>a.p.water_change_mm3*1e6,
            'Negative values mean lower net demand after savings and desalination. Water quality and ecological flows require separate checks.','utility-panel'),
        layer(3,'solar','Solar energy','Programme solar output','MWh',a=>a.p.pv_gwh*1000,
            'Generation assigned by project weights. The model also reports a solar resource input at the reporting centre.','project-check'),
        layer(3,'power','Grid load','Change in annual electricity use','MWh',a=>a.p.load_change_gwh*1000,
            'Programme process energy less energy saved. Negative values show lower load. Solar generation is separate.','utility-panel'),
        layer(3,'land','Desert use','Land in active desert programmes','ha',a=>land(a),
            'Seven uses share each proposed site. Joint sites show the same area at both ends. The national total counts them once.','new-industries',{scope:'Proposed sites'}),
        layer(3,'habitat','Ecosystems','Native cover and soil restoration','ha',a=>land(a,['ecology']),
            'Hectares assigned to soil and habitat work at desert sites. Species recovery and survival require field surveys.','utility-panel',{scope:'Proposed sites'}),
        layer(3,'reuse','Reused water','Water reuse at desert sites','m³',a=>land(a,null,'reuse_m3'),
            'Reused water allocated to the proposed sites. Treatment and water quality must be checked before use.','utility-panel',{scope:'Proposed sites'}),
        layer(3,'circular','Repair & reuse','Desert space for repair and reuse','ha',a=>land(a,['workshops']),
            'Land for repair workshops. EcoCollect’s national recovery figures are shown separately until local waste records are available.','net-view-systems',{scope:'Proposed sites'})
    ]
    function land(a,uses=null,field='ha'){
        return a.sites.length?sum(a.sites.filter(r=>!uses||uses.includes(r.use)),field):null
    }
    // Reuse the 13 lines' own installation weights from Rust. A firm has
    // no annual ledger row until it operates or retires an installation.
    for(const [theme,project,label,title,unit] of [
        [0,'roof','Cool roofs','Reflective roof improvements','m²'],
        [0,'care','Childcare','Staffed childcare','place-years'],
        [0,'water','Leak repairs','Water saved by leak repairs and reuse','m³ saved'],
        [1,'crops','Grain storage','Crop handling and storage','tonnes handled'],
        [1,'repair','Pumps & motors','Refurbished pumps and motors','repairs'],
        [1,'customs','Customs','Trade processing','clearances'],
        [2,'college','Apprenticeships','Shared laboratories and training','places'],
        [2,'digital','Digital access','Shared business software','users'],
        [2,'tourism','Hospitality','Visitor accommodation programme','visitor nights'],
        [3,'solar','Local PV','Distributed solar equipment','kW'],
        [3,'grid','Grid efficiency','Distribution losses recovered','MWh'],
        [3,'gas','Gas recovery','Power from captured gas','MWh'],
        [3,'desal','Desalination','Desalinated water','m³']
    ]){
        const weight=a=>data.projectWeights[project][a.p.area]
        const firm=f=>f.firms.find(r=>r.id===project)
        layers.push(layer(theme,'project-'+project,label,title,unit,
            (a,f)=>weight(a)*(firm(f)?.delivered??0),
            'Annual programme output distributed using the project’s regional weights. These are planning estimates. Zero means no output credited here by this programme.',
            'materials',{project,weight,firm,scope:'Project allocation'}))
    }
    layers.push(layer(3,'climate','Climate exposure','Climate vulnerability index · 2025','points out of 100',
        a=>100*a.p.vulnerability,'Higher values mean greater vulnerability. The 2025 index is fixed across the plan. Sulaymaniyah includes Halabja and uses the higher index.','utility-panel',
        {scope:'Baseline estimate'}))
    const facilities={homes:0,repairs:0,upgrades:0,clinics:0,beds:0,centres:0,transit:0,roads:0,
        factories:1,offices:1,rail:1,food:1,digital:1,campuses:2,schools:2,habitat:3,sanitation:3,parks:3}
    const families={care:0,mobility:0,public_transport:0,food:0,digital:1,learning:2,heritage:2,civic:2,
        culture:2,energy:3,ecology:3,circular:3,cooling:3}
    function shareLayer(row,building){
        const theme=(building?facilities[row.id]:families[row.family])??2
        const label=building?row.asset:row.title
        const key=building?'construction':'public_services'
        const field=building?'id':'activity'
        const find=f=>f[key].find(r=>r[field]===row[field])
        const amount=building?'operational':'delivered'
        return layer(theme,key+'-'+row[field],label,label,row.unit,(a,f)=>{
            const part=find(f)
            return part?part[amount]*a.share:null
        },'Planning comparison only. Every area is assigned the same quantity per resident. Actual local '+(building?'sites and opening dates':'deliveries and service quality')+' remain unknown.','accounts',
        {scope:'If shared by population',find,amount,building,asset:row.id,kind:building?'Construction':row.family.replaceAll('_',' ')})
    }

    const industryNetwork=new Map(data.relationships.filter(r=>r.relation==='uses network').map(r=>[r.source,r.target]))
    const networkLabels={campuses:'Colleges',rail:'Rail',digital:'Computing',food:'Food',roads:'Streets',sanitation:'Sanitation',transit:'Urban transport'}
    let selectedWork='rail'
    function showNetwork(f){
        const key=selectedWork
        const w=f.gateway_works.find(r=>r.network===key)
        const related=f.production.filter(r=>industryNetwork.get(r.industry)===key)
        const count=new Set(related.map(r=>r.industry)).size
        for(const b of node('works').children)b.setAttribute('aria-pressed',String(b.value===key))
        const desc=w?units(w.operating,w.unit)+' operating · '+fmt(w.required_operating)+' required · '+fmt(w.next_unfunded_units)+' still unfunded. ':''
        put('work-summary',f.year+' · '+desc+(key==='campuses'?
            'Training supports every sector. See Skills & training for funded places.':
            count+' sectors and '+related.length+' product lines in this plan.'))
        node('lines').closest('.wrap').hidden=!related.length
        node('lines').replaceChildren(...related.map(r=>{
            const row=document.createElement('tr')
            for(const v of [r.industry,r.product,bn(r.delivered_bn),bn(r.skills_gap_bn),bn(r.network_gap_bn),bn(r.net_fx_bn)])
                row.insertCell().textContent=v
            return row
        }))
        node('work-show').onclick=()=>{
            change(programmes.find(l=>l.id==='construction-'+key))
            el('iraq-map').scrollIntoView({block:'start'})
        }
    }
    for(const [key,label] of Object.entries(networkLabels)){
        const b=action(label,()=>{selectedWork=key;showNetwork(years.find(f=>f.year===+el('year').value))})
        b.value=key
        node('works').append(b)
    }

    // Keep the scale and unit of each national account visible next to a local reading.
    function details(l,f,a){
        const {p,dec}=a
        const net=f.networks[0]
        const iraq=(label,value)=>['Iraq · '+label,value]
        const whole=(key,unit)=>units(sum(f.programme_regions,key),unit)
        const evidence=['Physical access',dec.physical_access==='short'?'Shortfall':'Unverified']
        if(l.project){
            const weight=l.weight(a),app=f.applications.find(r=>r.id===l.project),r=l.firm(f)
            return [['Area weight',fmt(100*weight,1)+'%'],['Area commitment',millions(weight*(r?.committed_m??0))],
                iraq('capacity',units(r?.capacity??0,l.unit)),iraq('delivered',units(r?.delivered??0,l.unit)),
                iraq('capital FX',millions(r?.capital_fx??0)),['Skill required',app?.skill||'Unknown'],
                ['National funding decision',app?.detail||'No application recorded']]
        }
        if(l.find){
            const item=l.find(f)
            if(!item)return [['National record','Unavailable this year']]
            const work=l.building&&f.gateway_works.find(r=>r.network===item.id)
            return [iraq(l.building?'operating by year end':'delivered',l.building?units(item[l.amount],l.unit):fmt(item[l.amount])),
                ['Area share of residents',fmt(a.share*100,1)+'%'],
                ...l.building?[iraq('new starts',units(item.starts,l.unit)),iraq('domestic capital',fmt(item.capital_iqd_tn*1e12)+' IQD'),
                    iraq('equipment and other FX',bn(item.capital_fx_bn)),
                    ...(work?[iraq('network need',units(work.required_operating,work.unit)),iraq('still unfunded',units(work.next_unfunded_units,work.unit))]:[])]
                    :[iraq('ordered',fmt(item.ordered)),iraq('service cost',millions(item.cost_m)),iraq('imports in cost',millions(item.imports_m)),
                        iraq('paid work',units(item.paid_h,'h')),iraq('voluntary work',units(item.voluntary_h,'h'))],
                ['Local delivery','Unknown']]
        }
        if(l.scope==='Proposed sites'){
            const total=l.read({sites:f.maker_sites})
            const national=[iraq('all sites, counted once',units(total,l.unit))]
            if(l.id==='circular')national.push(iraq('EcoCollect processed',units(net.processed_t,'t')),iraq('qualified resin',units(net.qualified_t,'t')))
            if(l.id==='habitat')national.push(iraq('ecological water gap',units(sum(f.utilities,'eco_gap_mm3')*1e6,'m³')))
            return [...national,...a.sites.length?[
                ['Site',a.sites[0].place],['All uses at site',units(sum(a.sites,'ha'),'ha')],
                ['Reused water',units(sum(a.sites,'reuse_m3'),'m³')],
                ['Local services',units(sum(a.sites,'local_iqd_bn')*1e9,'IQD')],
                ['Imported services and inputs',millions(sum(a.sites,'service_fx_m'))],
                ['Site work',units(sum(a.sites,'paid_h'),'paid hours')]]
                :[['Here','No site record this year']]]
        }
        if(['suppliers','tools'].includes(l.id)){
            const tools=l.id==='tools',key=tools?'delivered_bn':'filled_bn'
            const all=tools?f.machine_tools:f.domestic_bids
            return [iraq('delivered',bn(sum(all,key))),iraq('requested',bn(sum(all,'requested_bn'))),
                ...a[l.id].map(r=>[r.line+' · '+r.area,bn(r[key])]),
                ['How to count','Whole line, including any partner area']]
        }
        switch(l.id){
        case 'people':case 'homes':
            return [iraq('residents',fmt(f.iraq)),['Area census · 2024',fmt(p.residents_2024)],
                ['Households here',fmt(p.model_households)],['Local occupancy','Unknown'],
                iraq('homes still needed',fmt(result.years.find(r=>r.year===f.year).housing_gap)),evidence]
        case 'basics':case 'budget':case 'access':
            return [['Basic order · Dec',units(dec.base_iqd,'IQD')],['Basic gap · Dec',units(dec.gap_iqd,'IQD')],
                ['Service use assumed',fmt(dec.service_access*100)+'%'],['Quality input',dec.quality==null?'Unknown':dec.quality?'Meets assumption':'Below assumption'],
                ['Waiting time input',dec.wait_days==null?'Unknown':units(dec.wait_days,'days')],evidence]
        case 'rail':
            return [['Urban centres',fmt(a.cities.length)],['Track proposed',units(sum(a.cities,'planned_km'),'km')],
                ['Track open',units(sum(a.cities,'open_km'),'km')],['Centres here',a.cities.map(r=>r.name).join(' · ')||'None in catalogue'],
                iraq('urban rail offer',units(net.urban_m_km*1e6,'place-km')),['Station access','Unverified']]
        case 'freight':
            return [iraq('paid loads',fmt(sum(f.freight,'paid_loads'))),iraq('route receipts',bn(sum(f.freight,'receipts_bn'))),
                ...a.freight.map(r=>[r.via,units(r.paid_loads,'route loads')])]
        case 'visits':
            return [iraq('trips',fmt(sum(f.visitor_routes,'trips'))),iraq('rooms open',fmt(sum(f.visitor_routes,'open_rooms'))),
                ...a.trails.map(r=>[r.route,units(r.trips,'circuit trips')])]
        case 'hubs':
            return [['Assigned centre',areas[a.hub].centre],iraq('hubs',fmt(new Set(data.networks[result.choice.hubs].hub).size)),
                iraq('longest link',units(result.score.max_km,'km')),['Door to door','Unknown']]
        case 'services':
            return [['Service transfer',millions(p.service_transfer_m)],['Regional own funds',millions(p.regional_own_m)],
                iraq('service transfers',millions(sum(f.programme_regions,'service_transfer_m'))),evidence]
        case 'water':case 'solar':case 'power':case 'climate':
            return [['Model basin',areas[a.i].basin],['Solar input',units(areas[a.i].solar*1000,'Wh/m² a day')],
                ['Project solar',units(p.pv_gwh*1000,'MWh')],['Project water change',units(p.water_change_mm3*1e6,'m³')],
                iraq('unserved power',units(sum(f.utilities,'unserved_gwh')*1000,'MWh')),
                iraq('ecological water gap',units(sum(f.utilities,'eco_gap_mm3')*1e6,'m³'))]
        default:
            return [['Project commitments',millions(p.allocation_m)],['Contracts',millions(p.contract_m)],
                ['Net change in work',units(p.net_jobs,'job equivalents')],['Household change',millions(p.household_change_m)],
                iraq('jobs change',whole('net_jobs','job equivalents'))]
        }
    }

    const colours=['#e2f0e8','#b9ddd2','#7bc4bb','#3c9f99','#157774','#085153']
    const x=lon=>(lon-38)*32,y=lat=>(37.6-lat)*36
    const xy=([lon,lat])=>[x(lon),y(lat)].join(',')
    const outlines=boundaries.map(ring=>ring.map(xy).join(' '))
    function svg(parent,tag,attrs,text){
        const item=document.createElementNS('http://www.w3.org/2000/svg',tag)
        for(const [k,v] of Object.entries(attrs))item.setAttribute(k,v)
        if(text!=null)item.textContent=text
        parent.append(item)
        return item
    }
    function geography(l,f,i,values,range){
        const map=node('map')
        const [lo,hi]=range
        const colour=v=>v==null?'url(#infra-hatch)':colours[hi===lo?0:Math.round(Math.sqrt((v-lo)/(hi-lo))*(colours.length-1))]
        const focus=document.activeElement?.closest('#infra-map polygon')?.dataset.index
        map.replaceChildren()
        const pattern=svg(svg(map,'defs',{}),'pattern',{id:'infra-hatch',width:5,height:5,patternUnits:'userSpaceOnUse'})
        svg(pattern,'path',{d:'M0 5L5 0',stroke:'#aabdb6','stroke-width':1.5})
        for(const [j,a] of areas.entries()){
            const name=a.id+' · '+units(values[j],l.unit)
            const poly=svg(map,'polygon',{points:outlines[j],fill:colour(values[j]),stroke:'#fff','stroke-width':1.2,
                role:'button',tabindex:0,'data-index':j,'aria-label':name,'aria-pressed':j===i})
            svg(poly,'title',{},name)
            poly.onclick=()=>select(j)
            poly.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();select(j)}}
        }
        const marks=svg(map,'g',{'pointer-events':'none'})
        const line=points=>svg(marks,'polyline',{points:points.map(xy).join(' '),stroke:'#7a4127','stroke-width':1.6,'stroke-dasharray':'4 2',fill:'none'})
        const dot=([lon,lat],fill,r)=>svg(marks,'circle',{cx:x(lon),cy:y(lat),r,fill,stroke:fill==='white'?'#21545b':'white','stroke-width':1})
        const connect=ids=>{if(ids.length>1)line(ids.map(j=>centres[j]))}
        if(l.id==='hubs')for(const a of f.local)if(a.hub!==a.i)connect([a.i,a.hub])
        if(l.id==='visits')for(const stops of itineraries.values()){
            line(stops)
            stops.forEach(pt=>dot(pt,'#963c1c',3))
        }
        if(l.id==='rail')for(const c of f.city_rail)dot([c.longitude,c.latitude],c.offered_m_km?'#102f44':'white',2.6)
        if(l.id==='freight')for(const c of f.freight)connect(c.via.split(' – ').map(n=>index.get(n)).filter(j=>j!=null))
        if(l.id==='suppliers'||l.id==='tools')for(const r of l.id==='tools'?f.machine_tools:f.domestic_bids)connect(named(r.area))
        if(l.scope==='Proposed sites')for(const name of new Set(f.maker_sites.map(m=>m.place)))connect(named(name))
        svg(marks,'polygon',{points:outlines[i],stroke:'#75370e','stroke-width':4,fill:'none','stroke-linejoin':'round'})
        svg(marks,'polygon',{points:outlines[i],stroke:'#ffc357','stroke-width':2.6,fill:'none','stroke-linejoin':'round'})
        // Leaders keep the selected area's name legible even on the smallest polygons.
        const [lon,lat]=centres[i]
        const cx=x(lon),cy=y(lat),sign=cx>215?-1:1
        const end=cx+sign*44,ty=cy+(cy>180?-21:24)
        svg(marks,'path',{d:'M'+cx+' '+cy+' L'+end+' '+ty,stroke:'#173e4d','stroke-width':1.7,fill:'none'})
        dot(centres[i],'#a54322',4)
        svg(marks,'text',{x:end+sign*3,y:ty+5,'text-anchor':sign<0?'end':'start',stroke:'#fff','stroke-width':4,
            'paint-order':'stroke','font-size':15,'font-weight':750,fill:'#183a4b'},areas[i].id)
        svg(marks,'path',{d:'M367 46L374 25L381 46L374 42Z',fill:'#214350'})
        svg(marks,'text',{x:374,y:21,'text-anchor':'middle','font-size':11,fill:'#214350'},'N')
        if(focus!=null)map.querySelector('[data-index="'+focus+'"]').focus({preventScroll:true})
        const legend=node('legend')
        legend.replaceChildren()
        if(lo!=null){
            legend.append(fmt(lo))
            for(const c of hi===lo?[colours[0]]:colours){
                const mark=document.createElement('i')
                mark.style.background=c
                legend.append(mark)
            }
            legend.append(hi===lo?l.unit:units(hi,l.unit))
        }
        if(values.some(v=>v==null))legend.append('  ▨ No record')
    }

    const cross=['homes','suppliers','services','water']
    const shortcuts=[['homes','clinics','beds','centres'],['factories','food','digital','rail'],['schools','campuses','site-1','site-3'],['sanitation','parks','habitat']]
    const labels={homes:'New homes',clinics:'Clinics',beds:'Hospital beds',centres:'Nurseries',factories:'Factories',
        food:'Cold chains',digital:'Computing',rail:'Freight rail',schools:'Schools',campuses:'Colleges','site-1':'Sports',
        'site-3':'Studios',sanitation:'Sanitation',parks:'Parks',habitat:'Habitat'}
    const links={population:'Population paths',development:'Housing, education & health','goods-panel':'Essential goods',
        'resident-gains':'Income & dividends',households:'Household budgets',regions:'Regional access','city-networks':'City rail proposals',
        'import-replacement':'Local supply chains',suppliers:'Workshop bids',materials:'Project accounts','work-panel':'Work & automation',
        'new-industries':'New industries',freight:'Freight & trade','utility-panel':'Power & water',assumptions:'Plan assumptions',
        accounts:'Underlying accounts',visitors:'Visitor journeys','visitor-build':'Venues & logistics',skills:'Skills & training',
        'project-check':'Power projects','net-view-systems':'Computing & recycling'}
    let current=layers[0],activeBook,years,programmes=[]
    const chosen=()=>Number(el('area').value)
    function select(i){
        el('area').value=i
        draw()
    }
    function change(l){
        current=l
        if(l.building&&Object.hasOwn(networkLabels,l.asset))selectedWork=l.asset
        drawMap()
    }
    function buttons(){
        const focus=document.activeElement?.dataset.layer
        node('groups').replaceChildren(...themes.map((name,i)=>{
            const b=action(name,()=>change(layers.find(l=>l.theme===i)),current.theme===i)
            b.dataset.layer='theme-'+i
            return b
        }))
        const field=(l,text)=>{
            const b=action(text,()=>change(l),current.id===l.id)
            b.dataset.layer=l.id
            return b
        }
        const fields=layers.filter(l=>l.theme===current.theme&&!l.project).map(l=>field(l,l.label))
        const outputs=document.createElement('div')
        outputs.className='infra-shortcuts'
        outputs.append('Project output')
        for(const l of layers.filter(l=>l.theme===current.theme&&l.project))outputs.append(field(l,l.label))
        const more=document.createElement('div')
        more.className='infra-shortcuts'
        more.append('Equal share test')
        for(const k of shortcuts[current.theme]){
            const l=programmes.find(l=>l.id==='construction-'+k)
            if(l)more.append(field(l,labels[k]))
        }
        if(current.find&&!more.querySelector('[aria-pressed=true]'))more.append(field(current,current.label))
        node('fields').replaceChildren(...fields,outputs,more)
        if(focus)Array.from(el('iraq-map').querySelectorAll('[data-layer]')).find(b=>b.dataset.layer===focus)?.focus({preventScroll:true})
    }
    function filter(){
        const terms=node('query').value.toLowerCase().trim().split(/\s+/)
        const found=programmes.filter(l=>terms.every(t=>[l.label,l.kind,themes[l.theme],l.unit,l.id].join(' ').toLowerCase().includes(t)))
        put('count',found.length+' of '+programmes.length+' options')
        node('options').replaceChildren(...found.map(l=>{
            const b=action(l.label,()=>{
                node('picker').open=false
                change(l)
                node('fields').querySelector('[aria-pressed=true]').focus({preventScroll:true})
                node('fields').scrollIntoView({block:'start'})
            })
            b.dataset.type=l.kind
            return b
        }))
    }
    node('query').oninput=filter
    node('query').onkeydown=e=>{
        if(e.key==='Enter'){e.preventDefault();node('options').querySelector('button')?.click()}
    }
    const matrix=l=>years.map(f=>f.local.map(a=>l.read(a,f)))
    node('save').onclick=()=>{
        const rows=matrix(current).flatMap((vs,t)=>vs.map((value,i)=>({
            year:years[t].year,area:areas[i].id,value
        })))
        save({plan:result.choice.id,layer:current.id,unit:current.unit,title:current.title,
            scope:current.scope,method:current.explain,rows},'iraq-map-'+current.id)
    }
    function drawMap(){
        const i=chosen(),l=current,t=years.findIndex(f=>f.year===+el('year').value)
        const f=years[t],a=f.local[i]
        const m=matrix(l),values=m[t],numbers=m.flat().filter(v=>v!=null)
        const range=numbers.length?[Math.min(...numbers),Math.max(...numbers)]:[null,null]
        const history=m.map(r=>r[i])
        const name=areas[i].id
        const value=v=>l.kind&&!l.building&&v!=null?fmt(v):units(v,l.unit)
        const priorRank=node('rank').contains(document.activeElement)
        const priorTime=node('history').contains(document.activeElement)
        buttons()
        put('area',name)
        put('town',areas[i].centre+' · '+fmt(a.p.model_people)+' residents')
        put('period',f.year)
        put('title',l.title)
        put('date',f.year)
        put('value',value(values[i]))
        put('scope',l.scope)
        put('basis',(l.kind&&!l.building?'Unit of service · '+l.unit+'. ':'')+l.explain)
        put('explain',l.find?'Equal per resident · estimated quantities only. Select an area to compare with Iraq.':
            'Select any area. Gold marks your choice. Colours compare values across all 24 years.')
        node('more').href='#'+l.link
        put('more',links[l.link]+' →')
        geography(l,f,i,values,range)
        showNetwork(f)
        const min=Math.min(0,...history.filter(Number.isFinite)),max=Math.max(0,...history.filter(Number.isFinite))
        const span=max-min||1
        node('history').hidden=node('axis').hidden=history.every(v=>v==null)
        node('history').replaceChildren(...history.map((v,j)=>{
            const b=action('',()=>{el('year').value=years[j].year;draw()},t===j)
            b.title=years[j].year+' · '+value(v)
            b.setAttribute('aria-label',b.title)
            const bar=document.createElement('span')
            bar.style.bottom=100*(Math.min(0,v)-min)/span+'%'
            bar.style.height=Math.max(3,Math.abs(v)/span*100)+'%'
            bar.className=v==null?'missing':v<0?'negative':''
            b.append(bar)
            return b
        }))
        if(priorTime)node('history').children[t].focus({preventScroll:true})
        node('facts').replaceChildren(...details(l,f,a).map(([label,amount])=>{
            const row=document.createElement('div'),v=document.createElement('b')
            v.textContent=amount
            row.append(label,v)
            return row
        }))
        el('infra-compare-title').textContent='Compare all 18 areas · '+l.unit
        const rank=areas.map((area,j)=>{
            const b=action(area.id,()=>{
                select(j)
                if(node('read').getBoundingClientRect().top<0)node('read').scrollIntoView({block:'center'})
            },j===i)
            const n=document.createElement('span')
            n.textContent=values[j]==null?'No record':fmt(values[j])
            b.append(n)
            b.title=area.id+' · '+value(values[j])
            b.setAttribute('aria-label',b.title)
            return b
        })
        node('rank').replaceChildren(...rank)
        if(priorRank)rank[i].focus({preventScroll:true})
        node('related').replaceChildren(...cross.map((id,k)=>{
            const other=layers.find(l=>l.id===id)
            const label=themes[k]+' · '+other.label.toLowerCase()
            const b=action(label,()=>{
                change(other)
                el('iraq-map').scrollIntoView({block:'start'})
            })
            const n=document.createElement('b')
            n.textContent=units(other.read(a,f),other.unit)
            b.append(n)
            b.setAttribute('aria-label',name+' · '+label+' · '+n.textContent)
            return b
        }))
    }
    return {draw(theme=-1){
        if(!result||el('infrastructure').hidden||el('output').hidden)return
        if(theme>=0)current=layers.find(l=>l.theme===theme)
        if(activeBook!==result){
            years=frames(result)
            activeBook=result
            const catalog=new Map()
            for(const f of years){
                for(const key of ['construction','public_services'])for(const r of f[key]){
                    const code=key+'-'+(key==='construction'?r.id:r.activity)
                    if(!catalog.has(code))catalog.set(code,shareLayer(r,key==='construction'))
                }
            }
            programmes=[...catalog.values()]
            if(current.find)current=catalog.get(current.id)??layers[0]
            filter()
        }
        drawMap()
    }}
}
