import {timeMinutes,timeText} from './scheduleMath.js'
// Explicit selection includes its own anchored travel, never neighbouring bookings.
export function linkedSelection(ids,blocks){
 const selected=new Set(ids)
 return blocks.filter(b=>!b.cancelled&&(selected.has(b.id)||b.source==='travel'&&b.linked!==false&&selected.has(b.anchorId)))
}
export function selectionDraft(blocks,delta,from='',to=''){
 const ids=new Set(blocks.map(b=>b.id))
 return blocks.map(b=>{
  const technicians=(b.technicians||[b.technician]).map(n=>from&&to&&n===from?to:n)
  const anchored=b.source==='travel'&&b.linked!==false&&ids.has(b.anchorId)
  const duration=anchored?15:b.duration
  const start=timeMinutes(b.start)+delta+(anchored&&b.side==='before'?b.duration-duration:0)
  return {...b,start:timeText(start),duration,technician:technicians[0],technicians:[...new Set(technicians)]}
 })
}
export function selectionMoveError(blocks,delta){
 if(blocks.some(b=>b.source==='leave'))return 'Approved leave cannot be moved with a selection.'
 if(blocks.some(b=>b.source==='note'))return 'Manage recurring notes in Schedule settings.'
 const ids=new Set(blocks.map(b=>b.id))
 if(blocks.some(b=>!(b.source==='travel'&&b.linked!==false&&ids.has(b.anchorId))&&(timeMinutes(b.start)+delta<0||timeMinutes(b.start)+b.duration+delta>1440)))return 'The selection would leave the selected day.'
 return ''
}
export function intersectingIds(rows,rect){
 return rows.filter(row=>row.right>rect.left&&row.left<rect.right&&row.bottom>rect.top&&row.top<rect.bottom).map(row=>row.id)
}
