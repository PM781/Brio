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

    # The AI assistant. Leave the key empty to run the assistant in offline mode (numbers only, no written analysis).
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-5-5"

    # Text to match (case-insensitive) in an inbound ticket's party name to count it as boulders
    # supplied by the murugan tracked on the Murugan account page.
    MURUGAN_PARTY_MATCH: str = "murugan"

    class Config:
        env_file = ".env"


settings = Settings()
