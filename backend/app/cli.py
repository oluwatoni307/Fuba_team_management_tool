"""Command line: python -m app.cli create-team ..."""

import argparse
import getpass

from .db import SessionLocal
from .services.auth import bootstrap_team


def main() -> None:
    p = argparse.ArgumentParser(prog="app.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("create-team", help="Create a team and its first member")
    c.add_argument("--team-name", required=True)
    c.add_argument("--timezone", default="Africa/Lagos")
    c.add_argument("--name", required=True)
    c.add_argument("--email", required=True)
    c.add_argument("--password", help="Asked for if left out")
    args = p.parse_args()
    password = args.password or getpass.getpass("Password: ")
    with SessionLocal() as db:
        team = bootstrap_team(db, args.team_name, args.timezone, args.name,
                              args.email, password)
    print(f"Created team {team.name} ({team.timezone}) for {args.email}")


if __name__ == "__main__":
    main()
