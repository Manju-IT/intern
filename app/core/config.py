"""Application configuration loaded from environment variables."""

# pyrefly: ignore [missing-import]
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Attributes:
        DATABASE_HOST: PostgreSQL host address.
        DATABASE_PORT: PostgreSQL port number.
        DATABASE_NAME: PostgreSQL database name.
        DATABASE_USER: PostgreSQL username.
        DATABASE_PASSWORD: PostgreSQL password.
        DATABASE_SSLMODE: PostgreSQL SSL mode.
        DATABASE_URL: Full database connection URL (auto-generated).
        BATCH_SIZE: Default batch size for classification operations.
    """

    DATABASE_HOST: str = "localhost"
    DATABASE_PORT: int = 5432
    DATABASE_NAME: str = "analytics-service-syn"
    DATABASE_USER: str = "postgres"
    DATABASE_PASSWORD: str = "123"
    # DATABASE_SSLMODE: str = "require"
    BATCH_SIZE: int = 500

    @property
    def DATABASE_URL(self) -> str:
        """Construct the database URL from individual components."""
        return (
            f"postgresql://{self.DATABASE_USER}:{self.DATABASE_PASSWORD}"
            f"@{self.DATABASE_HOST}:{self.DATABASE_PORT}/{self.DATABASE_NAME}"
            # f"?sslmode={self.DATABASE_SSLMODE}"
        )

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
