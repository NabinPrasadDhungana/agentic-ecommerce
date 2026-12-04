from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm

from app.schemas.user_schemas import LoginRequest, UserCreate
from app.services.user_service import ACCESS_TOKEN_EXPIRE_MINUTES, UserServices

router = APIRouter()


# Registration route
@router.post("/register")
def register(user: UserCreate):
    try:
        user_obj = UserServices.register(user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return user_obj


# Login route
@router.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = UserServices.authenticate(
        LoginRequest(email=form_data.username, password=form_data.password)
    )
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")

    access_token = UserServices.create_access_token(
        str(user.id), timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return {"access_token": access_token, "token_type": "bearer"}


# Protected route (Reference for later)
@router.get("/protected")
def protected_route(token: str = Depends(UserServices.get_current_user)):
    # Access protected route or perform protected action
    return {"message": "This is a protected route"}
