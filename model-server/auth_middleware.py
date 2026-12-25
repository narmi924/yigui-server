import os
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer
import jwt
from typing import Dict, Any

# 与user-server/design-server保持一致的JWT配置
SECRET_KEY = os.environ["YIGUI_JWT_SECRET"]
if len(SECRET_KEY.strip().encode("utf-8")) < 32:
    raise RuntimeError("YIGUI_JWT_SECRET must contain at least 32 bytes")

ALGORITHM = "HS256"

security = HTTPBearer()

def get_current_user(credentials = Depends(security)) -> Dict[str, Any]:
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
