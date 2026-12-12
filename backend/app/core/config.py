from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Local site server points at its own Postgres instance.
    # Cloud instance uses its own DATABASE_URL — same schema, different host.
    DATABASE_URL: str = "postgresql://brio:brio@localhost:5432/brio_site"

    JWT_SECRET: str = "change-me-in-.env"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60

    # Used by the sync job to know where the cloud instance lives.
    CLOUD_SYNC_URL: str = "https://your-cloud-host.example.com"
    CLOUD_SYNC_API_KEY: str = "change-me-in-.env"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"

    # The AI assistant. Leave the key empty to run the assistant in offline mode (numbers only, no written analysis).
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-5-5"

    # Text to match (case-insensitive) in an inbound ticket's party name to count it as boulders
    # supplied by the contractor tracked on the Contractor account page.
    CONTRACTOR_PARTY_MATCH: str = "murugan"

    # "development" (default): /docs and /openapi.json are on, CORS also allows localhost/LAN origins.
    # "production": set this on the public cloud deployment. Disables /docs and /openapi.json.
    ENV: str = "development"

    # True ONLY on the public cloud deployment. Blocks every write (POST/PATCH/PUT/DELETE) except
    # the one the sync job itself uses (/sync/ingest, which checks CLOUD_SYNC_API_KEY, not this flag)
    # and /auth/login. Keeps the cloud copy a pure read replica even if someone is logged in as admin.
    READ_ONLY: bool = False

    # Comma-separated list of extra origins the public frontend is served from, e.g.
    # "https://brio.yourdomain.com". Only needed on the cloud deployment — the site server already
    # allows localhost/LAN origins via CORS_LAN_REGEX below regardless of this setting.
    CORS_ALLOWED_ORIGINS: str = ""
    CORS_LAN_REGEX: str = r"^http://(localhost|127\.0\.0\.1|192\.168\.\d+\.\d+|10\.\d+\.\d+\.\d+):\d+$"

    class Config:
        env_file = ".env"


settings = Settings()
