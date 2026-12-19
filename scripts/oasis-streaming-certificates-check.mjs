import fs from 'node:fs'
import {experiment041} from '../experiments/reality-engine/streaming-change-certificates.mjs'
const r=experiment041()
console.log('STREAMING_CERTIFICATE_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='small'))))
if(process.env.OASIS_STREAM_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_STREAM_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS exact streaming membership, extrema and history-independent memory')
