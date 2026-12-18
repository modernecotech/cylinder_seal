// Verification only. Fingerprint each column, including its position in the calendar.
// Ignore floating point noise while distinguishing an absent value, null and zero.
import {createHash} from 'node:crypto'

export function fingerprints(rows,fields) {
    const columns={}
    for(const key of fields) {
        const hash=createHash("sha256")
        for(const row of rows) {
            const value=row[key]
            if(typeof value==='number' && !Number.isFinite(value)) throw Error(key+' is not finite')
            const token=typeof value==='number' ?
                (Math.abs(value)<1e-7?'0':value.toPrecision(9)) :
                value===undefined?'missing':JSON.stringify(value)
            hash.update(token+'\n')
        }
        columns[key]=hash.digest('hex')
    }
    return columns
}
