import time
from typing import Dict
from fastapi import HTTPException, Request, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from sqlalchemy.orm import Session
from db_config import get_my_db
from .models import Blacklist, UserModel, UserRole

JWT_SECRET = "your-secret-key"
JWT_ALGORITHM = "HS256"

security = HTTPBearer()

def sign_jwt(user_email: str):
    payload = {
        "user_id": user_email,
        "expires": time.time() + 86400 
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return {
        "access_token": token
    }

def verify_jwt(token: str, db: Session):
    try:
        is_blacklisted = db.query(Blacklist).filter(Blacklist.token == token).first()
        if is_blacklisted:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Token is invalid (logged out)")

        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])

        if payload["expires"] < time.time():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Token has expired")
        
        return payload
        
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid token")

def jwt_required(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_my_db)):
    token = credentials.credentials
    return verify_jwt(token, db=db)

def get_current_user(payload: dict = Depends(jwt_required), db: Session = Depends(get_my_db)) -> UserModel:
    user_email = payload.get("user_id")
    if user_email is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")
    
    user = db.query(UserModel).filter(UserModel.email == user_email).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user

def admin_required(current_user: UserModel = Depends(get_current_user)):
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access is restricted to administrators only")
    return current_user

def teacher_required(current_user: UserModel = Depends(get_current_user)):
    if current_user.role not in [UserRole.teacher, UserRole.admin]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access is restricted to teachers and administrators only")
    return current_user