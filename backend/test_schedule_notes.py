import copy,unittest
from unittest.mock import patch
import schedule,schedule_notes,test_accounts
from core import Problem

class RecurringNotes(unittest.TestCase):
 def setUp(self):
  self.state={'staffSettings':{'technicians':[{'name':'Sample technician','rego':''}]},'quotes':{'keep':1},'stock':{'keep':2},'officeFiles':{'keep':3}}
  self.user={'email':'admin@example.nz'}
  self.data={'action':'create','title':'Paperwork','notes':'Complete notes','technicians':['Sample technician'],'weekday':0,'intervalWeeks':2,'start':'15:30','finish':'16:00','fromDate':'2026-10-21','toDate':''}
 def create(self,**changes):return schedule_notes.save(self.state,{**self.data,**changes},self.user)
 def test_interval_range_and_stable_per_staff_blocks(self):
  state=self.create();rule=next(iter(state['scheduleNoteSeries'].values()))
  self.assertFalse(schedule_notes.blocks(state,'2026-10-21'))
  self.assertTrue(schedule_notes.blocks(state,'2026-10-26'))
  self.assertFalse(schedule_notes.blocks(state,'2026-11-02'))
  a=schedule_notes.blocks(state,'2026-11-09')[0]
  self.assertEqual(a,schedule_notes.blocks(state,'2026-11-09')[0]);self.assertEqual(a['duration'],30)
  self.assertEqual(rule['history'][0]['by'],self.user['email'])
  bounded=self.create(toDate='2026-10-30');self.assertFalse(schedule_notes.blocks(bounded,'2026-11-09'))
 def test_validation_and_atomicity(self):
  before=copy.deepcopy(self.state)
  for changes in ({'intervalWeeks':0},{'intervalWeeks':True},{'weekday':7},{'technicians':[]},{'technicians':['Unknown']},{'start':'15:31'},{'finish':'15:00'},{'toDate':'2026-10-20'},{'title':''}):
   with self.subTest(changes=changes),self.assertRaises(Problem):self.create(**changes)
  self.assertEqual(self.state,before)
 def test_delete_restore_and_preserve_register(self):
  state=self.create();rule=next(iter(state['scheduleNoteSeries'].values()))
  deleted=schedule_notes.save(state,{'action':'delete','id':rule['id'],'version':1},self.user)
  self.assertFalse(schedule_notes.blocks(deleted,'2026-10-26'))
  restored=schedule_notes.save(deleted,{'action':'restore','id':rule['id'],'version':2},self.user)
  self.assertTrue(schedule_notes.blocks(restored,'2026-10-26'))
  self.assertEqual(len(restored['scheduleNoteSeries'][rule['id']]['history']),3)
  for key in ('quotes','stock','officeFiles'):self.assertEqual(restored[key],self.state[key])
  with self.assertRaises(Problem):schedule_notes.save(restored,{'action':'delete','id':rule['id'],'version':1},self.user)
 def test_series_can_overlap_bookings_and_approved_leave_still_blocks(self):
  self.state=self.create()
  self.state=self.create(intervalWeeks=3)
  self.state=self.create(fromDate='2026-11-02') # alternating weeks share no dates
  self.state['appointments']={'a':{'id':'a','date':'2026-11-02','start':'15:30','duration':30,'technician':'Sample technician','client':'Existing client'}}
  self.state=self.create(fromDate='2026-11-02')
  self.state['leaveRequests']={'leave':{'id':'leave','technician':'Sample technician','dates':['2026-10-26'],'status':'Approved','hoursPerDay':8,'startTime':'08:00','endTime':'16:00','leaveType':'Annual leave'}}
  with self.assertRaisesRegex(Problem,'approved leave'):self.create(fromDate='2026-10-26')
  self.state['leaveRequests']['leave']['status']='Pending'
  self.state=self.create(fromDate='2026-10-26',title='Pending leave overlap')
  self.assertEqual(len(self.state['scheduleNoteSeries']),5)
 def test_delete_one_occurrence_for_one_technician(self):
  self.state['staffSettings']['technicians']=[{'name':'Sample technician','rego':''},{'name':'Second technician','rego':''}]
  state=self.create(technicians=['Sample technician','Second technician']);rule=next(iter(state['scheduleNoteSeries'].values()))
  self.assertEqual(len(schedule_notes.blocks(state,'2026-10-26')),2)
  for bad in ({'technician':'Unknown','date':'2026-10-26','version':1},{'technician':'Sample technician','date':'2026-10-27','version':1},{'technician':'Sample technician','date':'2026-10-26','version':0}):
   with self.subTest(bad=bad),self.assertRaises(Problem):schedule_notes.save(state,{'action':'delete_occurrence','id':rule['id'],**bad},self.user)
  deleted=schedule_notes.save(state,{'action':'delete_occurrence','id':rule['id'],'date':'2026-10-26','technician':'Sample technician','version':1},self.user)
  self.assertEqual([b['technician'] for b in schedule_notes.blocks(deleted,'2026-10-26')],['Second technician'])
  self.assertEqual(len(schedule_notes.blocks(deleted,'2026-11-09')),2)
  self.assertEqual(deleted['scheduleNoteSeries'][rule['id']]['excluded'][0]['technician'],'Sample technician')
  self.assertEqual(deleted['scheduleNoteSeries'][rule['id']]['version'],2)
  with self.assertRaises(Problem):schedule_notes.save(deleted,{'action':'delete_occurrence','id':rule['id'],'date':'2026-10-26','technician':'Sample technician','version':2},self.user)
  restored=schedule_notes.save(deleted,{'action':'restore_occurrence','id':rule['id'],'date':'2026-10-26','technician':'Sample technician','version':2},self.user)
  self.assertEqual(len(schedule_notes.blocks(restored,'2026-10-26')),2)
  self.assertEqual(restored['scheduleNoteSeries'][rule['id']]['excluded'],[])
  self.assertEqual(len(restored['scheduleNoteSeries'][rule['id']]['history']),3)
 def test_note_overlap_is_allowed_but_note_and_approved_leave_stay_protected(self):
  state=self.create();base={'date':'2026-10-26','technician':'Sample technician','start':'15:30','duration':30,'client':'Visit','address':'1 Sample Road','type':'Other','timing':'flexible'}
  state,booking=schedule.save(state,base,self.user)
  self.assertTrue(schedule.overlaps(booking,schedule_notes.blocks(state,base['date'])[0]))
  with patch.object(schedule,'travel_blocks',return_value=[]):state,resized=schedule.save(state,{**booking,'action':'resize','edge':'end','duration':60},self.user)
  self.assertEqual(resized['duration'],60)
  note=schedule_notes.blocks(state,base['date'])[0]
  with self.assertRaises(Problem):schedule.save_travel(state,{'date':base['date'],'action':'delete_selection','ids':[note['id']]},self.user)
  state['leaveRequests']={'leave':{'id':'leave','technician':'Sample technician','dates':[base['date']],'status':'Approved','hoursPerDay':8,'startTime':'08:00','endTime':'16:00','leaveType':'Annual leave'}}
  with self.assertRaisesRegex(Problem,'approved leave'):schedule.save(state,{**base,'client':'Leave conflict'},self.user)
  state['leaveRequests']['leave']['status']='Pending'
  state,pending=schedule.save(state,{**base,'client':'Pending leave overlap'},self.user)
  self.assertTrue(schedule.overlaps(pending,schedule_notes.blocks(state,base['date'])[0]))
 def test_admin_api_permissions_and_revision(self):
  api=test_accounts.AccountsAPI();api.setUp();data={**self.data,'technicians':['Scott Yearbury']}
  self.assertEqual(api.call('/api/schedule-notes',token='tech')[0],403)
  self.assertEqual(api.call('/api/schedule-notes','POST',data,token='tech')[0],403)
  self.assertEqual(api.call('/api/schedule-notes','POST',data,match=False)[0],409)
  status,result,_=api.call('/api/schedule-notes','POST',data);self.assertEqual(status,200);self.assertEqual(len(result['series']),1)
  self.assertEqual(schedule.read(api.store.state,'2026-10-26')['noteBlocks'][0]['client'],'Paperwork')
 def test_type_defaults_validation_and_old_client_preservation(self):
  defaults={'Other':{'colour':'#ab12cd','duration':45,'timing':'fixed','bookingStatus':'confirmed','urgency':'low','bookingControlsVersion':1}}
  state=schedule.save_settings(self.state,{'appointmentTypes':['Other'],'typeDefaults':defaults})
  self.assertEqual(schedule.settings(state)['typeDefaults'],defaults)
  self.assertEqual(schedule.save_settings(state,{'appointmentTypes':['Other']})['scheduleSettings']['typeDefaults'],defaults)
  for invalid in ({'colour':'red'},{'duration':31},{'urgency':'wrong'},{'bookingStatus':'wrong'}):
   with self.assertRaises(Problem):schedule.save_settings(state,{'appointmentTypes':['Other'],'typeDefaults':{'Other':{**defaults['Other'],**invalid}}})
