# Indian Shipping Route Synchronization & Crisis Rerouting Platform (P1 Backend)

This is the P1 backend and data layer for the shipping route synchronization and crisis rerouting platform. It is designed to track crude, LNG, and LPG shipping routes, adjacent ports, and key maritime chokepoints (e.g., Strait of Hormuz, Bab-el-Mandeb, Strait of Malacca), and support rerouting/alternative analysis during crisis scenarios.

## Technology Stack
- **Python 3.11** managed via standalone interpreter
- **FastAPI** for the REST API
- **SQLAlchemy ORM** with SQLite (designed to migrate easily to PostgreSQL+PostGIS)
- **Alembic** for schema migrations
- **Pydantic v2** for validation
- **pytest** for testing

---

## Setup & Running Locally

### 1. Prerequisite: Install `uv`
If you do not have the `uv` package manager installed:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. Create Virtual Environment & Install Dependencies
Run the following commands in the project directory:
```bash
# Create Python 3.11 virtual environment
uv venv --python 3.11

# Activate the virtual environment
source .venv/bin/activate

# Install dependencies from requirements.txt
uv pip install -r requirements.txt
```

### 3. Run Database Migrations
Create the database tables using Alembic:
```bash
export PYTHONPATH=.
alembic upgrade head
```

### 4. Seed the Database
Populate the database with real-world port coordinates, routes, constraints, and the Feb-March 2026 Strait of Hormuz crisis scenario replay shipments:
```bash
python seed_db.py
```
*Note: The seed script is idempotent; running it multiple times will not duplicate records.*

### 5. Run the Server
Launch the FastAPI development server:
```bash
uvicorn app.main:app --reload
```
Once started, you can access:
- **Interactive API Documentation (Swagger UI)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Alternative Redoc Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## Testing
Run the test suite to verify the endpoints (happy path and edge cases):
```bash
pytest -v
```

---

## API Endpoints

### Ports
- `GET /ports` — List ports. Optional filters: `country`, `is_chokepoint_adjacent`.
- `GET /ports/{id}` — Retrieve a port by ID.

### Chokepoints
- `GET /chokepoints` — List chokepoints.
- `PATCH /chokepoints/{id}/status` — Manually modify status (`open`/`restricted`/`closed`) and `severity_score` (1-5) to simulate disruptions.

### Routes
- `GET /routes` — List routes. Filters: `commodity`, `chokepoint_id`, `origin` (UN/LOCODE), `destination` (UN/LOCODE).
- `GET /routes/{id}/alternates` — Get ranked alternate routes for a route (sorted by extra cost estimate ascending) with their `distance_km`, `transit_days`, and calculated `extra_cost_estimate` compared to the original base route.

### Shipments
- `GET /shipments` — List shipments. Filters: `commodity`, `status`.
- `POST /shipments` — Create a new shipment (default `simulated` data source).
