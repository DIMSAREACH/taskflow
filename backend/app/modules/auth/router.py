from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.email import EmailSender, get_email_sender
from app.core.errors import UnauthorizedError, build_error_response
from app.core.rate_limit import RateLimiter, get_client_ip, get_rate_limiter
from app.modules.auth.cookies import REFRESH_COOKIE_NAME, clear_refresh_cookie, set_refresh_cookie
from app.modules.auth.dependencies import (
    get_current_session_user,
    get_current_user,
    get_optional_session_user,
)
from app.modules.auth.models import UserSession
from app.modules.auth.schemas import (
    AuthUserResponse,
    LoginRequest,
    LoginResponse,
    LogoutAllResponse,
    LogoutResponse,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResendVerificationResponse,
    SessionInfoResponse,
    VerifyEmailRequest,
    VerifyEmailResponse,
)
from app.modules.auth.service import (
    authenticate_user,
    list_active_sessions,
    logout_all_sessions,
    logout_session,
    refresh_user_session,
    register_user,
    resend_verification_email,
    to_auth_user_response,
    verify_email,
)
from app.modules.users.models import User

auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_endpoint(
    payload: RegisterRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> RegisterResponse:
    """Create a new TaskFlow user account and send a verification link."""
    client_ip = get_client_ip(request)
    rate_limiter.check(key=f"auth:register:{client_ip}", limit=5, window_seconds=60)
    return register_user(
        db,
        payload=payload,
        email_sender=email_sender,
        ip_address=client_ip,
    )


@auth_router.post(
    "/verify-email",
    response_model=VerifyEmailResponse,
    status_code=status.HTTP_200_OK,
)
def verify_email_endpoint(
    payload: VerifyEmailRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> VerifyEmailResponse:
    """Verify a user's email address with a single-use verification token."""
    client_ip = get_client_ip(request)
    rate_limiter.check(key=f"auth:verify:{client_ip}", limit=10, window_seconds=60)
    return verify_email(db, raw_token=payload.token, ip_address=client_ip)


@auth_router.post(
    "/resend-verification",
    response_model=ResendVerificationResponse,
    status_code=status.HTTP_200_OK,
)
def resend_verification_endpoint(
    payload: ResendVerificationRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    email_sender: Annotated[EmailSender, Depends(get_email_sender)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> ResendVerificationResponse:
    """Resend an email verification link subject to rate limit and 60s account cooldown."""
    client_ip = get_client_ip(request)
    rate_limiter.check(key=f"auth:resend:{client_ip}", limit=3, window_seconds=60)
    return resend_verification_email(
        db,
        payload=payload,
        email_sender=email_sender,
        ip_address=client_ip,
    )


@auth_router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
)
def login_endpoint(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> LoginResponse:
    """Authenticate a verified user, issue a JWT access token, and set the refresh cookie."""
    client_ip = get_client_ip(request)
    rate_limiter.check(key=f"auth:login:ip:{client_ip}", limit=10, window_seconds=60)
    rate_limiter.check(key=f"auth:login:email:{payload.email}", limit=5, window_seconds=60)

    login_response, raw_refresh_token = authenticate_user(
        db,
        payload=payload,
        ip_address=client_ip,
        user_agent=request.headers.get("user-agent"),
    )
    set_refresh_cookie(response, raw_refresh_token=raw_refresh_token)
    return login_response


@auth_router.post(
    "/refresh",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
)
def refresh_endpoint(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    rate_limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> LoginResponse | JSONResponse:
    """Rotate refresh token from HttpOnly cookie and issue a fresh JWT access token."""
    client_ip = get_client_ip(request)
    rate_limiter.check(key=f"auth:refresh:{client_ip}", limit=30, window_seconds=60)
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)

    try:
        login_response, new_refresh_token = refresh_user_session(
            db,
            raw_refresh_token=raw_refresh,
            ip_address=client_ip,
            user_agent=request.headers.get("user-agent"),
        )
    except UnauthorizedError as exc:
        err_response = build_error_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            request=request,
        )
        clear_refresh_cookie(err_response)
        return err_response

    set_refresh_cookie(response, raw_refresh_token=new_refresh_token)
    return login_response


@auth_router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
)
def logout_endpoint(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    optional_session: Annotated[
        tuple[User, UserSession] | None, Depends(get_optional_session_user)
    ],
) -> LogoutResponse:
    """Revoke the current session and clear the HttpOnly refresh cookie."""
    bearer_session = optional_session[1] if optional_session is not None else None
    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)
    result = logout_session(
        db,
        raw_refresh_token=raw_refresh,
        bearer_session=bearer_session,
        ip_address=get_client_ip(request),
    )
    clear_refresh_cookie(response)
    return result


@auth_router.post(
    "/logout-all",
    response_model=LogoutAllResponse,
    status_code=status.HTTP_200_OK,
)
def logout_all_endpoint(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    session_user: Annotated[tuple[User, UserSession], Depends(get_current_session_user)],
) -> LogoutAllResponse:
    """Revoke all active sessions for the authenticated user and clear the refresh cookie."""
    user, _ = session_user
    result = logout_all_sessions(db, user=user, ip_address=get_client_ip(request))
    clear_refresh_cookie(response)
    return result


@auth_router.get(
    "/sessions",
    response_model=list[SessionInfoResponse],
    status_code=status.HTTP_200_OK,
)
def list_sessions_endpoint(
    db: Annotated[Session, Depends(get_db)],
    session_user: Annotated[tuple[User, UserSession], Depends(get_current_session_user)],
) -> list[SessionInfoResponse]:
    """List active non-expired sessions for the authenticated user."""
    user, current_session = session_user
    return list_active_sessions(db, user=user, current_session_id=current_session.id)


@auth_router.get(
    "/me",
    response_model=AuthUserResponse,
    status_code=status.HTTP_200_OK,
)
def current_user_endpoint(
    user: Annotated[User, Depends(get_current_user)],
) -> AuthUserResponse:
    """Return the currently authenticated user's profile summary."""
    return to_auth_user_response(user)
