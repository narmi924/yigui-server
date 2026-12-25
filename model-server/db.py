import os
from sqlalchemy.engine import URL
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime

MYSQL_PASS = os.environ["YIGUI_MYSQL_PASSWORD"]
if not MYSQL_PASS.strip():
    raise RuntimeError("YIGUI_MYSQL_PASSWORD must not be empty")

SQLALCHEMY_DATABASE_URL = URL.create(
    "mysql+pymysql", username="yigui_user", password=MYSQL_PASS,
    host="localhost", database="yigui",
)

engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True, hide_parameters=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# --- 新增：从 design-server “复制”过来的 DesignProject 模型定义 ---
# 这让 model-server 的代码能够理解和查询 design_projects 表的结构
class DesignProject(Base):
    __tablename__ = "design_projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    project_name = Column(String(255), nullable=False)
    base_model_key = Column(String(50), nullable=True)
    design_type = Column(String(50), nullable=True)
    design_value = Column(String(255), nullable=True)
    status = Column(String(50), default='draft')
    glb_url = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class UserCharacter(Base):
    __tablename__ = "user_characters"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False, index=True)
    character_name = Column(String(255), nullable=False, default="我的模型")
    glb_url = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    # --- 新增字段：记录生成此模型的原始任务ID ---
    source_task_id = Column(String(64), nullable=True)

# 数据库会话生成器函数
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
