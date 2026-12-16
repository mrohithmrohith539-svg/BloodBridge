# BloodBridge – Every Drop Connects a Life

> **Tagline:** *One Registration. One Connection. One More Life Saved.*

BloodBridge is a modern, responsive, full-stack **Smart Blood Donation and Emergency Management System** built with **Python (Flask)**, **Bootstrap 5**, **Chart.js**, and a dual-database architecture supporting **Local SQLite** for zero-config development and **Amazon DynamoDB (`boto3`)** for cloud production on **Amazon EC2 + IAM + Nginx + HTTPS**.

---

## Key Features

1. **Modern Healthcare Startup UI**
   - Deep Red, White, and Soft Pink visual palette with smooth animations, rounded cards, SVG branding, responsive layouts, and accessible typography.
2. **Dynamic Home Page (`/`)**
   - Hero section (*"Donate Blood, Save Lives."*), live database-driven KPI counters, 8 blood group availability cards (`A+` to `O-`), How BloodBridge Works, Why Choose BloodBridge, Emergency CTA, and Testimonials.
3. **Privacy-Protected Donor Registration (`/register-donor`)**
   - Validates age (18–65), mobile number, email, blood group, location, non-future donation date, availability, and consent.
   - Donor mobile numbers and emails are masked on all public pages.
4. **Find Blood Donors (`/donors`)**
   - Filter by Blood Group, City/Area, and Availability Status, with a *"Request Safe Connection"* modal that logs requests without leaking donor contact numbers publicly.
5. **Emergency Blood Request Desk (`/emergency`)**
   - Dedicated emergency intake form + live priority-ordered Emergency Queue (`Critical`, `Urgent`, `High`).
6. **Live User Dashboard (`/dashboard`)**
   - Database-driven donor availability, request status breakdown (`Pending`, `Matched`, `Completed`), Chart.js blood group bar chart, recent requests, emergency dispatches, and authenticated user request history.
7. **Secure Admin Portal (`/admin`) with RBAC**
   - Protected by administrator login (`/admin/login`) and role checks (`403` for non-admin users).
   - Manage donor availability & verification, update blood request status & donor matches, monitor emergency requests, and manage 8-group blood inventory levels.

---

## Project Structure

```text
BloodBridge/
├── app/
│   ├── __init__.py             # Flask app factory, CSRF, ProxyFix, error handlers
│   ├── config.py               # Environment-driven configuration (SQLite / DynamoDB)
│   ├── db/
│   │   ├── base.py             # Abstract DatabaseBackend & live statistics aggregation
│   │   ├── sqlite_backend.py   # Local SQLite3 backend (6 tables)
│   │   ├── dynamodb_backend.py # AWS DynamoDB backend via boto3
│   │   └── seed.py             # Sample demonstration data seeder
│   ├── routes/
│   │   ├── public.py           # Home, Donor Registration, Find Donors, Request, Emergency
│   │   ├── auth.py             # User Login/Signup, Admin Login, Logout
│   │   ├── dashboard.py        # User Dashboard
│   │   ├── admin.py            # RBAC-protected Admin CRUD & Inventory routes
│   │   └── api.py              # /api/health and /api/stats JSON endpoints
│   ├── utils/
│   │   ├── auth_helpers.py     # Session management & @admin_required RBAC
│   │   ├── csrf.py             # Session-based CSRF protection
│   │   ├── privacy.py          # Phone & email masking helpers
│   │   └── validators.py       # Server-side input validation
│   ├── static/
│   │   ├── css/style.css
│   │   ├── js/main.js
│   │   └── img/logo.svg
│   └── templates/              # Jinja2 Bootstrap 5 templates
├── deploy/
│   ├── bloodbridge.service     # Systemd Gunicorn service unit
│   ├── iam-dynamodb-policy.json# Least-privilege AWS IAM policy
│   └── nginx-bloodbridge.conf  # Nginx reverse proxy + HTTPS config
├── scripts/
│   ├── create_admin.py         # CLI tool to create an admin account securely
│   └── init_dynamodb.py        # Provision DynamoDB tables and seed sample data
├── tests/
│   └── test_app.py             # Pytest automated test suite
├── .env.example
├── .python-version             # Python version pin for Render (3.12.8)
├── Procfile                    # Gunicorn start command for PaaS hosting
├── render.yaml                 # Render Blueprint deployment configuration
├── requirements.txt
├── app.py                      # Local development entry point (127.0.0.1:5000)
├── run.py                      # Alternative local entry point (127.0.0.1:5000)
└── wsgi.py                     # Production WSGI entry point for Gunicorn
```

---

## Database Schema (6 Tables)

Implemented identically in both **SQLite** and **Amazon DynamoDB**:

