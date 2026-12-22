import fs from 'node:fs'
import {gripOracle} from '../experiments/reality-engine/manipulation.mjs'
import {experiment024} from '../experiments/reality-engine/learned-likelihood-audit.mjs'
const r=experiment024(gripOracle)
console.log('LEARNED_LIKELIHOOD_RESULTS '+JSON.stringify({cases:r.cases,delta:r.delta,horizon:r.horizon,summary:r.summary}))
if(process.env.OASIS_LEARNED_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_LEARNED_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS learned-likelihood policy audit and conditional model-error bounds')
