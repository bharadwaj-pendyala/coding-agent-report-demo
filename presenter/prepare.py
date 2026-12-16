"""Reset the disposable walkthrough workspace and its database."""

import argparse
import os
import shutil
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("version", choices=("starter", "reference"))
parser.add_argument("--reset", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
working = root / "working"
connection = os.environ["DATABASE_URL"]
if conninfo_to_dict(connection).get("dbname") != "coding_agents_demo":
    raise SystemExit("Use a disposable database named coding_agents_demo")
if working.exists() and not args.reset:
    raise SystemExit("working/ exists. Save its patch, then use --reset to replace it.")
if working.exists():
    shutil.rmtree(working)
shutil.copytree(root / args.version, working)
with psycopg.connect(connection, autocommit=True, client_encoding="utf8") as db:
    db.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public")
    db.execute((working / "schema.sql").read_text())
print(
    f"Prepared {args.version} in {working}. Database reset. Start uvicorn from that folder."
)
