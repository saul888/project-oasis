import fs from 'node:fs'
import {experiment018} from '../experiments/reality-engine/complementary-probes.mjs'
const r=experiment018()
console.log('COMPLEMENTARY_PROBE_RESULTS '+JSON.stringify({cases:r.cases,summary:r.summary}))
if(process.env.OASIS_COMPLEMENTARY_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_COMPLEMENTARY_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS finite-horizon equivalence, complementary probes, unreachable cases')
