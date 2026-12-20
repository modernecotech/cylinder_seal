// Read-only reporting over the selected Rust replay. Never use these totals to
// fund a second programme. Every field below has the same meaning in the CSV.
export function deliverySchedule(book){
    const byYear=name=>{
        const groups=new Map()
        for(const row of book[name]){
            if(!groups.has(row.year))groups.set(row.year,[])
            groups.get(row.year).push(row)
        }
        return year=>groups.get(year)||[]
    }
    const tables=Object.fromEntries(['monthly','progress','regional_provision','transition_support',
        'public_services','power_stations','construction','export_evidence','national_comparisons',
        'trade','household_deliveries','networks','visitor_routes','resident_provision','treasury'].map(k=>[k,byYear(k)]))
    const total=(rows,k)=>rows.reduce((n,r)=>n+r[k],0)
    const distinct=(rows,k)=>new Set(rows.map(r=>r[k])).size
    return book.years.map(y=>{
        const {year}=y
        const months=tables.monthly(year),p=tables.progress(year)[0],rate=months[0].rate
        const power=tables.power_stations(year)[0],sites=tables.construction(year)
        const homes=sites.find(r=>r.id==='homes'),repairs=sites.find(r=>r.id==='repairs'),local=tables.regional_provision(year)
        const awards=tables.export_evidence(year),policies=tables.national_comparisons(year)
        const labour=tables.transition_support(year),network=tables.networks(year)[0]
        const tenders=tables.trade(year),unpriced=tenders.filter(t=>!(t.unit_price>0))
        const goods=tables.household_deliveries(year),service=tables.public_services(year).filter(r=>r.ordered>0)
        const tours=tables.visitor_routes(year),dec=local.filter(r=>r.month===12)
        const documented=policies.find(r=>r.case==='project backed')
        const sum=k=>total(months,k)
        const low=months.reduce((a,b)=>a.reserves_m<=b.reserves_m?a:b)
        const peak=months.reduce((a,b)=>a.bridge_debt_m>=b.bridge_debt_m?a:b)
        return {
            plan:book.score.id,year,residents:y.residents_m*1e6,
            basic_gap_months:y.short_months,wider_gap_months:y.provision_gaps,
            basic_monthly_iqd_per_resident:p.real_basic_iqd,services_monthly_iqd_per_resident:p.real_service_iqd,
            dividend_monthly_iqd_per_resident:p.real_dividend_iqd,
            extra_requested_monthly_iqd_per_resident:p.real_request_iqd,
            extra_supplied_monthly_iqd_per_resident:p.real_extra_iqd,
            services_ordered:service.length,services_short:service.filter(r=>r.ordered-r.delivered>1e-6).length,
            areas:dec.length,areas_financially_short_dec:dec.filter(r=>!r.financial_coverage).length,
            areas_verified_dec:dec.filter(r=>r.physical_access==='verified').length,
            areas_with_wait_and_quality_dec:dec.filter(r=>r.wait_days!=null&&r.quality!=null).length,
            household_categories:distinct(goods,'category'),
            physical_minima:distinct(goods.filter(r=>r.required_units!=null&&r.delivered_units!=null),'category'),
            missing_goods_months:tables.resident_provision(year).filter(r=>r.missing_goods>0).length,
            domestic_capital_bn_iqd:y.capital_iqd_tn*1000,capital_imports_m_usd:y.capital_fx_bn*1000,
            investment_m_usd:y.investment_bn*1000,deferred_capital_m_usd:y.deferred_capital_bn*1000,
            treasury_revenue_bn_iqd:y.treasury_revenue_bn*rate,
            treasury_arrears_dec_bn_iqd:tables.treasury(year).at(-1).arrears_m*rate/1000,
            fx_open_m_usd:y.opening_fx_bn*1000,oil_m_usd:y.oil_bn*1000,
            non_crude_m_usd:y.exports_bn*1000,imports_m_usd:y.imports_bn*1000,
            net_financing_m_usd:sum('net_financing_m'),outward_income_m_usd:sum('outward_income_m'),
            foreign_returns_m_usd:sum('foreign_returns_m'),private_conversion_m_usd:sum('personal_conversion_m'),
            fx_close_m_usd:y.closing_fx_bn*1000,
            fx_low_month:low.month,fx_low_m_usd:low.reserves_m,bridge_peak_month:peak.month,bridge_peak_m_usd:peak.bridge_debt_m,
            bridge_draw_m_usd:sum('bridge_draw_m'),bridge_principal_m_usd:sum('bridge_principal_m'),
            bridge_interest_m_usd:sum('bridge_interest_m'),bridge_balance_dec_m_usd:months.at(-1).bridge_debt_m,
            power_starts_mw:power.started_mw,eligible_project_mw:power.project_eligible_mw,
            power_commissioned_mw:power.commissioned_mw,power_installation_hours:power.installation_h,
            power_local_bn_iqd:power.domestic_m*rate/1000,power_imports_m_usd:power.imported_m,
            power_unserved_gwh:sum('unserved_gwh'),essential_power_short_gwh:sum('essential_short_gwh'),
            water_short_m_m3:sum('water_short_mm3'),ecological_gap_m_m3:sum('eco_gap_mm3'),
            homes_ready:homes.ready,restored_homes:repairs.ready,homes_gap_dec:y.housing_gap,
            homes_pipeline_unfunded:homes.pipeline_unfunded,
            housing_local_bn_iqd:(homes.capital_iqd_tn+repairs.capital_iqd_tn)*1000,
            housing_imports_m_usd:(homes.capital_fx_bn+repairs.capital_fx_bn)*1000,
            projects:sites.length,rail_open_km:network.active_km,
            visitors_trips:total(tours,'trips'),rooms_started:total(tours,'room_starts'),
            care_filled_pct:y.care_pct,transition_paid_bn_iqd:total(labour,'paid_m')*rate/1000,
            transition_claims_dec_bn_iqd:labour.at(-1).outstanding_m*rate/1000,
            linked_residents_dec:labour.at(-1).linked_residents,
            ai_and_robot_local_bn_iqd:(y.ai_local_iqd_tn+y.robotics_local_iqd_tn)*1000,
            ai_and_robot_imports_m_usd:(y.ai_fx_bn+y.robotics_fx_bn)*1000,
            domestic_supplier_deliveries_m_usd:y.supplier_deliveries_bn*1000,
            trade_lines:tenders.length,lines_without_unit_price:unpriced.length,
            sales_without_unit_price_m_usd:total(unpriced,'sold_bn')*1000,
            pipeline_lines:distinct(awards,'product'),
            contacted_lines:distinct(awards.filter(r=>r.stage>=1),'product'),
            collected_trial_usd:total(awards,'trial_usd'),collected_repeat_usd:total(awards,'repeat_usd'),
            supported_forward_usd:total(awards,'supported_usd'),
            project_test_exports_m_usd:documented.exports_bn*1000,
            project_test_housing_gap:documented.housing_gap,
            project_test_wider_gap_months:documented.provision_gaps
        }
    })
}

