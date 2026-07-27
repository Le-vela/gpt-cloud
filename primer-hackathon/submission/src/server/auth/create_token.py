from __future__ import annotations

import argparse
import os

from server.auth.policy import create_access_token


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a local FOMO Shield access token")
    parser.add_argument("--subject", required=True)
    parser.add_argument("--role", choices=("investor", "operator"), required=True)
    parser.add_argument("--expires-in", type=int, default=3600)
    args = parser.parse_args()

    secret = os.getenv("FOMO_SHIELD_AUTH_SECRET", "")
    if not secret:
        raise SystemExit("FOMO_SHIELD_AUTH_SECRET is required")
    print(
        create_access_token(
            subject=args.subject,
            role=args.role,
            secret=secret,
            expires_in_seconds=args.expires_in,
        )
    )


if __name__ == "__main__":
    main()
