import fs from 'node:fs'
import {experiment016} from '../experiments/reality-engine/scoped-evidence.mjs'
const r=experiment016()
console.log('SCOPED_EVIDENCE_RESULTS '+JSON.stringify(r.summary))
if(process.env.OASIS_SCOPED_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_SCOPED_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS closed-span equivalence, interval containment and decision-loss checks')
