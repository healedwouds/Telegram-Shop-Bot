"""
Конфигурация бота интернет-магазина.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Основная конфигурация приложения."""
    bot_token: str
    admins: list[int]
    db_path: str = "shop.db"
    
    @classmethod
    def from_env(cls) -> "Config":
        """Загрузка конфигурации из переменных окружения."""
        token = os.getenv("BOT_TOKEN")
        if not token:
            raise ValueError("BOT_TOKEN не задан в .env")
        
        admins_str = os.getenv("ADMINS", "")
        admins = [int(x.strip()) for x in admins_str.split(",") if x.strip()]
        
        return cls(
            bot_token=token,
            admins=admins,
            db_path=os.getenv("DB_PATH", "shop.db"),
        )


config = Config.from_env()
