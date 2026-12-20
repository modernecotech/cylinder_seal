// Regenerate all figures from the two national experiments and the trade snapshot.
import {readFile,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {openSolver} from './solver.mjs'
const read=name=>readFile(new URL('../'+name,import.meta.url))
const n=v=>Math.round(v).toLocaleString('en-US').replace(/^-0$/,'0')
export function worldReport(solver,world,upgrade,prices){
    const out=['# Iraqi fashion and beauty in international competition',
        '[Run the factory comparison](https://modernecotech.github.io/cylinder_seal/#world-standards) · [Read the plan, sources and limitations](WORLD_STANDARDS.md) · [Rebuild these tables](web/world-report.mjs)',
        'Each case settles all 288 months of the national plan. Start from Reset to reproduce the tables. Read the two experiments separately. All projected orders are hypothetical and all totals round independently.']
    function table(head,rows){
        out.push([head,head.map((v,i)=>i?'---:':'---'),...rows].map(row=>'| '+row.map(x=>typeof x==='number'?n(x):x).join(' | ')+' |').join('\n'))
    }
    function replay(study,i){
        const {grid,plan}=solver.selectCase(study.spec,i)
        solver.open(grid)
        return solver.replay(plan).world_trials
    }
    const flat=replay(world,20),moving=replay(world,22),faster=replay(upgrade,8),combined=replay(upgrade,6)
    out.push('## What the trade records show',
        'The UK reported these 2025 imports. Rank origins by value and show all three unit values in nominal US cents. The last column counts the three origins together. An asterisk marks an estimated quantity. A kg can contain very different products. The benchmark uses the lowest unit value of these three in constant 2024 dollars.')
    table(['Product','HS','Unit','First','Second','Third','Combined units'],flat.filter(r=>r.year===2050).map(r=>{
        const g=prices.find(x=>x.hs===r.hs)
        return [r.product,g.hs,g.unit,...g.leaders.map(l=>l.origin+' '+n(l.usd/l.quantity*100)+(l.estimated?'∗':'')),g.leaders.reduce((a,l)=>a+l.quantity,0)]
    }))
    out.push('## Which products compete in 2050?',
        'The overseas price falls 1% each year. All prices are in 2024 US cents per article or kg kept. Test results are assumptions. Faster equipment costs more per line. The combined proposal also reduces the route quote by 25%. A low bid alone does not win an order.')
    table(['Product','Foreign comparison','Automated','Faster','Combined','Combined status','Combined receipts, $m'],moving.filter(v=>v.year===2050).map(v=>{
        const forProduct=rows=>rows.find(a=>a.hs===v.hs&&a.year===v.year)
        const final=forProduct(combined)
        return [v.product,v.rival_cents,v.bid_cents,forProduct(faster).bid_cents,final.bid_cents,final.status,final.receipts_usd/1e6]
    }))
    const k=(r,name)=>r.changes['/grid/economy/world/'+name]
    const values=r=>[r.competitive_designs,r.design_sales_m,r.design_repeat_m,r.design_net_m,r.design_investment_m,r.real_common_iqd,r.basic_gap_months,r.wider_gap_months]
    const end=['Pass','Receipts','Repeat','Operating FX','Investment','Monthly common IQD','Basic gaps','Wider gaps']
    out.push('## Compare 24 factory choices',
        'Turn checks off to leave the test unverified. Each product must compete again every year. Receipts, including repeats, and operating FX are for 2050. Investment covers 2027–50. All three use USD millions at 2024 prices. Operating FX deducts inputs and selling costs before capital spending. It can turn negative when an installed line loses business. The common share is the real monthly basic order and dividend per resident across the whole economy. Gaps count months out of 288.',
        'The opening plan contains the two broad export markets without six dedicated lines. The experiments reassign demand from those markets. Compare cases 14 and 20 for automation, 19 and 20 for utilisation, and 20, 22 and 24 for competitor improvement. Case 8 keeps the same terms as 20 with no assumed test clearance.')
    table(['Case','Checks assumed','Automated','Use %','Rival cut %',...end],world.rows.map(r=>r.case?
        [r.case,k(r,'assume_checks')?'Yes':'No',k(r,'automated')?'Yes':'No',k(r,'run_pct'),k(r,'rival_gain_pct'),...values(r)]:
        ['Opening','—','—','—','—',...values(r)]))
    out.push('## Compare 12 equipment and route choices',
        'Use the same rival trajectory across each group of four. Route is the percentage of the initial quote. Case 7 repeats factory case 22. Case 8 replaces the automated lines, case 5 changes freight alone and case 6 combines them. The cost of obtaining a freight concession is unknown.')
    table(['Case','Faster','Route %','Rival cut %',...end],upgrade.rows.slice(1).map(r=>[r.case,r.case%2?'No':'Yes',k(r,'shipping_pct'),k(r,'rival_gain_pct'),...values(r)]))
    out.push('## Annual competition and spending',
        'Each group shows active competitive offers, investment and collections in that year. Dollar columns are millions. Flat and moving refer to factory cases 20 and 22. Combined is equipment case 6.')
    table(['Year','Flat count','Spend','Sales','Moving count','Spend','Sales','Combined count','Spend','Sales'],Array.from({length:24},(_,i)=>[String(2027+i),...[flat,moving,combined].flatMap(rows=>{
        const year=rows.filter(v=>v.year===2027+i)
        const sum=key=>year.reduce((s,v)=>s+v[key],0)/1e6
        return [year.filter(v=>v.eligible).length,sum('investment_usd'),sum('receipts_usd')]
    })]))
    return out.join('\n\n')+'\n'
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
    const solver=await openSolver(name=>read('target/browser/'+name))
    const study=async key=>{
        const spec=JSON.parse(await read('experiments/'+key+'.json'))
        return {spec,rows:Array.from({length:solver.countCases(spec)},(_,i)=>solver.evaluateCase(spec,i))}
    }
    await writeFile(new URL('../WORLD_LEDGER.md',import.meta.url),worldReport(solver,await study('world'),await study('upgrade'),JSON.parse(await read('src/world_prices.json'))))
}
