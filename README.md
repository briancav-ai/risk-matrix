# Risk Matrix Dashboard

Reads Risk impact/probability scores from a RAID log (SharePoint/OneDrive Excel, Google Sheet, or bundled sample CSV) and shows a 3×3 risk matrix:
impact on the left (High at top), probability along the bottom (High at right) — top-right is highest impact/highest probability.
Cells show risk counts; click one to see ID, description, due date, owner, mitigating action, milestone and release. **Flag to leadership** posts a templated message to Slack `Leadership_Channel`.

## Run (Python 3.9+, no dependencies)
    python -m server.app        # http://localhost:8000

With no config it runs in **demo mode**: sample data, and Slack posts are previewed, not sent.

## Connectors (`server/connectors/`)
| Connector | File | Config (`.env`, see `.env.example`) |
|---|---|---|
| SharePoint / OneDrive (Microsoft Graph) | `sharepoint.py` | `RAID_SOURCE=sharepoint`, `MS_*` |
| Google Drive (Sheets API) | `gdrive.py` | `RAID_SOURCE=gdrive`, `GOOGLE_*` |
| Slack | `slack.py` | `SLACK_BOT_TOKEN`, `SLACK_CHANNEL` |

Column headings are mapped via `COL_*` settings. Only rows with Impact and Probability 1–5 (and Type blank or "Risk") are shown.
Grid is 3×3: raw 1–5 scores are bucketed Low (1–2), Medium (3), High (4–5); Slack posts still show the original scores.

## Google Drive setup
1. Google Cloud Console: enable the **Google Sheets API**; create an OAuth client (Desktop app).
2. Put `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_SHEET_ID` and `RAID_SOURCE=gdrive` in `.env`.
3. `python -m server.connectors.gdrive_auth`, sign in, and copy the printed `GOOGLE_REFRESH_TOKEN` into `.env`.
4. Set `GOOGLE_SHEET_RANGE` to your tab, e.g. `RAID Log!A1:Z1000`. The tab name must match exactly. A sheet made by importing a CSV is named after the file, so quote it: `'sample_raid_log.csv'!A1:Z1000`. A "bad range" error means the tab name is wrong.
5. Add the Google account you sign in with as a **Test user** (OAuth consent screen), or Google shows "Access blocked".

**Refresh tokens expire after 7 days** while the OAuth app is in *Testing* mode. When the dashboard reports "Google rejected the refresh token", rerun `python -m server.connectors.gdrive_auth` and replace `GOOGLE_REFRESH_TOKEN` in `.env`. Publishing the app (which needs Google verification) removes the limit.

Run tests: `python -m unittest discover -s tests`

## Prototype limits / next steps
- Tokens are pasted into `.env`; production needs OAuth (Google refresh flow / service account) and token refresh.
- No auth on the dashboard itself; add SSO before exposing beyond localhost.
- Flagging is not de-duplicated or logged; add a "flagged" audit trail.
- The Slack bot must be invited to the channel (or have `chat:write.public`).
