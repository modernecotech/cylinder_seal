// Render the independent comparison. The browser solver never loads this report.
const number=n=>n!==0&&Math.abs(n)<1e-5?n.toExponential(5):n.toLocaleString('en-US',{maximumFractionDigits:6})
const month=({year,month})=>year+'-'+String(month).padStart(2,'0')
const label=name=>'`'+name+'`'

export function comparison(report){
    const tables=Object.entries(report.coverage)
    const fields=Object.entries(report.monthly)
    const count=fields.reduce((n,[,v])=>n+288-v.matched,0)
    const complete=tables.length-report.missingOrIncomplete.length-report.differentValues.length
    const lines=[
        '# Iraq national solver comparison','',
        report.strictMatch?'**All study comparisons passed.**':report.reviewed?
            '**Publication accepted with [documented differences](../record-differences.csv).** Five ledgers differ from the historical study.':
            '**Release blocked.** Unreviewed national differences remain.',
        '',
        'The comparison uses the [pinned study](../tests/reference/README.md). The desktop and browser share a Rust calculation. Agreement between them tests portability. It cannot establish economic equivalence or validate a forecast.',
        '',
        '| Test | Result |',
        '|---|---|',
        '| Annual measures in 32 configurations | '+number(report.matches)+' of '+number(report.records)+' agree |',
        '| Monthly measures for plan '+report.referencePlan+' | '+number(count)+' of '+number(288*fields.length)+' differ |',
        '| Complete matching ledgers | '+complete+' of '+tables.length+' |',
        '| Ledgers with differing values | '+report.differentValues.length+' |',
        '| Missing or incomplete ledgers | '+report.missingOrIncomplete.length+' |',
        '',
        '## First monthly differences','',
        'Dates show the first failed comparison for each field. The change is Rust minus study. Each row keeps the original units. Amounts ending in `_m` are millions of constant 2024 USD, except `_iqd_m` in millions of IQD. Hours, power, staff and prices have their own units. See [all monthly differences](monthly-differences.csv) for unrounded amounts.',
        '',
        '| Field | Matched months | First difference | Study | Rust | Change |',
        '|---|---:|---|---:|---:|---:|'
    ]
    const date=v=>v.firstDifference?month(v.firstDifference):'—'
    for(const [name,v] of fields.sort(([,a],[,b])=>date(a)<date(b)?-1:date(a)>date(b)?1:0)){
        const first=v.firstDifference
        const values=first?[first.national,first.native,first.change].map(number):['—','—','—']
        lines.push('| '+[label(name),v.matched,date(v),...values].join(' | ')+' |')
    }
    lines.push('','## Annual comparison','',
        'Each measure has 768 values spanning 2027–2050. See [annual differences](national-differences.csv) for individual configurations.',
        '','| Measure | Matched | Largest absolute difference |','|---|---:|---:|')
    for(const [k,v] of Object.entries(report.fields))
        lines.push('| '+[label(k),v.matched,number(v.largestDifference)].join(' | ')+' |')
    lines.push('','## National ledgers','',
        'A blank Rust count means there is no corresponding ledger. The calendar checks each year independently against the pinned study. The first discrepancy can be a different number of records, a missing field, an ordering difference or a changed value. A dash indicates that no comparison was available or that there were no differences. The column check compares the full time series, including row order, for each available field when record counts agree. Missing fields still block release.',
        '','| Ledger | Study records | Rust records | Missing fields | Changed columns | Years matched | First discrepancy |','|---|---:|---:|---:|---:|---:|---|')
    for(const [k,r] of tables){
        const series=r.calendar
        const first=series?.different[0]
        const reason=first?first.year+' · '+(first.expected===first.actual?first.reason:first.expected+' study rows, '+first.actual+' Rust rows'):'—'
        const years=series?.periods?series.agreed+' / '+series.periods:'—'
        lines.push('| '+[label(k),number(r.expected),r.available===null?'':number(r.available),
            r.missingFields.length,r.changedColumns?.length??'—',years,reason].join(' | ')+' |')
    }
    lines.push('','[Detailed field inventory](native-check.json) · [Reproduction guide](../README.md)','')
    return lines.join('\n')
}
