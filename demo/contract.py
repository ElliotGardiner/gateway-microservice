"""Independent oracle. Never read the service's audience settings."""
import argparse
import os
import time
from pathlib import Path

import jwt
import requests

EXPECTED = {"dev": "price-dev", "qa": "price-qa", "canary": "price-canary", "prod": "price-prod"}


def check(environment):
    key = Path("/run/demo/key").read_bytes()
    claims = {"iss": "local-demo", "sub": "example", "exp": int(time.time()) + 60}
    results = []
    for audience, expected in [(EXPECTED[environment], 200), ("price-staging", 401)]:
        token = jwt.encode(dict(claims, aud=audience), key, algorithm="HS256")
        response = requests.get(
            f"http://gateway/demo/{environment}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=5, allow_redirects=False,
        )
        print(f"{environment} aud={audience} expected={expected} actual={response.status_code}")
        results.append(response.status_code == expected and (
            expected != 200 or response.json() == {"environment": environment}
        ))
    return results == [True, True]


if __name__ == "__main__":
    # Detect an old container even if the mounted files changed after startup.
    fixture = os.environ["FIXTURE"]
    for source, running in [
        (f"{fixture}.json", "/run/demo/config"),
        ("service.py", "demo/service.py"),
        ("contract.py", "demo/contract.py"),
    ]:
        if (Path("/inputs") / source).read_bytes() != Path(running).read_bytes():
            raise SystemExit("Demo inputs changed. Run make jwt-up again.")
    parser = argparse.ArgumentParser()
    parser.add_argument("target", choices=["canary", "all"])
    target = parser.parse_args().target
    environments = ["dev", "qa", "canary", "prod"] if target == "all" else ["canary"]
    outcomes = [check(env) for env in environments]
    raise SystemExit(0 if all(outcomes) else 1)
