from fastapi import APIRouter, HTTPException, status, Depends, Request
from .models import User
from app.db.config import SessionDep
from fastapi.responses import JSONResponse
from .dependency import get_current_user, required_admin
from .utlis import (
    create_token,
    verify_refresh_token,
    revoke_refresh_token,
)
from .schemas import (
    UserCreate,
    UserOut,
    UserLogin,
    PasswordChangeRequest,
    ForgetPassword,
    PasswordResetRequest,
)
from .services import (
    create_user,
    login_user,
    email_verification_send,
    verify_email_token,
    change_password,
    password_reset_email_send,
    verify_password_reset_token,
)


router = APIRouter()


@router.post("/regester", response_model=UserOut)
async def user_create(session: SessionDep, user: UserCreate):
    return await create_user(session, user)


@router.post("/login")
async def user_login(session: SessionDep, user_login: UserLogin):
    user = await login_user(session, user_login)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Creditional",
        )

    tokens = await create_token(session, user)
    response = JSONResponse(content={"msg": "Login successful"})
    response.set_cookie(
        "access_token",
        value=tokens["access_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 1,
    )
    response.set_cookie(
        "refresh_token",
        value=tokens["refresh_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )
    return response


@router.get("/profile", response_model=UserOut)
async def profile(user: User = Depends(get_current_user)):
    return user


@router.post("/refresh")
async def refresh_token(session: SessionDep, request: Request):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )

    user = verify_refresh_token(session, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    tokens = await create_token(session, user)
    response = JSONResponse(content={"msg": "Login successful"})
    response.set_cookie(
        "access_token",
        value=tokens["access_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 1,
    )
    response.set_cookie(
        "refresh_token",
        value=tokens["refresh_token"],
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7,
    )
    return response


@router.post("/send-verification-email")
async def send_verification_email(user: User = Depends(get_current_user)):
    return await email_verification_send(user)


@router.get("/verifiy-email")
async def verifiy_email(session: SessionDep, token: str):
    return await verify_email_token(session, token)


@router.post("/change-password")
async def password_change(
    session: SessionDep,
    data: PasswordChangeRequest,
    user: User = Depends(get_current_user),
):
    change_password(session, user, data)
    return {"msg": "Password change successfully!"}


@router.post("/send-password-reset-email")
async def send_password_reset_email(session: SessionDep, data: ForgetPassword):
    return await password_reset_email_send(session, data)


@router.post("/verify-password-reset-token")
async def verify_password_reset_email_send(
    session: SessionDep,
    data: PasswordResetRequest,
):
    return verify_password_reset_token(session, data)


@router.get("/admin")
async def admin(user: User = Depends(required_admin)):
    return {"msg": f"Welcome Admin{user.email}"}


@router.post("/logout")
async def logout(
    session: SessionDep,
    request: Request,
    user: User = Depends(get_current_user),
):
    refresh_token = request.cookies.get("refresh_token")
    if refresh_token:
        await revoke_refresh_token(session, refresh_token)
    response = JSONResponse(content={"detail": "Logged out"})
    response.delete_cookie("refresh_token")
    response.delete_cookie("access_token")
    return response
