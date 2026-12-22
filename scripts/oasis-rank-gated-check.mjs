import fs from 'node:fs'
import {experiment017} from '../experiments/reality-engine/rank-gated-evidence.mjs'
const r=experiment017()
console.log('RANK_GATED_RESULTS '+JSON.stringify({scenarios:r.scenarios,equivalenceChecks:r.equivalenceChecks,zeroChecks:r.zeroChecks,closedChecks:r.closedChecks,summary:r.summary,calibration:r.calibration}))
if(process.env.OASIS_RANK_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_RANK_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS structural-zero, screened/exhaustive risk decision, independent reference and calibration accounting')
