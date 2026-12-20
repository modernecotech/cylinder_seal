// Each chapter points at existing solver views. Navigation never replays a plan.
function setupNavigation(){
    const groups=[
        ['Households','What can a family rely on?', 'M2 11 12 3l10 8M5 9v12h14V9M9 21v-7h6v7',[
            ['resident-gains','Income & dividends','basic order dinar spending wages family additional orders savings'],
            ['daily','Daily life','basics per person access income goods choice'],
            ['employment','Employment transition','current employees work job earnings automation bridge support wages currency'],
            ['households','Household budgets','purchasing power expenses basket prices public finances'],
            ['goods-panel','Essential goods','food clothing medicine delivery essentials supplies'],
            ['development','Housing & health','education learning development HDI homes school care']
        ]],
        ['Maps & transport','Which places benefit, what connects them and where are the gaps?', 'M6 17V6Q6 3 12 3t6 3v11q0 2-2 2H8q-2 0-2-2ZM6 12h12M6 7h12M9 15v.1M15 15v.1M6 22l3-3m9 3-3-3',[
            ['infrastructure','Infrastructure map','people industry society environment water heat ecology schools clinics hospitals housing suppliers factories corridors tourism rail solar climate desert digital energy capacity investment construction freight food access public services all areas map districts'],
            ['city-networks','City networks','railway trains city map transport passenger travel time safety datacentre EcoCollect computing recycling industry 139'],
            ['public-transport','Public transport','tram bus metro stations train timetable vehicles service imports'],
            ['regions','Regional access','map governorate area local provision foreign currency']
        ]],
        ['Travel & hospitality','What would it take to host visitors across Iraq?', 'M5 22V5q7-6 14 0v17M2 22h20M9 22v-9q3-4 6 0v9M9 7h.1M15 7h.1',[
            ['visitors','Destinations','tourism travel heritage map markets marshes pilgrimage festivals mountain diaspora trips cities entertainment'],
            ['visitor-build','Hotels & logistics','rooms food catering staffing electricity water transfer capacity funding connections bookings peak'],
            ['visitor-money','Visitor spending','guest nights receipts tickets net fx revenue tourism yearly cash flow']
        ]],
        ['New industries','Which new businesses could grow from Iraqi experience at home and abroad?', 'M9 18h6M10 22h4M8 15Q1 6 12 2q11 4 4 13M12 15V9m-3 2 3 2 3-2',[
            ['new-industries','Industry ideas','pilots solar robot cooling heat palm panels museum games water testing satellite space engineering'],
            ['diaspora','Diaspora & skills','mentors overseas cost learning innovation knowledge transfer training export trials']
        ]],
        ['Industry & AI','How can Iraqi producers do more with fewer resources?', 'M3 21V10l6 3V9l6 4 1-10h4l1 18H3ZM7 17v1m4-1v1m4-1v1',[
            ['work-panel','AI & robotics','jobs paid hours free time automation productivity artificial intelligence'],
            ['world-standards','Fashion & beauty','clothing clothes garments knitwear perfume perfumery makeup cosmetics lipstick fragrance productivity world leaders international standards factory automation benchmarks Iraq'],
            ['suppliers','Local suppliers','machines equipment tools workshops new businesses enterprise common share'],
            ['skills','Skills & training','workers education human capital workforce specialists'],
            ['materials','Processing & contracts','raw materials local processors public partnerships']
        ]],
        ['Energy & water','What needs to be built and paid for?', 'm13 2-9 12h7l-1 8 10-12h-8l1-8Z',[
            ['utility-panel','Power & water','electricity demand irrigation environment grid'],
            ['project-check','Power projects','power station funding evidence sites construction']
        ]],
        ['Trade & culture','What could Iraq make, exchange and earn abroad?', 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM2 12h20M12 2q-10 10 0 20 10-10 0-20Z',[
            ['import-replacement','Imports & local goods','trucks tractors agricultural equipment car replacement tariffs domestic suppliers trade balance machinery CBI local digital IQD'],
            ['international','International relations','partners neighbouring countries cooperation diplomacy programmes exchanges'],
            ['freight','Freight & transit','transport shipping services logistics ports'],
            ['exporter','Export earnings','wages foreign currency fx payments'],
            ['buyers','Commercial offers','trade markets overseas prices competition orders'],
            ['customer-evidence','Buyer evidence','customers trials demand data register']
        ]],
        ['Plan builder','Which choices change the outcome?', 'M3 21h18M6 17v-6h3v6zm6 0V4h3v13zm6 0V8h3v9z',[
            ['open-plans','Compare plans','design scenario simulations change create experiment choices product activity'],
            ['government','Government roadmap','cabinet first 100 days delivery steps annual budget real results targets progress implementation evidence finance government action'],
            ['change-one','Change one assumption','compare assumption scenario test share oil exports automation population'],
            ['basis-check','Evidence & assumptions','observed funded contracted modelled assumed evidence status'],
            ['assumptions','Assumptions','edit inputs policy settings cost plan baseline reference'],
            ['population','Population','demographics people growth paths'],
            ['comparison','Stress tests','compare million policies 1048576 search'],
            ['accounts','Accounts','data ledgers download payment records csv audit']
        ]]
    ]
    const reasons={
        'resident-gains':'Wages, dividends and goods supplied through orders give residents different kinds of security.',
        daily:'A family without wages still needs a way to obtain essentials.',
        employment:'A worker can lose pay before a new machine starts delivering benefits.',
        households:'A higher income can buy less if local prices rise faster.',
        'goods-panel':'A paid order is useful only if the goods people need are available.',
        development:'More housing starts help residents only when homes become usable.',
        infrastructure:'A national total can conceal shortages in a particular area.',
        'city-networks':'A new line needs power, vehicles and stations before people can use it.',
        'public-transport':'Transport improves access when people can reach services at an affordable fare.',
        regions:'A delivery in one area cannot establish access in another.',
        visitors:'A trip can support several Iraqi businesses. Counting the visitor once avoids inflating demand.',
        'visitor-build':'Rooms, staffing and local utilities must be ready when visitors arrive.',
        'visitor-money':'Foreign receipts also pay for imported equipment and supplies.',
        'new-industries':'A good idea still needs a producer and a paying customer.',
        diaspora:'A visiting specialist can help build a team that stays in Iraq.',
        'work-panel':'Hours saved on a task can become leisure, lost pay or time for other work.',
        'world-standards':'An Iraqi producer has to compete on delivered price, quality and service.',
        suppliers:'A local order can build skills and reduce the cost of future imports.',
        skills:'Training takes time. A shortage today can delay production for years.',
        materials:'Local processing may save foreign currency after equipment and inputs are paid for.',
        'utility-panel':'Homes, farms and factories depend on the same power and water systems.',
        'project-check':'A proposed power station cannot supply a factory until it is connected.',
        'import-replacement':'Making the finished product in Iraq can still require imported parts.',
        international:'Mutual benefits depend on what each partner actually delivers.',
        freight:'Transit can support Iraqi repair, assembly and logistics businesses.',
        exporter:'Only foreign earnings left after external costs can pay for other imports.',
        buyers:'A market opportunity has to become a competitive offer and a paid order.',
        'customer-evidence':'A buyer enquiry gives a producer less certainty than a paid repeat order.',
        'open-plans':'Changes that work alone can compete for the same resources when combined.',
        government:'Before committing money, check who can deliver, when capacity opens and which evidence is missing.',
        'change-one':'Holding other inputs steady helps explain which choice changed the outcome.',
        'basis-check':'An assumption about future demand is weaker evidence than an invoice and a payment.',
        assumptions:'The opening inputs shape every later result.',
        population:'Total spending can rise simply because there are more people.',
        comparison:'A policy that works in one future may fail under different conditions.',
        accounts:'Following both sides of a payment helps detect missing or repeated amounts.'
    }
    for(const menu of document.querySelectorAll('.reader-jump')){
        menu.ontoggle=()=>{
            if(!menu.open)return
            const root=menu.id==='overview-jump'?el('overview'):el('frame')
            const targets=[...root.querySelectorAll('[data-page]:not([hidden]) :is(h2,h3)')]
                .filter(h=>h.getClientRects().length&&h.textContent.trim()&&!h.closest('dialog'))
            const links=targets.map(h=>{
                const button=document.createElement('button')
                button.type='button'
                button.textContent=h.innerText
                button.onclick=()=>{
                    menu.open=false
                    h.tabIndex=-1
                    h.focus({preventScroll:true})
                    h.scrollIntoView({block:'start'})
                }
                return button
            })
            menu.querySelector('div').replaceChildren(...links)
        }
    }
    const icon=path=>'<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.65" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>'
    const groupsByPage=new Map()
    const index=el('topic-index'),field=el('topic-query')
    const link=(id,label)=>{
        const a=document.createElement('a')
        a.href='#'+id
        a.textContent=label
        return a
    }
    function showTopics(){
        field.value=''
        filter()
        index.showModal()
        field.focus()
    }
    function filter(){
        let hits=0
        const words=field.value.trim().toLowerCase().split(/\s+/)
        for(const group of el('topic-list').children){
            let found=0
            for(const a of group.querySelectorAll('a')){
                a.hidden=!words.every(q=>a.dataset.search.includes(q))
                if(!a.hidden)found++
            }
            group.hidden=!found
            hits+=found
        }
        el('no-matches').hidden=!!hits
    }
    for(const group of groups){
        const [title,,path,items]=group
        const tile=link(items[0][0],title)
        tile.innerHTML=icon(path)+'<span>'+title+'</span>'
        el('pathways').append(tile)
        const column=document.createElement('div')
        const h=document.createElement('h3')
        h.textContent=title
        column.append(h)
        for(const [id,label,terms] of items){
            groupsByPage.set(id,group)
            const a=link(id,label)
            a.dataset.search=[title,label,terms].join(' ').toLowerCase()
            column.append(a)
        }
        el('topic-list').append(column)
    }
    field.oninput=filter
    field.onkeydown=ev=>{
        if(ev.key==='Enter'){
            const entry=index.querySelector('a:not([hidden])')
            if(entry){ev.preventDefault();entry.click()}
        }
    }
    el('topics-button').onclick=el('all-topics').onclick=showTopics
    el('close-topics').onclick=()=>index.close()
    index.onclick=ev=>{if(ev.target===index)index.close()}
    const pages=Array.from(document.querySelectorAll('[data-page]'))
    const routeList=groups.flatMap(g=>g[3])
    // Each step has a stable URL. Guides only change the view, never the inputs.
    const tours=[
        ['life','For residents','Where does my income come from?',[
            ['daily','Start with the two amounts shared by everyone. Try 2027 and compare with the year you chose.'],
            ['households','Check how much the household basket costs. Compare income, purchases and savings before deciding whether families are better off.'],
            ['goods-panel','Look for essentials that were actually supplied. A funded order alone cannot tell you whether a family received everything it needed.'],
            ['development','Check the housing shortage and the delivery of education and health services. Which improvements still need local evidence?']
        ]],
        ['work','For workers and families','What happens when paid work changes?',[
            ['employment','Start with what everyone receives, including people who have never had paid work.'],
            ['employment','When tasks change, compare the paid workload with the hours saved.'],
            ['employment','Trace protection for lost pay from contributions to claims and unpaid balances.'],
            ['employment','Follow foreign earnings into retained currency or a voluntary exchange for dinars.']
        ]],
        ['visit','For destination planners','What can one trip make possible?',[
            ['visitors','Pick a circuit on the map. Follow one main reason for travelling through every account. A trip can include many stops.'],
            ['visitor-build','Check rooms, seasonal availability and service needs. Try investing earlier and see what changes across Iraq.'],
            ['visitor-money','Trace one receipt through five suppliers. Compare annual FX after construction with the full 24 years.'],
            ['new-industries','Pick one supplier idea. Test its price, required capital and route to a first overseas contract.']
        ]],
        ['invent','For founders abroad','How could I build an industry in Iraq?',[
            ['new-industries','Choose a local problem you know how to solve. Test a first offer, then check the skills and capital it needs.'],
            ['diaspora','Select Build the teams. Compare with Without mentors. Check collected sales and FX after costs.'],
            ['skills','Look for missing instructors, infrastructure and paid places. A proposal needs trained Iraqi successors.'],
            ['customer-evidence','Inspect the customer record for the proposed product. Check reported trials and repeat payments separately.']
        ]],
        ['delivery','For decision makers','Can cities deliver the promised services?',[
            ['city-networks','Try the 139-city plan and move the year forward. Compare funded track, open lines and places on trains. Journey savings depend on the assumptions you enter.'],
            ['public-transport','Compare the transport offered with reported access. Look for the evidence that residents can reach a school, clinic or market.'],
            ['project-check','See how much electricity depends on proposed projects. Test what changes when only documented power projects can qualify.'],
            ['population','Compare the same plan with fewer or more residents. Read the total purchases and homes needed alongside the per-person figures.']
        ]],
        ['produce','For producers','What could Iraq make and sell?',[
            ['import-replacement','Choose a product. Test how much of the order an Iraqi supplier could win and how much foreign currency it would still need.'],
            ['work-panel','Compare the cost of automation with the tasks it can perform. Time saved on a task does not measure a person’s leisure.'],
            ['skills','Check which orders need qualified specialists. Look at what the plan pays for training and how long it takes.'],
            ['customer-evidence','Choose a product and follow the buyer. Look for collected trials and repeat orders before relying on export receipts.']
        ]]
    ]
    const steps=new Map()
    const guideMenu=el('tour-index')
    for(const [key,audience,goal,stops] of tours){
        const start=link('guide-'+key+'-1',goal)
        const role=document.createElement('strong')
        role.textContent=audience+' · '+stops.length+' steps'
        start.prepend(role)
        el('tour-list').append(start)
        stops.forEach(([page,prompt],i)=>{
            const step=n=>'guide-'+key+'-'+n
            steps.set(step(i+1),{page,prompt,key,index:i,position:audience+' · '+(i+1)+' of '+stops.length,
                back:i?[step(i),'Previous']:['planner','Overview'],
                next:i===stops.length-1?['planner','Finish tour']:[step(i+2),key==='work'?'Next':routeList.find(([id])=>id===stops[i+1][0])[1]]})
        })
    }
    el('choose-tour').onclick=()=>guideMenu.showModal()
    el('close-tours').onclick=()=>guideMenu.close()
    guideMenu.onclick=event=>{if(event.target===guideMenu)guideMenu.close()}
    const mapLinks=['map-people','map-industry','map-society','map-environment']
    const ledgerLinks={'transition-support':'transition support','personal-fx':'personal fx','resident-provision':'resident provision'}
    const guide={ idea:'planner','package-detail':'planner','current-needs':'planner','public-finance':'households',...Object.fromEntries(Object.keys(ledgerLinks).map(k=>[k,'accounts'])), ...Object.fromEntries(mapLinks.map(k=>[k,'infrastructure'])), 'national-growth':'planner','national-outcomes':'planner','family-orders':'resident-gains',
        'net-view-systems':'city-networks','net-view-industry':'city-networks','net-view-cities':'city-networks',
        'import-evidence':'import-replacement','import-products':'import-replacement','import-cars':'import-replacement','import-invoices':'import-replacement','add-activity':'open-plans',
        settings:'assumptions','industrial-options':'assumptions'}
    function locate(){
        const [target,params]=location.hash.slice(1).split('?')
        const step=steps.get(target)
        const page=step?.page??(Object.hasOwn(guide,target)?guide[target]:groupsByPage.has(target)?target:'planner')
        if(guideMenu.open)guideMenu.close()
        el('guide-step').hidden=!step
        el('siblings').hidden=el('question').hidden=!!step
        const home=page==='planner'
        el('overview-jump').open=el('topic-jump').open=false
        if(index.open)index.close()
        for(const box of pages)box.hidden=box.dataset.page!==page
        el('intro').hidden=!home
        el('trail').hidden=el('continue').hidden=home
        for(const a of document.querySelectorAll('#mast a:not(.wordmark),#topic-list a,#edit-plan')){
            if(a.hash==='#'+page)a.setAttribute('aria-current','page')
            else a.removeAttribute('aria-current')
        }
        if(!home){
            const [title,question,,items]=groupsByPage.get(page)
            const idx=routeList.findIndex(([id])=>id===page)
            el('trail-section').textContent=title
            el('subject').textContent=routeList[idx][1]
            el('question').textContent=question
            el('topic-purpose').textContent=reasons[page]
            el('topic-jump').hidden=!pages.some(box=>box.dataset.page===page&&box.querySelectorAll('h2,h3').length>1)
            el('siblings').replaceChildren(...items.map(([id,label])=>{
                const a=link(id,label)
                if(id===page)a.setAttribute('aria-current','page')
                return a
            }))
            const prev=step?.back??routeList[idx-1]??['planner','Overview']
            const next=step?.next??routeList[idx+1]??['planner','Overview']
            if(step){
                el('step-position').textContent=step.position
                el('step-prompt').textContent=step.prompt
                el('guide-nav').replaceChildren(link(prev[0],'← Back'),link(page,'Leave tour'),link(next[0],next[1]+' →'))
            }
            el('continue').replaceChildren(link(prev[0],'← '+prev[1]),link(next[0],next[1]+' →'))
        }
        const tab={'import-evidence':'view-evidence','import-products':'view-products','import-cars':'view-cars','import-invoices':'view-invoices'}[target]
        if(!home)readingStatus(page,Number(el('year').value))
        if(result&&Object.hasOwn(ledgerLinks,target)){
            const ledger=el('ledger')
            ledger.selectedIndex=[...ledger.options].findIndex(o=>o.textContent===ledgerLinks[target])
            ledger.dispatchEvent(new Event('input'))
            ledger.dispatchEvent(new Event('change',{bubbles:true}))
        }
        welcome.route(page,step,target,params)
        if(page==='infrastructure')infrastructure.draw(mapLinks.indexOf(target))
        if(page==='city-networks')el(target.startsWith('net-view-')?target:'net-view-cities').click()
        if(page==='import-replacement')el(typeof tab==='string'?tab:'view-local').click()
        if(target==='add-activity')el(target).open=true
        el(home?'planner':'subject').focus({preventScroll:true})
        if(['idea','package-detail','current-needs','public-finance','national-growth','national-outcomes','family-orders','add-activity','industrial-options'].includes(target)){
            el(target).scrollIntoView({block:'start'})
        }else window.scrollTo(0,0)
    }
    function go(id){
        if(location.hash==='#'+id)locate()
        else location.hash=id
    }
    const scope={
        households:'National accounts and separate household budgets',
        development:'All Iraq · Costs in 2024 USD',
        regions:'Annual regional estimates · 2024 USD',
        visitors:'Annual trips and receipts · 2024 USD',
        'visitor-build':'Annual capacity and costs · 2024 prices',
        'visitor-money':'Annual receipts · 2024 prices unless marked cumulative',
        'new-industries':'Proposed offers · Prices and costs in 2024 USD',
        diaspora:'Annual programme results · 2024 USD',
        'work-panel':'All Iraq · Annual purchases at 2024 prices',
        suppliers:'All Iraq · Annual amounts at 2024 prices',
        'utility-panel':'All Iraq · Annual totals unless marked monthly',
        'project-check':'National project budgets · Annual amounts at 2024 prices',
        international:'Annual programme results at 2024 prices unless marked cumulative',
        buyers:'Assumed markets · Annual results at 2024 prices',
        population:'All Iraq · Annual purchases and receipts at 2024 prices',
        'public-transport':'Annual service and investment at 2024 prices'
    }
    function readingStatus(page,year){
        const label=scope[page]
        const editing=['assumptions','open-plans','basis-check','customer-evidence','change-one'].includes(page)
        el('reading-status').textContent=label?'Modelled · '+year+' · '+label:
            editing?'Assumptions and evidence · Check the source of each claim':
            'Modelled results · Check sources for observed figures'
    }
    function update(year){
        const page=pages.find(box=>!box.hidden)?.dataset.page
        if(page&&page!=='planner')readingStatus(page,year)
        el('headline-year').textContent=year
        el('earlier').disabled=year<=2027
        el('later').disabled=year>=2050
        const id=result.score.id
        const custom=JSON.stringify(result.grid)!==JSON.stringify(data.grid)
        el('scenario-name').textContent='About this simulation'
        el('edit-plan').querySelector('span').textContent=custom?'Edited inputs':'Assumptions'
        el('edit-plan').title=el('plan-description').textContent
        el('edit-plan').setAttribute('aria-label',custom?'Edit custom assumptions':'Edit plan assumptions')
        el('edit-plan').classList.toggle('custom',custom||![data.reference,data.reference-31].includes(id))
    }
    for(const [key,step] of [['earlier',-1],['later',1]])el(key).onclick=()=>{
        if(!result)return
        el('year').value=Number(el('year').value)+step
        draw()
    }
    for(const [key,id] of [['outcomes','national-outcomes'],['income','resident-gains'],['relations','international']]){
        el('view-'+key).onclick=()=>go(id)
    }
    function start(){
        if('scrollRestoration' in history) history.scrollRestoration='manual'
        window.addEventListener('hashchange',locate)
        document.addEventListener('click',e=>{
            const a=e.target.closest('a[href^="#"]')
            if(!a||e.defaultPrevented||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return
            e.preventDefault()
            go(a.hash.slice(1))
        })
        locate()
    }
    return {start,update,go}
}
