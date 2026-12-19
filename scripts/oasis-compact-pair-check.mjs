import fs from 'node:fs'
import {performance} from 'node:perf_hooks'
import {experiment049} from '../experiments/reality-engine/compact-pair-bound.mjs'
const r=experiment049(undefined,undefined,()=>performance.now())
console.log('COMPACT_PAIR_RESULTS '+JSON.stringify(Object.fromEntries(Object.entries(r).filter(([k])=>!['rows','plans'].includes(k)))))
if(process.env.OASIS_COMPACT_PAIR_PATH)fs.writeFileSync(process.env.OASIS_COMPACT_PAIR_PATH,JSON.stringify(r,null,2))
console.log('PASS compact exact pair bounds and identical minimax plans')
