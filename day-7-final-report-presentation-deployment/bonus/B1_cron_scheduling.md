# B1 — Scheduled ETL: Auto-fetch NAV every weekday at 8 PM

`scripts/live_nav_fetch.py` already fetches live NAV from mfapi.in for 6
schemes and saves them as CSVs. This wraps it in a cron schedule.

## Setup

1. Make the fetch script executable and locate your Python interpreter:
   ```bash
   which python3   # note this path, e.g. /usr/bin/python3
   ```

2. Open your crontab:
   ```bash
   crontab -e
   ```

3. Add this line (runs Mon-Fri at 8:00 PM, logs output, uses absolute paths
   as required by cron — cron does not use your shell's PATH or working
   directory):
   ```cron
   0 20 * * 1-5 cd /path/to/bluestock_mf_capstone && /usr/bin/python3 scripts/live_nav_fetch.py >> reports/cron_nav_fetch.log 2>&1
   ```

   Cron field breakdown: `0 20 * * 1-5`
   - `0` — minute 0
   - `20` — hour 20 (8 PM, 24-hour format)
   - `*` — every day of month
   - `*` — every month
   - `1-5` — Monday through Friday only

4. Verify it's scheduled:
   ```bash
   crontab -l
   ```

## Why this design

- **Absolute paths only** — cron jobs run with a minimal environment (no
  shell profile, no relative working directory), so `cd` into the project
  root explicitly and use the full interpreter path, not just `python3`.
- **Weekdays only (`1-5`)** — Indian markets are closed on weekends, so NAV
  doesn't update; running on weekends would just refetch the Friday value.
- **8 PM** — AMFI typically publishes the day's NAV in the evening, after
  markets close and funds strike their NAV for the day; fetching earlier
  risks getting stale data.
- **Logged, not silent** — `>> reports/cron_nav_fetch.log 2>&1` captures both
  stdout and stderr so failures (e.g. no internet, API down) are visible
  rather than silently skipped.

## Alternative: systemd timer (if cron isn't available)

```ini
# /etc/systemd/system/mf-nav-fetch.service
[Unit]
Description=Bluestock MF live NAV fetch

[Service]
Type=oneshot
WorkingDirectory=/path/to/bluestock_mf_capstone
ExecStart=/usr/bin/python3 scripts/live_nav_fetch.py
```

```ini
# /etc/systemd/system/mf-nav-fetch.timer
[Unit]
Description=Run MF NAV fetch weekdays at 8 PM

[Timer]
OnCalendar=Mon..Fri 20:00
Persistent=true

[Install]
WantedBy=timers.target
```

Enable with: `systemctl enable --now mf-nav-fetch.timer`

## Note on this sandbox

This environment has no internet access and no persistent cron daemon
(the sandbox resets between sessions), so the schedule above could not be
installed and left running here. The crontab line was verified for syntax
correctness but not executed live — the `scripts/live_nav_fetch.py` logic
itself was however verified working with real mfapi.in data during the
original live-NAV task (see `reports/` from that task for the verification).
