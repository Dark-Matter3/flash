# Google Play install counter

The website shows "Google Play installations": the sum of daily
**Install events** across every monthly overview report, and the date of the
newest day. It **includes reinstalls** and is not a number of users; never label
it as users or learners. Only the total, the date and the metric name are
published.

    Play Console monthly reports (private Cloud Storage)
      -> daily GitHub Actions run -> data/play-installs.json
      -> Cloudflare build -> flash.innkeray.com

`Total User Installs` is not used: it is zero on every day of every report
(checked for 2026-03-16 to 2026-12-22, 282 days, total 855 install events).

The total is recomputed from all reports each run. The run is refused if a day
is missing, the history does not start on 2026-03-16, two files disagree about a
day, or the newest day is over 14 days old.

## Setup

1. Check by hand: download the overview reports and run
   `python3 scripts/update_play_installs.py --output /tmp/out.json FILES...`
2. In a Google Cloud project, create a service account with no project roles.
3. In Play Console > Users and permissions, invite that account's email with
   only "View app information", set to Global.
4. In the same project, create a Workload Identity pool and a GitHub OIDC
   provider limited to this repository and the `main` branch, and let it
   impersonate the service account. No key file is created.
5. In this repository, add three Actions secrets:
   - `PLAY_REPORTS_BUCKET`: the `pubsite_prod_rev_...` name shown under
     Play Console > Download reports.
   - `GCP_WORKLOAD_IDENTITY_PROVIDER`: `projects/N/locations/global/workloadIdentityPools/POOL/providers/PROVIDER`
   - `PLAY_REPORTS_SERVICE_ACCOUNT`: the service account email.
6. Run the workflow by hand and check the count and date on the website.

## Monitoring

Until all three secrets exist the run succeeds with a "skipped" warning.
After that, GitHub emails on failure. The published number is never replaced by
a failed run. GitHub turns off schedules after 60 days without repository
activity; re-enable it from the Actions tab.

| Message | Meaning |
|---|---|
| No overview reports found | Wrong bucket name, or no access yet (access can take a day) |
| Newest report is N days old | Google stopped exporting; reports normally lag 3 to 7 days |
| History must start on / days are missing | A monthly file is gone or incomplete |
| Reports disagree about a date | Two files give different numbers for one day |
| Total is lower than the published | Google corrected old days, or a file is wrong. Check, then run by hand with "allow lower" |
| flash.innkeray.com did not update | Look at the Cloudflare build for the snapshot commit |

Never commit credentials or downloaded reports.
