"""
This contains a simple GrapHQL server using FastAPI and Strawberry.

The Query class is a GraphQL resolver with two operations:
- get_users: A query that retrieves all users from an in-memory database.
- create_user: A mutation that creates a new user and adds it to the in-memory database

The server uses an in-memory list to store users, which is accessible via the FastAPI app state.

The Resolver uses Input GraphQL types for input and Output GraphQL types for output.
An Input type is decorated with the strawberry.input decorator, while an Output type is decorated with the strawberry.type decorator.

We also store the in-memory database in the FastAPI app state to ensure it's accessible across different requests.
The Info object is used to access the FastAPI app state within the resolver methods.
"""

import strawberry
from strawberry.types import Info
from src.models.input_types import InputUser, InputQueryFilter
from src.models.output_types import OutputUser, OutputUsers
from strawberry.fastapi import GraphQLRouter
from fastapi import FastAPI, Request
import copy

async def get_context(request: Request):
    # Whatever you put here becomes available as info.context[...] in resolvers
    return {"db": request.app.state.db}


@strawberry.type
class Query:

    @strawberry.field
    def get_users(self, info: Info, filter: InputQueryFilter) -> OutputUsers:
        db: list[OutputUser] = info.context["db"]
        filtered_db: list[OutputUser] = copy.deepcopy(db)
        name_filter: str | None = filter.name_contains
        email_filter: str | None = filter.email_contains
        if name_filter:
            filtered_db = [user for user in filtered_db if name_filter in user.name]
        if email_filter:
            filtered_db = [user for user in filtered_db if email_filter in user.email]
        return OutputUsers(users=filtered_db)

    @strawberry.mutation
    def create_user(self, info: Info, user: InputUser) -> OutputUser:
        db: list[OutputUser] = info.context["db"]
        output_user = OutputUser(name=user.name, email=user.email)
        db.append(output_user)
        return output_user


schema = strawberry.Schema(query=Query, mutation=Query)
graphql_app = GraphQLRouter(schema, context_getter=get_context)
app = FastAPI()
app.state.db = []  # server-wide in-memory store
app.include_router(graphql_app, prefix="/graphql")
