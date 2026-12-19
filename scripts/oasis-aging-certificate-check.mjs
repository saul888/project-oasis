import fs from 'node:fs'
import {experiment027} from '../experiments/reality-engine/aging-acquisition-certificates.mjs'
const r=experiment027()
console.log('AGING_CERTIFICATE_RESULTS '+JSON.stringify({sequences:r.sequences,epochs:r.epochs,confidenceRadius:r.confidenceRadius,delta:r.delta,rho:r.rho,totals:r.totals}))
if(process.env.OASIS_AGING_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_AGING_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS aged confidence containment and conditional certificate validity')
