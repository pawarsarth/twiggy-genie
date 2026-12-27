# Architecture
flowchart LR
    U[User] --> W[Next.js web app<br/>Vercel]
    W -->|REST and SSE| A
    C[MCP clients<br/>e.g. Inspector] -->|Bearer token| M

    subgraph R[FastAPI service on Render]
        A[REST API and /chat]
        G[Genie agent]
        M[MCP server /mcp]
        S[services.py and guardrails.py]
        A --> G
        A --> S
        G -->|MCP over HTTP| M
        M --> S
    end

    G --> L[Groq LLM]
    S --> D[(Neon Postgres)]
## Overview

```mermaid
flowchart LR
    U[User] --> W[Next.js web app<br/>Vercel]
    W -->|REST and SSE| A
    C[MCP clients<br/>e.g. Inspector] -->|Bearer token| M

    subgraph R[FastAPI service on Render]
        A[REST API and /chat]
        G[Genie agent]
        M[MCP server /mcp]
        S[services.py and guardrails.py]
        A --> G
        A --> S
        G -->|MCP over HTTP| M
        M --> S
    end

    G --> L[Groq LLM]
    S --> D[(Neon Postgres)]
```

## Files

| File | Job |
|---|---|
| `app/main.py` | Starts the app, mounts MCP, rejects invalid MCP tokens |
| `app/api.py` | Sign up, log in, profile, search, cart and order routes |
| `app/auth.py` | Password hashing and bearer token lookup |
| `app/agent.py` | Genie's tool-calling loop and confirmation handling |
| `app/mcp_server.py` | Eight MCP tools with typed inputs and outputs |
| `app/services.py` | Search, cart, order lifecycle and ETA |
| `app/guardrails.py` | Diet and allergen rules |
| `app/models.py` | Database tables |
| `seed.py` | Loads restaurants and dishes |
| `evals.py` | Runs sample intents and writes a report |
| `frontend/` | Login, chat, tool trace and live cart |

## Data model

`users`, `restaurants`, `dishes`, `carts`, `cart_items`, `previews`, `orders`

A cart belongs to one user and holds items from one restaurant. A preview stores a snapshot of the cart. An order stores its own copy of the items.

## Ordering flow

```mermaid
sequenceDiagram
    participant U as User
    participant G as Genie
    participant L as LLM
    participant M as MCP tools
    U->>G: order it
    G->>L: message and tools (without place_order)
    L->>G: call preview_order
    G->>M: preview_order
    M-->>G: confirmation id and total
    G-->>U: show preview, ask for "yes"
    U->>G: yes
    G->>M: place_order (called by code)
    M-->>U: order id
```

Above ₹2,000, Genie asks for "yes" a second time.

## Safety design

- Rules live in `services.py` and `guardrails.py`, so REST, MCP and Genie share them.
- Diet and allergens are checked when adding, previewing and ordering.
- A confirmation id is single-use, expires in 5 minutes and fails if the cart changes. The row is locked while ordering to prevent duplicates.
- The model cannot see restaurant descriptions, which may contain prompt injections.
- Users can only view or cancel their own orders.

## Design decisions and trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| One FastAPI service for API, agent and MCP | One free deployment, shared logic | They cannot scale separately |
| Hand-written agent loop | Easy to read and explain | Fewer built-in features than a framework |
| Order status calculated from elapsed time | No background worker needed | Simulation only |
| Chat history and pending confirmations in memory | Simple | Lost on restart, works on one server only |
| Last 4 user turns kept | Stays within free token limits | Older context is forgotten |

## What to improve next

- Store chat history and pending confirmations in the database.
- Add token expiry and restrict CORS to the web app's address.
- Search by food category instead of a fixed dessert list.
- Push live order updates to the chat.