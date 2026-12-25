import os
from sqlalchemy.engine import URL
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text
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

# --- 模型定义变更 ---

class DesignProject(Base):
    __tablename__ = "design_projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    project_name = Column(String(255), nullable=False)

    # 新增字段，用于存储新版设计的核心信息
    base_model_key = Column(String(50), nullable=True)
    design_type = Column(String(50), nullable=True) # 'color' 或 'texture'
    design_value = Column(String(255), nullable=True) # 存储HEX颜色值或未来用于存储源图片路径

    # 保留原有字段
    status = Column(String(50), default='draft')
    glb_url = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class TaskStatus(Base):
    # TaskStatus 表保持不变，它依然有用
    __tablename__ = "task_status"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(String(64), unique=True, nullable=False)
    user_id = Column(Integer, nullable=False)
    task_type = Column(String(50), nullable=False)
    status = Column(String(50), default='pending')
    progress = Column(Integer, default=0)
    result_url = Column(String(500), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# === 添加这个缺失的数据库会话生成器函数 ===
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
# 注意：旧的 Pattern 和 DesignPattern 类已被完全删除