export function annualDeliveryCsv(rows){
    // All columns are numeric. Round only for presentation, after reconciliation.
    const keys=Object.keys(rows[0])
    return [keys.join(','),...rows.map(r=>keys.map(k=>{
        if(!Number.isFinite(r[k]))throw Error('Missing value for '+r.year+' '+k)
        return Math.round(r[k])
    }).join(','))].join('\n')+'\n'
}

// No free text or private source identifiers enter the public numeric CSV.
export function decisionYearsCsv(book){
    return annualDeliveryCsv(book.trials.flatMap(t=>t.years.map(y=>({
        plan:book.plan,response:t.code,year:y.year,
        protect_inputs:+!!t.grid.economy.response?.protect_inputs,rebid_sites:+!!t.grid.economy.response?.rebid_sites,rebid_tools:+!!t.grid.economy.response?.rebid_tools,
        switch_priority:+!!(t.code&8),resident_first:+t.grid.economy.make_local.resident_first,
        continuity:+!!book.continuity,import_fallback_bp:10000*t.grid.economy.import_fallback,
        allocation_start:t.grid.economy.works_from,works_shortage_bp:10000*t.grid.economy.shortage_works_share,
        works_fulfilled_bp:10000*t.grid.economy.fulfilled_works_share,domestic_inputs_bp:10000*t.grid.economy.domestic_inputs_share,
        require_grid_projects:+t.grid.economy.evidence.require_grid_projects,new_orders_factor_bp:10000*t.grid.economy.new_orders_factor,
        arrears_months:y.arrears_months,programme_operations_fx_usd_m:y.programme_operations_m,deferred_upkeep_usd_m:y.deferred_upkeep_m,
        residents:y.residents,basic_gaps_months:y.basic_misses,wider_gaps_months:y.wider_misses,
        goods_gaps_months:y.local_quantity_misses,unmeasured_categories_dec:y.missing_standards.length,
        areas_missing_access_evidence_dec:y.unknown_access,
        basic_iqd_person_month:y.basic_iqd,services_iqd_person_month:y.services_iqd,
        dividend_iqd_person_month:y.dividend_iqd,extra_asked_iqd_person_month:y.requested_iqd,
        extra_delivered_iqd_person_month:y.extra_iqd,purchases_usd_person_year:y.purchases_usd,
        paid_hours_person_year:y.paid_hours_per_resident,homes_missing_dec:y.homes_missing,
        power_short_gwh:y.power_short_gwh,ecology_short_million_m3:y.ecology_short_mm3,
        unstaffed_output_usd_m:y.unstaffed_output_m,automation_iqd_bn:y.technology_local_bn,
        automation_usd_m:y.technology_fx_m,capital_iqd_bn:y.capital_local_bn,capital_usd_m:y.capital_fx_m,
        imports_usd_m:y.imports_m,noncrude_usd_m:y.exports_m,net_noncrude_usd_m:y.net_exports_m,
        supported_forward_orders_usd:y.supported_usd,net_import_savings_usd_m:y.avoided_m,
        basic_inputs_unfunded_usd_m:y.unfunded_inputs_m,emergency_draw_usd_m:y.emergency_m,
        equipment_draw_usd_m:y.equipment_m,principal_dec_usd_m:y.debt_m,
        overdue_dec_usd_m:y.overdue_m,treasury_overdue_dec_iqd_m:y.treasury_arrears_iqd_m,
        worker_claims_dec_iqd_m:y.worker_unpaid_iqd_m,fx_dec_usd_m:y.fx_m,
        improved:y.improved,unchanged:y.unchanged,declined:y.declined
    }))))
}

