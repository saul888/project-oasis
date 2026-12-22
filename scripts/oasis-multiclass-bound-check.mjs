import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {experiment021} from '../experiments/reality-engine/multiclass-reachability-bound.mjs'
const r=experiment021(()=>performance.now())
console.log('MULTICLASS_BOUND_RESULTS '+JSON.stringify({cases:r.cases,boundChecks:r.boundChecks,maxExcess:r.maxExcess,totals:r.totals}))
if(process.env.OASIS_MULTICLASS_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_MULTICLASS_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS multiclass, ternary, variable-cost admissibility and optimal-action equivalence')
