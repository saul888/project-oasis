import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {experiment048} from '../experiments/reality-engine/noisy-pair-bound.mjs'
const r=experiment048(undefined,()=>performance.now())
console.log('NOISY_PAIR_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='rows'))))
if(process.env.OASIS_PAIR_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_PAIR_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact capped minimax equivalence, pair-bound admissibility and adversarial leaves')