1. **`users`** (`id`, `full_name`, `email`, `password_hash`, `role`, `city`, `phone`, `created_at`)
2. **`admin_accounts`** (`id`, `full_name`, `email`, `password_hash`, `role`, `department`, `created_at`)
3. **`donors`** (`id`, `full_name`, `age`, `gender`, `mobile`, `email`, `blood_group`, `city`, `area`, `last_donation_date`, `availability_status`, `consent_given`, `verified`, `created_at`)
4. **`blood_requests`** (`id`, `requester_name`, `patient_name`, `blood_group`, `units_required`, `hospital_name`, `city`, `contact_number`, `donor_id`, `status`, `notes`, `created_by_user_id`, `created_at`, `updated_at`)
5. **`emergency_requests`** (`id`, `patient_name`, `blood_group`, `hospital_name`, `location`, `required_units`, `contact_number`, `priority`, `description`, `status`, `created_at`, `updated_at`)
6. **`blood_inventory`** (`blood_group`, `units_available`, `min_threshold`, `bank_location`, `updated_at`)

---

## Running Locally & in VS Code

### Prerequisites
- Python 3.10+ installed and added to `PATH`
- Visual Studio Code with the **Python** extension

### Step-by-Step Setup (Windows PowerShell / VS Code Terminal)

1. **Open the folder in VS Code**:
   - Launch VS Code -> `File` -> `Open Folder...` -> select `BloodBridge`.
2. **Open the integrated terminal** (`Ctrl + ~`) and create a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
   *(If PowerShell execution policy blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.)*
3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
4. **Create `.env` from `.env.example` and configure your local secrets**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` (which is gitignored and never pushed to GitHub) and set:
   - `SECRET_KEY` to a random hex string (generate one with `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `DEFAULT_ADMIN_EMAIL` and a strong `DEFAULT_ADMIN_PASSWORD` (or create an admin interactively with `python scripts/create_admin.py`)
   By default (`DB_BACKEND=auto`, `USE_DYNAMODB=false`), BloodBridge runs immediately on local SQLite (`instance/bloodbridge.db`) and seeds sample blood inventory, donor, and request records automatically.
5. **Select the Python interpreter in VS Code**:
   - Press `Ctrl + Shift + P` -> `Python: Select Interpreter` -> choose `.\venv\Scripts\python.exe`.
6. **Run the application**:
   ```powershell
   python app.py
   ```
   Open Google Chrome at: `http://127.0.0.1:5000`

---

## Deploying Online with Render (Beginner Guide for Windows 11)

This repository includes [render.yaml](render.yaml), [Procfile](Procfile), [.python-version](.python-version), and [wsgi.py](wsgi.py) so you can deploy directly from GitHub.

### Step 1: Verify Your Code Is Pushed to GitHub
In VS Code terminal (`Ctrl + ~`), verify no `.env` or `.db` files are staged and push any local changes:
```powershell
git status
git add .
git commit -m "Prepare BloodBridge for Render deployment"
git push
```

