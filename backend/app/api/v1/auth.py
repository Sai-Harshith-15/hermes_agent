from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from app.db.database import get_db
from app.models.users import User
from app.core.security import verify_password, create_access_token, get_password_hash, create_refresh_token
from pydantic import BaseModel
from sqlalchemy import func
from app.api.deps import get_current_user
from fastapi import Request, Response
from app.core.limiter import limiter
from app.core.config import settings
import pyotp

router = APIRouter()

class SetupRequest(BaseModel):
    username: str = "admin"
    password: str = "admin123"

@router.post("/setup")
async def setup_admin(req: SetupRequest, session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(func.count(User.id)))
    count = result.scalar()
    if count > 0:
        raise HTTPException(status_code=400, detail="Setup already complete")
    
    new_user = User(
        username=req.username,
        hashed_password=get_password_hash(req.password),
        role="owner"
    )
    session.add(new_user)
    await session.commit()
    return {"status": "success", "message": "Admin user created"}

@router.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, response: Response, form_data: OAuth2PasswordRequestForm = Depends(), session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(User).where(User.username == form_data.username))
    user = result.scalars().first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.totp_secret:
        totp_code = request.headers.get("X-TOTP-Code")
        if not totp_code:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="2FA required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        totp = pyotp.TOTP(user.totp_secret)
        if not totp.verify(totp_code):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid 2FA code",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    refresh_token = create_refresh_token(
        data={"sub": user.username},
        expires_delta=timedelta(days=7)
    )
    
    response.set_cookie(
        key="refresh_token", 
        value=refresh_token, 
        httponly=True, 
        secure=True, 
        samesite="lax",
        max_age=7 * 24 * 60 * 60
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/refresh")
async def refresh_token(request: Request, session: AsyncSession = Depends(get_db)):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing")
    try:
        from jose import jwt, JWTError
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username: str = payload.get("sub")
        token_type: str = payload.get("type")
        if username is None or token_type != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        
    result = await session.execute(select(User).where(User.username == username))
    user = result.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("refresh_token")
    return {"status": "success"}

@router.get("/me")
async def read_users_me(current_user: User = Depends(get_current_user)):
    return {
        "username": current_user.username,
        "role": current_user.role,
        "totp_enabled": bool(current_user.totp_secret)
    }

class Verify2FARequest(BaseModel):
    totp_secret: str
    code: str

@router.post("/setup-2fa")
async def setup_2fa(current_user: User = Depends(get_current_user)):
    secret = pyotp.random_base32()
    uri = pyotp.totp.TOTP(secret).provisioning_uri(name=current_user.username, issuer_name="Hermes")
    return {"totp_secret": secret, "uri": uri}

@router.post("/verify-2fa")
async def verify_2fa(req: Verify2FARequest, current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    totp = pyotp.TOTP(req.totp_secret)
    if not totp.verify(req.code):
        raise HTTPException(status_code=400, detail="Invalid 2FA code")
    
    current_user.totp_secret = req.totp_secret
    session.add(current_user)
    await session.commit()
    return {"status": "success", "message": "2FA enabled successfully"}
