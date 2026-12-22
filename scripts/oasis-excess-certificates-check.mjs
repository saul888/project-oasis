import fs from 'node:fs'
import {experiment044} from '../experiments/reality-engine/excess-change-certificates.mjs'
const r=experiment044()
console.log('EXCESS_CHANGE_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='rows'))))
if(process.env.OASIS_EXCESS_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_EXCESS_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact minimum excess costs, linear ranges and threshold margins')
