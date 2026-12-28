"""Uptime Kuma monitor nodes and /metrics reader."""
import base64
import hashlib
import ipaddress
import re
import ssl
import time
import urllib.error
import urllib.request
import udi_interface

LOGGER = udi_interface.LOGGER
LINE = re.compile(r'^([A-Za-z_:][A-Za-z0-9_:]*)(?:\{(.*)\})?\s+(\S+)')
LABEL = re.compile(r'(\w+)="((?:[^"\\]|\\.)*)"')
STATUS_WORD = {0: 'Down', 1: 'Up', 2: 'Pending', 3: 'Maintenance', 4: 'Not Reported'}
COUNT_DRIVERS = [
    {'driver': 'GV1', 'value': 0, 'uom': 56, 'name': 'Monitors Down'},
    {'driver': 'GV2', 'value': 0, 'uom': 56, 'name': 'Monitors Up'},
    {'driver': 'GV3', 'value': 0, 'uom': 51, 'name': 'Lowest Uptime 24 Hours (%)'},
    {'driver': 'GV4', 'value': 0, 'uom': 10, 'name': 'Soonest SSL (Days)'},
]


def base_url(url):
    u = url.strip().rstrip('/')
    u = re.sub(r'/(metrics|dashboard)(/.*)?$', '', u)
    if re.match(r'(?i)^https?://', u):
        return u
    host = u.split('/')[0]
    name = host[1:].split(']')[0] if host.startswith('[') else host.split(':')[0]
    try:
        local = ipaddress.ip_address(name).is_private
    except ValueError:
        local = '.' not in name or name.lower().endswith(('.local', '.lan', '.home.arpa'))
    return ('http://' if local else 'https://') + u


def fetch_metrics(url, api_key, verify, username='', password=''):
    u = base_url(url)
    req = urllib.request.Request(u + '/metrics')
    cred = ':' + api_key if api_key else (username + ':' + password if username else '')
    if cred:
        req.add_header('Authorization', 'Basic ' + base64.b64encode(cred.encode('utf-8')).decode())
    ctx = None
    if u.lower().startswith('https') and not verify:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    text = urllib.request.urlopen(req, timeout=10, context=ctx).read().decode('utf-8', 'replace')
    mons = {}
    for line in text.splitlines():
        if not line.startswith('monitor_'):
            continue
        m = LINE.match(line)
        if not m:
            continue
        name, lab, val = m.group(1), m.group(2) or '', m.group(3)
        labels = dict(LABEL.findall(lab))
        try:
            v = float(val)
        except ValueError:
            continue
        key = labels.get('monitor_id') or labels.get('monitor_name')
        if not key:
            continue
        d = mons.setdefault(key, {'name': labels.get('monitor_name', key)})
        win = labels.get('window')
        if win:
            name = name + '_' + win
        d[name] = v
    if not mons and '# HELP' not in text:
        raise ValueError('that address did not return Uptime Kuma data')
    return mons


def address_for(key):
    k = str(key)
    if k.isdigit() and len(k) <= 10:
        return 'm_' + k
    return 'm_' + hashlib.sha1(k.encode('utf-8')).hexdigest()[:10]


def pct(v):
    return round(v * 100.0, 2) if v <= 1.0 else round(v, 2)


