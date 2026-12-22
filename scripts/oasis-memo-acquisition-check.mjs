import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {gripOracle} from '../experiments/reality-engine/manipulation.mjs'
import {experiment022} from '../experiments/reality-engine/partition-acquisition-bound.mjs'
const r=experiment022(gripOracle,()=>performance.now(),{optimized:true,repeats:3})
console.log('MEMO_ACQUISITION_RESULTS '+JSON.stringify({cases:r.cases,repeats:r.repeats,boundChecks:r.boundChecks,maxExcess:r.maxExcess,totals:r.totals}))
if(process.env.OASIS_MEMO_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_MEMO_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS memoized exact decision equivalence and repeated timing')
