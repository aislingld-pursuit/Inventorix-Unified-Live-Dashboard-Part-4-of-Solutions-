"""Quick Supabase connection test."""
from database import test_connection

print("Testing database connection...")
ok, msg = test_connection()
if ok:
    print(f"✅ {msg}")
else:
    print(f"❌ {msg}")
