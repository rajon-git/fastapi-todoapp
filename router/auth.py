from fastapi import FastAPI, Depends, HTTPException, APIRouter
from pydantic import BaseModel, Field
from models import Users
from fastapi.responses import JSONResponse
from typing import Annotated, Optional
from sqlalchemy.orm import Session
from database import engine, SessionLocal
from passlib.context import CryptContext
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm,
    OAuth2PasswordRequestFormStrict,
)
from jose import JWTError, jwt
from datetime import datetime, timedelta, timezone

router = APIRouter()

bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oAuth2_bearer = OAuth2PasswordBearer(tokenUrl="/login")
SECRET_KEY = "a7f4060f784cc7f56f7df23f41a7cdaa7fd3044ffd467e77dd1b70e55ad4840c"
ALGORITHM = "HS256"


def create_access_token(
    username: str, user_id: int, role: str, expires_delta: timedelta
):
    encode = {"sub": username, "id": user_id, "role": role}
    expires = datetime.now(timezone.utc) + expires_delta
    encode.update({"exp": expires})
    return jwt.encode(encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: Annotated[str, Depends(oAuth2_bearer)]):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        user_id = payload.get("id")
        role = payload.get("role")
        if username is None or user_id is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return {"username": username, "id": user_id, "role": role}
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


class CreateUsers(BaseModel):
    email: str
    username: str
    firstname: str
    lastname: str
    password: str
    role: str = "user"


class UserUpdate(BaseModel):
    email: Optional[str] = Field(default=None)
    username: Optional[str] = Field(default=None)
    firstname: Optional[str] = Field(default=None)
    lastname: Optional[str] = Field(default=None)


class PasswordUpdate(BaseModel):
    current_password: str
    new_password: str


def authenticatuser(username, password, db):
    user = db.query(Users).filter(Users.username == username).first()
    if user is None:
        return False
    if bcrypt_context.verify(password, user.hash_password):
        return user
    return False


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


db_dependency = Annotated[Session, Depends(get_db)]
user_dependency = Annotated[dict, Depends(get_current_user)]


@router.post("/createuser")
def create_users(db: db_dependency, new_user: CreateUsers):
    hashed_pw = bcrypt_context.hash(new_user.password)
    user_model = Users(
        email=new_user.email,
        username=new_user.username,
        firstname=new_user.firstname,
        lastname=new_user.lastname,
        hash_password=hashed_pw,
        is_active=True,
        role=new_user.role,
    )
    db.add(user_model)
    db.commit()
    return JSONResponse(
        status_code=201, content={"message": "User created successfully"}
    )


@router.post("/login")
def login_user(
    db: db_dependency, form_data: Annotated[OAuth2PasswordRequestForm, Depends()]
):
    user = authenticatuser(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        user.username, user.id, user.role, timedelta(minutes=30)
    )
    return {"access_token": token, "token_type": "bearer"}


@router.put("/edituser}")
def update_user(user: user_dependency, db: db_dependency, update_user: UserUpdate):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    user = db.query(Users).filter(Users.id == user.get("id")).first()
    updated_data = update_user.model_dump(exclude_unset=True)

    for key, value in updated_data.items():
        setattr(user, key, value)

    db.commit()
    return JSONResponse(
        status_code=200, content={"message": "User updated successfully"}
    )


@router.put("/changepassword}")
def update_password(
    user: user_dependency, db: db_dependency, update_password: PasswordUpdate
):
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    user = db.query(Users).filter(Users.id == user.get("id")).first()

    if not bcrypt_context.verify(update_password.current_password, user.hash_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    user.hash_password = bcrypt_context.hash(update_password.new_password)
    db.add(user)
    db.commit()
    return JSONResponse(
        status_code=200, content={"message": "Password updated successfully"}
    )
