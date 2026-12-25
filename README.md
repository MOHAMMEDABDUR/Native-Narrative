# Native Narrative

**AI-Powered Personalized Tourism Recommendation & Cultural Storytelling Platform**  
Built as a fresh project in full alignment with the J.B. Institute of Engineering & Technology (Dept. of AI&DS, 2025–2026) Major Project Report.

## What's Inside

```text
Native-Narrative/
├── app.py                   # Flask REST API, JWT + bcrypt auth, RBAC, secure static serving
├── database.py              # SQLite Database class, normalized schema, indexes & CSV seeding
├── recommender.py           # Hybrid ML engine: TF-IDF + Cosine Similarity + Haversine GPS + Hidden Gems + Adaptive Feedback
├── narrative_service.py     # Regional guide assignment, HTML sanitizer, optional Gemini API + offline storytelling engine
├── data/
│   └── destinations.csv     # 18 curated Indian destinations (icons & hidden gems) with cultural narratives
├── tests/
│   └── test_app.py          # Automated unittest suite (DB, ML math, auth, tours, guide, admin, security)
├── public/
│   ├── index.html           # Landing page, Adventures, Smart ML Finder, Cultural Story Modal, AI Planner + Map, Packages, Contact
│   ├── auth.html            # Dark glassmorphic Login / Signup portal
│   ├── guide.html           # Local Guide Dashboard (assigned tours, mark Completed)
│   ├── admin.html           # Admin Dashboard (stats, tours, destinations CRUD, users, inquiries, analytics, CSV export)
│   ├── css/                 # Responsive style.css + shared glassmorphic dashboard.css
│   ├── js/                  # Modular api.js, recommender.js, main.js, auth.js, guide.js, admin.js
│   └── images/              # Local destination & adventure assets (zero 404s)
├── requirements.txt
├── .env.example
└── start.bat                # One-click Windows launcher
```

## Quick Start (Full Flask + SQLite Backend)

> Requires **Python 3.10+**. If Python is not yet installed on Windows:
> ```powershell
> winget install Python.Python.3.12
> ```

1. Double-click `start.bat` (or run manually):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   copy .env.example .env
   python app.py
   ```
2. Open **http://localhost:3000**

## Optional: Enable Live Gemini AI Itineraries
Edit `.env` and add your own key (never commit `.env`):
```env
GEMINI_API_KEY=your_key_here
```
If `GEMINI_API_KEY` is blank, Native Narrative automatically uses its built-in cultural storytelling engine with real waypoint coordinates — zero errors offline.

## Seeded Demo Accounts

| Role | Email | Password | Specialty / Notes |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@nativenarrative.com` | `admin123` | Full Destinations CRUD, Users, Inquiries, Analytics, CSV Export |
| **Guide** | `zubair@tour.com` | `guide123` | Hyderabad / Telangana |
| **Guide** | `satya@tour.com` | `guide123` | Odisha |
| **Guide** | `mujeeb@tour.com` | `guide123` | Andhra Pradesh |
| **Guide** | `vighnesh@tour.com` | `guide123` | Rajasthan / North & West India |
| **Traveler** | `alice@example.com` | `user123` | Heritage & Culture profile |
| **Traveler** | `bob@example.com` | `user123` | Adventure & Nature profile |
| **Traveler** | `raouf@example.com` | `user123` | Heritage, Nature & Culture profile |

## Run Automated Tests

```powershell
python -m unittest discover -s tests -v
```

## Key API Endpoints

- `GET /api/health` — Backend status check
- `POST /api/auth/signup` · `POST /api/auth/login` · `GET /api/auth/me` · `PUT /api/auth/preferences`
- `GET /api/destinations` · `GET /api/destinations/<id>`
- `POST /api/recommend` — Hybrid TF-IDF + Cosine Similarity + GPS + Hidden Gem diversity + Adaptive feedback
- `POST /api/feedback` — Save rating (1–5) to adapt future rankings
- `GET /api/history` — User's past recommendation logs & tours
- `POST /api/generate-tour` · `POST /api/tour/book` · `GET /api/user/tours`
- `GET /api/guide/tours` · `PATCH /api/guide/tours/<id>/status` (Guide role required)
- `POST /api/contact`
- `GET /api/admin/stats` · `GET /api/admin/recent-tours` · `GET /api/admin/users` · `GET /api/admin/contacts`
- `POST /api/admin/destinations` · `PUT /api/admin/destinations/<id>` · `DELETE /api/admin/destinations/<id>`
- `GET /api/admin/export/tours` — CSV export with formula-injection protection (Admin role required)

## Security Improvements Over Draft Code
- No hardcoded API keys (environment variables via `.env` only).
- Admin routes strictly require JWT + `admin` role; signup cannot self-assign `admin`.
- Parameterized SQLite queries everywhere (zero SQL injection).
- `bcrypt` password hashing + HS256 JWT tokens.
- Server-side & client-side HTML sanitization to prevent XSS.
- Static serving restricted strictly to `./public` (blocks path traversal & access to `.py`/`.db`/`.env`).
- CSV export neutralizes spreadsheet formula injection.
- Interactive Preview Mode fallback when opened statically without the Flask server running.
