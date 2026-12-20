from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "ValoStore API"
    debug: bool = False

    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "valostore"

    riot_api_key: str = ""
    riot_platform: str = "asia"
    valorant_region: str = "ap"

    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # Store data provider: "mock" | "manual" | "riot"
    store_provider: str = "mock"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
