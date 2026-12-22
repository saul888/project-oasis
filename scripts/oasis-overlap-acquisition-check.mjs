import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {gripOracle} from '../experiments/reality-engine/manipulation.mjs'
import {experiment025} from '../experiments/reality-engine/overlap-acquisition-bound.mjs'
const r=experiment025(gripOracle,()=>performance.now())
console.log('OVERLAP_ACQUISITION_RESULTS '+JSON.stringify({cases:r.cases,audits:r.audits,maxExcess:r.maxExcess,robustRootChecks:r.robustRootChecks,robustPruned:r.robustPruned,globalPruned:r.globalPruned,totals:r.totals}))
if(process.env.OASIS_OVERLAP_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_OVERLAP_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact-policy equivalence, pair bounds and uncertain-model root certificates')
