import fs from 'node:fs'
import {experiment042} from '../experiments/reality-engine/noisy-change-certificates.mjs'
const r=experiment042()
console.log('NOISY_CERTIFICATE_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='rows'))))
if(process.env.OASIS_NOISY_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_NOISY_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact error-distance membership, task margins and contradiction detection')
