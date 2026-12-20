// Page controls only. The shared Rust solver expands and settles each case.
function setupExperiments(){
    const axes=el('axes'),note=el('case-note'),table=el('case-rows')
    let worker,url,report,reopening=false,fields=new Map()
    const message=(text,bad=false)=>{
        note.textContent=text
        note.classList.toggle('reject',bad)
    }
    function stopStudy(){
        worker?.terminate()
        if(url)URL.revokeObjectURL(url)
        worker=url=null
        el('try-cases').textContent='Compare combinations'
    }
    function clear(){
        if(reopening)return
        stopStudy()
        report=null
        table.replaceChildren()
        el('case-report').hidden=el('save-cases').hidden=true
        message('Enter one or several values per row, separated by commas. The starting case is always included.')
    }
    const structured=el('structured-axes')
    structured.oninput=clear
    function setStructured(extra={}){
        const present=Object.keys(extra).length>0
        structured.value=present?JSON.stringify(extra,null,2):''
        el('structured').open=present
        el('structured').querySelector('summary').textContent='Additional choices in JSON'+(present?' · '+Object.keys(extra).length+' fields':'')
    }
    function reset(){
        setStructured()
        axes.replaceChildren()
        el('indicator').value='real_common_iqd'
        el('proposal-kind').value='household_offers'
        configure()
        el('proposal-status').textContent=''
        el('load-experiment').value=''
        clear()
    }
    function label(parent,title,control){
        const node=document.createElement('label')
        node.append(title,control)
        parent.append(node)
        return control
    }
    const btn=(parent,name,action)=>{
        const b=document.createElement('button')
        b.type='button'
        b.className='secondary'
        b.textContent=name
        b.onclick=action
        parent.append(b)
        return b
    }
    const escapeKey=k=>k.replaceAll('~','~0').replaceAll('/','~1')
    const econ='/grid/economy/'
    function catalogue(){
        fields=new Map()
        const add=(group,path,title,current,tip='',map=null,key=null)=>{
            fields.set(path,{group,title,current,tip,map,key})
        }
        const groups={
            'Housing & basic security':{
                serviced_home_usd:'Cost of a serviced home · USD',finishing_usd:'Cost of finishing a home · USD',
                housing_priority:'Housing priority share',inherited_unfinished_m:'Homes to finish · million',
                choice_iqd:'Monthly choice allowance · IQD',resident_orders_fraction:'Additional orders · factor',
                additional_request_iqd:'Direct monthly request per resident · IQD',
                public_service_scale:'Public service orders · factor',basic_monthly_usd:'Monthly basic budget · USD'},
            'Education, health & work':{
                specialist_places:'Specialist places per campus',specialist_completion:'Course completion share',
                adult_tutorials:'Adult tutorials',care_budget_share:'Care budget share',care_take_up:'Care recruitment share',
                replacement_rate:'Lost earnings replacement share',flexible_shifts:'Additional voluntary shifts',service_turns:'Uses of shared facilities'},
            'Land, food & water':{
                river_inflow:'River inflow · factor',reclaimed_water:'Water reuse · factor',desert_consent:'Consent for desert uses',
                processor_expansion:'Processing expansion',processor_returns:'Processing returns share',input_order_share:'Local material order share'},
            'Culture, tourism & recreation':{
                experience_share:'Experience investment share',visitor_priority:'Visitor investment priority share',
                related_product_priority:'Related product priority share',all_ventures:'Include all linked ventures'},
            'Power, transport & logistics':{
                local_transit_equipment:'Invite Iraqi rolling stock and bus equipment bids',
                annual_trains_per_route:'Annual train-km per route-km',
                usd_per_kw:'Station construction cost · USD per kW',flexible_power:'Flexible power share',
                annual_maintenance:'Annual maintenance share',cooling_demand:'Cooling demand · factor',
                border_hours:'Time at border · hours',freight_on_time:'On-time freight share'},
            'Industry, research & automation':{
                investment_share:'Initial investment share',mature_investment_share:'Mature investment share',
                automation_efficiency:'Automation efficiency share',
                local_technology_share:'Local technology share',equipment_build_years:'Equipment lead time · years',
                factory_advance_share:'Factory priority share'},
            'Trade, finance & ownership':{
                new_orders_factor:'New export demand · factor',imported_price:'Import prices · factor',
                export_share:'Export investment share',collections:'Export collection share',equipment_financed:'Equipment financed share',
                initial_reserves_bn:'Opening reserves · USD bn',oil_exit_year:'Last oil transition year',
                savings_rate:'Savings share',payroll_share:'Payroll share',export_common_share:'Shared export returns fraction',
                supplier_redemption:'Supplier redemption share',sales_tax:'Sales tax rate'}
        }
        const e=result.grid.economy,p=e.portfolio
        const networks={city_rail:'Use city rail programme',extension_scale:'Scale of additional routes',rail_weight:'Rail operating priority',pue:'Computing overhead · PUE',resin_share:'Resins in collected material · fraction',local_service_tools:'Iraqi digital and recovery equipment bids'}
        for(const [k,title] of Object.entries(networks))add('Shared networks',econ+'networks/'+k,title,e.networks[k])
        for(const [key,title] of Object.entries({household:'Household orders',machines:'Machinery',factory:'Factory inputs',service:'Service equipment',business:'Business inputs'})){
            add('Iraqi sourcing',econ+'local_bids/'+key,'Invite local bids · '+title,e.local_bids[key])
        }
        for(const [group,options] of Object.entries(groups)){
            for(const [key,name] of Object.entries(options))add(group,econ+key,name,e[key])
        }
        add('Industry, research & automation',econ+'portfolio/automation_investment_share',
            'Automation investment share',p.automation_investment_share,
            'Fraction of growth capital offered to automation, from 0 to 1. Replaces the study’s 45% bid and early minimum.')
        add('Other national inputs',econ+'technology_share','Study minimum for automation through 2031',e.technology_share,
            'Only raises the study bid. Ignored when you choose an automation investment share.')
        add('Resident income',econ+'resident_dividend_share','Share of eligible surplus for all residents',e.resident_dividend_share,
            'Fraction from 0 to 1. Applies from the first surplus, regardless of machinery orders.')
        add('International relations',econ+'fund_outreach','Fund commercial programmes',e.fund_outreach)
        add('International relations',econ+'outreach_reinvestment','Reinvest producer margin · share',e.outreach_reinvestment)
        add('Land, food & water',econ+'portfolio/ecology_share','Ecology share after care',p.ecology_share)
        for(const [i,year] of [2030,2040,2050].entries()){
            add('Population',econ+'population_targets_m/'+i,year+' residents · million',e.population_targets_m[i])
        }
        const multi=(group,map,items,tip)=>{
            for(const key of items){
                add(group,econ+'portfolio/'+map+'/'+escapeKey(key),key,p[map][key]??1,tip,map,key)
            }
        }
        multi('Household choices','household_weights',data.householdTypes,
            'Relative weight in the optional 2050 basket. Protected orders remain in place.')
        const families=[...new Set(result.public_services.map(r=>r.family))].filter(f=>!['care','ecology'].includes(f)).sort()
        multi('Public service priorities','service_weights',families,
            'Relative weight per activity in the shared service budget after care and ecology.')
        multi('Individual export markets','market_factors',[...data.markets,...p.offers.map(o=>o.name)].sort(),
            'Multiplier on the hypothetical buyer budget. A sale still needs competitive bids and capacity.')
        add('Other national inputs','/plan','Policy number',result.score.id)
        function list(obj,path){
            if(fields.has(path))return
            if(obj && typeof obj==='object'){
                for(const [k,v] of Object.entries(obj))list(v,path+'/'+escapeKey(k))
            }else if(typeof obj==='number'||typeof obj==='boolean'||obj===null){
                add('Other national inputs',path,path.replace(/^\/grid\/(economy\/)?/,'').replaceAll('_',' '),obj)
            }
        }
        list(result.grid,'/grid')
    }
    function axis(previous){
        const row=document.createElement('div')
        row.className='axis'
        const group=label(row,'Area',document.createElement('select'))
        const setting=label(row,'What to vary',document.createElement('select'))
        const input=label(row,'Values to test',document.createElement('input'))
        const remove=btn(row,'Remove',()=>{
            row.remove()
            if(!axes.children.length)axis()
            clear()
        })
        remove.setAttribute('aria-label','Remove assumption')
        const hint=document.createElement('small')
        hint.className='hint'
        row.append(hint)
        axes.append(row)
        for(const g of new Set([...fields.values()].map(f=>f.group)))group.add(new Option(g,g))
        function display(){
            const {title,current,tip}=fields.get(setting.value)
            input.placeholder=typeof current==='boolean'?'true, false':'Enter values'
            hint.textContent=title+' · Current value '+(typeof current==='number'?String(+current.toFixed(4)):current??'from catalogue')+'. '+(tip||(title.includes('share')?'Enter fractions from 0 to 1.':''))
            input.value=''
        }
        function populate(){
            setting.replaceChildren()
            for(const [path,f] of fields)if(f.group===group.value)setting.add(new Option(f.title,path))
            display()
        }
        group.onchange=()=>{populate();clear()}
        setting.onchange=()=>{display();clear()}
        input.oninput=clear
        if(previous && fields.has(previous.path)){
            group.value=fields.get(previous.path).group
            populate()
            setting.value=previous.path
            display()
            input.value=previous.values
        }else{
            group.selectedIndex=(axes.children.length-1)%group.options.length
            populate()
        }
    }
    const readAxes=()=>Array.from(axes.children,row=>({path:row.querySelectorAll('select')[1].value,values:row.querySelector('input').value}))
    function sync(){
        const previous=readAxes()
        catalogue()
        axes.replaceChildren()
        if(previous.length)previous.forEach(axis)
        else axis()
        el('open-plans').hidden=false
        const host=el('new-industry')
        if(host){
            const value=host.value
            host.replaceChildren(...sectors().map(s=>new Option(s,s)))
            if(sectors().includes(value))host.value=value
        }
    }
    function current(){
        if(!result||el('download').disabled)throw Error('Recalculate your starting plan first.')
        return {grid:structuredClone(result.grid),plan:result.score.id}
    }
    function specification(){
        const extra=structured.value.trim()?JSON.parse(structured.value):{}
        if(!extra||Array.isArray(extra)||typeof extra!=='object')throw Error('Enter an object containing input paths and lists of alternatives.')
        const study={...current(),axes:extra}
        for(const {path,values} of readAxes()){
            if(!values.trim())continue
            const f=fields.get(path)
            if(path in study.axes)throw Error('Combine all values for '+f.title+' in one row.')
            if(f.map)study.grid.economy.portfolio[f.map][f.key]=f.current
            study.axes[path]=values.split(',').map(raw=>{
                const s=raw.trim()
                if(typeof f.current==='boolean'){
                    if(s==='true'||s==='false')return s==='true'
                    throw Error('Enter true or false for '+f.title+'.')
                }
                if(!s||!Number.isFinite(Number(s)))throw Error('Enter numbers for '+f.title+'.')
                return Number(s)
            })
        }
        if(!Object.keys(study.axes).length)throw Error('Enter values to test or select a starting question.')
        return study
    }
    function apply({plan,grid}){
        // The saved grid already includes the selected economic test.
        el('test').value=0
        el('grid').value=JSON.stringify(grid,null,2)
        el('demand').value=grid.economy.new_orders_factor
        el('price').value=grid.economy.imported_price
        el('plan').value=plan
        solve()
        if(!result)throw Error(el('status').textContent)
    }
    function append(row){
        report.rows.push(row)
        const tr=table.insertRow()
        if(row.error){
            tr.insertCell().textContent=String(row.case)
            const cell=tr.insertCell()
            cell.colSpan=19
            cell.textContent=row.error
            cell.className='reject'
            return
        }
        const changes=Object.entries(row.changes).map(([path,v])=>{
            const key=path.split('/').at(-1)
            if(path==='/grid/economy/world/trials')return 'Line rates per hour · '+v.map(t=>t.automated.starts_hour).join(' / ')
            if(path==='/grid/economy/cooperation')return v.length?v.map(a=>a.partner).join(', '):'No joint services'
            if(Array.isArray(v)&&['offers','household_offers','sectors','services'].includes(key)){
                if(v.length>=10 && key==='sectors')return fmt(totalOf(v,'opening_mentors'))+' opening mentors'
                if(v.length>=10 && key==='offers')return v.length+' offers · '+(v.some(o=>o.annual_cost_gain)?'costs improve':'no added learning')
                return v.map(o=>(o.title??o.name)+(key==='sectors'?' · opening mentors '+fmt(o.opening_mentors):'')).join(', ')
            }
            return (fields.get(path)?.title??path)+' · '+(typeof v==='object'?JSON.stringify(v):v)
        }).filter(Boolean).join(' / ')
        btn(tr.insertCell(),row.case?'Open '+row.case:'Starting case',()=>{
            if(worker)return
            reopening=true
            try{
                apply(solver.selectCase(report.study,row.case))
                for(const r of table.rows)r.setAttribute('aria-current',String(r===tr))
                if(el('added-lines').children.length)el('add-activity').open=true
                message('Opened case '+row.case+'. The comparison retains its original starting case. Change the year above to explore the accounts.')
                atlas.go('national-growth')
            } catch(err){message(err.message,true)}
            finally{reopening=false}
        })
        for(const v of [changes||'Unchanged inputs',row.cash_and_basic_pass?'Pass':'Shortfall',row.improved,row.declined,row.basic_gap_months,row.wider_gap_months,
            fmt(row.housing_gap),row.hdi.toFixed(4),row.joint_partners,fmt(row.visitor_trips_m*1e6),
            fmt(row.real_common_iqd-row.real_dividend_iqd),fmt(row.real_dividend_iqd),fmt(row.real_common_iqd),
            usd(row.purchases_per_resident),fmt(row.service_cost_m),fmt(row.service_exports_bn*1000),
            fmt(row.exports_bn*1000),fmt(row.imports_bn*1000),fmt(row.net_fx_bn*1000)]){
            tr.insertCell().textContent=v
        }
        if(!row.cash_and_basic_pass)tr.cells[2].className='reject'
    }
    const measures={
        improved:['National indicators improved since 2027',0],
        declined:['National indicators declining since 2027',0],
        real_common_iqd:['Order + dividend per resident · monthly 2024 IQD in 2050',0],
        real_dividend_iqd:['Dividend per resident · monthly 2024 IQD in 2050',0],
        repeat_partners:['Commercial partners with repeats · 2050',0],
        joint_partners:['Joint service partners · 2050',0],
        wider_gap_months:['Months with wider gaps · 2027–2050',0],
        basic_gap_months:['Months short of basics · 2027–2050',0],
        basic_iqd:['Basic order per resident · December 2050 nominal IQD',0],
        dividend_iqd:['Common dividend per resident · December 2050 nominal IQD',0],
        housing_gap:['Homes missing · 2050',0],
        hdi:['Programme HDI · 2050',5],
        purchases_per_resident:['Purchases per resident · 2050 annual 2024 USD',0],
        visitor_trips_m:['Visitor trips · 2050',0],
        guest_nights:['Guest nights · 2050',0],
        visitor_rooms:['Programme rooms open · 2050',0],
        visitor_sales_bn:['Visitor receipts · 2050 USD bn',2],
        visitor_net_bn:['Visitor FX after build · 2050 USD bn',2],
        visitor_capital_bn:['Visitor investment · 2050 USD bn',2],
        competitive_designs:['Products passing the overseas comparison · 2050',0],
        design_sales_m:['Fashion and beauty collections · 2050 USD m',0],
        design_repeat_m:['Repeat collections · 2050 USD m',0],
        design_net_m:['Operating FX · 2050 USD m',0],
        design_investment_m:['Fashion and beauty investment · 2027–50 USD m',0],
        new_offers_bn:['New offer receipts · 2050 USD bn',2],
        new_offers_net_bn:['New offer operating FX · 2050 USD bn',2],
        service_cost_m:['Public service costs · 2050 USD m',2],
        service_exports_bn:['Service exports · 2050 USD bn',2],
        exports_bn:['Non-crude receipts · 2050 USD bn',2],
        imports_bn:['Imports · 2050 USD bn',2],
        rail_cities:['Cities with allocated urban service · 2050',0],
        urban_km:['Active urban track · km in 2050',1],
        rail_offer_m:['Urban rail capacity · million place-km in 2050',1],
        computing_gwh:['Computing and cooling · GWh in 2050',1],
        recovered_t:['Qualified recovered resin · tonnes in 2050',1],
        machinery_fx_bn:['Machinery imports incl. inputs · 2050 USD bn',2],
        machine_avoided_bn:['Machinery FX avoided at same volume · 2050 USD bn',2],
        trade_net_bn:['Trade balance incl. oil and services · 2050 USD bn',2],
        sourcing_saved_bn:['FX avoided on local awards · 2050 USD bn',2],
        household_bid_bn:['Household imports offered for local bids · 2050 USD bn',0],
        household_made_bn:['Household orders made in Iraq · 2050 USD bn',0],
        fleet_orders_m:['Fleet ordered · 2050 USD m',0],
        fleet_made_m:['Fleet made in Iraq · 2050 USD m',0],
        redirected_m:['Car orders redirected · 2050 USD m',0],
        extra_iqd:['Additional orders supplied per resident · monthly 2024 IQD in 2050',0],
        sourcing_inputs_bn:['Imported inputs on local awards · 2050 USD bn',2],
        investment_bn:['Investment · 2050 USD bn',2],
        net_fx_bn:['Net FX · end 2050 USD bn',2],
        minimum_fx_bn:['Lowest monthly reserves · USD bn',2]
    }
    for(const [key,[title]] of Object.entries(measures))el('indicator').add(new Option(title,key))
    function chart(){
        const host=el('changes-chart'),key=el('indicator').value,decimals=measures[key][1]
        host.replaceChildren()
        if(!report||report.rows[0]?.error)return
        const start=report.rows[0][key]
        const span=report.rows.reduce((m,row)=>row.error?m:Math.max(m,Math.abs(row[key]-start)),0)
        for(const row of report.rows){
            if(row.error)continue
            const delta=row[key]-start
            const length=span?50*Math.abs(delta)/span:0
            const mark=document.createElement('div'),track=document.createElement('div'),bar=document.createElement('span'),value=document.createElement('span')
            mark.className='mark'
            track.className='delta-track'
            bar.style.width=length+'%'
            bar.style.marginLeft=(delta<0?50-length:50)+'%'
            if(delta<0)bar.style.background='#b3612c'
            const units=key==='visitor_trips_m'?1e6:1
            const diff=fmt(delta*units,decimals)
            value.className='quantity'
            value.textContent=fmt(row[key]*units,decimals)+(row.case?' ('+(delta>0 && diff!=='0'?'+':'')+diff+')':'')
            track.append(bar)
            mark.append(row.case?'Case '+row.case:'Starting case',track,value)
            host.append(mark)
        }
    }
    el('indicator').onchange=chart
    function run(study){
        clear()
        const n=solver.countCases(study)
        if(!Number.isSafeInteger(n))throw Error('Use the desktop for 64-bit case indices.')
        clearSearch()
        report={study,rows:[]}
        el('try-cases').textContent='Cancel comparison'
        message('Recalculating '+fmt(n)+' whole-country cases…')
        url=URL.createObjectURL(new Blob([workerScript],{type:'text/javascript'}))
        worker=new Worker(url)
        const running=worker
        const fail=reason=>{if(worker===running){clear();message(reason,true)}}
        worker.onerror=err=>fail(err.message||'Could not start local calculation.')
        worker.onmessage=({data:m})=>{
            if(running!==worker)return
            if(m.error){fail(m.error);return}
            append(m.row)
            const done=report.rows.length
            message(fmt(done)+' of '+fmt(n)+' national cases calculated')
            if(done===n){
                stopStudy()
                const errors=report.rows.filter(r=>r.error).length
                message(fmt(n-errors)+' national cases completed. '+(errors?fmt(errors)+' rejected. ':'')+'Open any completed case to see its full accounts.',errors>0)
                chart()
                el('case-report').hidden=el('save-cases').hidden=false
            }
        }
        worker.postMessage({files,study})
    }
    el('try-cases').onclick=()=>{
        if(worker){clear();message('Comparison cancelled.');return}
        try{run(specification())}catch(err){message(err.message,true)}
    }
    function chooseExample(id){
        if(id==='upgrade'){
            clear()
            axes.replaceChildren()
            setStructured(exampleChoices.upgrade)
            el('structured').open=false
            el('indicator').value='design_sales_m'
            message('The 12 equipment cases replace the six factory proposals. Compare higher-cost, faster machines and lower route costs against the same overseas prices.')
            return
        }
        if(id==='world'){
            clear()
            axes.replaceChildren()
            setStructured(exampleChoices.world)
            el('structured').open=false
            el('indicator').value='design_sales_m'
            message('Test current and automated lines, checks pending or assumed, plant use and falling foreign prices. Open a case, then visit Fashion & beauty to inspect the bids.')
            return
        }
        if(id==='local'){
            clear()
            axes.replaceChildren()
            setStructured(exampleChoices.local)
            el('structured').open=false
            el('indicator').value='real_common_iqd'
            message('Compare 48 options on the same city railway. Vary fleet demand, car buying, household priority, later investment and raw imports. Change the values under Additional choices.')
            return
        }
        if(id==='horizons'){
            if(!result||el('download').disabled){message('Recalculate the starting plan first.',true);return}
            const choices=structuredClone(exampleChoices.horizons)
            const p=result.grid.economy.portfolio
            for(const key of ['sectors','offers']){
                const name=econ+'portfolio/'+key,owned=new Set(choices[name][0].map(a=>a.name))
                choices[name]=choices[name].map(items=>[...p[key].filter(a=>!owned.has(a.name)),...items])
            }
            const market=econ+'portfolio/market_factors'
            choices[market]=choices[market].map(v=>({...p.market_factors,...v}))
            clear()
            axes.replaceChildren()
            setStructured(choices)
            el('structured').open=false
            el('indicator').value='visitor_net_bn'
            message('Compare 64 combinations of market access, room cost, seasonal bookings, investment, opening mentors and learning. The ten catalogue proposals replace entries of the same names in the comparison.')
            return
        }
        if(id==='partners'){
            clear()
            axes.replaceChildren()
            axis({path:econ+'fund_outreach',values:'false, true'})
            setStructured({[econ+'cooperation']:exampleChoices.partners[econ+'cooperation']})
            el('structured').open=false
            el('indicator').value='joint_partners'
            message('Compare no joint services with four proposed exchanges, with and without commercial work. The comparison replaces existing joint proposals in the alternatives. Your starting case is preserved.')
            return
        }
        if(id==='creative'){
            if(!result||el('download').disabled){message('Recalculate your starting plan first.',true);return}
            const extra={}
            for(const [path,values] of Object.entries(exampleChoices.creative)){
                const prior=result.grid.economy.portfolio[path.split('/').at(-1)]
                extra[path]=values.map(items=>[...prior,...items])
            }
            clear()
            axes.replaceChildren()
            axis()
            setStructured(extra)
            el('structured').open=false
            el('indicator').value='service_exports_bn'
            message('Compare museum licences with or without an opening workforce, public theatre and household exhibition tickets. Edit the proposals under Additional choices in JSON. Choose Compare combinations to run.')
            return
        }
        const choices=[]
        for(const [path,values] of Object.entries(exampleChoices[id])){
            // The portable experiments can set an entire map. Present their
            // single named multiplier as an editable field in this interface.
            const key=typeof values[0]==='object'?Object.keys(values[0])[0]:null
            choices.push({path:key?path+'/'+escapeKey(key):path,
                values:values.map(v=>key?v[key]:v).join(', ')})
        }
        clear()
        axes.replaceChildren()
        setStructured()
        choices.forEach(axis)
        el('indicator').value=id==='rail_delivery'?'purchases_per_resident':id==='networks'?'rail_offer_m':id==='sourcing'?'trade_net_bn':id==='visitors'?'visitor_trips_m':id==='sharing'?'real_common_iqd':'improved'
        message('Editable sensitivity test. Choose Compare combinations to use these values with the current national inputs.')
    }
    for(const id of Object.keys(exampleChoices))el(id+'-example').onclick=()=>chooseExample(id)
    el('add-axis').onclick=()=>{clear();axis()}
    el('save-cases').onclick=()=>save(report,'iraq-national-comparison')
    el('save-experiment').onclick=()=>{
        try{save(report?.study??specification(),'iraq-experiment')}catch(err){message(err.message,true)}
    }
    el('load-experiment').onchange=async ev=>{
        try{
            const loaded=JSON.parse(await ev.target.files[0].text())
            const study=loaded.study??loaded
            const starting=solver.selectCase(study,0)
            apply(starting)
            axes.replaceChildren()
            const extra={}
            for(const [path,values] of Object.entries(study.axes)){
                if(fields.has(path)&&values.every(v=>['number','boolean'].includes(typeof v))){
                    axis({path,values:values.join(', ')})
                }else extra[path]=values
            }
            setStructured(extra)
            if(!axes.children.length)axis()
            run({...study,grid:starting.grid,plan:starting.plan})
        }catch(err){message(err.message,true)}
        ev.target.value=''
    }

    const kind=el('proposal-kind'),proposal=el('proposal-fields'),status=el('proposal-status')
    function sectors(){return [...data.industries,...(result?.grid.economy.portfolio.sectors??[]).map(s=>s.name)]}
    function configure(){
        status.textContent=''
        proposal.replaceChildren()
        const publicService=kind.value==='services',home=kind.value==='household_offers'
        el('proposal-scope').textContent=home?
            'Choose which household purchases this offer competes for. A weight of 1 gives it as much interest as the whole existing category. All offers share the same budget, local capacity and import options. The basic order stays protected.':publicService?
            'Specify resources per unit. This activity competes within the existing public budget. Use a family such as learning, culture or mobility, or give a new family a name.':
            'Choose the skill and infrastructure profile. A proposed market is hypothetical. Delivery needs a competitive offer, finance, commissioned capacity, inputs and trained staff.'
        const fields=home?[
            ['name','Product or service name','text'],['category','Household category','category'],['unit','Unit sold','text'],
            ['price_usd','Unit price · 2024 USD','positive'],['first_year','First year','year'],['weight','Relative interest']
        ]:publicService?[
            ['title','Name','text'],['family','Service family','text'],['unit','Delivery unit','text'],
            ['paid_h','Paid hours'],['volunteer_h','Voluntary hours'],['power_kwh','Electricity · kWh'],
            ['water_l','Water · litres'],['material_kg','Materials · kg'],['capital_usd','Equipment · USD'],
            ['maintenance_usd','Annual upkeep · USD'],['life_y','Useful life · years','positive'],['automation','Automatable share · 0 to 1','fraction']
        ]:[
            ['name','Product or service name','text'],['industry','Industry profile','sector'],['first_market_year','First market year','year'],
            ['build_years','Build time · years','duration'],['price_usd','Unit price · USD','positive'],['rival_usd','Rival unit price · USD','positive'],
            ['capital_per_unit_usd','Capital per annual unit · USD','positive'],['imported_share','Direct import share · 0 to 1','fraction'],
            ['annual_cost_gain','Annual cost improvement after launch · share','fraction'],['market_bn','2050 buyer budget · USD bn'],['reach','Reachable share · 0 to 1','fraction'],['renewal','Renewal share · 0 to 1','fraction']
        ]
        for(const [key,title,type] of fields){
            const input=label(proposal,title,document.createElement(['sector','category'].includes(type)?'select':'input'))
            input.id='new-'+key
            input.name=key
            input.required=true
            if(type==='sector'||type==='category'){
                for(const s of type==='sector'?sectors():data.householdTypes)input.add(new Option(s,s))
            }else if(type!=='text'){
                input.type='number'
                input.step=['duration','year'].includes(type)?'1':'any'
                input.min=type==='year'?'2027':type==='duration'?'1':'0'
                if(type==='fraction')input.max='1'
                if(key==='annual_cost_gain')input.value='0'
            }
        }
    }
    function changeActivities(edit){
        const previous=current(),next=structuredClone(previous)
        edit(next.grid.economy.portfolio)
        try{apply(next)}
        catch(err){apply(previous);throw err}
    }
    kind.onchange=configure
    el('add-proposal').onclick=()=>{
        const a={}
        for(const x of proposal.querySelectorAll('input,select')){
            if(!x.reportValidity())return
            a[x.name]=x.type==='number'?x.valueAsNumber:x.value.trim()
        }
        if(kind.value==='services')a.id='resident-'+a.title.toLowerCase().replace(/\s+/g,'-')
        else if(kind.value!=='household_offers')a.service=kind.value==='offers'
        try{
            changeActivities(p=>p[kind.value==='goods'?'offers':kind.value].push(a))
            configure()
            status.textContent='Added to this national plan. The account below follows the reporting year.'
        }catch(err){status.textContent=err.message}
    }
    function showActivities(year){
        const p=result.grid.economy.portfolio
        const lines=el('added-lines')
        lines.replaceChildren()
        for(const type of ['household_offers','services','offers'])p[type].forEach((a,index)=>{
            const div=document.createElement('div')
            const text=document.createElement('p')
            if(type==='household_offers'){
                const rows=result.household_sales.filter(r=>r.year===year && r.product===a.name)
                text.textContent=year+' · '+a.name+(rows.length?' · Local volume ('+a.unit+') '+fmt(totalOf(rows,'domestic_units'))+' · '+usd(totalOf(rows,'optional_m')+totalOf(rows,'local_wallet_m'))+'m domestic · '+usd(totalOf(rows,'import_wallet_m'))+'m imported':' · Opens in '+a.first_year)
            }else if(type==='services'){
                const r=result.public_services.find(s=>s.activity===a.id && s.year===year)
                text.textContent=year+' · '+a.title+' · Volume ('+a.unit+') '+fmt(r.delivered)+' delivered of '+fmt(r.ordered)+' ordered · '+usd(r.cost_m)+'m cost · '+usd(r.imports_m)+'m imports'
            }else{
                const r=result.production.find(s=>s.product===a.name && s.year===year)
                text.textContent=year+' · '+a.name+' · '+compactUSD(r.investment_bn)+' investment · '+compactUSD(r.receipts_bn)+' hypothetical receipts · '+compactUSD(r.net_fx_bn)+' net FX'
            }
            div.append(text)
            btn(div,'Remove activity',()=>{
                try{
                    changeActivities(portfolio=>{
                        portfolio[type].splice(index,1)
                        if(type==='offers')delete portfolio.market_factors[a.name]
                        else if(type==='services' && !result.public_services.some(s=>s.family===a.family && s.activity!==a.id))delete portfolio.service_weights[a.family]
                    })
                    status.textContent='Activity removed. National accounts recalculated.'
                }catch(err){status.textContent=err.message}
            })
            lines.append(div)
        })
    }
    configure()
    return {clear,reset,sync,showActivities}
}
