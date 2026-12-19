import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {assess,decision,ledgerReview} from './release.mjs'
import {fingerprints} from './ledger-contract.mjs'

const review=JSON.parse(readFileSync(new URL('../tests/release-review.json',import.meta.url)))
const current={annual:true,monthly:true,complete:true,exceptions:review.ledgers,disclosure:review.disclosure}
assert.deepEqual(decision(current),{strictMatch:false,reviewed:true,releaseReady:true})
assert.deepEqual(decision({...current,exceptions:{}}),{strictMatch:true,reviewed:false,releaseReady:true})
for(const key of ['annual','monthly','complete']) {
    for(const exceptions of [review.ledgers,{}])
        assert.equal(decision({...current,exceptions,[key]:false}).releaseReady,false,key)
}
assert.equal(assess({...current,disclosure:'changed'},review).releaseReady,false)
for(const key of Object.keys(review.ledgers)){
    const exceptions={...review.ledgers,[key]:'changed'}
    assert.equal(decision({...current,exceptions}).releaseReady,false,key)
}
assert.equal(decision({...current,exceptions:{...review.ledgers,extra:'new'}}).releaseReady,false)
const signature=rows=>ledgerReview({},fingerprints(rows,['id','amount']),rows.length)
const a={id:1,amount:1},b={id:2,amount:2}
for(const rows of [[a],[b,a],[a,{...b,amount:3}],[a,b,b]])
    assert.notEqual(signature([a,b]),signature(rows))
console.log('Release policy distinguishes a strict match, the reviewed run and new differences.')
