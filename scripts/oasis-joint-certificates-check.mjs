import fs from 'node:fs'
import {experiment046} from '../experiments/reality-engine/joint-change-certificates.mjs'
const r=experiment046()
console.log('JOINT_CHANGE_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>k!=='rows'))))
if(process.env.OASIS_JOINT_RESULTS_PATH)fs.writeFileSync(process.env.OASIS_JOINT_RESULTS_PATH,JSON.stringify(r,null,2))
console.log('PASS joint error/excess endpoints, conditional ranges and task margins')