class KumaMonitor(udi_interface.Node):
    id = 'monitor'
    drivers = [
        {'driver': 'ST', 'value': 4, 'uom': 25, 'name': 'Status'},
        {'driver': 'GV1', 'value': 0, 'uom': 56, 'name': 'Response Time (ms)'},
        {'driver': 'GV2', 'value': 0, 'uom': 10, 'name': 'SSL Days Left'},
        {'driver': 'GV3', 'value': 0, 'uom': 51, 'name': 'Uptime 24 Hours (%)'},
        {'driver': 'GV4', 'value': 0, 'uom': 51, 'name': 'Uptime 30 Days (%)'},
        {'driver': 'GV5', 'value': 0, 'uom': 51, 'name': 'Uptime 1 Year (%)'},
        {'driver': 'GV6', 'value': 0, 'uom': 25, 'name': 'SSL Status'},
        {'driver': 'GV7', 'value': 0, 'uom': 45, 'name': 'Down For (Minutes)'},
    ]
    commands = {}
    warn_days = 14
    down_since = None

    def apply(self, d):
        if d is None:
            self.setDriver('ST', 4, text='Not Reported')
            return
        st = int(d.get('monitor_status', 4))
        if st not in STATUS_WORD:
            st = 4
        rt = d.get('monitor_response_time')
        txt = STATUS_WORD[st] + (' %d ms' % rt if rt is not None and rt >= 0 and st == 1 else '')
        self.setDriver('ST', st, text=txt)
        if rt is not None and rt >= 0:
            self.setDriver('GV1', int(rt))
        cd = d.get('monitor_cert_days_remaining')
        if cd is not None and cd >= 0:
            self.setDriver('GV2', int(cd))
            self.setDriver('GV6', 1 if int(cd) <= self.warn_days else 0)
        if st == 0:
            self.down_since = self.down_since or time.time()
            self.setDriver('GV7', min(100000, int((time.time() - self.down_since) // 60)))
        else:
            self.down_since = None
            self.setDriver('GV7', 0)
        for drv, win in (('GV3', '1d'), ('GV4', '30d'), ('GV5', '365d')):
            v = d.get('monitor_uptime_ratio_' + win)
            if v is not None:
                self.setDriver(drv, pct(v))


def notice(ctl, text):
    if text == getattr(ctl, '_note', ''):
        return
    ctl._note = text
    try:
        if text:
            ctl.poly.Notices['kuma'] = text
        else:
            ctl.poly.Notices.clear()
    except Exception as ex:
        LOGGER.warning('Uptime Kuma: notice failed: %s', ex)


def node_names(ctl, mons):
    # IoX rejects some characters (such as ?) in node names.
    clean = {}
    for key, d in mons.items():
        n = ctl.poly.getValidName(str(d.get('name', key))).strip()[:30].strip()
        clean[key] = n or ('Monitor %s' % str(key)[:10])
    used = list(clean.values())
    for key, n in clean.items():
        if used.count(n) > 1:
            tail = ' %s' % str(key)[:10]
            clean[key] = n[:30 - len(tail)].strip() + tail
    return clean


def add_count_drivers(ctl):
    have = set(d['driver'] for d in ctl.drivers)
    missing = [dict(d) for d in COUNT_DRIVERS if d['driver'] not in have]
    if missing:
        ctl.drivers = ctl.drivers + missing
        ctl.poly.addNode(ctl)
        time.sleep(3)


def explain(ex):
    if isinstance(ex, urllib.error.HTTPError) and ex.code == 401:
        return 'the login or API key was not accepted'
    return str(ex)


def refresh_now(ctl):
    if getattr(ctl, '_busy', False):
        return
    ctl._busy = True
    try:
        ctl._last = time.time()
        add_count_drivers(ctl)
        p = getattr(ctl, '_params', {}) or {}
        url = str(p.get('relay_url', '') or p.get('url', '') or '').strip()
        if not url:
            ctl.setDriver('ST', 0, force=True)
            notice(ctl, 'Enter the Uptime Kuma address in the url setting.')
            return
        verify = str(p.get('verify_ssl', 'true')).strip().lower() not in ('false', '0', 'no')
        try:
            mons = fetch_metrics(url, str(p.get('api_key', '') or '').strip(), verify,
                                 str(p.get('username', '') or '').strip(), str(p.get('password', '') or ''))
        except Exception as ex:
            ctl._fails += 1
            if ctl._fails == 1:
                LOGGER.warning('Uptime Kuma: cannot read it: %s', ex)
            ctl.setDriver('ST', 0, force=True)
            if ctl._fails >= 3:
                notice(ctl, 'Cannot read Uptime Kuma: %s. Check the url (or relay_url), the login or API key, and that the eisy can reach the server.' % explain(ex))
                for n in ctl.monitors.values():
                    n.apply(None)
            return
        if ctl._fails:
            LOGGER.warning('Uptime Kuma: reachable again')
        ctl._fails = 0
        notice(ctl, '')
        ctl.setDriver('ST', 1)
        seen = set()
        down = up = 0
        try:
            warn_days = max(1, int(float(str(p.get('ssl_warn_days', '14')).strip() or 14)))
        except ValueError:
            warn_days = 14
        names = node_names(ctl, mons)
        for key, d in mons.items():
            addr = address_for(key)
            seen.add(addr)
            node = ctl.monitors.get(addr)
            if node is None:
                node = KumaMonitor(ctl.poly, ctl.address, addr, names[key])
                ctl.poly.addNode(node)
                ctl.monitors[addr] = node
            node.warn_days = warn_days
            node.apply(d)
            st = d.get('monitor_status')
            if st == 0:
                down += 1
            elif st == 1:
                up += 1
        for addr, node in ctl.monitors.items():
            if addr not in seen:
                node.apply(None)
        ctl.setDriver('GV1', down)
        ctl.setDriver('GV2', up)
        pcts = [n.getDriver('GV3') for n in ctl.monitors.values() if str(n.getDriver('ST')) in ('0', '1', '2', '3') and n.getDriver('GV3') is not None]
        days = [int(float(n.getDriver('GV2'))) for n in ctl.monitors.values() if n.getDriver('GV2') and int(float(n.getDriver('GV2'))) > 0]
        ctl.setDriver('GV3', min(float(x) for x in pcts) if pcts else 0)
        ctl.setDriver('GV4', min(days) if days else 0)
    except Exception as ex:
        LOGGER.error('Uptime Kuma: refresh failed: %s', ex)
    finally:
        ctl._busy = False
