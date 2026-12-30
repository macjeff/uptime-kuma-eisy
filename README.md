# Uptime Kuma for eisy

![Uptime Kuma](uptime-kuma.png)

Know the moment a server or website goes down, with direct UD Mobile and Alexa alerts. Uptime Kuma puts the monitors from your own Uptime Kuma server (required) on your eisy, showing which are up or down and how many of each, so programs can flash a light or send you a message.

- Needs an Uptime Kuma server you already run (version 2.0 or newer) that your eisy can reach on your home network or the internet, and its sign-in or an API key.
- Direct UD Mobile alerts, no key needed, and Alexa alerts (requires the Alexa Devices plugin: https://github.com/macjeff/alexa-devices-eisy ). Both are off until you turn them on with phone_alerts = yes or alexa_alerts = yes on the Configuration page.
- Each monitor shows status, response time, SSL days left and uptime for 24 hours, 30 days and a year, plus minutes down.
- Warns you before a certificate expires (14 days, change it with ssl_warn_days).
- Optional daily report (report_time): how many monitors are down, the weakest 24 hour uptime and the certificate that expires soonest.
- Display only: it never changes anything in Uptime Kuma. Not made or approved by the Uptime Kuma project.

7-day free trial.

### You need
- An Uptime Kuma server you already run, version 2.0 or newer.
- An address for it that your eisy can reach, on your home network or on the internet.
- Its login, or an API key.

### Setup
1. Install and start the plugin.
2. In Configuration enter **url** (for example `192.168.1.20:3001` or `https://uptime.example.com`).
If the eisy cannot reach Kuma directly, you can put the address of your own relay in **relay_url**.
3. Enter your **username** and **password**, or an **api_key** from Kuma (Settings, API Keys). Save.

Display only: it never changes anything in Uptime Kuma. It reads Kuma's /metrics page about once a minute. On a plain `http` address your login travels unencrypted on your network.

Not made or approved by the Uptime Kuma project.

## Phone alerts

Phone alerts are off until you turn them on. To get a UD Mobile alert when a monitor goes down, add the setting **phone_alerts** = yes on the Configuration page. You also get one when it is OK again. You need the UD Mobile app with notifications on; there is no key to enter. To alert one UD Mobile group only, add **alert_group** with the group's name as UD Mobile shows it. To try it, reload the eisy page and press **Send Test Alert** on the Uptime Kuma controller node. Values are checked once a minute, starting a few minutes after the plugin starts. You can also add alert_message to use your own wording ({what} marks what happened), and alert_groups (Name=group) to send certain nodes to their own group.

### Phone alerts, step by step

1. On your phone, install the UD Mobile app, sign in to this eisy and allow notifications.
2. Open the Uptime Kuma Configuration page, add the setting **phone_alerts** with the value **yes**, and press Save.
3. Optional: to alert one UD Mobile group only, add **alert_group** with the group name exactly as UD Mobile shows it.
4. Reload the eisy page, open the Uptime Kuma controller node and press **Send Test Alert**. Your phone gets a test alert.

Plugin page: https://github.com/macjeff/uptime-kuma-eisy
Alexa Devices plugin (needed for spoken alerts): https://github.com/macjeff/alexa-devices-eisy

## Alexa spoken alerts

Uptime Kuma can also say its alerts out loud on your Amazon Echo. This needs the **Alexa Devices** plugin by macjeff, version 2.2 or newer, from the eisy plugin store. Instructions and details: https://github.com/macjeff/alexa-devices-eisy

Spoken alerts are off until you turn them on. No Amazon skill, extra key or program is needed.

### Step 1: set up Alexa Devices (once for all your plugins)

Skip this if Alexa Devices already works on your eisy.

1. In the eisy plugin store, install **Alexa Devices**.
2. In your Amazon account, turn on 2-step verification with an authenticator app. Text message codes do not work.
3. Open the Alexa Devices Configuration page and enter your Amazon **email** and **password**.
4. Wait for a new code in the authenticator app, type the 6 digits in **code** within about 30 seconds, press Save, and restart Alexa Devices once.
5. Wait about 2 minutes until your Echo devices show as nodes. Do not restart again while it says Signing in.

### Step 2: turn on spoken alerts in Uptime Kuma

1. Open the Uptime Kuma Configuration page.
2. Add the setting **alexa_alerts** with the value **yes**.
3. Press Save. No restart is needed.
4. Reload the eisy page, open the Uptime Kuma controller node and press **Send Test Alert**. Your Echo says: Uptime Kuma. Test alert. Spoken alerts are working.

Alexa speaks the same things as the phone alerts described above. The phone alerts do not have to be on. New problems are checked once a minute, starting a few minutes after the plugin starts.

### Optional settings

- **alexa_device**: which Echo or speaker group speaks. Leave it empty and every Echo speaks. To use one, type its **name** (for example `Kitchen`) or its **number** (for example `5`). Capitals, spaces and apostrophes do not matter: `Jeffs office` finds Jeff's office. Names need Alexa Devices 2.2 or newer. See "Pick which Echo speaks" below for how to find the name and the number.
- **alexa_message**: your own wording, with {what} where the alert goes, for example: Heads up. {what}
- Start alexa_message with [announce] to get the announcement chime, or with [device Kitchen] or [device 3] to use one Echo by name or number.
- **alert_skip** leaves alerts out of speech too.
- They can be spoken at any hour, including at night.

### Pick which Echo speaks

By default every Echo speaks. To use just one:

1. In eisy-ui, open the **Alexa Devices** plugin and click its **Announcements** node.
2. Press **Set Target**. The list shows every Echo and speaker group with its number, like **Kitchen (5)** or **Jeffs office (11)**. Do not choose one; just read it and close the list.
3. Open this plugin's **Configuration** page, add the setting **alexa_device**, and type the name (`Kitchen`) or the number (`5`). Press **Save**.
4. Press **Send Test Alert** on this plugin's controller node and listen. The Echo you picked should speak.

Good to know:
- A name or a number both work. Names are easier to read; numbers are shorter.
- If two Echos have similar names, type the whole name. A name that fits two Echos is refused, and the log says so.
- If the name matches no Echo, nothing is spoken and the log says "no Echo called ...". Check the spelling against the Set Target list.
- Speaker groups work too, so one group can reach many Echos.
- If you ever delete and reinstall Alexa Devices, names keep working, but numbers might change. Check the Set Target list again.
- To pick the Echo for one message only, start `alexa_message` with `[device Kitchen]` or `[device 5]`. Start it with `[announce]` for the announcement chime. You can use both: `[device Kitchen] [announce] Heads up. {what}`.

### If you hear nothing

- Check that alexa_alerts is yes and that you pressed Save.
- Check that Alexa Devices is running, signed in and version 2.2 or newer.
- Check the alexa_device name or number against the Set Target list (see Pick which Echo speaks), or leave it empty.
- A request that Alexa Devices does not pick up within 2 minutes is dropped, so nothing is said late. The log of this plugin notes it the next time it speaks.

## Certificate warning, new values and daily report

**SSL Status:** each monitor shows SSL Status, OK or Expiring Soon, when its certificate has 14 days or fewer left. Change the 14 with the setting `ssl_warn_days`. With phone_alerts or alexa_alerts on, you get an alert when a certificate becomes Expiring Soon and one when it is renewed. Skip it with `alert_skip` = ssl expiring.

**More values:** each monitor shows Down For (Minutes). The controller shows Lowest Uptime 24 Hours (%) and Soonest SSL (Days) over all monitors, for programs and the screen.

**Daily report:** for one message a day with how many monitors are down, the weakest 24 hour uptime and the certificate that expires soonest, add `report_time` with a time such as `7:00 AM` or `07:00`, and Save. It goes to UD Mobile if phone_alerts is yes and is spoken if alexa_alerts is yes. Optional: `report_group` sends it to another UD Mobile group than alert_group. Without `report_time` there is no report. Press **Send Test Alert** to send it now.

## Plugin notices

The messages this plugin shows on its own page about a problem (a failed sign-in, a lost connection and the like) can also alert you. Each is a separate setting, off until you add it: add a custom parameter named `Alert on plugin problem to UD Mobile` with the value `yes`, and/or one named `Alert on plugin problem to Alexa` with the value `yes`, then Save. Optional: `notice_group` sends the UD Mobile ones to another group than `alert_group`. Each problem is sent once, when it first appears. Alexa speaks on the Echo or speaker group set in `alexa_device` (empty or 0 is All Devices) and needs the Alexa Devices plugin.

## Changelog

1.0.1 - December 30, 2026
- The Echo for Alexa alerts can be chosen by its name (for example Kitchen) or its number. The Alexa instructions are rewritten step by step. Names need Alexa Devices 2.2 or newer.

1.0.0 - December 28, 2026
- First store release.

## License Notice

This plugin's development referenced the following source(s), whose license is not on the standard permissive allowlist. Review their license terms before relying on or redistributing this plugin:

- [thepowersgang/libudi-rs](https://github.com/thepowersgang/libudi-rs) -- license: unknown
- [bpaauwe/udi-noaa-poly](https://github.com/bpaauwe/udi-noaa-poly) -- license: NOASSERTION
- [BME-nodeservers/udi-noaa-poly](https://github.com/BME-nodeservers/udi-noaa-poly) -- license: NOASSERTION

See LICENSE.md for full third-party attribution.

FULLY COMPATIBLE WITH NEW EISY PLUGINS.
