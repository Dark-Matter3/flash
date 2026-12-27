# Google Play install counter

The website shows `data/play-installs.json`: the cumulative user installs and
the date of the report it came from. Only those two values are published.

    Play Console monthly report (private Cloud Storage)
      -> daily GitHub Actions run -> data/play-installs.json
      -> Cloudflare build -> flash.innkeray.com

## Setup

1. **Check the metric first.** In Play Console, download the installs report
   for the current month. The overview CSV must have `Total User Installs`
   filled in and matching what the Console shows. If it is empty or zero, stop:
   this pipeline cannot use it. Do not substitute another metric.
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
| No overview report found | Wrong bucket name, or no access yet (access can take a day) |
| Newest report is N days old | Google stopped exporting; reports normally lag 3 to 7 days |
| Total User Installs is empty | The column is no longer filled |
| Total is lower than the published count | Wrong file or metric; check the Console before editing anything |
| flash.innkeray.com did not update | Look at the Cloudflare build for the snapshot commit |

Never commit credentials or downloaded reports.