### Step 2: Create a Render Web Service
1. Go to [https://render.com](https://render.com) and sign in with your **GitHub** account (`mrohithmrohith539-svg`).
2. Click **New +** -> **Web Service** (or **Blueprint** to auto-read `render.yaml`).
3. Select the **`mrohithmrohith539-svg/BloodBridge`** repository and click **Connect**.
4. Confirm the service settings:
   - **Language / Runtime:** `Python 3`
   - **Branch:** `main`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn --workers 2 --threads 4 --bind 0.0.0.0:$PORT wsgi:app`
   - **Health Check Path:** `/api/health`

### Step 3: Set Production Environment Variables in Render
Under **Environment** -> **Add Environment Variable**, configure:
- `PYTHON_VERSION` = `3.12.8`
- `FLASK_ENV` = `production`
- `SECRET_KEY` = click **Generate** (creates a cryptographically random value)
- `SESSION_COOKIE_SECURE` = `true`
- `DB_BACKEND` = `sqlite` *(or `dynamodb` if connecting AWS DynamoDB)*
- `SEED_SAMPLE_DATA` = `true`
- `DEFAULT_ADMIN_EMAIL` = `admin@bloodbridge.org`
- `DEFAULT_ADMIN_PASSWORD` = `<choose-a-strong-password-for-your-live-admin>`

### Step 4: Deploy & Verify
1. Click **Deploy Web Service** and wait for Render's build logs to finish (`Your service is live`).
2. Open your live Render URL (e.g., `https://bloodbridge.onrender.com`):
   - Visit `/api/health` -> should return `{"database":"sqlite","service":"BloodBridge","status":"ok"}`.
   - Test `/` (Home + About section), `/register-donor`, `/donors`, `/emergency`, `/dashboard`, and `/admin/login`.

> **Important Note on SQLite vs. Persistent Storage on Render:** Render's **Free** tier uses an ephemeral filesystem, which resets local `instance/bloodbridge.db` whenever the service sleeps/redeploys. For persistent production storage across restarts, either attach a **Render Persistent Disk** mounted at `instance/` or configure **Amazon DynamoDB** by setting `DB_BACKEND=dynamodb`, `USE_DYNAMODB=true`, `AWS_REGION`, and your IAM credentials as secret environment variables in Render.

---

## AWS Deployment Guide (EC2, DynamoDB, IAM, Nginx & HTTPS)

### 1. Create an IAM Role for EC2 (No Hardcoded Credentials)
1. Open **AWS IAM Console** -> **Policies** -> **Create policy** -> paste `deploy/iam-dynamodb-policy.json` -> name it `BloodBridgeDynamoDBPolicy`.
2. Go to **Roles** -> **Create role** -> **AWS service** -> **EC2**.
3. Attach `BloodBridgeDynamoDBPolicy` and name the role `BloodBridgeEC2Role`.
4. Attach `BloodBridgeEC2Role` to your EC2 instance (Actions -> Security -> Modify IAM role).

### 2. Provision EC2 Instance & Install Dependencies
Launch an Ubuntu 22.04/24.04 EC2 instance with Security Group inbound rules for **SSH (22)**, **HTTP (80)**, and **HTTPS (443)**:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv nginx git certbot python3-certbot-nginx

sudo mkdir -p /var/www/bloodbridge
sudo chown -R $USER:www-data /var/www/bloodbridge
# Copy or git clone your BloodBridge files into /var/www/bloodbridge
cd /var/www/bloodbridge

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Environment & Initialize DynamoDB Tables
Create `/var/www/bloodbridge/.env`:

```ini
FLASK_ENV=production
SECRET_KEY=<generate-long-random-secret>
SESSION_COOKIE_SECURE=true
DB_BACKEND=dynamodb
USE_DYNAMODB=true
AWS_REGION=us-east-1
DYNAMODB_TABLE_PREFIX=bloodbridge_
SEED_SAMPLE_DATA=true
DEFAULT_ADMIN_EMAIL=admin@bloodbridge.org
DEFAULT_ADMIN_PASSWORD=<strong-production-password>
```

Provision all 6 DynamoDB tables and seed initial data:

```bash
python scripts/init_dynamodb.py
```

### 4. Configure Gunicorn Systemd Service & Nginx Reverse Proxy

```bash
sudo cp deploy/bloodbridge.service /etc/systemd/system/bloodbridge.service
sudo systemctl daemon-reload
sudo systemctl enable --now bloodbridge
sudo systemctl status bloodbridge
```

Configure Nginx (edit `server_name` inside `deploy/nginx-bloodbridge.conf` first):

```bash
sudo cp deploy/nginx-bloodbridge.conf /etc/nginx/sites-available/bloodbridge
sudo ln -s /etc/nginx/sites-available/bloodbridge /etc/nginx/sites-enabled/bloodbridge
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
```

### 5. Enable HTTPS with Let's Encrypt Certbot
Point your domain's DNS `A` record to the EC2 public IP, then run:

```bash
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

Certbot configures TLS certificates and automatic renewal over HTTPS (`443`).

---

## Testing Instructions

### 1. Automated Test Suite
Run all backend, validation, privacy, and RBAC tests with `pytest`:

```powershell
pytest -v
```

### 2. Manual End-to-End Feature Verification Checklist
1. **Home Page (`/`)**: Verify live counters (`Total Registered Donors`, `Blood Requests`, `Emergency Requests`, `Successful Connections`) and all 8 blood group cards reflect database counts.
2. **Donor Registration (`/register-donor`)**:
   - Try invalid age (e.g., `16`) -> confirm validation error appears.
   - Register a valid donor -> confirm success banner and redirect to `/donors`.
   - Confirm the home page `Total Registered Donors` count incremented by 1.
3. **Find Blood Donors (`/donors`)**:
   - Filter by Blood Group and City/Area -> verify matching records return.
   - Confirm mobile numbers and emails are masked (`••••••1234`), never exposed in raw form.
   - Click **Request Safe Connection**, submit the modal, and verify the new request appears in `/dashboard`.
4. **Emergency Blood Request (`/emergency`)**:
   - Submit an emergency request with `Critical` priority -> confirm it appears at the top of the Emergency Queue and increments the navbar Emergency badge and Home KPI.
5. **User Dashboard (`/dashboard`) & User Auth (`/signup`, `/login`, `/logout`)**:
   - Sign up a new user or log in with `user@bloodbridge.org` -> verify Chart.js chart, donor availability bars, request status breakdown, and **My Submitted Requests**.
   - While logged in as a regular user, visit `/admin` -> verify **403 Access Forbidden** (RBAC enforced).
6. **Admin Dashboard (`/admin/login` -> `/admin`)**:
   - Sign in as `admin@bloodbridge.org`.
   - Update a donor's availability, change a blood request status to `Completed`, update an emergency request priority/status, and modify `O-` blood inventory units.
   - Return to `/` and `/dashboard` to confirm `Successful Connections` and `Blood Group Availability` updated from live database records.
   - Click **Logout** -> confirm session ends and `/admin` redirects back to `/admin/login`.
