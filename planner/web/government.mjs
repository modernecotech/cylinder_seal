function governmentReader(){
    const out=(id,value)=>{el('gov-'+id).textContent=value}
    const element=(name,text)=>{
        const node=document.createElement(name)
        node.textContent=text
        return node
    }
    const amount=n=>Math.abs(n)>1e-6&&Math.abs(n)<0.5?(n<0?'between −1 and 0':'<1'):fmt(n)
    const usdM=n=>amount(n)+' million USD',iqdB=n=>amount(n)+' billion IQD'
    const per=n=>amount(n)+' IQD'
    const month=n=>['January','February','March','April','May','June','July','August','September','October','November','December'][n-1]
    const pair=(local,imports)=>iqdB(local)+' local · '+usdM(imports)+' imported'
    const col=(target,labels)=>el('gov-'+target).innerHTML=labels.map(row=>moneyRow(...row)).join('')
    const table=(id,rows)=>el('gov-'+id).replaceChildren(...rows.map(row=>{
        const tr=document.createElement('tr')
        for(const text of row)tr.insertCell().textContent=text
        return tr
    }))
    const local=/* LOCAL RECORDS */
    const national=local.rows.find(v=>v.area==='Iraq')
    const percent=v=>v.toLocaleString('en-US',{maximumFractionDigits:1})+'%'
    el('local-source').href=local.source
    el('local-baseline').textContent='In 2024, '+percent(national.urban)+' of urban households and '+percent(national.rural)+' of rural households reported piped water inside the home as their main source. Iraq recorded '+fmt(national.total)+' primary health centres in 2022.'
    table('local-services',local.rows.map(v=>[v.area,percent(v.urban),percent(v.rural),percent(v.all),fmt(v.doctor),fmt(v.professional),fmt(v.total)]))
    let book,schedule,r,report,ticket=0
    const years=Array.from({length:24},(_,i)=>{
        const year=2027+i,button=element('button',year)
        button.type='button'
        button.onclick=()=>{el('year').value=year;el('year').dispatchEvent(new Event('input'))}
        return button
    })
    el('gov-years').append(...years)
    function testCase(key){
        atlas.go('change-one')
        document.querySelector('[data-test="'+key+'"]').click()
        el('single-run').click()
    }
    el('gov-credit').onclick=()=>testCase(book.grid.economy.equipment_financed===0?'credit-high':'credit-low')
    el('gov-inventory').onclick=()=>testCase(book.grid.economy.inherited_unfinished_m===2?'unfinished-low':'unfinished-high')
    el('gov-csv').onclick=()=>{
        const a=element('a','')
        a.href=URL.createObjectURL(new Blob([annualDeliveryCsv(schedule)],{type:'text/csv;charset=utf-8'}))
        a.download='iraq-delivery-'+r.plan+'.csv'
        a.click()
        setTimeout(()=>URL.revokeObjectURL(a.href),5000)
    }
    el('gov-template').onclick=()=>save(governmentTemplate(r.year),'iraq-report-'+r.year)
    function compare(){
        const container=el('gov-actuals')
        container.replaceChildren()
        if(!report)return
        if(report.year!==r.year)return out('notice','Report for '+report.year+' loaded. Select '+report.year+' to compare the same period.')
        out('notice','Reported · Unverified · Difference is reported minus modelled for '+r.year+' at 2024 prices.')
        for(const [key,item] of Object.entries(report.values)){
            const [title,unit]=reportFields[key]
            const diff=item.value-r[key]
            const row=element('div','')
            row.append(element('b',title+' · '+unit),
                element('p','Reported '+amount(item.value)+' · Plan '+amount(r[key])+' · Difference '+(diff>=0.5?'+':'')+amount(diff)),
                element('small',item.source+' · '+item.published))
            container.append(row)
        }
    }
    function clear(){ticket++;report=null;el('gov-file').value='';out('notice','No national report loaded.');compare()}
    el('gov-clear').onclick=clear
    el('reset').addEventListener('click',clear)
    el('gov-file').onchange=async event=>{
        const file=event.target.files[0]
        if(!file)return
        clear()
        const current=ticket
        try{
            const text=await file.text()
            if(current!==ticket)return
            report=readGovernmentReport(JSON.parse(text))
            compare()
        }catch(error){
            if(current===ticket)out('notice',error instanceof SyntaxError?'The file is not valid JSON. Check the reporting template.':error.message)
        }
    }
    // Keep expansion and focus when the selected year changes.
    const decisions=[]
    function step(title,owner,body,rows,response,link){
        const index=decisions.length+1,box=element('details','')
        const note=element('p',''),metrics=element('div',''),check=element('p','')
        const a=element('a',link[1]+' →')
        a.href='#'+link[0]
        box.append(element('summary',index+' · '+title),element('strong',owner),note,metrics,check,a)
        decisions.push(()=>{
            note.textContent=body
            metrics.innerHTML=rows().map(v=>moneyRow(...v)).join('')
            check.textContent=response()
        })
        el('gov-decisions').append(box)
    }
    step('Secure essentials and record unmet needs','Planning, governorates and service providers',
        'Check every month by locality. Record quantity, price, wait, quality and complaints. The first three figures are monthly averages per resident at 2024 prices.',
        ()=>[['Basic order',per(r.basic_monthly_iqd_per_resident)],['Direct services at cost',per(r.services_monthly_iqd_per_resident)],
            ['Additional value requested but unfilled',per(r.extra_requested_monthly_iqd_per_resident-r.extra_supplied_monthly_iqd_per_resident)],
            ['Months with a shortfall in measured goods',r.missing_goods_months+' of 12'],['Public service lines falling short',r.services_short+' of '+r.services_ordered]],
        ()=>r.basic_gap_months||r.missing_goods_months?'Locate missed orders, release stocks or procure emergency supply. Check receipt before settlement.':
        'Check access independently, including households with no wages. Give unresolved requests to the responsible local provider and publish the remedy.',
        ['goods-panel','Inspect goods'])
    step('Finance the work and reserve foreign currency','Finance, budget authorities and central bank analysts',
        'Identify the public, enterprise and lender share of each investment. This is economy-wide capital, including renewal. Local spending is an IQD equivalent. It is not a digital money issue. Imported capital is already part of imports.',
        ()=>[['Local capital',iqdB(r.domestic_capital_bn_iqd)],['Imported capital',usdM(r.capital_imports_m_usd)],['Total capital equivalent',usdM(r.investment_m_usd)],
            ['Deferred capital',usdM(r.deferred_capital_m_usd)],['Treasury revenue equivalent',iqdB(r.treasury_revenue_bn_iqd)],['Treasury arrears in December',iqdB(r.treasury_arrears_dec_bn_iqd)],
            ['Opening usable FX',usdM(r.fx_open_m_usd)],['Oil receipts',usdM(r.oil_m_usd)],['Non-crude receipts',usdM(r.non_crude_m_usd)],['All imports',usdM(r.imports_m_usd)],
            ['Net financing',usdM(r.net_financing_m_usd)],['Other net FX flows',usdM(r.outward_income_m_usd+r.private_conversion_m_usd-r.foreign_returns_m_usd)],
            ['Closing usable FX',usdM(r.fx_close_m_usd)],['Lowest month-end FX · '+month(r.fx_low_month),usdM(r.fx_low_m_usd)],['Bridge drawn',usdM(r.bridge_draw_m_usd)],['Principal paid',usdM(r.bridge_principal_m_usd)],
            ['Interest paid',usdM(r.bridge_interest_m_usd)],['Highest month-end bridge balance'+(r.bridge_peak_m_usd>1e-6?' · '+month(r.bridge_peak_month):''),usdM(r.bridge_peak_m_usd)],['Bridge outstanding in December',usdM(r.bridge_balance_dec_m_usd)]],
        ()=>'Loan flows are included in net financing. Verify draw dates, terms, servicing and the minimum monthly FX balance. '+(r.bridge_draw_m_usd>1e-6?'Obtain signed credit before promising imported equipment.':'Stress-test a fall in collections before committing spare FX.'),
        ['accounts','Trace the monthly accounts'])
    step('Connect electricity and water before opening sites','Electricity and water authorities with network operators',
        'Match each site to funding, equipment, installation crews, water, grid connection and maintenance. Starts and commissioning can refer to different projects.',
        ()=>[['Power construction starts',amount(r.power_starts_mw)+' MW'],['Eligible starts in the project register',amount(r.eligible_project_mw)+' MW'],
            ['Commissioned this year',amount(r.power_commissioned_mw)+' MW'],['Installation work',amount(r.power_installation_hours)+' hours'],
            ['Station capital',pair(r.power_local_bn_iqd,r.power_imports_m_usd)],['All unserved electricity',amount(r.power_unserved_gwh)+' GWh'],
            ['Of which essential loads',amount(r.essential_power_short_gwh)+' GWh'],['Water shortage',amount(r.water_short_m_m3)+' million m³'],
            ['Ecological shortfall',amount(r.ecological_gap_m_m3)+' million m³']],
        ()=>r.power_starts_mw>r.eligible_project_mw+1e-6?'Proposed starts exceed documented eligibility. Get signed packages and run the project test before counting dependent output.':
        'Confirm metered delivery and cooling supply before opening factories. Resequence loads where outages remain.',
        ['project-check','Inspect power projects'])
    step('Finish homes and connect neighbourhoods','Construction, municipal, transport, health and education authorities',
        'Inspect unfinished units first. Exclude duplicates and uninhabitable units. Match handovers to water, clinics, school places and accessible public transport.',
        ()=>[['Serviced homes ready, including inherited finishes',amount(r.homes_ready)],['Existing homes restored',amount(r.restored_homes)],
            ['Unfunded inherited units',amount(r.homes_pipeline_unfunded)],['Housing and repairs',pair(r.housing_local_bn_iqd,r.housing_imports_m_usd)],
            ['December shortage',amount(r.homes_gap_dec)+' homes'],['Urban rail in service',amount(r.rail_open_km)+' km']],
        ()=>r.homes_gap_dec>1e-6?'Locate the shortage, compare completion with new construction and arrange temporary accommodation until accepted handover.':
        'Check occupancy and travel times by neighbourhood. A national balance cannot locate an empty home near a family.',
        ['infrastructure','Inspect the map'])
    step('Staff services and protect incomes','Labour, education, health and employer representatives',
        'Before automation, register lost earnings, offers of paid learning or reassignment, voluntary choices, accrued rights and appeals. Reconcile contributions and payments monthly.',
        ()=>[['Care hours supplied against need',amount(r.care_filled_pct)+'%'],['Transition payments',iqdB(r.transition_paid_bn_iqd)],
            ['Outstanding claims in December',iqdB(r.transition_claims_dec_bn_iqd)],['Linked resident records in December',fmt(r.linked_residents_dec)]],
        ()=>r.linked_residents_dec?'Audit eligibility and coverage outside the register. Publish anonymous totals and resolve rejected claims.':
        'No linked residents are supplied. Reconcile payroll, training capacity and claims before relying on the modelled insurance bill.',
        ['employment','Follow a worker transition'])
    step('Buy local capability and test automation','Industry, agriculture, universities and purchasing agencies',
        'Publish product specifications and competing landed bids. Test Iraqi supply on quality, yields, repairs, import content and energy use. Reserve materials before awarding repeat work.',
        ()=>[['AI and robotics capital',pair(r.ai_and_robot_local_bn_iqd,r.ai_and_robot_imports_m_usd)],
            ['Domestic household deliveries',usdM(r.domestic_supplier_deliveries_m_usd)]],
        ()=>'Investigate missed household orders. Compare extra shifts, training, equipment and alternative suppliers. Share only realised surplus after obligations.',
        ['suppliers','Trace suppliers'])
    step('Turn visitor and export opportunities into collections','Trade, tourism, cultural institutions and commercial partners',
        'Match dated bookings to rooms, transfers, catering, water and local consent. Require landed prices, accepted trials, repeat receipts and operating capacity before counting a market as won.',
        ()=>[['Trips on the visitor routes',amount(r.visitors_trips)],['Room starts',amount(r.rooms_started)],
            ['Production lines with a recorded approach',r.contacted_lines+' of '+r.pipeline_lines],
            ['Trial collections in submitted records',amount(r.collected_trial_usd)+' USD'],['Repeat collections in submitted records',amount(r.collected_repeat_usd)+' USD'],
            ['Supported forward orders',amount(r.supported_forward_usd)+' USD']],
        ()=>'An order can still fail to pay. Keep documented amounts separate from hypothetical receipts. Reprice routes with missing costs and test lower collections.',
        ['customer-evidence','Inspect the buyer register'])
    step('Reconcile, publish and revise the next allocation','Planning, independent auditors and resident representatives',
        'Publish forecast, appropriation, contract, delivery and outcome separately. Reconcile failed deliveries, debt service and maintenance before allocating a surplus.',
        ()=>[['Equal dividend · monthly per resident',per(r.dividend_monthly_iqd_per_resident)],
            ['Areas with a financial gap in December',r.areas_financially_short_dec+' of '+r.areas],
            ['Areas with verified access in December',r.areas_verified_dec+' of '+r.areas]],
        ()=>'Report shortfalls with an owner and a new inspection date. Retest the proposed remedy against the same population and publish its costs and household effects.',
        ['change-one','Compare a policy change'])
    function draw(y){
        if(book!==result){
            book=result
            schedule=deliverySchedule(result)
            col('milestones',deliveryMilestones(schedule).map(([label,start])=>[label,start??'Still open in 2050']))
        }
        r=schedule[y.year-2027]
        for(const button of years)button.setAttribute('aria-pressed',String(Number(button.textContent)===r.year))
        out('date',el('score-title').textContent+' · Modelled · All Iraq · Annual flows at 2024 prices unless marked otherwise. Values round independently.')
        const signals=[['Basic order',12-r.basic_gap_months+' / 12 months'],['Wider provision',12-r.wider_gap_months+' / 12 months'],
            ['Homes short in December',amount(r.homes_gap_dec)],['Unserved electricity',amount(r.power_unserved_gwh)+' GWh']]
        el('gov-signals').replaceChildren(...signals.map(([title,value])=>{
            const box=element('div','')
            box.append(element('small',title),element('b',value))
            return box
        }))
        const issues=[]
        if(r.basic_gap_months||r.missing_goods_months)issues.push('restore essential deliveries')
        if(r.water_short_m_m3>1e-6||r.ecological_gap_m_m3>1e-6)issues.push('secure water and ecological flows')
        if(r.power_unserved_gwh>1e-6)issues.push('resolve electricity shortages')
        if(r.homes_gap_dec>1e-6)issues.push('arrange housing')
        if(r.services_short)issues.push('review '+r.services_short+' service shortfalls')
        if(r.power_starts_mw>r.eligible_project_mw+1e-6)issues.push('document power projects')
        if(r.areas_verified_dec<r.areas)issues.push('verify local access')
        out('priority',issues.length?'In '+y.year+', '+new Intl.ListFormat('en').format(issues)+'.':'Review maintenance, quality and the next year’s needs.')
        out('proof','Evidence check · '+r.areas_verified_dec+' of '+r.areas+' areas have verified December access. '+r.contacted_lines+' of '+r.pipeline_lines+' production lines have a recorded buyer approach. '+fmt(r.eligible_project_mw)+' MW of new starts qualify under the power register.')
        const short=result.public_services.filter(s=>s.year===y.year&&s.ordered-s.delivered>1e-6).sort((a,b)=>a.delivered/a.ordered-b.delivered/b.ordered)
        out('service-note',y.year+' · '+(short.length?'Lowest share delivered first. Compare staffing, equipment, transport and funding for each service. Units differ and must be read separately.':'All recorded service orders clear. Verify local access and check for people unable to request service.'))
        table('short-lines',short.map(s=>[s.title,s.unit,amount(s.ordered),amount(s.delivered),amount(s.ordered-s.delivered)]))
        const unpriced=result.trade.filter(t=>t.year===y.year&&!(t.unit_price>0)).sort((a,b)=>b.sold_bn-a.sold_bn)
        out('price-note',y.year+' · Annual receipts at 2024 prices, largest first. Specify a saleable unit, request a comparable quote and verify paid volume. A price alone cannot establish demand.')
        table('unpriced',unpriced.map(t=>[t.product,amount(t.sold_bn*1000)]))
        for(const update of decisions)update()
        const low=schedule.reduce((a,b)=>a.fx_low_m_usd<=b.fx_low_m_usd?a:b)
        out('low','The lowest month-end FX balance in the full plan is '+usdM(low.fx_low_m_usd)+' in '+month(low.fx_low_month)+' '+low.year+'. Test late collections and loan payments against that month before promising imports.')
        out('stress','Requiring project records for new power changes '+y.year+' non-crude receipts from '+usdM(r.non_crude_m_usd)+' to '+usdM(r.project_test_exports_m_usd)+'. The project test leaves a December gap of '+amount(r.project_test_housing_gap)+' homes. This is a sensitivity to the supplied register. Other assumptions still apply.')
        col('evidence',[
            ['Household categories with physical minimum quantities',r.physical_minima+' of '+r.household_categories],
            ['Areas with both wait and quality inputs in December',r.areas_with_wait_and_quality_dec+' of '+r.areas],
            ['Trade lines missing a unit price',r.lines_without_unit_price+' of '+r.trade_lines],
            ['Modelled receipts on those lines',usdM(r.sales_without_unit_price_m_usd)]])
        out('lots-note',r.year+' · '+r.projects+' construction lines at 2024 prices. Starts and handovers belong to different vintages. These lines cover only part of national investment. Zeros are included.')
        table('lots',result.construction.filter(c=>c.year===y.year).map(c=>[
            c.asset,c.unit,amount(c.starts),amount(c.ready),amount(c.capital_iqd_tn*1000),amount(c.capital_fx_bn*1000)]))
        out('month-note',r.year+' · Pass means the model meets that national test. Wider provision includes housing, services and essential utility loads. Unserved electricity includes other loads too. FX at 2024 prices.')
        const areas=result.regional_provision.filter(row=>row.year===y.year&&!row.financial_coverage)
        table('monthly',result.monthly.filter(m=>m.year===y.year).map(m=>[
            m.month,m.basic?'Pass':'Gap',m.provision?'Pass':'Gap',areas.filter(row=>row.month===m.month).length+' of '+r.areas,amount(m.unserved_gwh),amount(m.reserves_m)]))
        compare()
    }
    return {draw}
}

