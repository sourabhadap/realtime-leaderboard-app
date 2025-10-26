from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import models, schemas
from app.auth import authenticate_user, create_access_token, get_password_hash
from app.database import get_session


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.Token, status_code=status.HTTP_201_CREATED)
async def register_user(payload: schemas.UserCreate, session: AsyncSession = Depends(get_session)):
    existing = await session.execute(select(models.User).where(models.User.username == payload.username))
    if existing.scalars().first():
        raise HTTPException(status_code=400, detail="Username already registered")
    user = models.User(username=payload.username, password_hash=get_password_hash(payload.password))
    session.add(user)
    await session.flush()
    await session.commit()
    token = create_access_token(user.id)
    return schemas.Token(access_token=token)


@router.post("/login", response_model=schemas.Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(), session: AsyncSession = Depends(get_session)
):
    user = await authenticate_user(session, form_data.username, form_data.password)
    token = create_access_token(user.id)
    return schemas.Token(access_token=token)
