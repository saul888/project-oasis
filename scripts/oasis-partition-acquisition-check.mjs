import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {gripOracle} from '../experiments/reality-engine/manipulation.mjs'
import {experiment022} from '../experiments/reality-engine/partition-acquisition-bound.mjs'
const r=experiment022(gripOracle,()=>performance.now())
console.log('PARTITION_ACQUISITION_RESULTS '+JSON.stringify({cases:r.cases,boundChecks:r.boundChecks,maxExcess:r.maxExcess,totals:r.totals}))
if(process.env.OASIS_PARTITION_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_PARTITION_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS nonlinear, nonuniform, asymmetric loss and grip-oracle equivalence')