// A single good year is insufficient if the same gap returns.
export function deliveryMilestones(rows){
    function lasting(test){
        let year=null
        for(const r of rows.slice().reverse()){
            if(!test(r))break
            year=r.year
        }
        return year
    }
    return [
        ['Basic order covered every month',lasting(r=>!r.basic_gap_months)],
        ['Enough adequate homes in December',lasting(r=>r.homes_gap_dec<=1e-6)],
        ['No unmet grid demand',lasting(r=>r.power_unserved_gwh<=1e-6)],
        ['Wider national provision every month',lasting(r=>!r.wider_gap_months)],
        ['Wider provision with project records required',lasting(r=>!r.project_test_wider_gap_months)],
        ['Physical access verified in every area in December',lasting(r=>r.areas>0&&r.areas_verified_dec===r.areas)]
    ]
}

// Reports are annual national aggregates. Source text never becomes HTML, a
// hyperlink, a calculation input or part of the downloadable national plan.
const reportFields={
    basic_gap_months:['Months with basic gaps','months'],
    wider_gap_months:['Months with wider gaps','months'],
    homes_ready:['Serviced homes ready','homes'],
    homes_gap_dec:['December housing shortage','homes'],
    power_commissioned_mw:['Power commissioned','MW'],
    power_unserved_gwh:['Unserved electricity','GWh'],
    water_short_m_m3:['Water shortfall','million m³'],
    rail_open_km:['Urban rail in service','km'],
    visitors_trips:['Trips across visitor routes','trips'],
    domestic_capital_bn_iqd:['Domestic capital','billion IQD'],
    capital_imports_m_usd:['Imported capital','million USD'],
    non_crude_m_usd:['Non-crude receipts','million USD'],
    fx_close_m_usd:['Closing usable FX','million USD']
}
export function governmentTemplate(year){
    return {year,scope:'All Iraq',prices:2024,values:Object.fromEntries(
        Object.entries(reportFields).map(([k,[,unit]])=>[k,{unit,value:null,source:'',published:''}]))}
}
export function readGovernmentReport(input){
    if(!input||input.scope!=='All Iraq'||input.prices!==2024||!Number.isInteger(input.year)||
       input.year<2027||input.year>2050||!input.values||typeof input.values!=='object'||Array.isArray(input.values))
        throw Error('Use the national template for 2027–2050 at 2024 prices.')
    const values={}
    for(const [k,item] of Object.entries(input.values)){
        if(!Object.hasOwn(reportFields,k)||!item||item.unit!==reportFields[k][1])throw Error('Check the indicator and its unit.')
        const {value,source,published}=item
        if(value===null)continue
        if(!Number.isFinite(value)||value<0||
            (['months','homes','trips'].includes(item.unit)&&!Number.isSafeInteger(value))||
            (item.unit==='months'&&value>12))throw Error('Invalid quantity for '+k+'.')
        const date=new Date(published+'T00:00:00Z')
        if(typeof source!=='string'||!source.trim()||typeof published!=='string'||
           !Number.isFinite(+date)||date.toISOString().slice(0,10)!==published||date.getUTCFullYear()<input.year)
            throw Error('Give a public source and publication date (YYYY-MM-DD) for '+k+'.')
        values[k]={value,source:source.trim(),published}
    }
    if(!Object.keys(values).length)throw Error('No reported values. Use null only where the measurement is missing.')
    return {year:input.year,values}
}
