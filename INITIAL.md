# INITIAL.md - Talkmint AI (Android)

> DRAFT: confirm the open decisions, then run `/generate-prp INITIAL.md`

---

## OPEN DECISIONS

| Decision | Assumed for now |
|----------|-----------------|
| App name | Decided: Talkmint AI (check Google Play and trademarks before launch) |
| First audience | Decided: adults (18+) worldwide |
| Exam focus | Decided: general fluency, IELTS may come later |
| Pricing | Decided: free for now, with a daily usage cap to control AI cost |
| Platforms | Android first, iOS later from the same code |

---

## PRODUCT

**Name:** Talkmint AI

**Description:** A mobile app for people anywhere in the world who want to speak
English confidently. Users speak for up to 60 seconds or hold a conversation with
an AI partner, then get clear scores and corrections and follow a daily plan.

**Type:** Mobile SaaS

**Reference:** Stimuler, for the product category only. Use our own name, logo,
design, text, prompts and lesson content. Do not copy its branding or assets.

**How we aim to be better:**
- Show the exact words to fix, not only a score
- Never lose a recording: retry uploads and always show feedback or a clear error
- Work well on low-cost phones and slow connections
- Explain corrections in the user's own language
- Simple, uncluttered screens with one main action each

---

## TECH STACK

This is a mobile app. These choices override any web frontend instructions in
the template's skills, agents and commands.

| Layer | Choice |
|-------|--------|
| Mobile | React Native + Expo + TypeScript, in `mobile/` |
| Navigation | Expo Router |
| Recording | expo-audio |
| AI voice | expo-speech (on-device) for the MVP |
| Backend | FastAPI + Python 3.11+, in `backend/` |
| Database | PostgreSQL + SQLAlchemy + Alembic |
| Auth | Email + native Google sign-in, JWT |
| Speech scoring | Azure Speech pronunciation assessment |
| Conversation and feedback | Claude API |
| Payments | None for now (later: Google Play Billing through RevenueCat) |
| Builds | EAS Build, Android App Bundle (.aab) |

No Vite web app. Only small public web pages are needed: privacy policy, terms
and account deletion.

---

## HOW A RECORDING IS PROCESSED

1. The app records the user and uploads the audio to the backend.
2. The backend converts it with ffmpeg to 16 kHz mono WAV.
3. Azure returns the transcript plus pronunciation, fluency and prosody scores.
   Use continuous recognition, because recordings can exceed 30 seconds.
4. Claude gets the transcript and returns grammar and vocabulary feedback, or the
   next conversation reply, as validated structured data.
5. The backend saves the results and deletes the audio.

Azure prosody scoring supports en-US only, so the MVP scores against US English.
Say this in the app, and do not describe other accents as wrong.

---

## MODULES

All endpoints are under `/api/v1`.

### Module 1: Authentication and Account

**Models:** User, RefreshToken

**User extras:** native_language, country, timezone, goal, level,
daily_goal_minutes

**Endpoints:**
- POST /auth/register, /auth/login, /auth/refresh
- POST /auth/google (verifies a Google ID token)
- GET /auth/me, PUT /auth/me
- DELETE /auth/me (deletes the account and its data)

**Screens:** Welcome, Login, Register, Profile, Settings

### Module 2: Onboarding and Level Check

**Description:** Pick native language and goal, record one 60-second answer, and
get a starting level and plan.

**Endpoints:** POST /onboarding, GET /plan/today

**Screens:** Language, Goal, Level check, Your plan

### Module 3: 60-Second Speaking

**Description:** Answer a prompt aloud and get scored feedback.

**Models:**
```
Prompt:   id, text, topic, level
Attempt:  id, user_id (FK), prompt_id (FK), transcript, duration_seconds,
          status (processing / completed / failed), created_at
Feedback: id, attempt_id (FK, unique), pronunciation, fluency, prosody,
          grammar, vocabulary, filler_words (JSON), word_scores (JSON),
          corrections (JSON), summary
```

**Endpoints:**
```
GET  /prompts            - List by topic and level
POST /attempts           - Upload a recording
GET  /attempts/{id}      - Status and feedback
GET  /attempts           - History
```

**Screens:** Prompt, Recorder, Results, Word detail, History

### Module 4: AI Conversation

**Description:** Turn-based spoken role play, such as interviews, travel and small
talk. The AI speaks its reply. Feedback appears at the end.

**Models:**
```
Scenario:     id, title, category, level, ai_role, opening_line
Conversation: id, user_id (FK), scenario_id (FK), status, started_at, ended_at
Message:      id, conversation_id (FK), role, content, scores (JSON)
```

**Endpoints:**
```
GET  /scenarios
POST /conversations
POST /conversations/{id}/messages
POST /conversations/{id}/complete
```

**Screens:** Scenarios, Conversation, Conversation results

### Module 5: Progress

**Description:** Daily streak in the user's timezone, minutes spoken, score trends
and most common mistakes.

**Endpoints:** GET /progress

**Screens:** Home, Progress

### Module 6: Usage Limits

**Description:** The app is free. The backend enforces a daily limit per user, set
in config, to control AI and speech cost. Subscriptions may come later.

---

## WORLDWIDE USE

- Keep all interface text in translation files from day one
- Launch in English, then add languages based on demand
- Support right-to-left layouts, large text and screen readers
- Store times in UTC and show them in the user's timezone
- Follow privacy laws such as GDPR: consent before recording, data deletion

---

## GOOGLE PLAY REQUIREMENTS

- [ ] Google Play developer account
- [ ] Closed test before production: personal accounts created after
      13 November 2023 need 12+ testers opted in for 14 continuous days
- [ ] In-app reporting of AI content
- [ ] Account deletion in the app and through a public web page
- [ ] Privacy policy URL and an accurate Data safety form, including voice audio
- [ ] Microphone permission requested only when recording, with a reason
- [ ] Reviewer login with access to every feature
- [ ] Meet the target API level required at submission time
- [ ] Original icon, screenshots and store description

---

## TECHNICAL REQUIREMENTS

- Azure and Anthropic secret keys stay on the backend only
- Backend settings load the root `.env` by path with `extra="ignore"`
- The app reads `EXPO_PUBLIC_API_URL` from `mobile/.env`
- Docker Compose passes the AI and speech keys to the backend
- Rate limit per user, and cap audio length, file size and turns
- Log speech and AI cost per attempt so limits can be set from real data
- Automated tests mock Azure and Claude

---

## BUILD PHASES

1. **Core loop:** auth, 60-second speaking, results. Test on a real phone.
2. **Conversation:** scenarios and spoken AI role play.
3. **Habit:** onboarding, daily plan, streaks, progress.
4. **Launch:** reporting, account deletion, policies, closed test.
5. **After launch:** subscription, IELTS mode, iOS, more interface languages.

---

## ACCEPTANCE CRITERIA

- [ ] A user can record on a real Android phone and see scored feedback
- [ ] A failed upload can be retried without recording again
- [ ] A user can complete a spoken AI conversation
- [ ] Users can only access their own data
- [ ] Free limits cannot be bypassed from the app
- [ ] Deleting an account removes its data
- [ ] 80%+ backend test coverage
- [ ] EAS produces an installable Android build
