// Visitor routes read the same national accounts as the full planner.
function visitorReader(){
    const text=(id,value)=>{el(id).textContent=value}
    const iqd=value=>fmt(value)+' IQD'
    const millions=bn=>Math.abs(bn)>=10?usd(bn)+' billion':usd(bn*1000)+' million'
    const rows=items=>items.map(([label,value])=>moneyRow(label,value)).join('')
    const buttons=(parent,labels,onChoose)=>labels.map((label,i)=>{
        const button=document.createElement('button')
        button.textContent=label
        button.onclick=()=>onChoose(i)
        el(parent).append(button)
        return button
    })
    const mark=(list,index)=>list.forEach((button,i)=>button.setAttribute('aria-pressed',String(i===index)))
    const preset=()=>result.score.id===data.reference?'Ambitious':result.score.id===data.reference-31?'Reference':'Custom'
    const planName=()=>preset()+' plan'+(JSON.stringify(result.grid)===JSON.stringify(data.grid)?'':' · Edited inputs')
    let active,stage=0,stop=0
    const stages=buttons('order-steps',['Place an order','Make it locally','Check delivery','Settle in IQD','Use the money','Invest & trade'],i=>{stage=i;flow()})
    const stops=buttons('work-stops',['Everyone','Changing work','Lost pay','Foreign income'],i=>atlas.go('guide-work-'+(i+1)))
    function full(enabled){
        el('full-overview').hidden=!enabled
        mark([el('simple-view'),el('full-view')],Number(enabled))
    }
    el('simple-view').onclick=()=>full(false)
    el('full-view').onclick=()=>full(true)
    for(const key of ['ambition','reference']){
        el(key).onkeydown=event=>{
            const keys=['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End']
            if(!keys.includes(event.key))return
            event.preventDefault()
            const first=event.key==='Home'||(event.key!=='End'&&key==='reference')
            const target=el(first?'ambition':'reference')
            target.focus()
            target.click()
        }
    }
    function flow(){
        mark(stages,stage)
        const {p,y,a}=active
        const [rule,measure,risk,link]=[
            ['A family asks for a uniform. The request signals demand and creates no money.',
                iqd(p.real_request_iqd)+' requested in extra goods per resident per month at 2024 prices.',
                'The assumed mix of products may miss what families need.','family-orders'],
            ['A workshop bids to make it with Iraqi labour, tools and materials. Imported parts still need foreign currency.',
                millions(a.local_household_bn)+' of purchases from local suppliers.',
                'Cloth, machines, power or trained staff may be unavailable.','suppliers'],
            ['The family must receive the eligible goods. The model checks supply totals. It cannot inspect the uniform.',
                y.short_months+' months short of the national basic order.',
                'A national total can hide a missing size or a neighbourhood without delivery.','regions'],
            ['An eligible new delivery can trigger digital dinar issue once. An ordinary sale draws on existing balances.',
                fmt(y.issued_iqd_tn)+' trillion nominal IQD issued across Iraq.',
                'Duplicate delivery records or a shortfall in supply would undermine the issue.','resident-provision'],
            ['The supplier can pay wages and buy inputs. The same dinars can circulate without a new issue.',
                millions(a.worker_payroll_bn)+' in payroll across Iraq.',
                'Higher prices can reduce what that pay buys. Workers may also lose paid shifts.','employment'],
            ['Producers pay for upkeep and investment. Exports can earn foreign currency for imported equipment. Only eligible remaining surplus can fund a dividend.',
                millions(y.investment_bn)+' invested across Iraq.',
                'An overseas bid may never become a collected sale.','customer-evidence']
        ][stage]
        el('stage-copy').innerHTML='<div><b>Proposed rule</b>'+rule+'</div><div><b>Modelled · '+y.year+'</b>'+measure+' <a href="#'+link+'">Explore →</a></div><div><b>What could fail?</b>'+risk+'</div>'
    }
    function employment(){
        const {p,y}=active
        const december=key=>result[key].find(r=>r.year===y.year&&r.month===12)
        const roles=result.worker_roles.filter(r=>r.year===y.year)
        const w=december('worker_roles'),s=december('transition_support'),fx=december('personal_fx')
        const value=m=>usd(m*1e6)
        const [title,rule,unit,amounts,limit,link,action]=[
            ['The same starting point for every resident',
                'The basic order covers eligible deliveries for everyone, including people who have never worked. A separate equal cash dividend depends on prior surplus. Paid work can add to either amount.',
                'Monthly average per person · 2024 prices',
                [['Basic order',iqd(p.real_basic_iqd)],['Equal cash dividend',iqd(p.real_dividend_iqd)]],
                'An equal national order cannot guarantee that every family can reach the same services.','daily','Check daily provision'],
            ['When a workplace automates',
                'People may keep some paid hours, move into a new role or choose training. Machines can reduce time needed for a task while total paid work grows elsewhere.',
                'Iraq · December unless stated',
                [['Paid work in full-time equivalents',fmt(w.paid_fte)],['Full-time equivalents released during the year',fmt(totalOf(roles,'released_fte'))],['Full-time equivalents returning during the year',fmt(totalOf(roles,'returning_fte'))],['Hours saved against conventional tasks',fmt(w.saved_h)],['Domestic payroll in USD equivalent',value(w.payroll_m)]],
                'A full-time equivalent measures workload. It cannot identify a displaced person or establish that time off was voluntary.','work-panel','Inspect automation and paid work'],
            ['How is lost pay protected?',
                'The transition fund collects producer contributions and draws on its balance to cover eligible lost pay. As replacement earnings or covered provision rise, the remaining claim can shrink. This payment is separate from the common entitlement.',
                'December · Iraq · USD equivalent',
                [['Opening reserve',value(s.opening_reserve_m)],['Contributions',value(s.contribution_m)],['Unpaid claims brought forward',value(s.opening_claim_m)],['New support due',value(s.due_m)],['Paid including earlier claims',value(s.paid_m)],['Still owed',value(s.outstanding_m)],['Fund at month end',value(s.closing_reserve_m)],['Total support paid from 2027 through '+y.year,value(totalOf(result.transition_support.filter(r=>r.year<=y.year),'paid_m'))]],
                'Linked residents in the register this month · '+fmt(s.linked_residents)+'. The national totals cannot by themselves verify an individual’s claim, choice, training or appeal.','transition-support','Inspect the transition support ledger'],
            ['Keep or exchange foreign earnings',
                'A resident can keep foreign currency, spend it or sell some for IQD. A sale debits private FX and credits dinars once. The model promises no automatic exchange back. Export proceeds belong to the seller and are counted separately.',
                'December · Iraq',
                [['Foreign wages',value(fx.foreign_wage_usd_m)],['Remittances',value(fx.remittance_usd_m)],['Private FX spent',value(fx.spent_usd_m)],['FX sold for IQD',value(fx.sold_usd_m)],['Exchange rate · IQD per USD',fmt(fx.rate)],['Nominal IQD credited',iqd(fx.converted_iqd_m*1e6)],['Private FX retained at month end',value(fx.closing_usd_m)]],
                'National receipts are scenario inputs. Identifying who earned or exchanged the money requires linked records.','personal-fx','Trace the personal FX ledger']
        ][stop]
        mark(stops,stop)
        text('work-title',title)
        text('work-rule',rule)
        text('work-period','Modelled · '+y.year+' · '+unit)
        el('work-amounts').innerHTML=rows(amounts)
        text('work-limit',limit)
        el('work-account').href='#'+link
        text('work-account',action+' →')
    }
    function draw(y){
        const year=y.year,annual=k=>result[k].find(r=>r.year===year)
        const a=annual('national_accounts'),p=annual('progress')
        const m=result.monthly.find(r=>r.year===year&&r.month===12)
        const regions=result.regional_provision.filter(r=>r.year===year&&r.month===12)
        const verified=regions.filter(r=>r.physical_access==='verified').length
        const proof=result.export_evidence.filter(r=>r.year===year)
        const supported=totalOf(proof,'supported_usd')
        const projects=result.grid.economy.evidence.grid_projects
        text('december-real','Equivalent to '+iqd(m.base_iqd/m.retail_price)+' at 2024 prices.')
        const areas='Physical access verified in '+verified+' of '+regions.length+' areas in December.'
        active={p,y,a}
        flow()
        employment()
        text('daily-year',year+' · Monthly average per resident in 2024 dinars')
        el('life-money').innerHTML=rows([['Basic order for eligible goods',iqd(p.real_basic_iqd)],['Equal cash dividend from surplus',iqd(p.real_dividend_iqd)]])
        text('daily-access',y.short_months+' months short of the basic order across Iraq. '+areas)
        text('score-title',planName()+' · '+year)
        text('policy-caption',el('plan-description').textContent)
        text('plan-summary', (preset()==='Ambitious'?'This plan expands local supply, visitor routes, freight processing, Iraqi operation of AI and robotics, and the residents’ share of surplus.':preset()==='Reference'?'This plan keeps the same service and credit settings with the five expansion policies switched off.':'This plan uses your chosen policy settings.'))
        const override=result.grid.economy.resident_dividend_share
        el('policy-rows').innerHTML=rows([['Freight','Transit → local processing too'],['Local suppliers','Standard procurement → supplier desk'],['AI and robots','Imported systems → Iraqi operation and support'],['Visitors','Existing offer → route expansion'],['Resident share of eligible surplus at maturity',override==null?'30% → 50%':fmt(override*100)+'% for both per your override']])
        living.drawReadings(y,p,verified,regions.length,supported)
        text('price-basis','The basic order averages '+iqd(p.real_basic_iqd)+' per resident per month in 2024 prices. In December '+year+' it is '+iqd(m.base_iqd)+' per person at that month’s prices. With a retail price index of '+fmt(100*m.retail_price)+' (2024 = 100), that buys the equivalent of '+iqd(m.base_iqd/m.retail_price)+' in 2024. The annual average adjusts each month separately. The dividend is additional. Progress compares six living conditions with the selected starting year. All Iraq converts monthly amounts to annual totals using the population of that year. Per resident divides annual national sales by that same population.')
        text('proof-year','What can we check in '+year+'?')
        el('proof-list').innerHTML=rows([['Products with recorded paid trials',fmt(proof.filter(r=>r.trial_usd>0).length)+' of '+proof.length],['Products with recorded repeat collections',fmt(proof.filter(r=>r.repeat_usd>0).length)+' of '+proof.length],['Supported forward orders',usd(supported)],['New power projects in the register, all years',fmt(projects.length)],['Areas with verified December access',verified+' of '+regions.length]])
        compare.draw()
    }
    const compare=visitorComparison(planName,preset)
    function route(current,step,target,params){
        if(!result)return
        if(['national-growth','national-outcomes','package-detail','current-needs'].includes(target))full(true)
        if(target==='idea')el('idea').open=true
        if(current==='employment'){
            stop=step?.index??0
            employment()
        }
        if(current==='change-one')compare.restore(params)
    }
    return {route,draw}
}

