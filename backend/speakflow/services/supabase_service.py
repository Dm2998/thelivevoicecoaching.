from speakflow.config import (
    ENABLE_SUPABASE,
    SUPABASE_URL,
    SUPABASE_SERVICE_ROLE_KEY,
)

try:
    from supabase import create_client
except Exception:
    create_client = None


class SupabaseService:
    def __init__(self):
        self.client = None

        if ENABLE_SUPABASE and create_client and SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY:
            try:
                self.client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
                print("Supabase enabled")
            except Exception as exc:
                print(f"Supabase disabled: {exc}")

    def save_voice_session(self, record):
        if not self.client:
            print("Supabase disabled. Session not saved.")
            return

        try:
            self.client.table("voice_sessions").insert(record).execute()
        except Exception as exc:
            print(f"Supabase save failed: {exc}")


supabase_service = SupabaseService()