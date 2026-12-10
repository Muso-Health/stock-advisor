from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

AdapterChoice = Literal["mock", "real"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    supervisor_resupply_predictor_adapter: AdapterChoice = "mock"
    chw_consumption_predictor_adapter: AdapterChoice = "mock"
    default_reallocation_margin: int = Field(default=0, ge=0)
    trial_credential: SecretStr | None = None
    public_base_url: str | None = None
