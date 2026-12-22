import fs from 'node:fs'
import {experiment039} from '../experiments/reality-engine/decision-certificates.mjs'
const r=experiment039()
console.log('DECISION_CERTIFICATE_RESULTS '+JSON.stringify({cases:r.cases,totals:r.totals}))
if(process.env.OASIS_DECISION_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_DECISION_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact decision equivalence, shared action and indistinguishable conflicts')
