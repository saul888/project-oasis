import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {gripOracle} from '../experiments/reality-engine/manipulation.mjs'
import {experiment026} from '../experiments/reality-engine/sparse-overlap-bound.mjs'
const r=experiment026(gripOracle,()=>performance.now())
console.log('SPARSE_OVERLAP_RESULTS '+JSON.stringify({cases:r.cases,repeats:r.repeats,totals:r.totals}))
if(process.env.OASIS_SPARSE_OVERLAP_PATH)fs.writeFileSync(process.env.OASIS_SPARSE_OVERLAP_PATH,JSON.stringify(r,null,2))
console.log('PASS sparse overlap exact-decision equivalence and repeated timing')
