from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    mistral_api_key: str = ""
    database_url: str = "postgresql://aria:aria@localhost:5432/aria"
    chroma_persist_dir: str = "./data/chroma"
    langsmith_api_key: str = ""
    langsmith_project: str = "aria"
    langsmith_tracing: bool = True
    mcp_web_search_url: str = ""
    allowed_origins: str = "http://localhost:5173"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    mistral_model: str = "mistral-small-latest"
    docs_source_dir: str = "./data/sample_docs"
    chroma_collection: str = "aria_docs"
    top_k: int = 4
    max_rewrites: int = 2

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()
