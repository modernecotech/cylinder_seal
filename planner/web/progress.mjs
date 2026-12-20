// All outcome values, directions and paired units come from the Rust ledgers.
function progressReader(){
    const text=(id,v)=>el(id).textContent=v
    const units=v=>fmt(v)+' IQD'
    const signed=(v,d=0)=>(v>0&&fmt(v,d)!=='0'?'+':'')+fmt(v,d)
    const money=m=>compactUSD(m/1000)
    const colors=['#ad5027','#738785','#056b5a']
    function trend(r){
        const samples=result.outcomes.filter(x=>x.measure===r.measure)
        const vals=samples.map(x=>x.value)
        const lo=Math.min(...vals),hi=Math.max(...vals)
        const xy=(v,i)=>[4+92*i/(vals.length-1),hi===lo?20:35-30*(v-lo)/(hi-lo)]
        const [x,y]=xy(r.value,r.year-2027)
        const points=vals.map(xy).map(pair=>pair.join(',')).join(' ')
        const tint=r.higher_is_better==null?'#536e7b':colors[r.direction+1]
        return '<svg viewBox="0 0 100 40" aria-hidden="true"><polyline points="'+points+'" fill="none" stroke="'+tint+'" stroke-width="2.4"/><circle cx="'+x+'" cy="'+y+'" r="3.8" fill="'+tint+'"/></svg>'
    }
    function drawOutcomes(row,y){
        const {year}=row
        const from=living.from(year), start=from===year
        const base=new Map(result.outcomes.filter(r=>r.year===from).map(r=>[r.measure,r.value]))
        const selected=result.outcomes.filter(r=>r.year===year).map(r=>{
            if(from===2027)return r
            const opening=base.get(r.measure)
            const direction=Math.sign(Number(fmt(r.value,r.decimals).replaceAll(',',''))-Number(fmt(opening,r.decimals).replaceAll(',','')))*(r.higher_is_better===false?-1:1)
            return {...r,opening,direction}
        })
        const measures=selected.filter(r=>r.higher_is_better!=null)
        const total=measures.length
        const improved=measures.filter(r=>r.direction>0).length,declined=measures.filter(r=>r.direction<0).length,unchanged=total-improved-declined
        text('breadth',start?'Opening year':improved+' of '+total+' improved')
        text('direction-counts',start?total+' measures to follow through 2050':unchanged+' steady · '+declined+' declined since '+from)
        el('direction-bar').replaceChildren(...[improved,unchanged,declined].map((v,i)=>{
            const segment=document.createElement('span')
            segment.style.width=(100*v/total)+'%'
            segment.style.background=['#70dfb6','#96aaa9','#ff9d65'][i]
            return segment
        }))
        text('outcome-heading',start?'The 2027 starting point':'What changed from '+from+' to '+year+'?')
        for(const panel of ['wellbeing-grid','activity-grid']){
          const tracked=panel==='activity-grid'
          el(panel).replaceChildren(...selected.filter(r=>(r.higher_is_better==null)===tracked).map(r=>{
            const item=document.createElement('div')
            item.className='indicator'
            const fullMonths=['Essential power and water met','Wider provision met'].includes(r.measure)&&r.value===12
            const noGap=['Homes missing','Ecological water deficit'].includes(r.measure)&&r.value===0
            const label=start?'Opening':r.direction>0?(tracked?'Increased':'Improved'):r.direction<0?(tracked?'Decreased':'Declined'):fullMonths?'All 12 months met':noGap?'No deficit':'Steady'
            const style=tracked?'':r.direction>0?'up':r.direction<0?'down':''
            const amount=start?fmt(r.value,r.decimals):fmt(r.opening,r.decimals)+' → '+fmt(r.value,r.decimals)
            // These names, units and numbers are defined in progress.rs.
            item.innerHTML='<div><span>'+r.measure+'</span><small>'+r.unit+'</small></div>'+trend(r)+
                '<div><b>'+amount+'</b><small class="'+style+'">'+label+'</small></div>'
            return item
        }))
        }
        showTransport(row)
        const through=result.years.filter(a=>a.year<=year)
        text('growth-caution','From 2027 through '+year+', '+totalOf(through,'short_months')+' months fell short of basic orders and '+totalOf(through,'provision_gaps')+' had wider gaps. Paid hours per resident this year averaged '+fmt(y.paid_h_per_resident,1)+'. Local access, free time and happiness remain unverified.')
    }
    function showTransport(r){
        const yr=r.year
        const modes=result.public_services.filter(s=>s.year===yr && s.family==='public_transport')
        const works=result.construction.filter(s=>s.year===yr && ['rail','transit'].includes(s.id))
        const longest=Math.max(1,...modes.map(s=>s.delivered))
        text('rail-heading','Public transport · '+yr+' · '+fmt(r.transit_km,1)+' place-km per resident')
        el('transit-modes').replaceChildren(...modes.map(s=>{
            const div=document.createElement('div')
            div.className='route-row'
            const name=document.createElement('span'),bar=document.createElement('i'),value=document.createElement('b')
            name.textContent=s.title
            value.textContent=fmt(s.delivered/1e6,1)
            bar.style.width=100*s.delivered/longest+'%'
            div.append(name,bar,value)
            return div
        }))
        const share=(label,v)=>moneyRow(label,v==null?'Unknown':fmt(v,1)+'%')
        text('transit-coverage',r.transit_areas+' of '+data.areas.length+' reporting areas'+
            (r.transit_people==null?' · Incomplete national evidence':' · '+fmt(r.transit_people)+' residents in the supplied records'))
        el('transit-access').innerHTML=share('Frequent stop in walking range',r.frequent_pct)+
            share('Essentials within 30 minutes',r.essentials_30_pct)+
            share('Affordable and accessible',r.accessible_pct)+share('Scheduled departures on time',r.on_time_pct)
        const route=id=>works.find(s=>s.id===id)?.operational??0
        text('transit-build','Commissioned in the scenario by '+yr+' · '+fmt(route('transit'),1)+' km of urban rapid transit and '+fmt(route('rail'),1)+' km of intercity and freight rail. '+
          (route('rail')+route('transit')===0?'Rail service awaits usable track. ':'')+'Actual ridership and vehicle purchases displaced are unknown.')
        el('transit-funding').innerHTML=moneyRow('Local service bill',fmt(r.transit_local_iqd_m/1000,2)+'bn IQD')+
            moneyRow('Operating imports',money(r.transit_fx_m))+
            moneyRow('Traction electricity',fmt(r.transit_power_gwh,1)+' GWh')+
            moneyRow('Paid operating hours',fmt(totalOf(modes,'paid_h')/1e6,2)+'m')
        el('transit-supply').innerHTML=moneyRow('Fleet equipment bill',money(totalOf(modes,'tool_order_m')))+
            moneyRow('Iraqi awards within it',money(totalOf(modes,'tool_local_m')))+
            moneyRow('Rail construction · IQD',fmt(totalOf(works,'capital_iqd_tn'),2)+'tn')+
            moneyRow('Rail construction · FX',compactUSD(totalOf(works,'capital_fx_bn')))
        const old=priorTransport?.[yr-2027]
        text('transit-status',old?'Previous → current operating imports in '+yr+' · '+money(old.transit_fx_m)+' → '+money(r.transit_fx_m)+
          '. Capacity per resident · '+fmt(old.transit_km,1)+' → '+fmt(r.transit_km,1)+' place-km.':'')
    }
    let previous,paired,priorTransport
    el('transit-run').onclick=()=>{
        if(!el('rail-frequency').reportValidity())return
        const before=result.progress
        const frequency=el('rail-frequency').valueAsNumber,local=el('transit-source').value==='local'
        if(change(e=>{e.annual_trains_per_route=frequency;e.local_transit_equipment=local},'transit-status')){
            priorTransport=before
            showTransport(result.progress[+el('year').value-2027])
        }
    }
    function request(value){
        if(change(e=>{e.replicate_study=false;e.additional_request_iqd=value},'order-status'))
            text('order-status','Recomputed the national plan from January 2027.')
    }
    el('order-set').onclick=()=>{if(el('order-bid').reportValidity())request(el('order-bid').valueAsNumber)}
    el('order-reset').onclick=()=>request(null)
    function change(edit,status){
        const prior=el('grid').value
        if(!result||el('download').disabled)throw Error('Recalculate the starting plan first.')
        changeRegister(edit)
        if(!result){
            const err=el('status').textContent
            el('grid').value=prior
            solve()
            text(status,err)
            return false
        }
        return true
    }
    for(const [id,enabled] of [['fixed-choice',false],['indexed-choice',true]]){
        el(id).onclick=()=>{
            if(result.grid.economy.index_choice!==enabled)
                change(e=>{e.index_choice=enabled},'choice-status')
        }
    }
    function share(share){
        const prior=result.progress.map((r,i)=>({...r,spend:result.years[i].purchases_per_person,misses:result.years[i].provision_gaps}))
        if(change(e=>{e.resident_dividend_share=share},'share-status')){
            paired=prior
            drawIncome(result.progress[+el('year').value-2027])
            text('share-status','Recalculated all 288 months. Only the dividend rule changed.')
        }
    }
    el('share-now').onclick=()=>{if(el('resident-rate').reportValidity())share(el('resident-rate').valueAsNumber/100)}
    el('restore-rule').onclick=()=>share(null)
    for(const name of ['sharing','partners'])el('test-'+name).onclick=()=>{
        el(name+'-example').click()
        atlas.go('open-plans')
    }
    function drawIncome(row){
        const {year,real_basic_iqd:basic,real_dividend_iqd:dividend,real_common_iqd:common,real_extra_iqd:extra}=row
        const y=result.years[year-2027],start=result.progress[0],first=result.years[0]
        const basis=result.grid.economy.resident_dividend_share
        text('shared-value',units(common))
        text('shared-split',fmt(basic)+' basic order + '+fmt(dividend)+' cash dividend')
        text('other-orders','Also delivered · '+fmt(extra)+' real IQD in additional orders')
        text('order-heading','Additional orders · '+year+' · real IQD per resident per month')
        const months=result.monthly.filter(m=>m.year===year)
        const e=result.grid.economy
        el('fixed-choice').setAttribute('aria-pressed',String(!e.index_choice))
        el('indexed-choice').setAttribute('aria-pressed',String(e.index_choice))
        text('choice-status',fmt(e.choice_iqd)+(e.index_choice?' IQD at 2024 prices':' nominal IQD')+' per resident per month. In '+year+' this averages '+fmt(row.real_choice_iqd)+' IQD at 2024 prices before the minimum quantities test.')
        el('order-values').innerHTML=moneyRow('Requested',units(row.real_request_iqd))+
            moneyRow('Delivered and credited',units(extra))+moneyRow('Unfilled',units(row.real_unfilled_iqd))
        el('order-months').innerHTML=moneyRow('Months with requests',months.filter(m=>m.family_orders_m>0).length+' / 12')+
            moneyRow('Months with deliveries',months.filter(m=>m.family_issue_m>1e-6).length+' / 12')+
            moneyRow('Months fully filled',months.filter(m=>m.family_orders_m>0&&m.family_orders_m-m.family_issue_m<=1e-6).length+' / 12')
        const source=e.replicate_study?'Historical study with a national stop and prior-year demand':e.additional_request_iqd==null?'Current local wallet bids are the demand assumption':'Direct request of '+units(e.additional_request_iqd)
        text('order-explanation',source+' · factor '+fmt(e.resident_orders_fraction,4)+'. Each product needs available Iraqi supply after protected orders and wallet purchases. Existing commitments, staffing and imported inputs use shared resources. Unfilled requests guide investment and create no debt.')
        text('income-heading',year===2027?'What reaches residents in 2027?':'What reaches residents? 2027 → '+year)
        const flow=(k,a,b,unit=' IQD')=>moneyRow(k,(year===2027?'':fmt(a)+' → ')+fmt(b)+unit)
        el('resident-flows').innerHTML=flow('Basic order',start.real_basic_iqd,basic)+
            flow('Direct services at cost',start.real_service_iqd,row.real_service_iqd)+
            flow('Basic order and services',start.real_package_iqd,row.real_package_iqd)+
            flow('Cash dividend',start.real_dividend_iqd,dividend)+
            flow('Basic order and dividend',start.real_common_iqd,common)+
            flow('Additional deliveries',start.real_extra_iqd,extra)
        el('resident-annual').innerHTML=flow('All household purchases',first.purchases_per_person,y.purchases_per_person,' USD')+
            flow('Output',start.output_per_person,row.output_per_person,' USD')
        const nationalUSD=m=>usd(m)+' million'
        el('dividend-funding').innerHTML=moneyRow('Eligible operating surplus',nationalUSD(row.surplus_m))+
            moneyRow('Share reserved for residents',fmt(100*row.dividend_rate,3)+'%')+
            moneyRow('Reserved this year',nationalUSD(row.reserved_m))+
            moneyRow('Outside this allocation',nationalUSD(row.surplus_m-row.reserved_m))+
            moneyRow('Paid this year',nationalUSD(row.distributed_m))+
            moneyRow('Investment across Iraq',nationalUSD(y.investment_bn*1000))+
            moneyRow('Unpaid transition claims',nationalUSD(y.outstanding_claims_bn*1000))
        const factor=(n,d)=>d>0?fmt(n/d,2)+' times its starting value':'an amount with no positive opening comparison'
        text('growth-diagnosis',year===2027?'Move the reporting year to compare future payments with this starting point.':
            'Since 2027, output per person reached '+factor(row.output_per_person,start.output_per_person)+'. The real shared monthly amount reached '+factor(common,start.real_common_iqd)+'. The monthly basic order changed by '+signed(basic-start.real_basic_iqd)+' real IQD and the dividend by '+signed(dividend-start.real_dividend_iqd)+' real IQD. The basic order reflects essential costs, services supplied directly and the buying power of the choice allowance.')
        text('allocation-rule',basis==null?'The study starts at 14%. After a year with at least half of machinery orders supplied locally, no new draws and no missed basic orders, it uses '+(result.score.id&16?'50':'30')+'%. It returns to 14% when these conditions lapse.':
            'Your plan reserves '+fmt(100*basis,4)+'% from the first eligible surplus, independently of the machinery mix.')
        const old=paired?.[year-2027]
        el('matched-change').innerHTML=old?
            '<strong>'+year+' · Previous rule → current rule</strong>'+
            flow('Monthly dividend',old.real_dividend_iqd,dividend)+
            flow('Shared monthly value',old.real_common_iqd,common)+
            flow('Purchases / person / year',old.spend,y.purchases_per_person,' USD')+
            flow('Months with wider gaps',old.misses,y.provision_gaps,'')+
            flow('Output / person / year',old.output_per_person,row.output_per_person,' USD')+
            flow('Indicators improved',old.improved,row.improved,''):''
    }
    // Proposals for joint work, never reported as actual treaties or orders.
    const neighbours={__proto__:null,
        'Jordan':['learning_exchange','Reciprocal language practice and food safety training for students and exporters.'],
        'Kuwait':['ecology_water','Compare water conditions at Gulf sites and exchange coastal monitoring methods.'],
        'Saudi Arabia':['ecology_nursery','Share native plant propagation methods for desert restoration.'],
        'Türkiye':['ecology_water','Compare river measurements upstream and downstream to support drought planning.'],
        'Iran':['ecology_reeds','Coordinate marsh restoration inspections and wetland field methods.'],
        'Syria':['ecology_water','Exchange Euphrates water observations and early warnings.']
    }
    const further={__proto__:null,
        UAE:['learning_mentor','Pair hospitality apprentices with Iraqi and Emirati design teams.'],
        India:['learning_labs','Joint testing of food processing and packaging equipment.'],
        Kenya:['learning_mentor','Train refrigeration mechanics together to reduce food losses.'],
        Germany:['learning_labs','Compare machinery tests and repair methods in shared technical courses.'],
        Japan:['ecology_watch','Exchange wetland observation and flood response training.'],
        'South Korea':['culture_film','Co-produce short films and exchange production techniques.'],
        'United Kingdom':['learning_exchange','Pair museum and language students for bilingual interpretation.']
    }
    const selected=el('partner-country')
    const joint=el('joint-service')
    function explainUnit(){
        const activity=result.public_services.find(r=>r.activity===joint.value)
        text('joint-unit','Unit per side · '+(activity?.unit??'Select a service')+'. The Iraqi quantity must fit within services delivered that year.')
    }
    function choose(){
        const name=selected.value
        el('joint-name').value=name
        const activity=neighbours[name]?.[0]??further[name]?.[0]
        if(activity&&Array.from(joint.options).some(o=>o.value===activity))joint.value=activity
        explainUnit()
        text('joint-status','')
    }
    selected.onchange=()=>{choose();drawRelations(result.progress[Number(el('year').value)-2027])}
    joint.onchange=explainUnit
    function controls(){
        const last=selected.value
        const other=new Set([...result.partnerships.map(p=>p.partner),...result.grid.economy.cooperation.map(a=>a.partner)])
        selected.replaceChildren()
        for(const [title,names] of [['Neighbouring states',Object.keys(neighbours)],['Further partners',Object.keys(further)],['Additional partners',[...other]]]){
            const group=document.createElement('optgroup')
            group.label=title
            for(const name of names){
                if(title==='Additional partners'&&!other.has(name))continue
                group.append(new Option(name,name))
                other.delete(name)
            }
            if(group.children.length)selected.append(group)
        }
        if(Array.from(selected.options).some(o=>o.value===last))selected.value=last
        const prior=joint.value
        joint.replaceChildren(...result.public_services.filter(r=>r.year===2027).map(r=>new Option(r.title,r.activity)))
        if([...joint.options].some(o=>o.value===prior))joint.value=prior
        choose()
        el('joint-start').value=2027
        el('joint-end').value=2050
        el('joint-request').value=el('joint-offer').value=''
    }
    el('add-agreement').onclick=()=>{
        for(const input of el('cooperation-inputs').querySelectorAll('input'))if(!input.reportValidity())return
        const a={partner:el('joint-name').value.trim(),activity:joint.value,start:+el('joint-start').value,
            end:+el('joint-end').value,annual_request:+el('joint-request').value,partner_offer:+el('joint-offer').value}
        if(change(e=>{e.cooperation??=[];e.cooperation.push(a)},'joint-status')){
            selected.value=a.partner
            selected.onchange()
            text('joint-status','Joint programme included. Expected deliveries remain conditional.')
        }
    }
    function drawRelations(row){
        const {year}=row
        const name=selected.value
        const history=result.partnerships.filter(p=>p.kind==='commercial'&&p.year<=year)
        const annual=history.filter(p=>p.year===year)
        const cumulative=totalOf(history,'margin_after_work_m')
        const amount=v=>(v<0?'−':'')+usd(Math.abs(v)*1e6)
        text('trade-count',amount(totalOf(annual,'repeats_m')))
        text('trade-count-label','Simulated repeats across '+row.repeat_partners+' of '+annual.length+' commercial programmes')
        text('world-margin','All commercial programmes · '+amount(totalOf(annual,'collected_m'))+' in modelled receipts this year. Cumulative producer margin after programme work from 2027 through '+year+' · '+amount(cumulative)+'. Even a small positive receipt counts toward the reach measure. These are simulated orders.')
        const levels=history.filter(r=>r.partner===name)
        text('exchange-count',result.grid.economy.cooperation.length?row.joint_partners+(row.joint_partners===1?' partner':' partners')+' sharing services':'Unverified · No joint service targets entered. Trade is counted separately.')
        text('relations-heading','Working with other countries in '+year)
        text('country-title',name+' · '+(Object.hasOwn(neighbours,name)?'Neighbouring state':'Further partner'))
        const work=result.market_work.find(r=>r.year===year&&r.project===name)
        const p=result.partnerships.find(p=>p.year===year&&p.kind==='commercial'&&p.partner===name)
        text('country-aim',work?'Proposed Iraqi activity · '+work.activity:'No commercial programme supplied. Joint services can be modelled separately.')
        text('country-offer',work?'Proposed partner benefit · '+work.partner_benefit:'')
        text('country-next',neighbours[name]||further[name]?'Joint proposal · '+(neighbours[name]??further[name])[1]:'Design a joint service with this partner below.')
        const value=(title,n)=>moneyRow(title,amount(n))
        el('country-accounts').innerHTML=p?
            moneyRow('Domestic work',fmt(p.local_iqd_m*1e6)+' IQD')+value('Foreign work',p.foreign_usd_m)+
            value('Modelled collections',p.collected_m)+value('Including repeats',p.repeats_m)+value('Producer margin after work',p.margin_after_work_m)+
            value('Cumulative margin after work',totalOf(levels,'margin_after_work_m')):''
        text('country-commercial',p?'Repeat sales are included once. The margin deducts domestic and foreign work.':'No commercial budget in this scenario.')
        const list=el('joint-results')
        list.replaceChildren()
        result.grid.economy.cooperation.forEach((a,i)=>{
            const actual=result.partnerships.find(r=>r.year===year&&r.partner===a.partner&&r.activity===a.activity&&r.kind==='joint service')
            const title=result.public_services.find(r=>r.activity===a.activity)?.title
            const block=document.createElement('div'),remove=document.createElement('button'),label=document.createElement('p')
            label.textContent=a.partner+' · '+title+' · '+a.start+'–'+a.end+' · '+
                (actual?year+' · '+actual.unit+' · '+fmt(actual.matched)+' paired units per side from '+fmt(a.annual_request)+' requested and '+fmt(a.partner_offer,2)+' offered. Iraqi costs already booked · '+fmt(actual.local_iqd_m*1e6)+' IQD and '+usd(actual.foreign_usd_m*1e6)+' FX.':'Outside the selected year.')
            remove.textContent='Remove programme'
            remove.className='quiet'
            remove.onclick=()=>change(e=>e.cooperation.splice(i,1),'joint-status')
            block.append(label,remove)
            list.append(block)
        })
    }
    function draw(y){
        if(previous!==result){
            paired=null
            priorTransport=null
            previous=result
            const e=result.grid.economy
            el('transit-source').value=e.local_transit_equipment?'local':'imports'
            el('rail-frequency').value=e.annual_trains_per_route
            el('order-bid').value=e.additional_request_iqd??''
            text('order-status','')
            el('resident-rate').value=Number(((result.grid.economy.resident_dividend_share??(result.score.id&16?0.5:0.3))*100).toFixed(8))
            text('share-status','')
            text('joint-status','')
            const s=result.score
            const gaps=[]
            if(s.basic)gaps.push(s.basic+' months short of the basic order')
            if(s.min_fx_bn< -1e-9)gaps.push(compactUSD(-s.min_fx_bn)+' reserve shortfall')
            if(s.peak_arrears_bn>1e-9)gaps.push(compactUSD(s.peak_arrears_bn)+' in peak arrears')
            if(s.service_fx_gap_bn>1e-9)gaps.push(compactUSD(s.service_fx_gap_bn)+' of unfunded service imports')
            el('unfunded-path').hidden=!gaps.length
            text('unfunded-path','This path fails the full 2027–2050 funding and basic provision test. '+gaps.join(' · '))
            controls()
        }
        const row=result.progress[y.year-2027]
        drawOutcomes(row,y)
        drawIncome(row)
        drawRelations(row)
    }
    return {draw}
}
