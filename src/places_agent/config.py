from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str
    google_places_api_key: str
    search_radius_meters: int = 5000
    max_results_per_location: int = 20
    output_dir: str = "output"
    model: str = "anthropic:claude-sonnet-4-6"

    class Config:
        env_file = ".env"


settings = Settings()
