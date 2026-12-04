import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


from config import SUPABASE_URL
JWKS_URL = f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json"
jwks_client = jwt.PyJWKClient(JWKS_URL)

bearer = HTTPBearer(auto_error=False)

def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer))-> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Please sign in")

    token = credentials.credentials

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token, 
            signing_key.key,
            algorithms=["ES256", "RS256"],
            audience= "authenticated"
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Your session has expired. Please sign in again")
    return claims


def get_user_id(claims: dict = Depends(get_current_user)) -> str:
    # FastAPI runs get_current_user once per request, so the token is not checked twice
    return claims["sub"]

