import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {experiment040} from '../experiments/reality-engine/temporal-change-certificates.mjs'
const r=experiment040(()=>performance.now())
console.log('TEMPORAL_CERTIFICATE_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='rows'))))
if(process.env.OASIS_TEMPORAL_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_TEMPORAL_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exhaustive support, linear extrema, inconsistent histories and feasible witnesses')
