"""Synthetic local service. Only loaded by the demo container."""
import json
import os
import secrets
from pathlib import Path

import jwt
from fastapi import Header, HTTPException

from app.main import app

fixture = os.environ["FIXTURE"]
if fixture not in {"audiences", "mismatch"}:
    raise RuntimeError("Unknown demo fixture")
config = Path(f"/inputs/{fixture}.json").read_bytes()
audiences = json.loads(config)
if set(audiences) != {"dev", "qa", "canary", "prod"} or any(
    not isinstance(value, str) or not value.strip() for value in audiences.values()
):
    raise RuntimeError("Incomplete audience configuration")

Path("/run/demo/config").write_bytes(config)
key = secrets.token_bytes(32)
Path("/run/demo/key").write_bytes(key)


@app.get("/demo/{environment}")
def verify(environment: str, authorization: str = Header("")):
    if environment not in audiences:
        raise HTTPException(404)
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401)
    try:
        jwt.decode(token, key, algorithms=["HS256"], issuer="local-demo",
                   audience=audiences[environment], options={"require": ["iss", "exp", "aud", "sub"]})
    except jwt.InvalidTokenError:
        raise HTTPException(401) from None
    return {"environment": environment}
