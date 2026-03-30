# NYC Showroom — Unified Inventory Tracker
### Solution 04 | Multi-user Desktop App + PostgreSQL (Supabase)

---

## What This Is
A Windows desktop app (.exe) for managing sample room inventory.  
All 2,730+ items from the spreadsheet live in a PostgreSQL database hosted on Supabase.  
Every employee connects to the same database from their own PC.

---

## Features
| Screen | What it does |
|---|---|
| **Login** | Named accounts, bcrypt passwords, role-based access |
| **Dashboard** | Live KPI cards, low-stock alerts, OOS items |
| **Inventory** | Search/filter all items, inline edit bin/notes/qty/overflow |
| **Check In / Out** | Daily transactions — look up item, enter qty, commit to DB |
| **History** | Full audit log — who did what, when, quantity change |
| **Admin** | Create/deactivate users, assign roles (admin only) |

---

## Step 1 — Set Up Supabase (Free, 5 min)

1. Go to **https://supabase.com** → Sign up (free)
2. Click **New Project** → name it `nyc-showroom` → set a password
3. Wait ~2 min for it to spin up
4. Go to **Project Settings → Database → Connection string → URI**
5. Copy the URI — it looks like:
   ```
   postgresql://postgres:[YOUR-PASSWORD]@db.xxxxxxxxxxxx.supabase.co:5432/postgres
   ```

---

## Step 2 — Configure the App

1. Copy `.env.example` → rename to `.env`
2. Paste your Supabase URI into `.env`:
   ```
   DATABASE_URL=postgresql://postgres:MyPassword@db.abc123.supabase.co:5432/postgres
   ```

---

## Step 3 — Install Python Dependencies (dev machine only)

```bash
# Python 3.11+ required
pip install -r requirements.txt
```

---

## Step 4 — Seed the Database (run once)

Put `NYC_Showroom.xlsx` in the same folder, then:

```bash
python seed_database.py --excel NYC_Showroom.xlsx
```

This will:
- Create all tables in Supabase
- Import all 2,730+ inventory rows
- Safe to run again — it upserts (won't create duplicates)

---

## Step 5 — Run the App (for testing)

```bash
python main.py
```

**First login credentials:**
- Username: `admin`
- Password: `admin123`
- ⚠️ Change this immediately in the Admin panel!

---

## Step 6 — Build the .exe (for distribution)

On Windows, run:
```
build.bat
```

Your `.exe` will be at: `dist\NYC_Showroom_Tracker.exe`

**To deploy to other PCs:**
1. Copy `dist\NYC_Showroom_Tracker.exe` to the target machine
2. Copy `.env` into the same folder as the `.exe`
3. Double-click and run — no Python install needed

---

## Roles

| Role | Can do |
|---|---|
| `admin` | Everything + create/manage users |
| `coordinator` | Dashboard, inventory browse, check in/out, history, edit items |
| `viewer` | Dashboard, inventory browse (read-only), history |

---

## Folder Structure

```
nyc_showroom_app/
├── main.py               ← Entry point
├── app.py                ← Main window + sidebar navigation
├── theme.py              ← Colors, fonts, shared widgets
├── seed_database.py      ← One-time DB setup + Excel import
├── requirements.txt
├── build.bat             ← Windows .exe build script
├── .env.example          ← Copy to .env, fill in Supabase URL
├── database/
│   ├── schema.sql        ← PostgreSQL table definitions
│   ├── connection.py     ← All DB queries
│   └── __init__.py
└── views/
    ├── login_view.py
    ├── dashboard_view.py
    ├── inventory_view.py
    ├── transaction_view.py
    ├── history_view.py
    ├── admin_view.py
    └── __init__.py
```

---

## Security Notes
- Passwords are hashed with bcrypt (never stored as plain text)
- `.env` file is never committed to git
- Each `.exe` instance connects directly to Supabase over SSL
- Supabase handles backups, uptime, and security patches

---

## Next Steps (after MVP)
- Solution 05: Add barcode scanner support to Check In/Out screen
- Solution 06: Email alerts when items hit low-stock threshold
- Export transaction history to Excel report
