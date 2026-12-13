# LearnAI X 2.0 — Full-Stack Edition

**Created for BALAJI ARIKICHERLA** · Student Intelligence · Build skills. Unlock your potential.

LearnAI X 2.0 is a full-stack student learning and career platform. It includes a responsive dashboard, personal learning goals, skill analytics, study-session tracking, an AI study assistant, career guidance, resume preparation, interview practice, and an administrator console.

## Included features

- **Authentication:** email/password registration and sign-in, password hashing, signed JWT access tokens, role-based administrator routes.
- **Advanced dashboard:** goal completion, skill count, weekly study hours, logged sessions and personalized summaries.
- **Daily goals:** create, complete, and delete goals with target dates and planned minutes per day.
- **Skill analytics:** add skills, set target proficiency, and update progress with sliders.
- **Study activity:** log sessions and view the last seven days of learning time.
- **AI study assistant:** guided fallback responses work without an API key; optional server-side OpenAI integration is enabled by `OPENAI_API_KEY`.
- **Career guidance:** role suggestions, skill recommendations, resume structure and interview practice prompts.
- **Admin console:** platform totals and registered student directory. Admin account creation is a separate CLI action.
- **Appearance:** pearl-white default, dark mode toggle, lavender/rose/emerald/champagne accents, animated ambient lighting and responsive layouts. No blue theme.
- **Database:** SQLite by default for easy local setup; MySQL supported through `DATABASE_URL`.

## Quick start — Windows

1. Install **Python 3.10 or newer**.
2. Extract the ZIP into a folder.
3. Double-click `run_windows.bat` (or run it from PowerShell).
4. Wait for dependencies to install and the server to start.
5. Open **http://127.0.0.1:8000** in your browser.
6. Create your student account. Your account data is stored in the database.

The app and API are served from the same FastAPI origin; do not open `frontend/index.html` directly as a `file://` page.

## Quick start — macOS / Linux

```bash
chmod +x run_mac_linux.sh
./run_mac_linux.sh
```

## Create an administrator account

Open a second terminal:

```bash
cd backend
# Activate the environment first:
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python seed_admin.py
```

Enter the administrator's name, email and password. Sign in using that account to reveal the Admin console. Never expose admin credentials or use a student account as an admin.

## MySQL setup (optional)

1. Install and start MySQL.
2. Run `database/schema.sql` in MySQL Workbench. Change the example database password first.
3. Edit `backend/.env` and set:

```env
DATABASE_URL=mysql+pymysql://learnai_user:YOUR_PASSWORD@localhost:3306/learnai_x?charset=utf8mb4
SECRET_KEY=use-a-long-random-secret-value
CORS_ORIGINS=http://localhost:8000
```

Tables are created by SQLAlchemy when the application starts. For production, use Alembic migrations and a managed secrets store.

## Optional live AI

The assistant works in guided demo mode without an API key. To enable live AI responses, add a valid server-side key to `backend/.env`:

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Restart the server. **Never put an API key in frontend JavaScript or commit `.env` to Git.** Model/API availability and billing depend on your provider account.

## API documentation

With the server running, open **http://127.0.0.1:8000/docs** for interactive Swagger documentation. Health check: `/api/health`.

## Project structure

```text
LearnAI_X_2_0_FullStack_Balaji/
├── backend/
│   ├── app/              # FastAPI routes, SQLAlchemy models, auth and schemas
│   ├── requirements.txt
│   ├── .env.example
│   └── seed_admin.py
├── frontend/             # Responsive HTML, CSS and JavaScript client
├── database/schema.sql   # MySQL database and user setup
├── run_windows.bat
├── run_mac_linux.sh
└── README.md
```

## Important security and deployment notes

This is a complete local-development starter, not a production security audit. Before public deployment: set a strong unique `SECRET_KEY`, use HTTPS, configure exact CORS origins, use a production database and migrations, add rate limiting and email verification/password reset, review privacy and retention, configure backups, and use a managed secret store. The optional AI endpoint sends the prompt to the configured AI provider; do not submit sensitive personal data unless your provider/privacy setup permits it.

## Brand

**LearnAI X — BALAJI ARIKICHERLA**  
GROW KNOWLEDGE · BUILD SKILLS · SHAPE YOUR FUTURE
