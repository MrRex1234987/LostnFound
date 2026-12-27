from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


DEV_SECRET_KEY = "dev-only-secret-change-me-in-env-file-0123456789"


class Settings(BaseSettings):
    database_url: str = "sqlite:///./lostfound.db"
    secret_key: str = DEV_SECRET_KEY
    access_token_expire_minutes: int = 60

    # Image policy (SRS TBD-04 is still open, so these are configurable defaults)
    upload_dir: str = "uploads"
    max_image_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_images_per_report: int = 5

    # Feedback policy (SRS TBD-09 is open): rating scale 1..N and comment length
    feedback_max_rating: int = 5
    feedback_max_comment: int = 500

    # Websites allowed to call this API (comma separated). Add your GitHub Pages address here.
    # The deployed GitHub Pages frontend is included by default so the hosted site works out of
    # the box; set CORS_ORIGINS in the environment to override this list entirely.
    cors_origins: str = "http://localhost:3000,http://localhost:5173,https://mrrex1234987.github.io"

    # Optional: create this admin automatically at startup if it does not exist yet
    # (hosting free tiers give no shell to run create_admin.py).
    admin_email: str = ""
    admin_password: str = ""
    admin_name: str = "Administrator"

    # Optional: Google Sign-In. Set this to your OAuth 2.0 Web Client ID to enable POST /auth/google.
    # Leave empty to turn the feature off (the endpoint then returns 503). See docs/GOOGLE_AUTH_SETUP.md.
    google_client_id: str = ""

    # Optional: email OTP on registration. Set these to turn it on (see docs/EMAIL_OTP_SETUP.md).
    # When SMTP is NOT configured, registration works without a code (unchanged behaviour).
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""               # defaults to smtp_user when empty
    smtp_from_name: str = "Lost & Found"
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5

    @field_validator("database_url")
    @classmethod
    def fix_postgres_url(cls, v: str) -> str:
        # Hosts hand out "postgres://", "postgresql://" or "postgresql+psycopg://" URLs.
        # We install psycopg2, so always name that driver explicitly.
        v = v.strip()
        for prefix in ("postgres://", "postgresql://", "postgresql+psycopg://"):
            if v.startswith(prefix):
                v = "postgresql+psycopg2://" + v[len(prefix):]
                break
        # psycopg2 does not need Neon's channel_binding option and some builds reject it.
        v = v.replace("&channel_binding=require", "").replace("channel_binding=require&", "").replace("?channel_binding=require", "")
        return v

    @model_validator(mode="after")
    def require_real_secret_outside_dev(self):
        # The built-in key is public (it is in the repository). With it, anyone could forge an
        # admin token, so refuse to start against a real (non-SQLite) database without a real key.
        if not self.database_url.startswith("sqlite") and (
            self.secret_key == DEV_SECRET_KEY or len(self.secret_key) < 32
        ):
            raise ValueError(
                "SECRET_KEY must be set to a random string of at least 32 characters "
                "when DATABASE_URL is not SQLite."
            )
        return self

    @property
    def cors_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
