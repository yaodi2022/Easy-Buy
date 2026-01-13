"""
配置管理模块
负责读取 .env 文件中的配置信息
"""
import os
from pathlib import Path
from dotenv import load_dotenv


class ConfigManager:
    """配置管理器"""

    # 必需的配置项
    REQUIRED_KEYS = ["BHSS_ACCOUNT", "BHSS_PASSWORD", "BASE_URL"]

    def __init__(self, env_file: str = ".env"):
        """
        初始化配置管理器

        Args:
            env_file: .env 文件路径，默认为项目根目录下的 .env
        """
        self.env_file = env_file
        self.config = {}
        self.load_env()

    def load_env(self):
        """加载 .env 文件中的配置"""
        env_path = Path(__file__).parent.parent / self.env_file

        if not env_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {env_path}")

        load_dotenv(env_path)

        # 加载所有环境变量
        for key in self.REQUIRED_KEYS:
            value = os.getenv(key)
            if value is None:
                raise ValueError(f"配置项 {key} 未在 .env 文件中设置")
            self.config[key] = value

    def get(self, key: str, default=None):
        """
        获取配置值

        Args:
            key: 配置项名称
            default: 默认值

        Returns:
            配置值
        """
        return self.config.get(key, default)

    @property
    def account(self) -> str:
        """获取账号"""
        return self.get("BHSS_ACCOUNT")

    @property
    def password(self) -> str:
        """获取密码"""
        return self.get("BHSS_PASSWORD")

    @property
    def base_url(self) -> str:
        """获取基础 URL"""
        return self.get("BASE_URL")

    def __repr__(self):
        return f"ConfigManager(base_url={self.base_url}, account={self.account})"
