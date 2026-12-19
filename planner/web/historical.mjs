// Tests only. The national research archive predates direct resident bids
// and the commissioned passenger service catalogue.
import {fingerprints} from './ledger-contract.mjs'

export function studyGrid(solver){
    const grid=solver.open().grid
    grid.economy.replicate_study=true
    grid.economy.transit=[]
    return grid
}

// The old archive has a retired service title. Translate only the exact
// original title column. Every other column and the full calendar are
// still verified by the caller, including the identity of every activity.
export function studyArchive(archive){
    const rows=archive.programme_services
    if(fingerprints(rows,['title']).title==='ed12f6503f97e1556477634ebe92c15f7031f0fb17fac3a33fcdb83a1e282f7e'){
        for(const r of rows)if(r.activity==='mobility_dispatch')r.title='Historical connection reservations'
    }
    return archive
}
