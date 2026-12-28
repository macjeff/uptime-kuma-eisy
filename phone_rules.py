"""Which node values send a phone or Alexa alert."""
TITLE = 'Uptime Kuma'
# (nodedef, driver, label, bad values or 'count', words, good values)
RULES = [('monitor', 'ST', 'monitor', {0}, {0: 'Down', 1: 'Up'}, {1}),
         ('monitor', 'GV6', 'ssl expiring', {1}, {0: 'renewed', 1: 'certificate expiring soon'}, {0})]
PHRASE = {'ssl expiring': {'any': 'certificate expiring soon'}}


def report(nodes, text, number):
    """The daily report: monitors down, the weakest 24 hour uptime and the nearest certificate expiry."""
    mons = [n for n in nodes if n.id == 'monitor' and number(n, 'ST') in (0, 1, 2, 3)]
    if not mons:
        return ''
    down = [n for n in mons if number(n, 'ST') == 0]
    words = ['%d of %d monitors down' % (len(down), len(mons))]
    if down:
        words.append('Down: ' + ', '.join(n.name for n in down[:5]))
    up = [(number(n, 'GV3'), n.name) for n in mons if number(n, 'GV3') is not None]
    if up:
        low = min(up)
        words.append('Lowest 24 hour uptime: %d percent, %s' % low)
    ssl = [(number(n, 'GV2'), n.name) for n in mons if (number(n, 'GV2') or 0) > 0]
    if ssl:
        soon = min(ssl)
        words.append('Certificate expiring soonest: %s in %d days' % (soon[1], soon[0]))
    return 'Uptime Kuma. ' + '. '.join(words)
