import argparse

from app.auth import create_api_key
from app.db import connect, init_db


def main():
    parser = argparse.ArgumentParser(description="Керування ключами API")
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create", help="створити новий ключ")
    create.add_argument("name", help="кому належить ключ")
    sub.add_parser("list", help="список ключів")
    revoke = sub.add_parser("revoke", help="вимкнути ключ")
    revoke.add_argument("id", type=int)
    args = parser.parse_args()

    init_db()
    if args.command == "create":
        key = create_api_key(args.name)
        print(f"API key for '{args.name}':\n{key}\nЗбережіть його: у базі зберігається лише хеш.")
    elif args.command == "list":
        with connect() as conn:
            for r in conn.execute("SELECT id, name, is_active, created_at FROM api_keys"):
                print(f"{r['id']:>3}  {'active ' if r['is_active'] else 'revoked'}  {r['created_at']}  {r['name']}")
    elif args.command == "revoke":
        with connect() as conn:
            changed = conn.execute("UPDATE api_keys SET is_active = 0 WHERE id = ?", (args.id,)).rowcount
        print("Ключ вимкнено." if changed else "Ключ не знайдено.")


if __name__ == "__main__":
    main()
