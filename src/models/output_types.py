import strawberry


@strawberry.type
class OutputUser:
    name: str
    email: str


@strawberry.type
class OutputUsers:
    users: list[OutputUser]
