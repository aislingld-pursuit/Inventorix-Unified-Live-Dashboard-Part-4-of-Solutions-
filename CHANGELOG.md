# Changelog - Alpha Build

## [Alpha Build] - 2026-03-31

### 🐛 Bug Fixes
- **Fixed Tcl/Tk "invalid command name" errors** — Resolved customtkinter callback errors (`update`, `check_dpi_scaling`, `_click_animation`) that fired after window destruction
- **Fixed window lifecycle management** — Refactored from dual-root architecture to single-root pattern, preventing stale widget references during login → main app transitions

### 🔧 Architecture Changes
- **Single-root window pattern** — `MainApp` now extends `CTkFrame` instead of `CTk`, sharing one root window for the entire session
- **LoginView parent injection** — `LoginView` now accepts a parent parameter, creating a proper widget hierarchy
- **Callback lifecycle management** — All `after()` callbacks are now tracked and cancelled before widget destruction

### 🗄️ Database & Network
- **Supabase PostgreSQL connection verified** — Direct psycopg2 connection confirmed working
- **Database seeded** — 2,494 inventory rows imported from `NYC_Showroom.xlsx`
- **RLS policies added** — Created anon read policies for `inventory`, `users`, and `transactions` tables
- **REST API endpoint verified** — Supabase REST API returning live data with proper authentication

### 🧪 Network Testing Results

| Test Method | Result | Notes |
|-------------|--------|-------|
| `test_db.py` (Python/psycopg2) | ✅ Connected | Direct database connection working |
| `ping db.xxx.supabase.co` | ❌ Blocked | Expected — Supabase blocks ICMP at infrastructure level |
| REST API (curl) | ✅ Working | Returns live inventory data with anon key auth |
| `psql` CLI | ✅ Connected | 2,494 rows confirmed via command-line client |
| `tracert` | ✅ Route visible | 16 hops visible, ~30-60ms latency. Final hops timeout (expected ICMP blocking) |
| `netstat -an` | ✅ Verified | Shows `TIME_WAIT` connections to Supabase IP on port 5432 |
| `Test-NetConnection` | ⏳ Available | TCP port reachability test (alternative to ping) |

### 📋 Data Verification
- **Total inventory items:** 2,494
- **In stock:** 2,457
- **Low stock:** 58
- **Out of stock:** 37
- **Overflow rack:** 169
- **Total quantity:** 15,876

### 📝 Notes
- ICMP blocking by Supabase is intentional and does not affect database connectivity
- All actual database traffic uses TCP port 5432, which is fully operational
- Connection-per-call pattern confirmed working (connections open, query, close cleanly)
