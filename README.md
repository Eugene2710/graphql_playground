# GraphQL Playground

This repository hosts a lean GraphQL backend server in Python. The backend uses FastAPI (ASGI app) with Strawberry for GraphQL, and Uvicorn as the ASGI server.

## Project Setup

Install dependencies

```bash
# Activate poetry shell
poetry shell
# Install dependencies
poetry install
```

Run the server (serves GraphQL at http://localhost:8000/graphql):

--reload is great for development (auto-restarts on code changes).

```bash
poetry run uvicorn src.main:app --reload
```

## Client Concept: GraphQL Schema Introspection

GraphQL supports schema introspection. Clients can discover available queries and mutations by sending an introspection query to the existing GraphQL endpoint.

POST http://localhost:8000/graphql

```graphql
query IntrospectionQuery {
  __schema {
    types {
      name
      kind
    }
  }
}
```

![Image](./images/schema_introspection.png)

## Client Concept: Query

A GraphQL query is read-only (it does not change server state). It’s commonly sent via HTTP POST (GET is also possible for short or persisted queries).

Here is a sample query template.

```graphql
query <YourArbitraryQueryName>($yourArbitraryVariableName: YourInputGraphQLClass!) {
	<queryName>(inputFieldSample: $yourArbitraryVariableName) {
		field {
			nestedField1
			nestedField2
		}
	}
}
```

Here is a sample query example.

```graphql
query GetUser($inputFilter: QueryFilter!) {
  getUsers(filter: $inputFilter) {
    users {
      name
      email
    }
  }
}
```

Variable:

```json
{
  "inputFilter": {
    "nameContains": "Eugene"
  }
}
```

## Client Concept: Mutation

A GraphQL mutation changes server state (create/update/delete). It’s typically sent via HTTP POST.

Here is a sample mutation template.

```graphql
mutation <YourArbitraryMutationName>($yourArbitraryVariableName: YourInputGraphQLClass!) {
	<mutationName>(inputFieldSample: $yourArbitraryVariableName) {
		field {
			nestedField1
			nestedField2
		}
	}
}
```

Here is a sample mutation example.

```graphql
mutation CreateUser($inputUser: InputUser!) {
  createUser(user: $inputUser) {
    email
    name
  }
}
```

Variables:

```
{
  "inputUser": {
    "name": "Eugene",
    "email": "eugeneleejunping@gmail.com"
  }
}
```

## Server Concept: Input & Output GraphQL Types

Use @strawberry.input for input object types (arguments).

Use @strawberry.type for output object types (what you return).

Do not use output types as inputs (GraphQL best practice is to keep them separate).

```python
import strawberry

@strawberry.input
class InputUser:
    name: str
    email: str
```

```python
import strawberry

@strawberry.type
class OutputUser:
    name: str
    email: str

@strawberry.type
class OutputUsers:
    users: list[OutputUser]
```

## Server Concept: Schema and Resolvers

In Strawberry, a Schema defines what operations are available in the GraphQL API (queries, mutations), while Resolvers define how those operations are executed.

### strawberry.Schema

A strawberry.Schema is the compiled GraphQL API.
It takes the root Query type (and optionally Mutation and Subscription) and produces the GraphQL schema that clients introspect and execute against.

The schema describes what the API looks like:

What fields can be queried

What types those fields return

What input types are allowed

This is similar to defining an API contract.

### strawberry.Resolvers

Resolvers are the Python functions that run when a client requests a specific field in a GraphQL query.

They are defined on classes decorated with @strawberry.type:

You can access per-request metadata via Info, including a custom context (e.g., an in-memory DB stored on FastAPI’s app.state).

Minimal example (src/main.py)

In production, replace the in-memory list with a real database/session and keep using info.context[...] to access it.

```python
import strawberry
from strawberry.types import Info
from strawberry.fastapi import GraphQLRouter
from fastapi import FastAPI, Request

# === Types ===
@strawberry.input
class InputUser:
    name: str
    email: str

@strawberry.type
class OutputUser:
    name: str
    email: str

@strawberry.type
class OutputUsers:
    users: list[OutputUser]

# === Context provider ===
async def get_context(request: Request):
    # Expose the shared in-memory store to resolvers
    return {"db": request.app.state.db}

# === Resolvers ===
@strawberry.type
class Query:
    @strawberry.field
    def getUsers(self, info: Info) -> OutputUsers:
        db: list[OutputUser] = info.context["db"]
        return OutputUsers(users=db)

@strawberry.type
class Mutation:
    @strawberry.mutation
    def createUser(self, info: Info, user: InputUser) -> OutputUser:
        db: list[OutputUser] = info.context["db"]
        out = OutputUser(name=user.name, email=user.email)
        db.append(out)
        return out

# === App wiring ===
schema = strawberry.Schema(query=Query, mutation=Mutation)

app = FastAPI()
app.state.db: list[OutputUser] = []  # in-memory store for demo

graphql_app = GraphQLRouter(schema, context_getter=get_context)
app.include_router(graphql_app, prefix="/graphql")
```

## Server Concept: GraphQLRouter

GraphQLRouter is the component that plugs the Strawberry GraphQL schema into FastAPI.

It exposes the schema at a route (e.g., /graphql) and provides:

HTTP handling (POST/GET)

GraphiQL web IDE

Request -> resolver execution routing

Ability to inject per-request context (info.context)

```python
from strawberry.fastapi import GraphQLRouter

graphql_app = GraphQLRouter(schema, context_getter=get_context)
app.include_router(graphql_app, prefix="/graphql")
```

Without GraphQLRouter, You would manually parse requests, read bodies, interpret GraphQL, and serialize responses.

No GraphiQL UI.

No request context injection.

Schema cannot accept HTTP requests.

## Server Concept: GraphQLRouter's context_getter.

context_getter is a callable that runs once per incoming GraphQL request, and whatever it returns becomes available as info.context inside your resolvers.

```python
graphql_app = GraphQLRouter(schema, context_getter=get_context)
```

get_context is called for every request

It receives the fastapi.Request object (so you can read headers, cookies, auth, etc.)

It must return a dict-like object

Resolvers access that data via info.context[...]

## Server Concept: fastapi.Request

The fastapi.Request object represents the incoming HTTP request in FastAPI.

It provides access to everything sent by the client, including:

- Headers
- Query parameters
- Cookies
- Body
- Client IP
- The underlying ASGI scope
- The FastAPI app instance (and therefore app.state)

```python
from fastapi import Request

async def get_context(request: Request):
    print(request.headers)
    print(request.url)
    print(request.app.state.db)
    return {"db": request.app.state.db}
```

## Server Concept: FastAPI()

FastAPI() is the ASGI application instance. It defines your web application (routes, middleware, dependency injection, OpenAPI docs).

Note: It is not the HTTP server itself. It does not listen on ports. It does not run the event loop.

## Server Concept: Uvicorn

Uvicorn (or Hypercorn) is the ASGI server that actually runs the application and handles network traffic.

Uvicorn is the web server that accepts connections, runs event loop, and calls FastAPI in this case.
