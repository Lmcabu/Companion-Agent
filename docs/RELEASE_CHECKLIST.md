# Release Checklist — TestFlight + App Store

## 1 · Supabase DB (run once in SQL Editor)

```sql
-- 1. Run schema
-- Paste contents of supabase/schema.sql

-- 2. Enable RLS
-- Paste contents of supabase/rls_policies.sql
```

- [ ] `GET /health` on local backend returns `"store": "supabase"`
- [ ] Do NOT run `seed_memories.sql` on production

---

## 2 · Backend — deploy to Fly.io

### First-time setup
```bash
# Install Fly CLI if needed
brew install flyctl

# Login
fly auth login

# Create the app (only if "companion-agent-api" doesn't exist yet)
fly apps create companion-agent-api --org personal
```

### Set secrets (required before first deploy)
```bash
fly secrets set \
  OPENAI_API_KEY="sk-..." \
  SUPABASE_URL="https://xxxx.supabase.co" \
  SUPABASE_SERVICE_ROLE_KEY="sb_secret_..." \
  SCHEDULER_TZ="America/New_York"
```

### Deploy
```bash
# From repo root
fly deploy
```

### Verify
```bash
curl https://companion-agent-api.fly.dev/health
# Expected: {"status":"ok","store":"supabase"}
```

- [ ] `/health` returns 200 with `"store": "supabase"`
- [ ] `pytest` green on local before deploying

---

## 3 · iOS — Xcode setup

### One-time (do in Xcode, not automated)
1. Open `ios/CompanionAgent.xcodeproj`
2. Select the **CompanionAgent** target → **Signing & Capabilities**
3. Set **Team** to your Apple Developer account
4. **Bundle Identifier**: `com.companionagent.app` (must be unique — register it first at developer.apple.com)
5. Enable **Automatic signing**

### Update `project.yml` with your Team ID (optional)
```yaml
# Find your 10-char Team ID: developer.apple.com → Account → Membership
DEVELOPMENT_TEAM: "XXXXXXXXXX"
```
Then regenerate: `cd ios && xcodegen generate`

### Production API URL
`APIConfig.swift` already returns `https://companion-agent-api.fly.dev` for Release builds.
Update the app name there if your Fly app name differs.

---

## 4 · Archive & Upload

```
Xcode → Product → Archive   (scheme: CompanionAgent, destination: Any iOS Device)
Organizer → Validate App
Organizer → Distribute App → App Store Connect → Upload
```

- [ ] No signing errors in Organizer
- [ ] Upload succeeds
- [ ] Build appears in App Store Connect → TestFlight

---

## 5 · App Store Connect

### Required before TestFlight external or App Store release
- [ ] **Privacy Policy URL** — host a simple page (GitHub Gist works):
  ```
  This app stores your conversations, mood logs, and reflections
  privately on your own account. No data is sold or shared with
  third parties. AI responses are generated via OpenAI.
  ```
- [ ] **Privacy Nutrition Labels** (App Store Connect → App Privacy):
  - Data used to track you: **No**
  - Data linked to you: check **User ID** (the Keychain UUID), **Other Data** (chat content, mood)
  - Data not linked to you: None
- [ ] **Age Rating**: 12+
- [ ] **App Description**: no claims of therapy, diagnosis, or medical treatment

### Internal TestFlight (fastest — no Apple review required)
1. Add yourself as internal tester in App Store Connect
2. Install TestFlight on your iPhone, accept invite

---

## 6 · Smoke test on device

- [ ] Chat sends and receives bubbles
- [ ] Mood Journal saves and shows history
- [ ] Reflection Studio opens and asks the opening question
- [ ] Planwise creates a direction and shows suggestions
- [ ] Settings shows your Keychain UUID (not `00000000-0000-4000-8000-000000000001`)
- [ ] Proactive messages appear when foregrounding the app
- [ ] No HTTP (non-HTTPS) requests in production logs

---

## 7 · Post-release monitoring

```bash
fly logs                          # live backend logs
fly status                        # machine health
```

- [ ] OpenAI usage dashboard — watch for unexpected spikes
- [ ] Rotate keys if leaked: `fly secrets set SUPABASE_SERVICE_ROLE_KEY="new_key" && fly deploy`
