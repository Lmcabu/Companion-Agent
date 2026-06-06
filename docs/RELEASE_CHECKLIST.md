# Release Checklist — TestFlight (iOS) + Backend

## Backend / Supabase

- [ ] Run `supabase/schema.sql` on production project
- [ ] Run `supabase/seed.sql` only on **dev** (not prod) or customize prod seed
- [ ] Enable **RLS** on all tables; define policies per auth model
- [ ] Service role key only on server; rotate if leaked
- [ ] Set env: `OPENAI_API_KEY`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`
- [ ] Deploy API with HTTPS (Fly.io, Railway, etc.)
- [ ] `GET /health` returns 200 from production URL
- [ ] pytest green on release tag

## iOS — project setup

- [ ] Apple Developer account active
- [ ] Bundle ID registered (match Xcode)
- [ ] Signing: Automatic or Distribution cert for Archive
- [ ] `ios/README.md` steps completed
- [ ] API base URL in Settings points to production HTTPS
- [ ] No secrets in app binary

## iOS — TestFlight

- [ ] Archive: Product → Archive (Release, Any iOS Device)
- [ ] Validate app in Organizer
- [ ] Distribute → App Store Connect → Upload
- [ ] TestFlight internal testing group added
- [ ] Smoke test: chat, mood, settings on physical device
- [ ] Privacy nutrition labels / App Store questionnaire (no medical claims)

## Product / compliance

- [ ] Copy does not claim therapy or diagnosis
- [ ] App description matches [PRODUCT_SPEC.md](./PRODUCT_SPEC.md)
- [ ] Crisis resources: optional footer “not a crisis line” in Settings (non-alarmist)

## Post-release

- [ ] Monitor API errors and OpenAI rate limits
- [ ] Plan push notifications (device_tokens + scheduled_messages) in next milestone
