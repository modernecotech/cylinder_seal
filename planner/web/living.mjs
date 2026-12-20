// One scope for both sets of money figures. Rescale the same settled rows
// using each year's population. This presentation does not issue any IQD.
function livingReader(){
    let national=false,prior=false,filter='gap',selected
    const text=(id,v)=>{el(id).textContent=v}
    const press=(id,selected)=>el(id).setAttribute('aria-pressed',String(selected))
    const from=year=>prior?Math.max(2027,year-1):2027
    const years=year=>year===2027?'2027 · Opening year':from(year)+' → '+year
    const choose=(id,action)=>{el(id).onclick=()=>{action();if(result)draw()}}
    for(const id of ['per-resident','service-rate'])choose(id,()=>{national=false})
    for(const id of ['all-iraq','service-total'])choose(id,()=>{national=true})
    for(const id of ['from-opening','outcome-start'])choose(id,()=>{prior=false})
    for(const id of ['from-prior','outcome-prior'])choose(id,()=>{prior=true})
    for(const key of ['gap','lower','change','all'])el('service-'+key).onclick=()=>{filter=key;serviceList(selected)}
    const describe=(n,unit='')=>fmt(n)==='0'?'unchanged':fmt(Math.abs(n))+unit+(n>0?' more':' less')
    const delta=(v,d=0)=>fmt(v,d)==='0'?'0':(v>0?'+':'')+fmt(v,d)
    function fraction(filled,total){
        if(total<=0)return 'No requests'
        const shown=fmt(100*filled/total,1)
        if(+shown===100&&filled+Math.max(1,total)*1e-12<total)return '>99.9%'
        return +shown===0&&filled>0?'<0.1%':shown+'%'
    }
    function card(target,title,value,sub){
        const link=document.createElement('a')
        link.href='#'+target
        for(const [tag,label] of [['span',title],['strong',value],['small',sub]]){
            const node=document.createElement(tag)
            node.textContent=label
            link.append(node)
        }
        return link
    }
    function drawReadings(y,p,verified,areas,supported){
        selected=y
        const year=y.year,first=from(year),opening=first===year
        const old=result.progress[first-2027],then=result.years[first-2027]
        for(const id of ['from-opening','outcome-start'])press(id,!prior)
        for(const id of ['from-prior','outcome-prior']){
            press(id,prior)
            el(id).disabled=opening
        }
        press('all-iraq',national)
        press('per-resident',!national)
        text('living-period','Modelled · '+years(year)+' · '+fmt(y.residents_m*1e6)+' residents in '+year+'. '+(opening?'Move the year forward to compare.':'Changes use unrounded values.'))
        const houseUnit=national?'All Iraq · Annual total · Billion IQD':'Per resident · Monthly average · IQD'
        const tradeUnit=national?'All Iraq · Annual total · Million USD':'Per resident · Annual average · USD'
        text('house-unit',year+' · '+houseUnit+' at 2024 prices')
        text('trade-unit',year+' · '+tradeUnit+' at 2024 prices')
        const homeScale=annual=>national?annual.residents_m*12/1000:1
        const tradeScale=annual=>national?1000:1000/annual.residents_m
        const money=(title,a,b,link,unit)=>card(link,title,fmt(b)+' '+unit,opening?'Opening value':first+' · '+fmt(a)+'\nChange '+delta(b-a))
        el('headline-results').replaceChildren(...[
            ['Basic order','real_basic_iqd','package-detail'],
            ['Direct services at cost','real_service_iqd','current-needs'],
            ['Dividend','real_dividend_iqd','resident-gains'],
            ['Additional orders supplied','real_extra_iqd','family-orders']
        ].map(([title,key,link])=>money(title,old[key]*homeScale(then),p[key]*homeScale(y),link,national?'bn IQD':'IQD')))
        text('request-unit',year+' · '+houseUnit+' at 2024 prices')
        el('request-rows').innerHTML=[['Requested',p.real_request_iqd],['Supplied',p.real_extra_iqd],['Unfilled',p.real_unfilled_iqd]]
            .map(([name,value])=>moneyRow(name,fmt(value*homeScale(y))+(national?' bn IQD':' IQD'))).join('')
        const move=(key)=>describe(p[key]*homeScale(y)-old[key]*homeScale(then),national?' billion IQD':' IQD')
        text('living-change',(opening?'':('Basic order and services together · '+move('real_package_iqd')+' since '+first+'. '))+
            'Additional orders show goods and services supplied beyond the basics. Only the dividend is a cash payment.')
        const accounts=yr=>result.national_accounts.find(a=>a.year===yr)
        const before=accounts(first),now=accounts(year)
        el('headline-trade').replaceChildren(...[
            ['Domestic value for use in Iraq','domestic_value_bn','suppliers'],
            ['Of which, local household purchases','local_household_bn','households'],
            ['Gross non-crude exports','exports_bn','customer-evidence'],
            ['Net after inputs and selling costs','net_non_crude_bn','exporter']
        ].map(([title,key,link])=>money(title,before[key]*tradeScale(then),now[key]*tradeScale(y),link,national?'m USD':'USD')))
        text('trade-basis',(national?'These are the country’s totals.':'These are national flows divided by the population in each year. Residents do not receive these amounts as income.')+
            ' Local purchases are part of domestic value. Net export receipts deduct imported inputs and selling costs from gross receipts. Export demand is assumed. '+(supported>0?'Inspect the recorded portion in Buyer evidence.':'No supported forward orders are on file for this year.'))
        text('needs-year','How much of '+year+' demand is met?')
        el('needs-overview').replaceChildren(
            card('goods-panel','Basic orders funded',12-y.short_months+' of 12 months','National funding test'),
            card('development','Adequate homes',fraction(p.homes_required-y.housing_gap,p.homes_required),fmt(y.housing_gap)+' homes short'),
            card('current-needs','Public service orders',p.fulfilled_services+' of '+p.active_services,'Active lines filled in full'),
            card('family-orders','Additional orders',fraction(p.real_extra_iqd,p.real_request_iqd),'Share of requested value supplied'))
        text('needs-note','Across Iraq · '+y.provision_gaps+' months with wider provision gaps. Physical access verified in '+verified+' of '+areas+' areas in December. An order filled nationally cannot establish local access.')
        breakdown(y,p,old)
        serviceList(y)
    }
    function breakdown(y,p,old){
        const open=p.year===old.year
        text('package-title','Why the basic order changes · '+years(y.year))
        const grid=el('provision-math')
        grid.replaceChildren()
        const cells=(items,kind)=>{
            const row=document.createElement('div')
            row.className=kind
            for(const item of items){
                const cell=document.createElement('span')
                cell.textContent=item
                row.append(cell)
            }
            grid.append(row)
        }
        cells(['How the order is calculated',...(open?[]:[old.year]),p.year,...(open?[]:['Change'])],'calc-heading')
        function line(label,key,kind='',sign=1){
            const a=sign*old[key],b=sign*p[key]
            cells([label,...(open?[]:[fmt(a)]),fmt(b),...(open?[]:[delta(b-a)])],kind)
        }
        grid.classList.toggle('opening',open)
        line('Basket left after direct services','real_basket_iqd')
        line('Choice allowance after inflation','real_choice_iqd')
        line('Extra needed for minimum quantities','real_floor_topup_iqd')
        line('Unfilled local amount (deducted)','real_domestic_gap_iqd','',-1)
        line('Basic order supplied locally','real_basic_iqd','subtotal')
        line('Direct services at cost','real_service_iqd')
        line('Basic order and direct services','real_package_iqd','subtotal')
        const indexed=result.grid.economy.index_choice
        const explain=indexed?'The allowance tracks the monthly retail price index.':'The allowance stays at '+fmt(result.grid.economy.choice_iqd)+' nominal IQD. It buys less when prices rise.'
        text('package-note',explain+' A direct service can replace part of the order. The physical minimum can raise it again. The last line excludes wages, dividends and discretionary purchases. Imported fallback is accounted for separately.')
        for(const id of ['compare-index','try-index'])text(id,indexed?'Test fixed IQD instead →':'Test price protection →')
        const priorGap=result.years[old.year-2027].housing_gap
        const change=p.homes_required-old.homes_required
        const stock=y.adequate_homes_stock-result.years[old.year-2027].adequate_homes_stock
        const cause=open?'':' Since '+old.year+', homes required changed by '+delta(change)+' and adequate stock by '+delta(stock)+'. The shortage went from '+fmt(priorGap)+' to '+fmt(y.housing_gap)+'.'
        text('needs-title','What does Iraq need in '+y.year+'?')
        const water=totalOf(result.monthly.filter(m=>m.year===y.year),'eco_mm3')
        text('water-diagnosis','Ecological water · '+fmt(water)+' of '+fmt(p.ecological_need_mm3)+' million m³ supplied this year. The deficit counts only water needed for the environment.')
        text('needs-diagnosis','Housing · '+fmt(p.homes_required)+' homes required at the current population and household size. '+fmt(y.adequate_homes_stock)+' adequate homes available.'+cause+
            ' Public services · '+p.fulfilled_services+' of '+p.active_services+' active orders filled in full.')
    }
    function serviceList(y){
        const year=y.year,compare=from(year),opening=year===2027
        for(const key of ['gap','lower','change','all'])press('service-'+key,filter===key)
        const orders=yr=>new Map(result.public_services.filter(s=>s.year===yr&&s.ordered>0).map(s=>[s.activity,s]))
        const current=orders(year),base=orders(compare)
        const ratio=s=>s.delivered/s.ordered
        const ids=new Set([...current.keys(),...base.keys()])
        const pairs=Array.from(ids,id=>({now:current.get(id),old:base.get(id)}))
        // Whole service units per 1,000 residents keep small programmes readable.
        // Use the population in the year of the order, even when totals are shown.
        const rate=(s,k)=>Math.round(s[k]/(result.years[s.year-2027].residents_m*1000))
        const both=pairs.filter(r=>r.now&&r.old)
        const more=both.filter(r=>rate(r.now,'delivered')>rate(r.old,'delivered')).length
        const lower=({now,old})=>now&&old&&rate(now,'delivered')<rate(old,'delivered')
        const less=both.filter(lower).length
        const summary=opening?'Opening year · '+current.size+' active services.':years(year)+' · Of '+both.length+' services ordered in both years, '+more+' delivered more per 1,000 residents, '+less+' delivered less and '+(both.length-more-less)+' held steady. '+(current.size-both.length)+' began and '+(base.size-both.length)+' paused.'
        text('service-summary',summary)
        text('needs-movement',summary)
        press('service-rate',!national)
        press('service-total',national)
        const lines=pairs.filter(({now,old})=>{
            if(filter==='lower')return lower({now,old})
            if(filter==='change')return !!now!==!!old
            if(filter==='all')return !!now
            return now&&now.delivered+Math.max(1,now.ordered)*1e-12<now.ordered
        }).sort((a,b)=>(a.now?ratio(a.now):2)-(b.now?ratio(b.now):2)||(a.now??a.old).title.localeCompare((b.now??b.old).title))
        const note=filter==='lower'?'Lower delivery per 1,000 residents. Check whether orders fell or suppliers missed demand.':filter==='gap'?'Ordered services with shortfalls, lowest fulfilment first.':filter==='change'?'Services ordered in only one of the two years. A pause does not establish that the need disappeared.':'All services with orders this year, lowest fulfilment first.'
        text('service-note',years(year)+' · '+(lines.length?note:filter==='gap'?'No recorded service orders fell short. Check unmet needs outside the orders.':filter==='lower'?'No comparable services delivered less per 1,000 residents.':filter==='change'?'No changes in the set of active orders.':'No recorded service orders.'))
        // Catalogue titles may be supplied by the visitor.
        el('service-list').replaceChildren(...lines.map(({now,old})=>{
            const s=now??old,item=document.createElement('div')
            const label=document.createElement('b'),value=document.createElement('span'),detail=document.createElement('small')
            label.textContent=s.title
            value.textContent=now?fraction(now.delivered,now.ordered):'Paused'
            const show=(row,k)=>{
                const n=national?Math.round(row[k]):rate(row,k)
                return n===0&&row[k]>0?'<1':fmt(n)
            }
            const amount=row=>row.year+' · '+show(row,'delivered')+' delivered of '+show(row,'ordered')+' ordered'
            const scope=national?'All Iraq':'Per 1,000 residents'
            detail.textContent=scope+' · '+s.unit+'. '+
                (opening?amount(now):(old?amount(old):compare+' · No order')+' → '+(now?amount(now):year+' · No order'))
            item.append(label,value,detail)
            return item
        }))
    }
    return {drawReadings,from}
}
