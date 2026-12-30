# CLAUDE.md - Project Rules

> Rules Claude follows in every conversation.

---

## Tech Stack

- **Backend:** FastAPI + Python 3.11+
- **Mobile:** React Native + Expo + TypeScript (Android first, no Vite web app)
- **Database:** PostgreSQL + SQLAlchemy
- **Auth:** JWT + Google OAuth
- **Speech:** Azure Speech (scoring), expo-audio (recording)
- **AI:** Claude API, backend only

---

## Project Structure

```
project/
├── backend/
│   ├── app/
│   │   ├── main.py, config.py, database.py
│   │   ├── models/, schemas/, routers/, services/, auth/
│   ├── alembic/
│   └── tests/
├── mobile/
│   ├── app/          # Expo Router screens
│   └── src/          # components, hooks, services, i18n, types
├── skills/           # 5 skill files
├── agents/           # Agent definitions
└── .claude/commands/ # /generate-prp, /execute-prp
```

---

## Code Standards

### Python
```python
# Type hints required
def get_user(db: Session, user_id: int) -> User:
    pass

# Async endpoints
@router.get("/users/{id}")
async def get_user(id: int, db: Session = Depends(get_db)):
    pass
```

### TypeScript
```typescript
// Interfaces required - NO any types
interface User { id: number; email: string; }

const fetchUser = async (id: number): Promise<User> => { ... };
```

---

## Forbidden

- `print()` → use `logging`
- Plain passwords → use bcrypt
- Hardcoded secrets → use env vars
- `any` type in TypeScript
- `console.log` in production
- Inline styles → use UI framework

---

## Workflow

```
1. Edit INITIAL.md (define product)
2. /generate-prp INITIAL.md
3. /execute-prp PRPs/[name]-prp.md
```

---

## Skills

| Task | Skill |
|------|-------|
| API + Auth | `skills/BACKEND.md` |
| Mobile app | Follow `INITIAL.md`; `skills/FRONTEND.md` is web-only |
| Models | `skills/DATABASE.md` |
| Tests | `skills/TESTING.md` |
| Docker | `skills/DEPLOYMENT.md` |

---

## Agents

| Agent | Role |
|-------|------|
| DATABASE-AGENT | Models + migrations |
| BACKEND-AGENT | API + auth |
| FRONTEND-AGENT | Mobile screens in `mobile/` |
| DEVOPS-AGENT | Docker + CI/CD |

---

## Validation

```bash
ruff check backend/ && pytest
cd mobile && npx expo lint && npx tsc --noEmit
docker-compose build
```

---

## Environment Variables

```env
DATABASE_URL=postgresql://user:pass@localhost:5432/db
SECRET_KEY=your-secret-key
GOOGLE_CLIENT_ID=xxx
AZURE_SPEECH_KEY=xxx
AZURE_SPEECH_REGION=xxx
ANTHROPIC_API_KEY=xxx
EXPO_PUBLIC_API_URL=http://localhost:8010  # in mobile/.env
EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID=xxx  # in mobile/.env, same as GOOGLE_CLIENT_ID
```
