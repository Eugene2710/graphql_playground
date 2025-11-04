import strawberry


@strawberry.input
class InputUser:
    name: str
    email: str

@strawberry.input
class InputQueryFilter:
    name_contains: str | None = None
    email_contains: str | None = None