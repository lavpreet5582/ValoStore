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

    @property
    def jwt_signing_secret(self) -> str:
        """Secret used to sign/verify JWTs.

        Falls back to a well-known dev secret ONLY in debug mode; in
        production a missing JWT_SECRET is a startup error (see validate()).
        """
        if self.jwt_secret:
            return self.jwt_secret
        if self.debug:
            return "dev-secret-change-me"
        raise RuntimeError(
            "JWT_SECRET is not configured. Set a long random JWT_SECRET "
            "environment variable (required when DEBUG=false)."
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
