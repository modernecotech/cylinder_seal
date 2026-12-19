// Verification only. Pin both sides of the reviewed comparison at exactly
// the precision and in the record order of the original column check.
import {createHash} from 'node:crypto'
import {readFileSync} from 'node:fs'

export const digest = data => createHash('sha256').update(data).digest('hex')

export function ledgerReview(study,observed,rows) {
    return digest(JSON.stringify({study,observed,rows}))
}

export function assess({annual,monthly,complete,exceptions,disclosure},review) {
    const strictMatch = annual && monthly && complete && Object.keys(exceptions).length===0
    const reviewed = annual && monthly && complete && !strictMatch &&
        disclosure===review.disclosure &&
        Object.keys(exceptions).length===Object.keys(review.ledgers).length &&
        Object.entries(exceptions).every(([name,value])=>Object.hasOwn(review.ledgers,name) &&
            value===review.ledgers[name])
    return {strictMatch,reviewed,releaseReady:strictMatch || reviewed}
}

export function decision(result) {
    const review=JSON.parse(readFileSync(new URL('../tests/release-review.json',import.meta.url)))
    const disclosure=digest(readFileSync(new URL('../record-differences.csv',import.meta.url)))
    return assess({...result,disclosure},review)
}
