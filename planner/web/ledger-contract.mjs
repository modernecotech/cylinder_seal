// Verification only. Fingerprint each column, including its position in the calendar.
// Ignore floating point noise while distinguishing an absent value, null and zero.
import {createHash} from 'node:crypto'

export function fieldToken(value,key) {
    if(typeof value==='number' && !Number.isFinite(value)) throw Error(key+' is not finite')
    return typeof value==='number' ?
        (Math.abs(value)<1e-7?'0':value.toPrecision(9)) :
        value===undefined?'missing':JSON.stringify(value)
}

export function fingerprints(rows,fields) {
    const columns={}
    for(const key of fields) {
        const hash=createHash("sha256")
        for(const row of rows) {
            const value=row[key]
            hash.update(fieldToken(value,key)+'\n')
        }
        columns[key]=hash.digest('hex')
    }
    return columns
}

// Explicit study to Rust names. Keep the raw calendar and column checks ordered.
export const ledgerMap=Object.freeze({
    "programme_gateway_skills": "gateway_skills",
    "programme_gateway_works": "gateway_works",
    "programme_market_work": "market_work",
    "programme_buyer_orders": "buyer_orders",
    "programme_market_plans": "market_plans",
    "programme_market_attribution": "market_attribution",
    "programme_grid_runoff": "grid_runoff",
    "programme_input_orders": "input_orders",
    "programme_claims": "claims",
    "programme_processor_invoices": "processor_invoices",
    "programme_equipment": "equipment",
    "programme_visitor_routes": "visitor_routes",
    "programme_freight": "freight",
    "programme_transit_work": "transit_work",
    "programme_worker_roles": "worker_roles",
    "programme_resident_provision": "resident_provision",
    "programme_sourcing": "sourcing",
    "programme_automation": "automation",
    "programme_foreign_account": "foreign_account",
    "programme_domestic_account": "domestic_account",
    "national": "national_accounts",
    "programme_monthly": "monthly",
    "programme_gateway_lines": "gateway_lines",
    "programme_attainment": "attainment",
    "programme_services": "public_services",
    "programme_tasks": "tasks",
    "programme_transactions": "transactions",
    "programme_transition_support": "transition_support",
    "programme_personal_fx": "personal_fx",
    "programme_regional_provision": "regional_provision",
    "programme_households": "households",
    "programme_statements": "statements",
    "programme_machine_tools": "machine_tools",
    "programme_domestic_bids": "domestic_bids",
    "programme_makers": "makers",
    "programme_maker_sites": "maker_sites",
    "programme_applications": "applications",
    "programme_firms": "firms",
    "programme_funding": "project_funding",
    "programme_supply": "supply",
    "programme_retirements": "retirements",
    "programme_necessities": "necessities"
})
