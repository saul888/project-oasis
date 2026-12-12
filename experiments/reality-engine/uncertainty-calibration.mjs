// Split calibration of no-change displacement scores; not a posterior probability of change.
export function conformalBound(scores,alpha=.05){
 if(!Array.isArray(scores)||!scores.length||scores.some(x=>!Number.isFinite(x)||x<0)||!(alpha>0&&alpha<1))throw Error('Invalid calibration')
 const rank=Math.ceil((scores.length+1)*(1-alpha))
 if(rank>scores.length)throw Error('Insufficient calibration observations')
 return [...scores].sort((a,b)=>a-b)[rank-1]
}
export function displacement(a,b){return Math.hypot(...a.map((x,i)=>x-b[i]))}
