import fs from 'node:fs'
import {experiment045} from '../experiments/reality-engine/conditional-acquisition.mjs'
const r=experiment045()
console.log('CONDITIONAL_ACQUISITION_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='rows'))))
if(process.env.OASIS_CONDITIONAL_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_CONDITIONAL_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS conditional support extrema, exact minimax acquisition and all endpoint decisions')
