import {test} from 'node:test'
import assert from 'node:assert/strict'
import {overlapLanes,blockPosition,isApprovedLeave,travelSourceLabel,travelTooltip} from '../src/scheduleMath.js'
const range={start:450,end:960}
const block=(id,start,duration)=>({id,start,duration,technician:'Rick'})
test('overlapping lunch and travel retain full duration in separate lanes',()=>{
 const travel=block('travel','11:45',30),lunch=block('lunch','12:00',30),next=block('next','12:30',30)
 const lanes=overlapLanes([lunch,next,travel],'Rick',range)
 assert.equal(lanes.get('travel').count,2);assert.notEqual(lanes.get('travel').lane,lanes.get('lunch').lane)
 assert.deepEqual(lanes.get('next'),{lane:0,count:1})
 assert.equal(blockPosition(travel,range).width,blockPosition(lunch,range).width)
 assert.equal(blockPosition(travel,range).width,2*blockPosition(block('short','09:30',15),range).width)
})
test('touching blocks stay full width; other technicians and cancellations do not add lanes',()=>{
 const a=block('a','09:00',30),b=block('b','09:30',30)
 const lanes=overlapLanes([a,b,{...a,id:'other',technician:'Allan'},{...a,id:'cancel',cancelled:true}],'Rick',range)
 assert.equal(lanes.size,2);assert.equal(lanes.get('a').count,1);assert.equal(lanes.get('b').count,1)
})
test('appointment note and travel overlap in three visible lanes',()=>{
 const appointment=block('appointment','09:00',60),note={...block('note','09:15',30),source:'note'},travel={...block('travel','09:30',30),source:'travel'}
 const lanes=overlapLanes([appointment,note,travel],'Rick',range)
 assert.equal(lanes.get('appointment').count,3);assert.equal(new Set([lanes.get('appointment').lane,lanes.get('note').lane,lanes.get('travel').lane]).size,3)
})
test('only approved leave is a hard leave block',()=>{
 assert.equal(isApprovedLeave({source:'leave',leaveStatus:'Pending'}),false)
 assert.equal(isApprovedLeave({source:'leave'}),true)
 assert.equal(isApprovedLeave({source:'leave',leaveStatus:'Approved'}),true)
 assert.equal(isApprovedLeave({source:'note'}),false)
})
test('travel provenance distinguishes successful Google estimates, manual and failed estimates',()=>{
 const a={...block('a','11:45',30),origin:'Depot',destination:'Client',estimatedSeconds:1000,locked:true}
 assert.equal(travelSourceLabel(a),'Calculated by Google Maps')
 assert.equal(travelSourceLabel({...a,locked:false}),'Manual travel')
 assert.match(travelSourceLabel({...a,routeError:'Unavailable'}),/needs review/)
 assert.match(travelTooltip(a),/From: Depot\nTo: Client\n11:45–12:15/)
})
