from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://kummerkasten:kummerkasten@localhost:5432/kummerkasten"
    corpus: Path = ROOT / "data" / "corpus.jsonl"

    # Any server that speaks the OpenAI chat API: llama.cpp, Ollama, vLLM or a paid one.
    llm_url: str = "http://localhost:8081/v1"
    llm_model: str = "qwen3.5-4b"
    llm_key: str = ""
    # Sent along with every request. Switches off the thinking phase of Qwen models.
    llm_extra: dict = {"chat_template_kwargs": {"enable_thinking": False}}
    llm_timeout: float = 180

    passages: int = 5
    # Host names under which other programs may reach /mcp. Add your own when it runs on a server.
    mcp_hosts: list[str] = ["localhost:*", "127.0.0.1:*"]


settings = Settings()
