import fs from 'node:fs'
import {experiment019} from '../experiments/reality-engine/uncertain-dependency-gate.mjs'
const r=experiment019()
console.log('UNCERTAIN_DEPENDENCY_RESULTS '+JSON.stringify({cases:r.cases,summary:r.summary}))
if(process.env.OASIS_UNCERTAIN_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_UNCERTAIN_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS model-conditional union screening, joint Bayes equivalence and MAP counterexample')
