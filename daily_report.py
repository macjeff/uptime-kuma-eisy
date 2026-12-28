"""Daily report: one UD Mobile and/or spoken message at a time of day.
Off until the setting report_time is filled in (for example 7:00 AM or 07:00). It goes to UD Mobile
when phone_alerts = yes and is spoken when alexa_alerts = yes. report_group sends it to another UD
Mobile group than alert_group. What the report says is decided by report() in phone_rules.py."""
import json
import logging
import os
import re
import threading
import time

LOGGER = logging.getLogger('udi_interface')

WARMUP = 240   # seconds, so real readings replace the starting values
LATE = 90      # minutes: a report later than this after its time waits for tomorrow


def parse_time(value):
    """'7:00 AM', '7am', '07:00', '19:30' -> (hour, minute), or None."""
    m = re.match(r'^\s*(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\s*$', str(value or '').lower())
    if not m:
        return None
    hour, minute, half = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if half == 'pm' and hour < 12:
        hour += 12
    if half == 'am' and hour == 12:
        hour = 0
    if hour > 23 or minute > 59:
        return None
    return hour, minute


def body(ctl):
    import phone_alerts
    import phone_rules
    return phone_rules.report(list(ctl.poly.nodes()), phone_alerts._text, phone_alerts._number)


def _mine(ctl, p):
    """The settings, with this eisy's own persist/phone_local.json on top when the plugin has one."""
    import phone_alerts
    return getattr(phone_alerts, 'local', lambda c, q: q)(ctl, p)


def send_now(ctl, p):
    """Send the report to every channel that is turned on. True if something was sent."""
    import phone_alerts
    p = _mine(ctl, p)
    import say_alerts
    from phone_rules import TITLE
    words = body(ctl)
    if not words:
        return False
    sent = False
    if phone_alerts.enabled(p):
        group = str(p.get('report_group', '')).strip() or str(p.get('alert_group', '')).strip()
        sent = phone_alerts.send(ctl, TITLE, words, dict(p, alert_group=group)) or sent
    if say_alerts.enabled(p):
        sent = say_alerts.say(ctl, p, TITLE, words) or sent
    return sent


def _run(ctl, attr):
    path = os.path.join(ctl.persist_dir, 'report_state.json')
    try:
        with open(path, 'r', encoding='utf-8') as f:
            state = json.load(f)
    except Exception:
        state = {}
    time.sleep(WARMUP)
    while True:
        try:
            p = _mine(ctl, getattr(ctl, attr, None) or {})
            at = parse_time(p.get('report_time'))
            now = time.localtime()
            today = time.strftime('%Y-%m-%d', now)
            if at and state.get('day') != today:
                late = (now.tm_hour * 60 + now.tm_min) - (at[0] * 60 + at[1])
                if 0 <= late <= LATE and send_now(ctl, p):
                    state['day'] = today
                    with open(path, 'w', encoding='utf-8') as f:
                        json.dump(state, f)
        except Exception as ex:
            LOGGER.warning('Daily report failed: %s', ex)
        time.sleep(60)


def watch(ctl, attr):
    if not getattr(ctl, '_report_thread', None):
        ctl._report_thread = threading.Thread(target=_run, args=(ctl, attr), daemon=True)
        ctl._report_thread.start()


def test(ctl, attr):
    """Send Test Alert also sends the report now, when report_time is filled in."""
    p = _mine(ctl, getattr(ctl, attr, None) or {})
    if parse_time(p.get('report_time')) and send_now(ctl, p):
        LOGGER.warning('Test report sent')
