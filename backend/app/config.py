from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    advisor_cost_fen: float | None = Field(None, ge=0, allow_inf_nan=False)
    tryon_cost_fen: float | None = Field(None, ge=0, allow_inf_nan=False)
    embedding_cost_fen: float | None = Field(None, ge=0, allow_inf_nan=False)
    app_name: str = "Nailtale API"
    environment: str = "development"
    api_prefix: str = "/api/v1"
    secret_key: str = "change-me-in-production-nailtale"
    access_token_minutes: int = 60 * 24 * 7
    allow_demo_login: bool = False
    allow_simulated_membership_payment: bool = False
    alipay_sandbox_enabled: bool = False
    alipay_app_id: str = ""
    alipay_seller_id: str = ""
    alipay_private_key_file: str = ""
    alipay_public_key_file: str = ""
    alipay_notify_url: str = ""
    alipay_return_url: str = "http://127.0.0.1:5173/?alipay_return=1"
    alipay_sandbox_test_user_ids: str = ""
    spug_sms_url: SecretStr = SecretStr("")
    amap_web_service_key: SecretStr = SecretStr("")
    database_url: str = "sqlite:///./nailed_dev.db"
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:5174,http://localhost:5174"
    admin_username: str = "admin"
    admin_password: str = "NailAdmin!2026"
    admin_display_name: str = "林晚的管理员"
    qwen_api_key: SecretStr = SecretStr("")
    qwen_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    qwen_model: str = "qwen3.8-max"
    community_vector_enabled: bool = False
    community_embedding_model: str = "text-embedding-v4"
    community_embedding_dimensions: int = 1024
    qdrant_url: str = ""
    jimeng_api_key: str = ""
    jimeng_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    jimeng_model: str = "doubao-seedream-4-0-20260415"
    public_base_url: str = "http://127.0.0.1:8000"
    media_root: str = "media"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def demo_login_enabled(self) -> bool:
        return self.environment.strip().lower() == "development" and self.allow_demo_login

    @property
    def membership_simulation_enabled(self) -> bool:
        return (
            self.environment.strip().lower() == "development"
            and self.allow_simulated_membership_payment and not self.alipay_sandbox_enabled
        )

    def sandbox_payment_available(self, user_id: int) -> bool:
        environments = {"development", "staging"}
        environment = self.environment.strip().lower()
        allowlist = {item.strip() for item in self.alipay_sandbox_test_user_ids.split(",") if item.strip()}
        return (
            environment in environments and self.alipay_sandbox_enabled
            and all((self.alipay_app_id, self.alipay_seller_id, self.alipay_private_key_file,
                     self.alipay_public_key_file, self.alipay_return_url))
            and (str(user_id) in allowlist if allowlist else environment == "development")
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