// Each test changes one economic input. Run it in an isolated Wasm instance so
// its grid, registries and policy search can never replace the active accounts.
function visitorComparison(planName,preset){
    const hypotheses=[
        ['choice','Choice allowance','index_choice','Set the IQD amount in each monthly order using either a fixed face value or the retail price index. Recalculate deliveries, inflation, investment and foreign costs.',['Fixed in IQD',()=>false],['Track prices',()=>true]],
        ['oil','Crude exports','oil_exit_year','The phase-out reaches zero in the chosen year.',['Earlier · 2040',()=>2040],['Later · 2060',()=>2060]],
        ['automation','Automation','automation_efficiency','Change the share of conventional tasks open to automation. Installation, power and maintenance are still required.',['70% of tasks',()=>0.7],['100% of tasks',()=>1]],
        ['suppliers','Iraqi suppliers','supplier_elasticity','Change how strongly accumulated production experience expands qualified tooling capacity.',['Half the response',v=>v*0.5],['Twice the response',v=>v*2]],
        ['buyers','Export customers','export_service_pct','Change the commercial support used in bids, win rates and renewals. Success still depends on prices and competition.',['Half the support',v=>v*0.5],['50% more support',v=>v*1.5]],
        ['orders','Foreign demand','new_orders_factor','Change the potential buyer budgets for new orders. These are hypothetical markets.',['25% smaller',v=>v*0.75],['25% larger',v=>v*1.25]],
        ['population','Population','population_targets_m','Move the 2030, 2040 and 2050 population assumptions together.',['10% lower',v=>v.map(n=>n*0.9)],['10% higher',v=>v.map(n=>n*1.1)]],
        ['household','Extra family orders','resident_orders_fraction','Change requests for extra purchases after essentials. Extra goods require spare domestic supply.',['Half the requests',v=>v*0.5],['25% more requests',v=>v*1.25]],
        ['services','Public services','public_service_scale','Change the scale of public service provision. Funding and delivery are recalculated.',['10% less',v=>v*0.9],['10% more',v=>v*1.1]]
    ]
    const cases=new Map()
    let solverPromise,base,chosen,output,version=0
    const status=message=>{el('single-status').textContent=message}
    const year=()=>Number(el('year').value)
    const publicCase=()=>preset()!=='Custom'&&JSON.stringify(result.grid)===JSON.stringify(data.grid)
    const hash=()=>'#change-one?plan='+preset().toLowerCase()+'&case='+chosen+'&year='+year()
    const link=()=>location.href.split(/[?#]/)[0]+hash()
    function clearLink(){
        el('share-box').hidden=true
        el('single-link').value=''
    }
    function updateHash(){
        if(location.hash.startsWith('#change-one?')){
            history.replaceState(null,'',output&&publicCase()?hash():'#change-one')
        }
    }
    function select(key){
        version++
        chosen=key
        output=undefined
        clearLink()
        el('single-report').hidden=el('single-share').disabled=true
        for(const [id,c] of cases)c.button.setAttribute('aria-pressed',String(id===key))
        const test=cases.get(key)
        let same=false
        if(test){
            const old=result.grid.economy[test.field],next=test.edit(old)
            same=JSON.stringify(old)===JSON.stringify(next)
            const format=v=>typeof v==='boolean'?(v?'Tracks prices':'Fixed in IQD'):Array.isArray(v)?v.map(n=>fmt(n*1e6)).join(' / '):test.field==='oil_exit_year'?String(v):test.field==='export_service_pct'?fmt(v)+'%':fmt(100*v,2)+'%'
            el('single-rule').textContent=test.rule+' '+format(old)+' → '+format(next)+'.'
        }else el('single-rule').textContent='Choose one change. The full 2027–2050 calculation runs on this device.'
        el('single-run').disabled=!key||same
        status(same?'This already matches the starting case. Choose a different value.':'')
    }
    for(const [id,title,field,rule,...changes] of hypotheses){
        const group=document.createElement('div'),label=document.createElement('strong')
        label.textContent=title
        group.append(label)
        changes.forEach(([desc,edit],i)=>{
            const key=id+(i?'-high':'-low')
            const button=document.createElement('button')
            button.dataset.test=key
            button.textContent=desc
            button.setAttribute('aria-label',title+' · '+desc)
            button.onclick=()=>{select(key);updateHash()}
            cases.set(key,{button,field,edit,rule,title,desc})
            group.append(button)
        })
        el('single-options').append(group)
    }
    // Keep the 24 annual comparisons, not another copy of all 75 ledgers.
    function annual(run){
        return run.years.map((y,i)=>{
            const a=run.national_accounts.find(r=>r.year===y.year)
            const p=run.progress[i]
            return [
                ['Choice allowance in the order',p.real_choice_iqd],
                ['Basic order supplied locally',p.real_basic_iqd],
                ['Direct services at cost',p.real_service_iqd],
                ['Basic order plus services',p.real_package_iqd],
                ['Cash dividend',p.real_dividend_iqd],
                ['Extra orders requested',p.real_request_iqd],
                ['Extra orders filled',p.real_extra_iqd],
                ['Extra orders unfilled',p.real_unfilled_iqd],
                ['Residents',y.residents_m*1e6],
                ['Homes required',p.homes_required],
                ['Homes short',y.housing_gap],
                ['Months short of basics',y.short_months],
                ['Months with wider gaps',y.provision_gaps],
                ['Active service lines',p.active_services],
                ['Service lines fulfilled',p.fulfilled_services],
                ['Domestic value for use in Iraq',a.domestic_value_bn*1000],
                ['Household purchases from Iraqi suppliers',a.local_household_bn*1000],
                ['All imports',y.imports_bn*1000],
                ['Gross non-crude receipts',y.exports_bn*1000],
                ['Net of inputs and selling costs',y.net_non_crude_bn*1000],
                ['Crude receipts',y.oil_bn*1000],
                ['Investment',y.investment_bn*1000],
                ['FX for capital goods',y.capital_fx_bn*1000],
                ['Closing FX reserves',y.closing_fx_bn*1000]
            ]
        })
    }
    function report(){
        const i=year()-2027,c=cases.get(chosen)
        el('comparison-heading').textContent=year()+' · '+c.title+' · '+c.desc
        const start=output.initial[i],change=output.changed[i]
        const steady=Math.round(start.real_extra_iqd)===Math.round(change.real_extra_iqd)
        const different=Math.round(start.real_request_iqd)!==Math.round(change.real_request_iqd)
        const context=c.field==='index_choice'?'Basic orders and direct services together move from '+fmt(start.real_package_iqd)+' to '+fmt(change.real_package_iqd)+' IQD per resident per month at 2024 prices. The dividend is separate. ':steady&&different?'Requests changed while deliveries stayed level at the displayed precision. Only eligible goods that can be supplied receive new IQD. ':''
        el('family-balance').textContent=context+'In the changed case, extra family orders average '+fmt(change.real_request_iqd)+' IQD per person per month in 2024 prices. Suppliers fill '+fmt(change.real_extra_iqd)+' IQD and leave '+fmt(change.real_unfilled_iqd)+' IQD unfilled.'
        const sections=new Map([
            ['Choice allowance in the order','Per resident · Monthly average · 2024 IQD'],
            ['Residents','All Iraq · Annual counts and year-end housing'],
            ['Domestic value for use in Iraq','All Iraq · Annual flows and closing reserves · Million 2024 USD']
        ])
        el('single-table').tBodies[0].replaceChildren(...output.start[i].flatMap(([label,a],j)=>{
            const b=output.end[i][j][1],diff=b-a
            const tr=document.createElement('tr')
            const th=document.createElement('th')
            th.scope='row'
            th.textContent=label
            tr.append(th)
            for(const v of [fmt(a),fmt(b),(diff>=0.5?'+':'')+fmt(diff)])tr.insertCell().textContent=v
            if(!sections.has(label))return [tr]
            const group=document.createElement('tr')
            group.className='unit-block'
            const cell=document.createElement('th')
            cell.colSpan=4
            cell.textContent=sections.get(label)
            group.append(cell)
            return [group,tr]
        }))
        const gap=s=>s.basic+' months short of basics, '+millionsUSD(s.peak_arrears_bn)+' peak arrears, '+millionsUSD(s.service_fx_gap_bn)+' in unfunded service imports and '+millionsUSD(s.min_fx_bn)+' minimum reserves'
        function millionsUSD(bn){return usd(bn*1000)+' million'}
        el('single-warning').textContent='Across 2027–2050 the starting case has '+gap(result.score)+'. The changed case has '+gap(output.score)+'. Retail amounts use 2024 purchasing power. Capital goods are included in imports. A funded national order still needs local delivery.'
        el('single-report').hidden=false
        el('single-share').disabled=!publicCase()
        status(publicCase()?'Only the selected assumption changed. Move the year to compare the same two paths.':'Edited inputs stay on this device. Use Reset in the header for a shareable public preset.')
        if(!el('share-box').hidden)el('single-link').value=link()
    }
    async function run(){
        if(!chosen||el('single-run').disabled)return
        const token=++version,c=cases.get(chosen),grid=structuredClone(result.grid)
        grid.economy[c.field]=c.edit(grid.economy[c.field])
        el('single-run').disabled=true
        status('Recalculating the whole country for 24 years…')
        try{
            await new Promise(resolve=>setTimeout(resolve,25))
            if(token!==version)return
            const alternate=await (solverPromise??=openSolver(source))
            if(token!==version||base!==result)return
            alternate.open(grid)
            const changed=alternate.replay(result.score.id)
            output={start:annual(result),end:annual(changed),score:changed.score,initial:result.progress,changed:changed.progress}
            if(output.end.flat().some(([,n])=>!Number.isFinite(n)))throw Error('Incomplete annual accounts.')
            report()
        }catch(error){
            if(token!==version)return
            solverPromise=undefined
            output=undefined
            el('single-report').hidden=el('single-share').disabled=true
            status('The changed case could not be calculated. '+error.message+' Your starting case is unchanged.')
        }finally{
            if(token===version){el('single-run').disabled=false;updateHash()}
        }
    }
    function draw(){
        el('case-start').textContent='Starting case · '+planName()+' · '+year()+'. The same policy and every other input stay fixed.'
        if(base!==result){
            const replace=!!base
            base=result
            select()
            if(replace)updateHash()
        }
        if(output){report();updateHash()}
    }
    function restore(params){
        if(params===undefined)return
        const p=new URLSearchParams(params),plan=p.get('plan'),id=p.get('case'),date=Number(p.get('year'))
        if(!['ambitious','reference'].includes(plan)||!cases.has(id)||!Number.isInteger(date)||date<2027||date>2050){
            select()
            status('Unknown scenario link. Choose a public plan, one change and a year from 2027 through 2050.')
            return
        }
        if(!publicCase()){
            status('Your edited inputs are still active. Open the public link in a new tab to keep them here.')
            return
        }
        el('year').value=date
        if(preset().toLowerCase()!==plan)el(plan==='ambitious'?'ambition':'reference').click()
        else el('year').dispatchEvent(new Event('input'))
        select(id)
        run()
    }
    for(const name of ['try-index','compare-index'])el(name).onclick=()=>{
        select(result.grid.economy.index_choice?'choice-low':'choice-high')
        atlas.go('change-one')
        run()
    }
    el('single-run').onclick=run
    el('single-reset').onclick=()=>{select();updateHash()}
    el('single-share').onclick=async()=>{
        if(!output||!publicCase())return
        const url=link()
        el('share-box').hidden=false
        const field=el('single-link')
        field.value=url
        field.select()
        if(location.protocol==='file:'){status('This offline link reopens the scenario with this copy of the planner.');return}
        try{await navigator.clipboard.writeText(url);status('Scenario link copied.')}
        catch{status('Copy the selected link to share this scenario.')}
    }
    return {draw,restore}
}
