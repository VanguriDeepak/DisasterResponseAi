# DisasterResponse AI
> **Social Impact Hackathon Winner** – Emergency Management System

Real-time disaster tracking, intelligent resource allocation, crowdsourced incident reporting, evacuation route optimization, and SMS alerting built with FastAPI + HTML/CSS/JS + MySQL.

---

## Tech Stack
| Layer      | Technology                                |
|------------|-------------------------------------------|
| Frontend   | HTML5, CSS3, Vanilla JavaScript           |
| Map        | Leaflet.js + OpenStreetMap tiles          |
| Backend    | **FastAPI** (Python 3.10+)                |
| Database   | **MySQL** via SQLAlchemy ORM + PyMySQL    |
| Allocation | Scikit-learn BallTree (haversine)         |
| Routing    | OSRM (OpenStreetMap) – free              |
| SMS        | Twilio (configurable, stub mode default)  |
| Disaster Feed | GDACS RSS Feed (free, no key required) |
| Geocoding  | Nominatim / OpenStreetMap (free)          |

---

## Features
- **Real-time Disaster Tracking** – GDACS feed sync with one click
- **Crowdsourced Incident Reporting** – Submit incidents with type, severity, GPS
- **AI Resource Allocation** – Nearest-neighbour + priority scoring via scikit-learn
- **Evacuation Route Optimization** – OSRM driving routes (auto-computed on save)
- **Emergency SMS Alerts** – Twilio integration (stub mode works out-of-box)
- **Live Dashboard** – Stats, interactive map with all layers
- **OpenStreetMap Geocoding** – Forward + reverse geocoding via Nominatim
- **RESTful API** – Full CRUD with FastAPI + auto-generated Swagger docs

---

## Project Structure
```
DisasterResponseAi/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI app entry point
│   │   ├── config.py         # Settings (reads .env)
│   │   ├── database.py       # SQLAlchemy engine & session
│   │   ├── models.py         # ORM models
│   │   ├── schemas.py        # Pydantic schemas
│   │   ├── routers/
│   │   │   ├── incidents.py  # Incidents + allocation
│   │   │   ├── resources.py  # Resource CRUD
│   │   │   ├── evacuation.py # Routes + OSRM
│   │   │   ├── alerts.py     # Alerts + SMS
│   │   │   └── disasters.py  # GDACS sync, dashboard, geocoding
│   │   └── services/
│   │       ├── allocation.py # Scikit-learn resource allocation
│   │       ├── routing.py    # OSRM route computation
│   │       ├── sms_service.py# Twilio SMS (stub mode available)
│   │       ├── gdacs_service.py # GDACS feed parser
│   │       └── osm_service.py   # Nominatim geocoding
│   ├── requirements.txt
│   └── .env                  # Your config (gitignored)
├── frontend/
│   ├── index.html            # Dashboard
│   ├── incidents.html        # Incident management
│   ├── resources.html        # Resource management
│   ├── evacuation.html       # Evacuation routes
│   ├── alerts.html           # Alert broadcasting
│   ├── css/style.css         # Dark theme UI
│   └── js/
│       ├── app.js            # Shared utilities, API helper
│       ├── map.js            # Leaflet map helpers
│       ├── incidents.js
│       ├── resources.js
│       ├── evacuation.js
│       └── alerts.js
├── database/
│   └── schema.sql            # MySQL schema + seed data
├── setup.bat                 # Windows one-click setup
└── README.md
```

---

## Quick Start (Windows)

### 1. Prerequisites
- Python 3.10+
- MySQL Server (see below)
- A modern browser

### 2. MySQL Setup
Install MySQL from https://dev.mysql.com/downloads/mysql/ and set the root password to `root`:
```sql
ALTER USER 'root'@'localhost' IDENTIFIED BY 'root';
FLUSH PRIVILEGES;
```
Then run the schema:
```bash
mysql -u root -proot < database/schema.sql
```

### 3. Backend Setup
```bash
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the server
uvicorn app.main:app --reload --port 8000
```

The API will be available at: http://localhost:8000  
Swagger docs: http://localhost:8000/docs

### 4. Frontend
Open `frontend/index.html` in a browser.

> **Recommended:** Use the VS Code **Live Server** extension for hot-reload:
> Right-click `frontend/index.html` → "Open with Live Server"

---

## API Endpoints

| Method | Endpoint                          | Description                        |
|--------|-----------------------------------|------------------------------------|
| GET    | `/api/dashboard`                  | Dashboard statistics               |
| GET    | `/api/map-data`                   | All map markers (incidents+resources+routes) |
| GET/POST | `/api/incidents/`               | List / Create incidents            |
| GET/PUT/DELETE | `/api/incidents/{id}`   | Get / Update / Delete              |
| GET    | `/api/incidents/{id}/allocate`    | Resource allocation suggestions    |
| POST   | `/api/incidents/{id}/allocate`    | Confirm resource allocation        |
| GET/POST | `/api/resources/`               | List / Create resources            |
| GET    | `/api/resources/summary/by-type` | Stock summary grouped by type      |
| GET/POST | `/api/evacuation/`              | List / Create routes (auto-OSRM)   |
| POST   | `/api/evacuation/optimize`        | Compute route without saving       |
| GET/POST | `/api/alerts/`                  | List / Send alerts (+ SMS)         |
| GET    | `/api/disasters`                  | GDACS events list                  |
| POST   | `/api/disasters/sync`             | Sync latest GDACS feed             |
| GET    | `/api/geocode?address=...`        | Forward geocode via Nominatim      |
| GET    | `/api/reverse-geocode?lat=&lon=`  | Reverse geocode via Nominatim      |

---

## Configuration (backend/.env)
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=root
DB_NAME=disaster_response

# Twilio SMS (optional - system runs in stub mode without this)
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_FROM=+1XXXXXXXXXX
```

---

## Team Roles
| Role | Responsibilities |
|---|---|
| Algorithm Specialist | `services/allocation.py` – scikit-learn BallTree |
| Backend Dev 1 | `routers/incidents.py`, `routers/resources.py` |
| Backend Dev 2 | `routers/evacuation.py`, `routers/alerts.py`, `services/routing.py` |
| Frontend Dev | All HTML/CSS/JS in `frontend/` |
| GIS/Mapping Expert | `services/osm_service.py`, `services/gdacs_service.py`, `js/map.js` |

---

## Hackathon Notes
- **Offline-friendly**: The frontend degrades gracefully when backend is unreachable; OSRM routing falls back to straight-line distance
- **Free APIs only**: GDACS, OpenStreetMap, OSRM, Nominatim — all free, no keys required
- **Extensible**: Twilio SMS wired and ready — just add credentials to `.env`
- **Seed data**: 5 incidents and 8 resources are pre-loaded in the schema for demo

---

## License
MIT — built for the Social Impact Hackathon 2026
