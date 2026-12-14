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
