"""Due-date calculations, durable mail queue, and TLS SMTP delivery."""
import copy, datetime as dt, os, smtplib, ssl, uuid
from email.message import EmailMessage
from zoneinfo import ZoneInfo
from core import Problem
import accounts, vehicles, stocktake_sessions

DEFAULTS = {'timesheetWeekday': 4, 'timesheetTime': '17:00', 'timesheetLeadHours': 24, 'timesheetRepeatHours': 24, 'vehicleLeadDays': 7, 'automaticTimesheets': False, 'automaticVehicles': False, 'onCallEnabled': True, 'timesheetRecipients': None, 'vehicleRecipients': None, 'stocktakeRecipients': None, 'leaveRecipients': []}

def settings(state):
    return {**DEFAULTS, **state.get('reminderSettings', {})}

def on_call_enabled(state):
    """Default to enabled so existing saved settings keep their current behaviour."""
    return settings(state).get('onCallEnabled', True) is not False

def recipient_options(state):
    return sorted([{'email':u['email'],'name':u.get('technician') or u.get('name') or u['email'],
                    'technician':bool(u.get('technician')),'admin':u.get('role')=='admin',
                    'active':bool(u.get('active')),'verified':bool(u.get('verified'))}
                   for u in accounts.users(state).values()],key=lambda u:(u['name'].lower(),u['email']))

def recipient_choices(state, key):
    users = recipient_options(state)
    if key in ('stocktakeRecipients', 'leaveRecipients'):
        return {u['email'] for u in users if u['admin']}
    return {u['email'] for u in users if u['technician']}

def settings_view(state):
    take=stocktake_sessions.status(state)
    return {**settings(state),'recipientOptions':recipient_options(state),
            'stocktakeIntervalDays':take['intervalDays'],'automaticStocktakes':take['automatic'],
            'stocktakeLastCompleted':take['lastCompleted'],'stocktakeNextDue':take['nextDue']}

