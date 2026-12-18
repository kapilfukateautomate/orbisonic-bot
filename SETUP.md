# Orbisonic: one-time setup (about 15 minutes)

⚠️ Several steps show **secret codes**. Never screenshot them, never paste them in a chat;
paste them only into GitHub's secret boxes.

You'll put 4 secrets into this repo:

| Secret name | What it is |
|---|---|
| `GOOGLE_CLIENT_ID` | the bot app's ID (same app as the sister channel) |
| `GOOGLE_CLIENT_SECRET` | the bot app's password |
| `GOOGLE_REFRESH_TOKEN_YT` | permission to upload to **Orbisonic** only |
| `GOOGLE_REFRESH_TOKEN_DRIVE` | permission to use Google Drive (the account that has the "the sister channel" folder) |

Where secrets go: **this repo on GitHub → Settings → Secrets and
variables → Actions → New repository secret**. Type the name exactly, paste the value, click
**Add secret**.

---

## Step 1 — App ID and app password (Google Cloud)

1. Open https://console.cloud.google.com/apis/credentials while signed in to the Google
   account that owns the **Google Cloud** project the bots use. Choose that project at the top.
2. Under **OAuth 2.0 Client IDs**, click the client the sister channel bot uses.
3. Copy **Client ID** → GitHub secret `GOOGLE_CLIENT_ID`.
4. Client secret: Google shows old secrets only once. Click **Add secret** (this does NOT
   break the sister channel; the old secret keeps working), copy the new one →
   GitHub secret `GOOGLE_CLIENT_SECRET`.
5. On the same page, under **Authorized redirect URIs**, make sure this line is there (add it
   and click **Save** if not):
   `https://developers.google.com/oauthplayground`

## Step 2 — YouTube permission for Orbisonic

1. Open https://developers.google.com/oauthplayground
2. Click the ⚙️ gear (top right) → tick **Use your own OAuth credentials** → paste the
   Client ID and Client secret from step 1 → close the box.
3. On the left, in the box **"Input your own scopes"**, paste:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube`
   and click **Authorize APIs**.
4. Sign in with the Google account that owns Orbisonic. **When it asks which channel,
   choose Orbisonic.** If Google says "hasn't verified this app": **Advanced → Go to … (unsafe)**
   (it's your own app). Click **Allow / Continue**.
5. Back on the playground, click **Exchange authorization code for tokens**.
6. Copy the **Refresh token** → GitHub secret `GOOGLE_REFRESH_TOKEN_YT`.

(The bot checks the channel: if this permission is for any channel other than Orbisonic, it
stops and uploads nothing.)


## Step 2b — Orbisonic's own Google Cloud project (needed for 2 videos a day)

The shared app's project gets 10,000 YouTube units a day. The sister channel's 3 videos use
about 6,800 and one Orbisonic upload about 1,670, so only ONE Orbisonic video fits a day. Its own
free project gives Orbisonic its own 10,000 units. (Drive keeps using the shared app.)

1. https://console.cloud.google.com → project menu at the top → **New project** → name it
   e.g. "orbisonic-uploads" → Create → select it.
2. **APIs & Services → Library** → search **YouTube Data API v3** → **Enable**.
3. **Google Auth Platform / OAuth consent screen** → Get started → app name "Orbisonic uploads",
   your email → audience **External** → finish. Then **Audience → Publish app** (In
   production). Without this the login stops working after 7 days.
4. **Clients → Create client** → type **Web application** → under *Authorized redirect URIs* add
   `https://developers.google.com/oauthplayground` → Create. Keep the box with the Client ID and
   Client secret open (never screenshot it).
5. GitHub → this repo → Settings → Secrets and variables → Actions → **New repository secret**:
   `GOOGLE_CLIENT_ID_YT` = the new Client ID, `GOOGLE_CLIENT_SECRET_YT` = the new Client secret.
6. Make a new YouTube token with this new app: do **Step 2** again, but in the OAuth Playground
   ⚙️ box paste the NEW Client ID / secret. Sign in, choose the **Orbisonic** channel, allow
   ("hasn't verified this app" → Advanced → Go to … (unsafe) is fine: it is your own app).
   Replace the secret `GOOGLE_REFRESH_TOKEN_YT` with the new refresh token.
7. Run the **Check logins** workflow: it should say "Orbisonic's own Google Cloud project".

Until steps 5 + 6 are both done the bot keeps using the shared quota (the 2:00 PM video is filled
first, the 4:30 AM one only when the quota has room).

## Step 3 — Drive permission

1. In the playground, click the ⚙️ gear again and check your own credentials are still there.
2. Open a new step 1: paste the scope `https://www.googleapis.com/auth/drive` → **Authorize APIs**.
3. Sign in with the Google account whose Drive has the **"the sister channel"** folder (the bot
   needs it to share the daily YouTube upload limit with the sister channel; Orbisonic's videos
   go into a separate "Orbisonic" folder).
4. **Exchange authorization code for tokens** → copy the **Refresh token** →
   GitHub secret `GOOGLE_REFRESH_TOKEN_DRIVE`.

## Step 4 — Watch the test videos

GitHub → **Actions → Make test video → Run workflow** (concept: all). After ~15 minutes the
videos are in Drive "Orbisonic/finished/" (and on the run page under **Artifacts**).

## Step 5 — Switch on daily uploads (only after you like the test videos)

GitHub → **Settings → Secrets and variables → Actions → Variables tab → New repository
variable**: name `UPLOAD_ENABLED`, value `true`.

From then on, "Daily Short" makes a video every day and schedules it on Orbisonic for
**6:30 PM India time**. To pause: change the value to `false`.