// Decisions live in a worker. Reading a year never recalculates a case. A
// selected trial is replayed in the main solver only on explicit application.
function decisionReader(){
    const risks=[
        ['selected','Selected conditions','Keep the active plan’s assumptions and compare only the response rules.'],
        ['oil','Lower oil','Scale the oil volume path by the 2026 to 2025 first-half crude export value ratio. This prolonged stress also changes physical supply.'],
        ['unfinanced','No bridge credit','Remove both the equipment and emergency credit facilities. Other financing arrangements stay in place.'],
        ['combined','Lower oil and no bridge','Combine the lower oil volume path with no equipment or emergency credit.'],
        ['projects','Document new power','Require qualifying projects for new power starts. An empty register tests dependence on unverified capacity.'],
        ['buyers','No new customer orders','Set the new order factor to zero. Existing and separately modelled receipts can remain.'],
        ['no_earmark','No automatic machinery allocation','Set the standing automation investment share to zero. Compare starting rules with Automation to see what can be installed in response to unfilled work.']
    ]
    const tabs=['Next decisions','Residents','Trade and technology','Public finance','Wellbeing','Local records']
    const node=(tag,s)=>{const n=document.createElement(tag);n.textContent=s;return n}
    const text=(id,s)=>{el(id).textContent=s}
    const empty=()=>({assets:[],outcomes:[],projects:[],funding:[],invoices:[],rules:{standards:[],care_orders:{},releases:null}})
    const amount=v=>v==null?'Unknown':typeof v!=='number'?String(v):Math.abs(v)<.5&&Math.abs(v)>1e-6?(v<0?'−<1':'<1'):fmt(v)
    let compareContinuity=false
    const label=code=>(compareContinuity?['Import choice','Start year','Site share','Supplier switch']:['Inputs','Works','Automation','Supplier switch']).filter((_,i)=>code&(1<<i)).join(' + ')||'Starting rules'
    const pressed=(buttons,i)=>buttons.forEach((b,k)=>b.setAttribute('aria-pressed',String(i===k)))
    let original,worker,workerUrl,book,register,code=0,tab=0,risk=0,year,version=0
    function stop(message=''){
        worker?.terminate()
        if(workerUrl)URL.revokeObjectURL(workerUrl)
        worker=workerUrl=null
        el('run-response').disabled=false
        el('stop-response').hidden=true
        text('response-note',message)
    }
    function clear(message=''){
        stop(message)
        el('save-response').disabled=el('response-csv').disabled=true
        el('response-output').hidden=true
        book=null
    }
    function switches(id,values,action){
        const buttons=values.map((title,i)=>{
            const b=node('button',title)
            b.type='button'
            b.onclick=()=>{pressed(buttons,i);action(i)}
            el(id).append(b)
            return b
        })
        pressed(buttons,0)
        return buttons
    }
    const modes=switches('decision-mode',['Immediate responses','Protect basic orders'],i=>{
        compareContinuity=i===1
        clear()
        modeNote()
    })
    function modeNote(){
        el('continuity').hidden=!compareContinuity
        text('mode-note',compareContinuity?'Choose alternatives to the active plan, then select the conditions below.':'Compare four changes to the same plan. Reserve next month’s inputs, reopen unpaid works, seek automation for unfilled tasks or switch local supplier priorities.')
    }
    modeNote()
    el('continuity').addEventListener('input',()=>clear('Assumptions changed. Run the comparison again.'))
    function alternatives(){
        const number=id=>{
            const field=el('continuity-'+id)
            if(!field.checkValidity()){
                const parent=field.closest('details')
                if(parent)parent.open=true
                field.reportValidity()
                throw Error('Check the year and percentages.')
            }
            return field.valueAsNumber
        }
        return {import_fallback:number('fallback')/100,works_from:number('from'),works_share:number('share')/100,
            domestic_inputs_share:el('continuity-inputs').value===''?null:number('inputs')/100,
            no_new_buyers:el('continuity-buyers').checked,documented_power:el('continuity-power').checked}
    }
    const picks=switches('risks',risks.map(r=>r[1]),i=>{
        risk=i;clear();text('risk-note',risks[i][2])
    })
    const views=switches('trial-tabs',tabs,i=>{tab=i;detail()})
    const toggles=switches('response-switches',[1,2,4,8].map(label),i=>{
        code^=1<<i
        detail()
    })
    text('risk-note',risks[0][2])
    function table(head,rows){
        const wrap=node('div',''),t=node('table','')
        wrap.tabIndex=0;wrap.className='wrap'
        wrap.setAttribute('role','region')
        wrap.setAttribute('aria-label',head.join(' · '))
        const h=t.createTHead().insertRow()
        for(const title of head)h.append(node('th',title))
        const body=t.createTBody()
        for(const row of rows){
            const tr=body.insertRow()
            for(const value of row)tr.insertCell().textContent=amount(value)
        }
        wrap.append(t)
        el('trial-detail').append(wrap)
    }
    function detail(){
        if(!book)return
        const trial=book.trials[code],m=trial.measures,r=trial.years[year-2027],base=book.trials[0].years[year-2027]
        pressed([...el('trial-table').querySelectorAll('button')],code)
        toggles.forEach((b,i)=>b.setAttribute('aria-pressed',String(!!(code&(1<<i)))))
        const start=book.trials[0].measures
        text('response-choice',label(code)+' · Months with a shortfall')
        el('response-impact').replaceChildren(...[['Basic order','missed'],['Wider provision','wider'],['Unpaid bills','arrears_months']].map(([title,k])=>{
            const b=node('div',''),change=m[k]-start[k]
            const diff=change===0?'Same as start':amount(Math.abs(change))+(change>0?' more':' fewer')+' than start'
            b.append(node('span',title),node('strong',amount(m[k])),node('span',diff))
            return b
        }))
        const policy=trial.grid.economy
        text('response-terms',book.continuity?'This combination · '+(100*policy.import_fallback).toLocaleString('en-US')+'% of unfilled optional local requests switch to imports. From '+policy.works_from+', sites receive '+(policy.shortage_works_share*100).toLocaleString('en-US')+'% of the remaining pool during basic shortages and '+(policy.fulfilled_works_share*100).toLocaleString('en-US')+'% otherwise.':'')
        el('continuity-result').hidden=!book.continuity
        if(book.continuity){
            const strip=el('continuity-years')
            strip.replaceChildren(...trial.years.map(y=>{
                const title=y.year+' · months with gaps · basic '+y.basic_misses+', wider '+y.wider_misses+', bills unpaid '+y.arrears_months
                const button=node('button','')
                button.type='button'
                button.title=title
                button.setAttribute('aria-label',title)
                button.setAttribute('aria-pressed',String(y.year===year))
                button.append(node('span',y.year))
                for(const [name,v] of [['Basic',y.basic_misses],['Wider',y.wider_misses],['Bills',y.arrears_months]]){
                    const row=node('span','')
                    row.append(node('small',name),node('b',v))
                    row.style.setProperty('--missed',100*v/12+'%')
                    button.append(row)
                }
                button.onclick=()=>{
                    el('year').value=y.year
                    el('year').dispatchEvent(new Event('input'))
                    if(book)strip.children[y.year-2027].focus({preventScroll:true})
                }
                return button
            }))
            text('continuity-note',year+' · '+r.basic_misses+' months missing basic orders, '+r.wider_misses+' missing wider provision and '+r.arrears_months+' with unpaid bills. Homes still needed in December · '+amount(r.homes_missing)+'. '+(m.missed?'Check the first missed order and its supplier inputs.':'Every basic order clears in this run. Check housing, services and payment delays separately.')+' Categories without physical standards in December · '+r.missing_standards.length+'. Open Residents for the list.')
        }
        text('trial-title',year+' · '+label(code))
        text('trial-history','Across 2027–2050 · First basic miss '+(trial.first_miss??'none')+' · First arrears '+(trial.first_overdue??'none')+'. Unfunded essential inputs over 24 years · '+amount(m.unfunded_inputs_m)+' million USD. Local household tenders take '+(trial.grid.economy.make_local.resident_first?'first':'standard')+' priority. A reported pass covers simulated orders only.')
        const box=el('trial-detail')
        box.replaceChildren()
        const note=s=>box.append(node('p',s))
        const compare=rows=>table(['Measure','Starting rules','Selected response','Change'],rows.map(([label,k])=>[label,base[k],r[k],r[k]-base[k]]))
        text('trial-basis',year+' · National totals at 2024 prices unless labelled per resident. Dollar amounts use USD. All figures are modelled unless labelled reported.')
        if(tab===0){
            note('Proposed actions for the selected year. The amounts describe gaps or exposures and can overlap. A response needs its own costed bid.')
            for(const a of r.actions){
                const line=node('div','');line.className='action-row'
                line.append(node('b',a.owner),node('span',a.need+' · '+amount(a.quantity)+' '+a.unit+'. '+a.response))
                box.append(line)
            }
            if(r.services_short.length){
                note('Reconcile these service estimates with actual requests before procurement. Without dated counts the model allocates assumed hours across care activities.')
                table(['Public service','Missing units','Unit'],r.services_short.map(v=>[v.name,v.missing,v.unit]))
            }
        }else if(tab===1){
            note('Monthly IQD per resident, adjusted to 2024 prices. The basic order and direct services stand apart from variable payments and optional requests.')
            compare([['Basic domestic order','basic_iqd'],['Direct services','services_iqd'],['Common dividend','dividend_iqd'],['Additional requested','requested_iqd'],['Additional delivered','extra_iqd']])
            compare([['Annual purchases · USD per person','purchases_usd'],['Paid hours per resident · diagnostic','paid_hours_per_resident'],['Homes missing in December','homes_missing'],['Basic misses · months','basic_misses'],['Wider misses · months','wider_misses'],['Domestic physical minimum missed · months','local_quantity_misses'],['December worker claims unpaid · million IQD','worker_unpaid_iqd_m']])
            note('Categories without a physical standard in December — '+(r.missing_standards.join(', ')||'none')+'. Access to the separate public services still needs local evidence.')
        }else if(tab===2){
            const shortYears=t=>t.years.filter(y=>y.unstaffed_output_m>1e-6).length
            note('Years with output lost to staffing gaps, 2027–2050 · '+shortYears(book.trials[0])+' under starting rules and '+shortYears(trial)+' with this response. If the ordinary allocation already meets the bid, a second tender buys nothing extra.')
            compare([['Output lost to staffing gaps · $m','unstaffed_output_m'],['AI and robotics · billion IQD local','technology_local_bn'],['AI and robotics · $m imported','technology_fx_m'],['Hours saved against reference workload','task_hours_saved'],['Foreign costs avoided after inputs · $m','avoided_m'],['Non-crude receipts · $m','exports_m'],['Net non-crude FX · $m','net_exports_m'],['Total imports · $m','imports_m']])
            table(['Iraqi tenders · $m','Quoted','Local awards','Imported inputs','Net FX saved'],r.channels.map(v=>[v.channel,v.invoice_m,v.local_awards_m,v.raw_m+v.advanced_m,v.avoided_fx_m]))
            note('Forward orders with supporting records · '+amount(r.supported_usd)+' USD. Lines with repeat receipts in the evidence file · '+r.repeat_records+'. Compare the full customer pipeline under Export evidence. Simulated sales below include assumed buyers.')
            table(['Product · $m','Commissioned','Receipts','Uncollected','Net FX'],r.products.map(v=>[v.product,v.commissioned_m,v.receipts_m,v.uncollected_m,v.net_m]))
        }else if(tab===3){
            compare([['Capital · billion IQD local','capital_local_bn'],['Capital · $m imported','capital_fx_m'],['Site requests · $m','sites_requested_m'],['Site awards · $m','sites_paid_m'],['Unfunded basic inputs · $m','unfunded_inputs_m'],['Equipment draws · $m','equipment_m'],['Emergency draws · $m','emergency_m'],['December bridge principal · $m','debt_m'],['December overdue service · $m','overdue_m'],['December Treasury arrears · million IQD','treasury_arrears_iqd_m'],['December usable FX · $m','fx_m']])
            compare([['Project operating imports · $m','programme_operations_m'],['Project upkeep deferred · $m','deferred_upkeep_m'],['Months with unpaid bills','arrears_months']])
            note('Overdue service can include unpaid principal. Do not add it to debt. The post-2050 schedule assumes immediate clearance of existing arrears. It does not establish repayment capacity.')
            const future=trial.closing_schedule.if_arrears_paid
            if(future.length)table(['Draw','Purpose','Next due','Maturity','Principal · $m','Interest · $m'],future.map(v=>[v.draw_month,v.purpose,v.first_remaining,v.maturity,v.principal_m,v.interest_m]))
            else note('No additional scheduled bridge principal after 2050 if all past-due amounts clear.')
        }else if(tab===4){
            note('Since 2027 · '+r.improved+' improved, '+r.unchanged+' unchanged, '+r.declined+' worsened. Read each measure separately. Changes in paid work cannot establish personal choice, and income cannot establish happiness.')
            table(['Measure','Unit','2027','Starting rules this year','Selected this year'],r.indicators.map(v=>[v.measure,v.unit,v.opening,base.indicators.find(b=>b.measure===v.measure)?.value,v.value]))
            note('Partners delivering joint services · '+r.joint_partners+'. For measured satisfaction and control over personal time, open Local records. Missing reports stay unknown.')
        }else{
            const a=book.register
            note('Reported inputs · '+a.area_ids.length+' areas in the model. Unknown outcomes remain separate from measured shortages. Only complete area returns with the same definition produce a national rate.')
            const o=a.outcomes.filter(v=>v.year===year)
            if(o.length)table(['Measure','Definition','Areas','Reached','Missed','Unknown','National %'],o.map(v=>[v.measure,v.definition,v.areas,v.reached,v.missed,v.unknown,v.national_pct]))
            else note('No local outcome returns this year. Happiness, freedom and personal access remain unknown.')
            const assets=a.stock.filter(v=>v.year===year)
            if(assets.length)table(['Area','Category','Last reported stage','Quantity','Unit'],assets.map(v=>[v.area,v.category,v.stage,v.quantity,v.unit]))
            else note('No dated asset observations for this year. A missing return says nothing about what exists.')
            const app=a.appraisal
            if(app.projects.length)table(['All projects','Owner','Due YYYYMM','Required','Accepted by due date','Unit','Next check'],app.projects.map(v=>[v.id,v.owner,String(v.due),v.required,v.accepted,v.unit,v.status]))
            if(app.payments.length)table(['Source · all dates','YYYYMM','Due · IQD m','Due · USD m','Balance · IQD m','Balance · USD m'],app.payments.map(v=>[v.source_id,String(v.date),v.iqd_due_m,v.usd_due_m,v.iqd_close_m,v.usd_close_m]))
            note('Project funding is checked separately. No submitted asset or invoice creates government revenue, national capacity or foreign currency.')
        }
        text('trial-evidence','December · '+r.areas_short+' areas short on the financial test. '+r.unknown_access+' areas missing quality or waiting-time records. Verified individual access remains unestablished.')
    }
    function render(){
        toggles.forEach((b,i)=>b.textContent=label(1<<i))
        const body=el('trial-table')
        body.replaceChildren()
        let fewest=288,clearCount=0
        for(const t of book.trials){
            const m=t.measures,row=body.insertRow(),b=node('button',label(t.code))
            fewest=Math.min(fewest,m.missed)
            if(!m.missed&&!m.wider&&!m.arrears_months)clearCount++
            b.type='button';b.onclick=()=>{
                code=t.code;detail()
                el('response-list').open=false
                el('response-list').querySelector('summary').focus({preventScroll:true})
                el('response-switches').scrollIntoView({block:'start'})
            }
            row.insertCell().append(b)
            for(const v of [m.missed,m.wider,m.arrears_months,m.emergency_m,m.debt_left_m,t.displaced_by.length?'Outperformed':'Trade-off'])row.insertCell().textContent=amount(v)
        }
        el('response-list').open=false
        text('response-summary',clearCount+' of 16 pass all three tests · Fewest basic misses '+fewest+' months')
        el('response-output').hidden=false
        el('save-response').disabled=el('response-csv').disabled=false
        detail()
    }
    el('response-template').onclick=()=>save(empty(),'iraq-decision-register')
    el('response-file').onchange=async e=>{
        const file=e.target.files?.[0]
        if(!file)return
        const token=++version
        clear()
        register=null
        try{
            const v=JSON.parse(await file.text())
            if(token!==version)return
            if(!v||typeof v!=='object'||Array.isArray(v))throw Error('Expected a register object.')
            register=v;text('register-status','Loaded '+file.name+'. Compare to validate. A download includes the register.')
        }catch(err){if(token===version)text('register-status','File rejected. '+err.message)}
    }
    el('clear-response').onclick=()=>{
        version++;register=null;el('response-file').value='';text('register-status','');clear()
    }
    el('save-response').onclick=()=>save({register,comparison:book},'iraq-decisions-'+book.plan)
    el('response-csv').onclick=()=>{
        const a=node('a','')
        a.href=URL.createObjectURL(new Blob([decisionYearsCsv(book)],{type:'text/csv;charset=utf-8'}))
        a.download='iraq-decisions-'+book.plan+'-'+book.stress+'.csv'
        a.click()
        setTimeout(()=>URL.revokeObjectURL(a.href),5000)
    }
    el('stop-response').onclick=()=>clear('Comparison stopped.')
    el('run-response').onclick=()=>{
        clear('Replaying 16 national policies on this device…')
        try{
            const grid=result.grid,id=result.score.id
            const study={stress:risks[risk][0],register:register??{rules:grid.economy.response??{}}}
            if(compareContinuity)study.continuity=alternatives()
            workerUrl=URL.createObjectURL(new Blob([workerScript],{type:'text/javascript'}))
            const w=worker=new Worker(workerUrl)
            el('run-response').disabled=true;el('stop-response').hidden=false
            w.onerror=e=>{if(worker===w)clear('Comparison stopped. '+e.message)}
            w.onmessage=({data})=>{
                if(worker!==w)return
                if(data.error)return clear('Comparison rejected. '+data.error)
                book=data.decisions;code=book.continuity?15:0;tab=0;pressed(views,0)
                stop('Plan '+id+' · '+risks[risk][1]+' · '+(risk===2||risk===3||study.register.rules?.releases?.length===0?'Both bridge facilities are closed.':study.register.rules?.releases==null?'Credit follows the plan’s assumptions.':'Credit draws require dated releases.'))
                render()
            }
            w.postMessage({files,grid,decision:{id,study}})
        }catch(err){clear(err.message)}
    }
    el('apply-response').onclick=()=>{
        const choice=book.trials[code],grid=choice.grid
        el('test').value=0
        el('demand').value=grid.economy.new_orders_factor
        el('price').value=grid.economy.imported_price
        el('grid').value=JSON.stringify(grid,null,2)
        solve()
        if(result)text('response-note','Applied '+label(code)+' across the national planner. Reset restores the opening assumptions.')
    }
    return {
        draw(y){
            year=y.year
            if(original!==result){original=result;clear();risk=0;pressed(picks,0);text('risk-note',risks[0][2])}
            if(book)detail()
        },
        reset(){
            el('clear-response').click()
            modes[0].click()
            el('continuity').querySelectorAll('input').forEach(b=>{
                if(b.type==='checkbox')b.checked=false
                else b.value=b.defaultValue
            })
        }
    }
}
