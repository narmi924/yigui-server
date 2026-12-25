from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from design_api_routes import router as design_router
import os # 引入os模块

app = FastAPI(title="Design Server", version="1.0.0")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载设计相关API路由
app.include_router(design_router, prefix="/api/v1/design", tags=["design"])

# --- 静态文件服务修正 ---
# 只保留我们需要用来提供下载的 generated_designs 目录
GENERATED_DESIGNS_DIR = "generated_designs"
os.makedirs(GENERATED_DESIGNS_DIR, exist_ok=True) # 确保目录存在
app.mount("/designs", StaticFiles(directory=GENERATED_DESIGNS_DIR), name="designs")

# 以下两行已被删除，因为我们不再使用 pattern_lib 和 fabrics 目录
# app.mount("/patterns", StaticFiles(directory="pattern_lib"), name="patterns")
# app.mount("/fabrics", StaticFiles(directory="fabrics"), name="fabrics")

@app.get("/")
def read_root():
    return {"message": "Design Server is running", "version": "1.0.0"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "design-server"}

if __name__ == "__main__":
    uvicorn.run(
        "design_api:app",
        host="0.0.0.0",
        port=8002,
        access_log=True,
        log_level="info"
    )