def save_settings(state, data):
    if not isinstance(data, dict): raise Problem(400, 'Invalid reminder settings.')
    for key, lo, hi in [('timesheetWeekday', 0, 6), ('timesheetLeadHours', 0, 168), ('vehicleLeadDays', 0, 30)]:
        if type(data.get(key)) is not int or not lo <= data[key] <= hi: raise Problem(400, 'Enter valid reminder timing.')
    import re
    if not isinstance(data.get('timesheetTime'), str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', data['timesheetTime']): raise Problem(400, 'Choose a valid time sheet due time.')
    if any(type(data.get(k)) is not bool for k in ('automaticTimesheets', 'automaticVehicles')): raise Problem(400, 'Choose whether automatic reminders are enabled.')
    if 'onCallEnabled' in data and type(data['onCallEnabled']) is not bool: raise Problem(400, 'Choose whether the on-call function is enabled.')
    cfg=settings(state)
    for key in DEFAULTS:
        if key.endswith('Recipients'):
            if key not in data:continue  # Older clients must preserve saved recipient choices.
            values=data[key]
            if key=='leaveRecipients' and values is None:raise Problem(400,'Choose the admins who receive leave notifications.')
            if values is not None:
                if not isinstance(values,list) or any(not isinstance(v,str) for v in values):raise Problem(400,'Choose valid reminder recipients.')
                choices=recipient_choices(state,key)
                existing=set(cfg.get(key) or [])
                if any(v not in choices and v not in existing for v in values):raise Problem(400,'Choose staff accounts for time sheets and vehicles, or admin accounts for stock takes and leave notifications. Refresh the page if staff changed.')
                values=sorted({v for v in values if v in choices})
            cfg[key]=values
        elif key=='onCallEnabled':
            if key in data:cfg[key]=data[key]
        elif key!='timesheetRepeatHours':cfg[key]=data[key]
    repeat=data.get('timesheetRepeatHours',cfg['timesheetRepeatHours'])
    if type(repeat) is not int or not 1<=repeat<=168:raise Problem(400,'Enter a follow-up interval from 1 to 168 hours.')
    cfg['timesheetRepeatHours']=repeat
    result=copy.deepcopy(state)
    result['reminderSettings']=cfg
    if not cfg['onCallEnabled'] and on_call_enabled(state):
        cancelled_at=dt.datetime.now(dt.timezone.utc).isoformat()
        for mail in result.get('mailOutbox',{}).values():
            if mail.get('kind')=='oncall' and mail.get('status')=='queued':
                mail.update(status='cancelled',finishedAt=cancelled_at,cancelReason='On-call function turned off')
    if 'stocktakeIntervalDays' in data or 'automaticStocktakes' in data:
        take=stocktake_sessions.config(state)
        interval=data.get('stocktakeIntervalDays',take['intervalDays']);automatic=data.get('automaticStocktakes',take['automatic'])
        if type(interval) is not int or not 1<=interval<=730:raise Problem(400,'Enter a stock take interval from 1 to 730 days.')
        if type(automatic) is not bool:raise Problem(400,'Choose whether automatic stock take reminders are enabled.')
        result['stockTakeSettings']={**state.get('stockTakeSettings',{}),'intervalDays':interval,'automatic':automatic}
    return result

def recipient_selected(cfg,kind,email):
    selected=cfg[{'timesheet':'timesheetRecipients','vehicle':'vehicleRecipients','stocktake':'stocktakeRecipients'}[kind]]
    return selected is None or email in selected


def mail_mode(local):
    # Local development never sends business email; previews remain private.
    return 'preview' if local else 'smtp' if os.environ.get('SMTP_HOST') and os.environ.get('SMTP_FROM') else 'unconfigured'

def require_mail(local):
    if mail_mode(local) == 'unconfigured': raise Problem(503, 'Email delivery is not configured. Ask your administrator to connect the email service.')


def within_delivery_hours(state, now=None):
    """Business email is held until the saved normal work hours."""
    zone = ZoneInfo('Pacific/Auckland')
    now = (now or dt.datetime.now(zone)).astimezone(zone)
    cfg = state.get('timeSettings') or {}
    try:
        start = dt.time.fromisoformat(cfg.get('start', '07:30'))
        finish = dt.time.fromisoformat(cfg.get('finish', '16:00'))
    except (TypeError, ValueError):
        return True
    if finish <= start:
        return True
    return start <= now.time() < finish


def queue(state, recipient, subject, body, kind, key=None, context=None):
    if kind=='oncall' and not on_call_enabled(state): return False
    mails = state.setdefault('mailOutbox', {})
    if key and any(m.get('dedupe') == key for m in mails.values()): return False
    mid = str(uuid.uuid4())
    mails[mid] = {'id': mid, 'to': recipient, 'subject': subject, 'body': body, 'kind': kind, 'status': 'queued', 'createdAt': dt.datetime.now(dt.timezone.utc).isoformat(), 'dedupe': key or ''}
    if context:mails[mid]['context']=context
    # Keep pending mail and a bounded history; automatic dedupe keys are separate.
    finished = [k for k, m in mails.items() if m['status'] in ('sent', 'preview', 'failed', 'cancelled')]
    for k in finished[:-300]: del mails[k]
    return True

def sheet_submitted(state, technician, week):
    return any((sheet.get('technician') or '').casefold()==technician.casefold() and sheet.get('weekStart')==week for sheet in state.get('timesheets',{}).values())


def sheet_first_reminder(due, week, cfg):
    finished=dt.datetime.combine(week+dt.timedelta(days=7),dt.time(),ZoneInfo('Pacific/Auckland'))
    # Lead hours are real elapsed hours; no email for an unfinished week.
    proposed=(due.astimezone(dt.timezone.utc)-dt.timedelta(hours=cfg['timesheetLeadHours'])).astimezone(ZoneInfo('Pacific/Auckland'))
    return max(finished,proposed)


def sheet_progress(state,row):
    saved=state.get('timesheetReminderCycles',{}).get(row['id'])
    if saved:return saved
    # Keep already-sent legacy reminders in the four-email limit on upgrade.
    marks={k:v for k,v in state.get('reminderSentKeys',{}).items() if k.startswith(row['id']+':')}
    stamps=[]
    for key,value in marks.items():
        mail=next((m for m in state.get('mailOutbox',{}).values() if m.get('dedupe')==key),{})
        try:
            stamp=dt.datetime.fromisoformat(mail.get('createdAt') or value)
            if stamp.tzinfo is None:stamp=dt.datetime.combine(stamp.date(),dt.time(23,59,59),ZoneInfo('Pacific/Auckland'))
            stamps.append(stamp)
        except (ValueError,TypeError):continue
    return {'recipient':row['recipient'],'technician':row['name'],'weekStart':row['weekStart'],'count':min(4,len(marks)),'lastQueuedAt':max(stamps).isoformat() if stamps else None}


def sheet_next_at(row,progress,cfg):
    if progress['count']>=4:return None
    first=sheet_first_reminder(dt.datetime.fromisoformat(row['due']),dt.date.fromisoformat(row['weekStart']),cfg).astimezone(dt.timezone.utc)
    if progress['lastQueuedAt']:
        next_time=dt.datetime.fromisoformat(progress['lastQueuedAt']).astimezone(dt.timezone.utc)+dt.timedelta(hours=cfg['timesheetRepeatHours'])
        first=max(first,next_time)
    return first.astimezone(ZoneInfo('Pacific/Auckland'))


def dashboard(state, now=None):
    now = now or dt.datetime.now(ZoneInfo('Pacific/Auckland'))
    now = now.astimezone(ZoneInfo('Pacific/Auckland'))
    cfg = settings(state)
    active_users = [u for u in accounts.users(state).values() if u['active'] and u.get('technician')]
    rows = []
    monday = now.date() - dt.timedelta(days=now.weekday())
    for user in active_users:
        # New cycles always concern the previous completed week. Continue a started
        # older cycle when a long configured interval crosses into another week.
        weeks={monday-dt.timedelta(days=7)}
        for cycle in state.get('timesheetReminderCycles',{}).values():
            if cycle.get('recipient')!=user['email'] or (cycle.get('technician') or '').casefold()!=user['technician'].casefold() or cycle.get('count',0)>=4:continue
            try:week=dt.date.fromisoformat(cycle['weekStart'])
            except (KeyError,ValueError,TypeError):continue
            if monday-dt.timedelta(days=35)<=week<monday:weeks.add(week)
        for week in sorted(weeks):
            if sheet_submitted(state,user['technician'],week.isoformat()):continue
            due=dt.datetime.combine(week+dt.timedelta(days=7+cfg['timesheetWeekday']),dt.time.fromisoformat(cfg['timesheetTime']),ZoneInfo('Pacific/Auckland'))
            first=sheet_first_reminder(due,week,cfg)
            row={'id':'sheet:'+user['email']+':'+week.isoformat(),'kind':'timesheet','recipient':user['email'],'name':user['technician'],'weekStart':week.isoformat(),'due':due.isoformat(),'firstReminderAt':first.isoformat(),'hoursRemaining':round((due-now).total_seconds()/3600,1)}
            progress=sheet_progress(state,row)
            row['remindersQueued']=progress['count']
            row['reminderLimit']=4
            next_time=sheet_next_at(row,progress,cfg)
            row['nextReminderAt']=next_time.isoformat() if next_time else None
            rows.append(row)
    for vehicle in vehicles.active_fleet(state):
        if not vehicle['active']: continue
        checks = [c for c in state.get('vehicleChecks', {}).values() if c['vehicleId'] == vehicle['id']]
        check = max(checks, key=lambda c: (c['checkDate'], c['createdAt'])) if checks else {}
        baseline = vehicle.get('baseline', {})
        if baseline.get('checkDate', '') > check.get('checkDate', ''): check = baseline
        checkdate = check.get('checkDate')
        due = check.get('nextCheckDue') or ((dt.date.fromisoformat(checkdate) + dt.timedelta(days=30)).isoformat() if checkdate else '')
        user = next((u for u in active_users if u['technician'] == vehicle['driver']), None)
        rows.append({'id': 'vehicle:' + vehicle['id'], 'kind': 'vehicle', 'vehicleId': vehicle['id'], 'registration': vehicle['registration'], 'name': vehicle['driver'], 'recipient': user['email'] if user else '', 'due': due, 'daysRemaining': (dt.date.fromisoformat(due) - now.date()).days if due else None})
    take=stocktake_sessions.status(state,now.date())
    for user in accounts.users(state).values():
        if user['active'] and user.get('role')=='admin':
            rows.append({'id':'stocktake:'+user['email'],'kind':'stocktake','recipient':user['email'],'name':user.get('name') or user['email'],'due':take['nextDue'],'daysRemaining':take['daysRemaining'],'lastCompleted':take['lastCompleted']})
    return rows

def enqueue_reminder(state, row, automatic=False, now=None):
    if not row['recipient']: raise Problem(400, 'Link the assigned driver to an active user in Settings before sending a reminder.')
    from accounts import users
    if not users(state)[row['recipient']].get('verified'): raise Problem(400, 'The recipient must confirm their email before receiving reminders.')
    now = now or dt.datetime.now(ZoneInfo('Pacific/Auckland'))
    if row['kind'] == 'stocktake':
        subject='Stocktake reminder · '+row['due']
        body=f"Hello {row['name']},\n\nA stocktake is due on {row['due']}. Last completed: {row['lastCompleted'] or 'Not yet recorded'}.\n\nSign in to Trident, open Stock and choose Start stock take.\n\nTrident Community Equipment"
    elif row['kind'] == 'vehicle':
        remaining = row['daysRemaining']
        timing = 'has no recorded check; please complete one' if remaining is None else f'is overdue by {abs(remaining)} days' if remaining < 0 else 'is due today' if remaining == 0 else f'is due in {remaining} days'
        subject = 'Vehicle check reminder · ' + (row['registration'] or row['vehicleId'])
        body = f"Hello {row['name']},\n\nYour vehicle check for {row['registration'] or row['vehicleId']} {timing}.\nDue date: {row['due'] or 'No check recorded'}.\n\nPlease sign in to Trident and submit a vehicle check.\n\nTrident Community Equipment"
    else:
        subject = 'Weekly time sheet reminder · ' + row['weekStart']
        body = f"Hello {row['name']},\n\nYour time sheet for the week starting {row['weekStart']} is still awaiting submission.\nDue: {row['due']} (Pacific/Auckland).\n\nPlease sign in to Trident, sign and submit your time sheet.\n\nTrident Community Equipment"
    context={'technician':row['name'],'weekStart':row['weekStart']} if row['kind']=='timesheet' else None
    if automatic and row['kind']=='timesheet':
        cfg=settings(state);progress=sheet_progress(state,row)
        next_time=sheet_next_at(row,progress,cfg)
        if sheet_submitted(state,row['name'],row['weekStart']) or next_time is None or now.astimezone(dt.timezone.utc)<next_time.astimezone(dt.timezone.utc):return False
        key=f"timesheet-cycle:{row['recipient']}:{row['weekStart']}:{progress['count']+1}"
        body+=f"\n\nAutomatic reminder {progress['count']+1} of 4. Further reminders stop when this week's time sheet is submitted."
        if not queue(state,row['recipient'],subject,body,row['kind'],key,context):return False
        state.setdefault('timesheetReminderCycles',{})[row['id']]={**progress,'count':progress['count']+1,'lastQueuedAt':now.isoformat()}
        return True
    key = f"{row['id']}:{row['due']}:{now.date().isoformat()}"
    # Vehicle and stock take reminders retain their daily deduplication.
    if automatic and key in state.get('reminderSentKeys', {}): return False
    if queue(state, row['recipient'], subject, body, row['kind'], key if automatic else None,context):
        if automatic:
            marks = state.setdefault('reminderSentKeys', {})
            marks[key] = now.date().isoformat()
            state['reminderSentKeys'] = {k: v for k, v in marks.items() if v >= (now.date() - dt.timedelta(days=45)).isoformat()}
        return True
    return False


def due_reminders(state, now=None):
    result = copy.deepcopy(state)
    now = (now or dt.datetime.now(ZoneInfo('Pacific/Auckland'))).astimezone(ZoneInfo('Pacific/Auckland'))
    cfg = settings(state)
    count = 0
    if cfg['onCallEnabled'] and state.get('onCallRoster'):
        import on_call_roster
        count += on_call_roster.rollover(result, now)
    for row in dashboard(state, now):
        enabled = cfg['automaticVehicles'] if row['kind'] == 'vehicle' else cfg['automaticTimesheets']
        due = (row['daysRemaining'] is None or row['daysRemaining'] <= cfg['vehicleLeadDays']) if row['kind'] == 'vehicle' else (row['kind']=='stocktake' or now >= dt.datetime.fromisoformat(row['due']) - dt.timedelta(hours=cfg['timesheetLeadHours']))
        if row['kind']=='stocktake':
            enabled=stocktake_sessions.config(state)['automatic'];due=row['daysRemaining']<=0
        if enabled and due and row['recipient'] and recipient_selected(cfg,row['kind'],row['recipient']) and accounts.users(state)[row['recipient']].get('verified'):
            count += enqueue_reminder(result, row, True, now)
    return result, count

def deliver(store, local=False, now=None):
    """Claim mail before sending: concurrent runners cannot send the same entry."""
    require_mail(local)
    if not local:
        _, current = store.read()
        if not within_delivery_hours(current, now):
            return 0
    processed = 0
    for _ in range(100):
        revision, state = store.read()
        item = next((m for m in state.get('mailOutbox', {}).values() if m['status'] == 'queued'), None)
        if not item: break
        mid = item['id']
        if item['kind']=='oncall' and not on_call_enabled(state):
            state['mailOutbox'][mid].update(status='cancelled',finishedAt=dt.datetime.now(dt.timezone.utc).isoformat(),cancelReason='On-call function turned off')
            if store.commit(revision,state):processed+=1
            continue
        context=item.get('context',{})
        if item['kind']=='timesheet' and context.get('technician') and sheet_submitted(state,context['technician'],context['weekStart']):
            state['mailOutbox'][mid].update(status='cancelled',finishedAt=dt.datetime.now(dt.timezone.utc).isoformat(),cancelReason='Time sheet submitted')
            if store.commit(revision,state):processed+=1
            continue
        state['mailOutbox'][mid]['status'] = 'preview' if local else 'sending'
        if not store.commit(revision, state): continue
        if local:
            processed += 1
            continue
        status = 'sent'
        try:
            msg = EmailMessage()
            msg['From'], msg['To'], msg['Subject'] = os.environ['SMTP_FROM'], item['to'], item['subject']
            msg.set_content(item['body'])
            port = int(os.environ.get('SMTP_PORT', '587'))
            context = ssl.create_default_context()
            factory = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
            kwargs = {'context': context} if port == 465 else {}
            with factory(os.environ['SMTP_HOST'], port, timeout=20, local_hostname='trice.nz', **kwargs) as smtp:
                if port != 465: smtp.starttls(context=context)
                if os.environ.get('SMTP_USER'): smtp.login(os.environ['SMTP_USER'], os.environ['SMTP_PASSWORD'])
                smtp.send_message(msg)
        except Exception as mail_error:
            # A delivery error can be ambiguous; never retry silently.
            import logging
            logging.exception('SMTP delivery failed: %s; code=%s', type(mail_error).__name__, getattr(mail_error, 'smtp_code', 'none'))
            status = 'failed'
        for _ in range(10):
            rev, current = store.read()
            if mid not in current.get('mailOutbox', {}): break
            current['mailOutbox'][mid].update(status=status, finishedAt=dt.datetime.now(dt.timezone.utc).isoformat())
            if current['mailOutbox'][mid]['kind'] == 'account': current['mailOutbox'][mid]['body'] = 'Confirmation link removed after delivery attempt. Request a new email if needed.'
            if store.commit(rev, current): break
        processed += 1
    return processed


def archive_mail(state,data,actor):
    if not isinstance(data,dict) or type(data.get('archived')) is not bool:
        raise Problem(400,'Choose whether to archive or restore this email.')
    ids=data.get('ids') if 'ids' in data else [data.get('id')]
    if not isinstance(ids,list) or not ids or any(not isinstance(mid,str) or mid not in state.get('mailOutbox',{}) for mid in ids):
        raise Problem(404,'One or more emails no longer exist. Refresh emails and try again.')
    if 'ids' in data and data['archived'] is not True:
        raise Problem(400,'Bulk archive requires Archive all emails.')
    result=copy.deepcopy(state)
    stamp=dt.datetime.now(dt.timezone.utc).isoformat()
    for mid in set(ids):
        message=result['mailOutbox'][mid]
        if bool(message.get('archived'))==data['archived']:continue
        message.update(archived=data['archived'],archivedAt=stamp if data['archived'] else '',archivedBy=actor if data['archived'] else '')
    return result


def scheduler_status(state, local=False, now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    last=state.get('reminderJob',{})
    if local:status='preview'
    elif not os.environ.get('REMINDER_JOB_TOKEN'):status='not-connected'
    elif not last.get('finishedAt'):status='not-running'
    else:
        try:age=(now-dt.datetime.fromisoformat(last['finishedAt'])).total_seconds()
        except (ValueError,TypeError):age=999999
        status='running' if 0<=age<1200 else 'stale'
    return {'status':status,'lastRunAt':last.get('finishedAt'),'lastQueued':last.get('queued',0),'lastProcessed':last.get('processed',0),'timezone':'Pacific/Auckland'}

def record_run(store, queued, processed):
    for _ in range(10):
        revision,state=store.read()
        state['reminderJob']={'finishedAt':dt.datetime.now(dt.timezone.utc).isoformat(),'queued':queued,'processed':processed}
        if store.commit(revision,state):return
    raise Problem(409,'Reminder run finished, but its status could not be saved. Check Email history before retrying.')


def queue_leave_notifications(state, entry, submitted=False):
    """Save event mail alongside the leave change; the normal outbox handles delivery."""
    eligible=[u for u in accounts.users(state).values() if u.get('active') and u.get('verified')]
    technicians=[u for u in eligible if (u.get('technician') or '').casefold()==entry['technician'].casefold()]
    # Technician identity, never the admin submitting on their behalf, determines receipts.
    link='https://trident-dashboard.admintrident01.workers.dev/#leave'
    dates=f"{entry['startDate']} to {entry['endDate']}"
    summary=f"Technician: {entry['technician']}\nLeave type: {entry.get('leaveType','Leave')}\nDates: {dates}\nHours per day: {entry['hoursPerDay']:g}\nTotal hours: {entry['totalHours']:g}"
    if entry.get('startTime'):summary+=f"\nTime each day: {entry['startTime']} to {entry['endTime']}"
    if entry.get('dailyBreakdown'):
        summary=f"Technician: {entry['technician']}\nDates: {dates}\nTotal hours: {entry['totalHours']:g}\nDaily breakdown:"
        for row in entry['dailyBreakdown']:
            summary+=f"\n{row['date']}: {row.get('leaveType',entry.get('leaveType','Leave'))} · {row.get('startTime','Full day')}"+(f"–{row['endTime']}" if row.get('endTime') else '')+f" · {row['hoursPerDay']:g}h"
            if row.get('startTime'):summary+=f" · unpaid lunch excluded {row['lunchHours']:g}h"
    event='submitted' if submitted else entry['status'].lower()
    key=f"leave:{entry['id']}:{entry['revision']}:{event}"
    if submitted:
        selected=settings(state)['leaveRecipients'] or []
        for user in eligible:
            if user.get('role')=='admin' and user['email'] in selected:
                queue(state,user['email'],'Leave request submitted — '+entry['technician'],
                      f"A leave request is waiting for review.\n\n{summary}\n\nReview the request securely: {link}", 'leave',key+':review:'+user['email'])
        subject='Leave request received'
        body=f"Your leave request has been submitted and is awaiting approval. It is not approved yet.\n\n{summary}"
    else:
        label={'Approved':'approved','Declined':'rejected','Cancelled':'cancelled'}[entry['status']]
        subject='Leave request '+label
        body=f"Your leave request has been {label}.\n\n{summary}"
        if entry.get('decisionNotes'):
            body+=('\n\nReason for rejection: ' if entry['status']=='Declined' else '\n\nDecision notes: ')+entry['decisionNotes']
    for user in technicians:
        queue(state,user['email'],subject,body+f"\n\nView your leave: {link}",'leave',key+':staff:'+user['email'])
