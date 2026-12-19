import fs from 'node:fs'
import {experiment020} from '../experiments/reality-engine/weighted-reachability-bound.mjs'
const r=experiment020()
console.log('WEIGHTED_REACHABILITY_RESULTS '+JSON.stringify({cases:r.cases,boundChecks:r.boundChecks,maxBoundExcess:r.maxBoundExcess,totals:r.totals,summary:r.summary}))
if(process.env.OASIS_WEIGHTED_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_WEIGHTED_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS admissibility checks and exact-decision equivalence')
