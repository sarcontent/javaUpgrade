from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    groq_api_key: str = ""
    groq_model_id: str = "llama-3.3-70b-versatile"
    embedding_model_id: str = "all-MiniLM-L6-v2"
    upload_dir: str = "./uploads"
    workspace_dir: str = "./workspaces"
    rag_index_dir: str = "./rag_index"
    max_build_retries: int = 3
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


def get_settings() -> Settings:
    return Settings()
