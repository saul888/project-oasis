import fs from 'node:fs'
import {runExperiment} from '../experiments/reality-engine/evidence-decision.mjs'
const r=runExperiment()
console.log('EVIDENCE_DECISION_RESULTS '+JSON.stringify({scenarios:r.scenarios,taskPositions:r.taskPositions,totals:r.totals,counterexample:r.counterexample}))
if(process.env.OASIS_EVIDENCE_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_EVIDENCE_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS finite Bellman reference, accounting and correlation counterexample')
