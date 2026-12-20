from typing import ClassVar

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "ValoStore API"
    debug: bool = False

    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "valostore"

    riot_api_key: str = ""
    riot_platform: str = "asia"
    valorant_region: str = "ap"

    # No default secret: must be provided outside of debug mode.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # Minimum byte length for a production HS256 signing secret.
    jwt_min_secret_bytes: int = 32

    # Store data provider: "mock" | "manual" | "riot"
    store_provider: str = "mock"

    # UTC rotation boundaries for store offers.
    store_daily_reset_hour_utc: int = 0
    store_night_market_reset_weekday: int = 3  # 0=Monday
    store_night_market_reset_hour_utc: int = 0

    # Comma-separated list of allowed browser origins for credentialed CORS.
    # Never use "*" together with credentials.
    cors_origins: str = "http://localhost:3000"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # Well-known placeholder secrets that must never sign production tokens.
    _PLACEHOLDER_JWT_SECRETS: ClassVar[frozenset] = frozenset(
        {
            "dev-secret-change-me",
            "secret",
            "changeme",
            "change-me",
            "jwt-secret",
            "jwt_secret",
            "your-secret",
            "your-jwt-secret",
            "super-secret",
            "test-secret",
            "password",
        }
    )

    @property
    def jwt_signing_secret(self) -> str:
        """Secret used to sign/verify JWTs.

        Falls back to a well-known dev secret ONLY in debug mode; in
        production a missing, placeholder, or low-entropy JWT_SECRET is a
        startup error (see validate()).
        """
        if self.jwt_secret:
            secret = self.jwt_secret
        elif self.debug:
            return "dev-secret-change-me"
        else:
            raise RuntimeError(
                "JWT_SECRET is not configured. Set a long random JWT_SECRET "
                "environment variable (required when DEBUG=false)."
            )
        if not self.debug:
            self._validate_jwt_secret_strength(secret)
        return secret

    def _validate_jwt_secret_strength(self, secret: str) -> None:
        """Reject placeholder or low-entropy secrets for HS256 production use."""
        normalized = secret.strip().lower()
        if normalized in self._PLACEHOLDER_JWT_SECRETS:
            raise RuntimeError(
                "JWT_SECRET is a known placeholder value. Generate a long "
                "random secret (e.g. `python -c \"import secrets; "
                "print(secrets.token_hex(32))\"`)."
            )
        if len(secret.encode("utf-8")) < self.jwt_min_secret_bytes:
            raise RuntimeError(
                f"JWT_SECRET must be at least {self.jwt_min_secret_bytes} "
                "bytes of high-entropy material for HS256 production use."
            )
        if len(set(secret)) < 8:
            raise RuntimeError(
                "JWT_SECRET has insufficient entropy (too few distinct "
                "characters). Generate a long random secret."
            )

    def validate(self) -> None:
        """Fail fast on insecure/missing production configuration."""
        origins = self.cors_origin_list
        if "*" in origins:
            raise RuntimeError(
                "CORS_ORIGINS must not contain '*' — credentialed CORS "
                "requires explicit origins."
            )
        # Raises RuntimeError when jwt_secret is empty and debug is False.
        _ = self.jwt_signing_secret


settings = Settings()
