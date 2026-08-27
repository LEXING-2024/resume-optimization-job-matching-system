import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# 从项目根目录加载 .env（数据库连接信息，敏感配置统一在 .env 中维护）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# 在 .env 中配置 DATABASE_URL
# 格式: mysql+pymysql://用户名:密码@主机:端口/数据库名
SQLALCHEMY_DATABASE_URL = os.getenv("DATABASE_URL", "")
if not SQLALCHEMY_DATABASE_URL:
    raise RuntimeError(
        "未配置 DATABASE_URL，请在项目根目录 .env 中设置，"
        "例如: mysql+pymysql://root:你的密码@localhost:3306/smart_resume"
    )

engine = create_engine(SQLALCHEMY_DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# 获取数据库会话的依赖函数
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
