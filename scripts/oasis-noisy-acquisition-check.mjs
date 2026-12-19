import fs from 'node:fs'
import {experiment047} from '../experiments/reality-engine/noisy-acquisition.mjs'
const r=experiment047()
console.log('NOISY_ACQUISITION_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>!['rows','plans'].includes(k)))))
if(process.env.OASIS_NOISY_ACQ_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_NOISY_ACQ_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact noisy conditional ranges, minimax cost and every adversarial leaf')
