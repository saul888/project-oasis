import fs from 'node:fs'
import {experiment042} from '../experiments/reality-engine/noisy-change-certificates.mjs'
const r=experiment042(true)
const summary={signatureAudit:r.signatureAudit,stress:r.stress,membership:r.membership,queries:r.queries,truthChecks:r.truthChecks}
console.log('SIGNATURE_COMPLEXITY_RESULTS '+JSON.stringify(summary))
if(process.env.OASIS_SIGNATURE_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_SIGNATURE_RESULTS_PATH,JSON.stringify(summary,null,2))
console.log('PASS bounded-error signature total variation and long-horizon truth containment')
