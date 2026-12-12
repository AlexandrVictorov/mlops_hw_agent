from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / 'src' / 'data'

class Settings(BaseSettings):
    api_key_yandex: str
    model_name: str
    yandex_cloud_folder: str
    yandex_base_url: str = 'https://ai.api.cloud.yandex.net/v1'
    model_config = SettingsConfigDict(env_file=ROOT_DIR / '.env', env_file_encoding='utf-8', extra='ignore')

settings = Settings()
