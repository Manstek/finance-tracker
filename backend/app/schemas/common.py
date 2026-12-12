"""Ограничения значений, передаваемых в PostgreSQL."""

from typing import Annotated

from pydantic import AfterValidator, Field

DatabaseId = Annotated[int, Field(ge=1, le=2147483647)]
Username = Annotated[str, Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")]


def valid_text(value: str) -> str:
    if "\0" in value:
        raise ValueError("Текст не должен содержать нулевой символ")
    if any(0xD800 <= ord(char) <= 0xDFFF for char in value):
        raise ValueError("Текст содержит некорректный символ Unicode")
    return value


DatabaseText = Annotated[str, AfterValidator(valid_text)]
