import copy, datetime as dt, unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo
import accounts, on_call_roster, reminders, test_accounts, timesheets
from core import Problem

NZ = ZoneInfo('Pacific/Auckland')
NOW = dt.datetime(2026, 11, 13, 10, 0, tzinfo=NZ)
MONDAY = '2026-11-09'


def second_tech(api):
    api.store.state['users']['tech2@example.nz'] = {
        'email': 'tech2@example.nz', 'name': 'Daryll', 'technician': 'Daryll Anderson',
        'role': 'tech', 'active': True, 'verified': True,
    }


class OnCallRosterTests(unittest.TestCase):
    def setUp(self):
        self.api = test_accounts.AccountsAPI()
        self.api.setUp()
        second_tech(self.api)
        base_verify = self.api.app.verify
        self.api.app.verify = lambda token: 'tech2@example.nz' if token == 'tech2' else base_verify(token)
        self.api.store.state['users'][accounts.FIRST_ADMIN]['verified'] = True
        self.state = self.api.store.state
        self.tech = accounts.users(self.state)['tech@example.nz']
        self.tech2 = accounts.users(self.state)['tech2@example.nz']
        self.admin = accounts.users(self.state)[accounts.FIRST_ADMIN]

    def at(self, when=NOW):
        return patch('on_call_roster.now_auckland', return_value=when)

    def mails(self):
        return list(self.api.store.state.get('mailOutbox', {}).values())

    def test_view_builds_six_month_rotation_and_does_not_mutate_state(self):
        view = on_call_roster.read(self.state, self.admin, now=NOW)
        self.assertNotIn('onCallRoster', self.state)
        self.assertEqual(view['currentWeek'], MONDAY)
        self.assertEqual(view['weekNumber'], 46)
        self.assertEqual(view['headerDates'], 'Mon 9 – Sun 15 November 2026')
        self.assertEqual(view['planMonths'], 6)
        self.assertEqual(view['planWeeks'], 26)
        self.assertEqual(len(view['rows']), 26)
        self.assertEqual(len(view['defaultPlan']), 26)
        self.assertEqual([row['status'] for row in view['rows']][:3], ['awaiting', 'awaiting', 'scheduled'])
        self.assertEqual(view['rows'][0]['technician'], 'Scott Yearbury')
        self.assertEqual(view['rows'][1]['technician'], 'Daryll Anderson')
        self.assertEqual(view['defaultPlan'][0]['technician'], 'Scott Yearbury')
        self.assertEqual(view['rows'][0]['deadlineLabel'], 'Sun 8 Nov, 5 pm')
        self.assertEqual(view['rows'][1]['deadlineLabel'], 'Sun 15 Nov, 5 pm')
        self.assertTrue(view['rows'][0]['canHandover'])
        self.assertFalse(view['rows'][0]['canAccept'])
        self.assertEqual(len(view['rows'][0]['days']), 7)
        self.assertEqual(view['rows'][0]['days'][0]['technician'], 'Scott Yearbury')
        self.assertFalse(view['rows'][0]['days'][0]['override'])
        self.assertEqual(view['rows'][0]['customDays'], 0)

    def test_admin_can_choose_eligible_staff_and_plan_six_months(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            staff_rows = timesheets.settings(self.api.store.state)['technicians']
            staff_rows.append({'name': 'Office Admin', 'rego': '', 'staffType': 'office', 'hasVehicle': False})
            self.api.store.state['staffSettings'] = {'technicians': staff_rows}
            code, body, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'eligibility',
                'eligible': ['Scott Yearbury', 'Bala Ganesh Venkatesan', 'Office Admin'],
            })
        self.assertEqual(code, 200, body)
        self.assertEqual(body['eligible'], ['Scott Yearbury', 'Bala Ganesh Venkatesan', 'Office Admin'])
        self.assertIn('Office Admin', body['order'])
        self.assertTrue(next(option for option in body['staffOptions'] if option['name'] == 'Bala Ganesh Venkatesan')['admin'])
        with self.at():
            plan = [
                {'weekStart': MONDAY, 'technician': 'Office Admin'},
                {'weekStart': '2026-11-16', 'technician': 'Bala Ganesh Venkatesan'},
            ]
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'plan', 'plan': plan})
        self.assertEqual(code, 200, body)
        self.assertEqual(body['rows'][0]['technician'], 'Office Admin')
        self.assertEqual(body['rows'][1]['technician'], 'Bala Ganesh Venkatesan')
        self.assertTrue(self.api.store.state['onCallRoster']['weeks'][MONDAY]['manual'])
        self.assertTrue(any('next six months' in mail['subject'].lower() for mail in self.mails()))
        later = on_call_roster.read(self.api.store.state, self.admin, now=NOW)
        self.assertEqual(later['defaultPlan'][0]['technician'], 'Office Admin')

    def test_plan_rejects_staff_who_are_not_eligible(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {
                'action': 'eligibility', 'eligible': ['Scott Yearbury']})[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {
                'action': 'plan', 'plan': [{'weekStart': MONDAY, 'technician': 'Daryll Anderson'}]})[0], 400)

    def test_admin_can_set_day_cover_and_confirm_without_email(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            before = len(self.mails())
            days = [
                {'date': '2026-11-09', 'technician': 'Daryll Anderson'},
                {'date': '2026-11-10', 'technician': ''},
                {'date': '2026-11-11', 'technician': None},
                {'date': '2026-11-12', 'technician': None},
                {'date': '2026-11-13', 'technician': None},
                {'date': '2026-11-14', 'technician': None},
                {'date': '2026-11-15', 'technician': None},
            ]
            code, body, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'days', 'weekStart': MONDAY, 'days': days, 'notify': False})
        self.assertEqual(code, 200, body)
        row = body['rows'][0]
        self.assertEqual(row['days'][0]['technician'], 'Daryll Anderson')
        self.assertTrue(row['days'][0]['override'])
        self.assertEqual(row['days'][1]['technician'], '')
        self.assertTrue(row['days'][1]['open'])
        self.assertTrue(row['days'][1]['override'])
        self.assertEqual(row['days'][2]['technician'], 'Scott Yearbury')
        self.assertFalse(row['days'][2]['override'])
        self.assertEqual(row['customDays'], 2)
        self.assertIn('Mon 9 Daryll Anderson', row['dayNote'])
        self.assertEqual(len(self.mails()), before)
        self.assertTrue(any(item['action'] == 'days' for item in self.api.store.state['onCallRoster']['activity']))
        with self.at():
            code, body, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'days', 'weekStart': MONDAY,
                'days': [
                    {'date': '2026-11-09', 'technician': None},
                    {'date': '2026-11-10', 'technician': None},
                ], 'notify': False})
        self.assertEqual(code, 200, body)
        self.assertEqual(body['rows'][0]['customDays'], 0)
        self.assertEqual(body['rows'][0]['days'][0]['technician'], 'Scott Yearbury')
        self.assertEqual(len(self.mails()), before)

    def test_day_cover_rejects_leave_ineligible_and_non_admin_changes(self):
        self.state['leaveRequests'] = {'leave-1': {'id': 'leave-1', 'technician': 'Daryll Anderson', 'status': 'Approved', 'dates': ['2026-11-09']}}
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            code, _, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'days', 'weekStart': MONDAY,
                'days': [{'date': '2026-11-09', 'technician': 'Daryll Anderson'}]})
            self.assertEqual(code, 409)
            code, _, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'days', 'weekStart': MONDAY,
                'days': [{'date': '2026-11-09', 'technician': 'Not on the roster'}]})
            self.assertEqual(code, 400)
            code, _, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'days', 'weekStart': MONDAY,
                'days': [{'date': '2026-11-16', 'technician': ''}]})
            self.assertEqual(code, 400)
            code, _, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'days', 'weekStart': MONDAY,
                'days': [{'date': '2026-11-09', 'technician': ''}]}, token='tech')
            self.assertEqual(code, 403)

    def test_admin_quiet_confirmation_skips_emails_for_roster_changes(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            before = len(self.mails())
            code, body, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'handover', 'weekStart': MONDAY, 'technician': 'Daryll Anderson', 'notify': False})
            self.assertEqual(code, 200, body)
            self.assertEqual(len(self.mails()), before)
            order = ['Daryll Anderson', 'Scott Yearbury']
            for name in body['eligible']:
                if name not in order:
                    order.append(name)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'order', 'order': order, 'notify': False})
            self.assertEqual(code, 200, body)
            self.assertEqual(len(self.mails()), before)
            code, body, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'plan', 'plan': [{'weekStart': '2026-11-23', 'technician': 'Daryll Anderson'}], 'notify': False})
            self.assertEqual(code, 200, body)
            self.assertEqual(len(self.mails()), before)
            code, body, _ = self.api.call('/api/on-call', 'POST', {
                'action': 'eligibility', 'eligible': [name for name in body['eligible'] if name != 'Daryll Anderson'], 'notify': False})
            self.assertEqual(code, 200, body)
            self.assertEqual(len(self.mails()), before)

    def test_technician_accepts_own_week_and_everyone_is_emailed(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': MONDAY}, token='tech')
        self.assertEqual(code, 200, body)
        row = body['rows'][0]
        self.assertEqual(row['status'], 'accepted')
        self.assertTrue(row['canAccept'] is False)
        self.assertEqual(row['acceptedBy'], 'tech@example.nz')
        mails = self.mails()
        self.assertEqual({mail['to'] for mail in mails}, {accounts.FIRST_ADMIN, 'nikita.trident2024@gmail.com', 'tech@example.nz', 'tech2@example.nz'})
        self.assertTrue(all(mail['status'] == 'preview' for mail in mails))
        self.assertTrue(all('Week 46' in mail['subject'] for mail in mails))

    def test_accept_requires_the_assigned_technician(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': MONDAY}, token='tech2')[0], 403)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': MONDAY})[0], 403)
        self.assertEqual(on_call_roster.read(self.api.store.state, self.tech2, now=NOW)['rows'][0]['status'], 'awaiting')

    def test_handover_to_another_technician_and_open_pool(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'handover', 'weekStart': MONDAY, 'technician': 'Daryll Anderson'}, token='tech')
        self.assertEqual(code, 200, body)
        record = self.api.store.state['onCallRoster']['weeks'][MONDAY]
        self.assertEqual(record['technician'], 'Daryll Anderson')
        self.assertEqual(record['status'], 'awaiting')
        self.assertIn('handed Week 46 to Daryll Anderson', next(mail['body'] for mail in self.mails() if mail['to'] == 'tech2@example.nz'))
        with self.at():
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'release', 'weekStart': MONDAY}, token='tech2')[0], 200)
        record = self.api.store.state['onCallRoster']['weeks'][MONDAY]
        self.assertEqual(record['status'], 'open')
        self.assertEqual(record['technician'], '')
        self.assertTrue(any('open pool' in mail['body'] for mail in self.mails()))

    def test_release_then_first_grab_wins(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'release', 'weekStart': MONDAY}, token='tech')[0], 200)
            first = self.api.call('/api/on-call', 'POST', {'action': 'grab', 'weekStart': MONDAY}, token='tech2')
            second = self.api.call('/api/on-call', 'POST', {'action': 'grab', 'weekStart': MONDAY}, token='tech')
        self.assertEqual(first[0], 200, first[1])
        self.assertEqual(first[1]['rows'][0]['technician'], 'Daryll Anderson')
        self.assertEqual(first[1]['rows'][0]['status'], 'accepted')
        self.assertEqual(second[0], 409)
        self.assertEqual(self.api.store.state['onCallRoster']['weeks'][MONDAY]['technician'], 'Daryll Anderson')

    def test_order_is_admin_only_and_preserves_accepted_week(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': MONDAY}, token='tech')[0], 200)
            order = ['Daryll Anderson', 'Scott Yearbury', 'Bala Ganesh Venkatesan', 'Andrew Thomas', 'Rick Leef', 'Allan Burney', 'Joby Shearing', 'Jackie Gough']
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'order', 'order': order}, token='tech')[0], 403)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'order', 'order': order})
        self.assertEqual(code, 200, body)
        self.assertEqual(body['order'][0], 'Daryll Anderson')
        current = self.api.store.state['onCallRoster']['weeks'][MONDAY]
        self.assertEqual(current['technician'], 'Scott Yearbury')
        self.assertEqual(current['status'], 'accepted')
        self.assertEqual(self.api.store.state['onCallRoster']['weeks']['2026-11-16']['technician'], 'Scott Yearbury')
        self.assertTrue(any('rotation order' in mail['subject'].lower() for mail in self.mails()))

    def test_future_scheduled_week_cannot_be_accepted_early(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': '2026-11-23'}, token='admin')
        self.assertEqual(code, 409, body)
        self.assertEqual(self.api.store.state['onCallRoster']['weeks']['2026-11-23']['status'], 'scheduled')

    def test_acceptance_deadline_opens_next_week_to_the_pool(self):
        sunday = dt.datetime(2026, 11, 15, 18, 0, tzinfo=NZ)
        view = on_call_roster.read(self.state, self.admin, now=sunday)
        self.assertEqual(view['rows'][1]['status'], 'open')
        self.assertEqual(view['rows'][1]['technician'], '')
        self.assertTrue(view['rows'][1]['canGrab'])
        with self.at(sunday):
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'grab', 'weekStart': '2026-11-16'}, token='tech2')
        self.assertEqual(code, 200, body)
        self.assertEqual(body['rows'][1]['technician'], 'Daryll Anderson')
        self.assertTrue(any('open to all technicians' in mail['body'] for mail in self.mails()))

    def test_admin_can_assign_an_open_week(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'release', 'weekStart': MONDAY}, token='tech')[0], 200)
            view = on_call_roster.read(self.api.store.state, self.admin, now=NOW)
            self.assertTrue(view['rows'][0]['canHandover'])
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'handover', 'weekStart': MONDAY, 'technician': 'Daryll Anderson'})
        self.assertEqual(code, 200, body)
        self.assertEqual(body['rows'][0]['technician'], 'Daryll Anderson')
        self.assertEqual(body['rows'][0]['status'], 'awaiting')

    def test_week_boundary_is_auckland_monday_midnight(self):
        before = dt.datetime(2026, 11, 15, 23, 59, tzinfo=NZ)
        after = dt.datetime(2026, 11, 16, 0, 0, tzinfo=NZ)
        self.assertEqual(on_call_roster.read(self.state, self.admin, now=before)['currentWeek'], '2026-11-09')
        self.assertEqual(on_call_roster.read(self.state, self.admin, now=after)['currentWeek'], '2026-11-16')

    def test_approved_leave_blocks_handover_and_grab(self):
        self.state['leaveRequests'] = {'leave-1': {'id': 'leave-1', 'technician': 'Daryll Anderson', 'status': 'Approved', 'dates': ['2026-11-09', '2026-11-10']}}
        with self.assertRaisesRegex(Problem, 'approved leave'):
            on_call_roster.action(self.state, {'action': 'handover', 'weekStart': MONDAY, 'technician': 'Daryll Anderson'}, self.admin, now=NOW)
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'release', 'weekStart': MONDAY}, token='tech')[0], 200)
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'grab', 'weekStart': MONDAY}, token='tech2')
        self.assertEqual(code, 409, body)

    def test_rollover_queues_once_and_change_keys_are_deduplicated(self):
        seeded = on_call_roster.initialise(self.state, now=NOW)
        result, count = reminders.due_reminders(seeded, NOW)
        self.assertGreaterEqual(count, 2)
        subjects = [mail['subject'] for mail in result['mailOutbox'].values()]
        self.assertTrue(any('Accept your on-call week' in subject for subject in subjects))
        again, count2 = reminders.due_reminders(result, NOW)
        self.assertEqual(count2, 0)
        self.assertEqual(len(again['mailOutbox']), len(result['mailOutbox']))

    def test_repeated_acceptance_is_rejected_without_duplicate_mail(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': MONDAY}, token='tech')[0], 200)
            before = len(self.mails())
            self.assertEqual(self.api.call('/api/on-call', 'POST', {'action': 'accept', 'weekStart': MONDAY}, token='tech')[0], 409)
        self.assertEqual(len(self.mails()), before)

    def test_resend_only_sends_to_the_assigned_technician(self):
        with self.at():
            self.assertEqual(self.api.call('/api/on-call')[0], 200)
            before = len(self.mails())
            code, body, _ = self.api.call('/api/on-call', 'POST', {'action': 'resend', 'weekStart': MONDAY})
        self.assertEqual(code, 200, body)
        new = self.mails()[before:]
        self.assertEqual([mail['to'] for mail in new], ['tech@example.nz'])
        self.assertIn('Sun 8 Nov, 5 pm', new[0]['body'])

    def test_master_switch_blocks_roster_without_initialising_it(self):
        self.api.store.state['reminderSettings'] = {**reminders.DEFAULTS, 'onCallEnabled': False}
        with self.at():
            code, body, _ = self.api.call('/api/on-call')
        self.assertEqual(code, 200, body)
        self.assertFalse(body['enabled'])
        self.assertTrue(body['isAdmin'])
        self.assertIn('turned off', body['message'])
        self.assertNotIn('onCallRoster', self.api.store.state)
        with self.at():
            tech_code, tech_body, _ = self.api.call('/api/on-call', token='tech')
            blocked, blocked_body, _ = self.api.call('/api/on-call', 'POST', {'action': 'release', 'weekStart': MONDAY})
        self.assertEqual(tech_code, 200, tech_body)
        self.assertFalse(tech_body['isAdmin'])
        self.assertEqual(blocked, 409, blocked_body)
        self.assertIn('turned off', blocked_body['error'])
        self.assertNotIn('onCallRoster', self.api.store.state)
        with self.assertRaisesRegex(Problem, 'turned off'):
            on_call_roster.action(self.api.store.state, {'action': 'accept', 'weekStart': MONDAY}, self.tech, now=NOW)

    def test_master_switch_pauses_rollover_and_cancels_pending_mail(self):
        seeded = on_call_roster.initialise(self.state, now=NOW)
        reminders.queue(seeded, 'tech@example.nz', 'Accept your on-call week', 'Body', 'oncall')
        seeded['reminderSettings'] = {**reminders.DEFAULTS, 'onCallEnabled': False}
        seeded['stockTakeSettings'] = {'intervalDays': 90, 'automatic': False}
        before = len(seeded['mailOutbox'])
        with self.at():
            self.assertEqual(on_call_roster.rollover(seeded, NOW), 0)
            result, count = reminders.due_reminders(seeded, NOW)
        self.assertEqual(count, 0)
        self.assertEqual(len(result['mailOutbox']), before)
        store = test_accounts.MemoryStore(result)
        self.assertEqual(reminders.deliver(store, local=True), 1)
        mail = next(iter(store.state['mailOutbox'].values()))
        self.assertEqual(mail['status'], 'cancelled')
        self.assertEqual(mail['cancelReason'], 'On-call function turned off')

    def test_reenabling_keeps_the_existing_roster_and_history(self):
        seeded = on_call_roster.initialise(self.state, now=NOW)
        self.api.store.state['onCallRoster'] = seeded['onCallRoster']
        weeks = copy.deepcopy(seeded['onCallRoster']['weeks'])
        self.api.store.state['reminderSettings'] = {**reminders.DEFAULTS, 'onCallEnabled': False}
        with self.at():
            disabled, view, _ = self.api.call('/api/on-call')
        self.assertEqual(disabled, 200, view)
        self.assertFalse(view['enabled'])
        self.api.store.state['reminderSettings']['onCallEnabled'] = True
        with self.at():
            enabled, view, _ = self.api.call('/api/on-call')
        self.assertEqual(enabled, 200, view)
        self.assertTrue(view['enabled'])
        self.assertEqual(len(view['rows']), 26)
        self.assertEqual(self.api.store.state['onCallRoster']['weeks'], weeks)

    def test_unrelated_state_is_preserved(self):
        self.state['quotes'] = {'a': 1}
        self.state['stock'] = {'b': 2}
        result = on_call_roster.action(self.state, {'action': 'accept', 'weekStart': MONDAY}, self.tech, now=NOW)
        self.assertEqual(result['quotes'], {'a': 1})
        self.assertEqual(result['stock'], {'b': 2})
        self.assertNotIn('onCallRoster', self.state)


if __name__ == '__main__':
    unittest.main()
