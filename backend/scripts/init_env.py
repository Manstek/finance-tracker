"""Создать .env с отдельными случайными секретами, не перезаписывая существующий."""
import argparse
from pathlib import Path
import secrets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".env"))
    args = parser.parse_args()
    password = secrets.token_urlsafe(24)
    content = (
        "# Generated locally. Do not commit this file.\n"
        f"POSTGRES_PASSWORD={password}\n"
        f"DATABASE_URL=postgresql+psycopg://finance:{password}@localhost:5432/finance\n"
        f"JWT_SECRET_KEY={secrets.token_urlsafe(48)}\n"
        "JWT_ALGORITHM=HS256\nACCESS_TOKEN_EXPIRE_MINUTES=30\nDEBUG=false\n"
    )
    try:
        with args.output.open("x", encoding="utf8") as target:
            target.write(content)
        args.output.chmod(0o600)
    except FileExistsError:
        parser.exit(1, "Файл уже существует; содержимое сохранено. Выберите другой --output.\n")
    print(f"Создан {args.output}. Значения секретов не выводятся.")


if __name__ == "__main__":
    main()
