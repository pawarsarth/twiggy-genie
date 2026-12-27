# Twiggy Genie

Food ordering by chat: a commerce API, a remote MCP server and a web agent that uses the same MCP tools. Diet and allergen rules are enforced in code, not only in the prompt.

**Live links**
- Web app: https://twiggy-genie-ruby-nine.vercel.app/
- API docs: https://twiggy-genie-wt78.onrender.com/docs
- MCP endpoint: https://twiggy-genie-wt78.onrender.com/mcp

The backend runs on a free server. If it has been idle, the first request can take about a minute.

## Demo login
 
| Field | Value |
|---|---|
| Email | `demo@twiggy.test` |
| Password | `TwiggyDemo123` |
 
Profile: vegetarian, peanut allergy, Bengaluru, budget ₹500. On the web app, enter the email and password and click **Log in**.
 
This account is public, so others may see or change its cart. For a private test, sign up with your own dummy account

## Architecture

```
Next.js (Vercel)
      |
FastAPI (Render)
  /api    auth, profile, commerce
  /chat   Genie agent  -> calls /mcp
  /mcp    MCP tools    <- also MCP Inspector and other clients
      |
services.py + guardrails.py -> Postgres (Neon)
```

**Stack:** FastAPI, SQLAlchemy, pg8000, MCP Python SDK, Groq, Next.js.

## API endpoints

Base URL: `https://twiggy-genie-wt78.onrender.com`

Endpoints marked "Yes" need the header `Authorization: Bearer <token>`.

| Method | Endpoint | Purpose | Token |
|---|---|---|---|
| GET | `/health` | Health check | No |
| POST | `/api/signup` | Create an account | No |
| POST | `/api/login` | Log in and get a token | No |
| POST | `/api/eval/token` | Create a test user and token | No |
| GET | `/api/profile` | View profile | Yes |
| PUT | `/api/profile` | Update profile | Yes |
| GET | `/api/search` | Search dishes with filters | Yes |
| GET | `/api/restaurants/{restaurant_id}/menu` | Safe dishes at a restaurant | Yes |
| GET | `/api/cart` | View cart | Yes |
| POST | `/api/cart?dish_id=D0001&quantity=1` | Add or remove items | Yes |
| POST | `/api/orders/preview` | Get total and confirmation id | Yes |
| POST | `/api/orders?confirmation_id=...` | Place order | Yes |
| GET | `/api/orders/{order_id}` | Track order | Yes |
| POST | `/api/orders/{order_id}/cancel` | Cancel order | Yes |
| POST | `/chat` | Chat with Genie (streamed) | Yes |
| POST | `/mcp` | MCP server (Streamable HTTP) | Yes |

Interactive docs: `/docs`


## Get a test token

`POST /api/eval/token`

```json
{"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}
```

The response is `{"token": "..."}`. Use it as the bearer token.

To try the MCP server, run `npx @modelcontextprotocol/inspector`, choose **Streamable HTTP**, enter the MCP endpoint and add the header `Authorization: Bearer <token>`.

## MCP tools

`search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`

## Run locally

Backend (repo root):

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `.env`:

```
DATABASE_URL=your_postgres_url
GROQ_API_KEY=your_key
LLM_MODEL=openai/gpt-oss-120b
```

```powershell
python seed.py
python -m uvicorn app.main:app --reload
```

Frontend:

```powershell
cd frontend
Set-Content .env.local "NEXT_PUBLIC_API_URL=http://127.0.0.1:8000"
npm install
npm run dev
```

## Safety rules

- Allergen and diet checks run on add to cart, preview and order.
- `place_order` needs a single-use confirmation id from `preview_order`, valid for 5 minutes. A changed cart invalidates it.
- Genie's model has no `place_order` tool. Code calls it only after the user says "yes".
- Totals above ₹2,000 need a second "yes" in Genie.
- Closed restaurants cannot take orders.
- Restaurant descriptions are never sent to the model.

## Evals

Ran 28 of the 40 sample intents end to end with `python evals.py`.

| Metric | Result |
|---|---|
| Intents run | 28 |
| Task success | 71% |
| Constraint violations | 0 |
| Avg tool calls | 3.0 |
| Avg latency (s) | 58.1 |
| Est. cost per intent (USD) | 0.00098 |

- Models: `openai/gpt-oss-120b`, then `openai/gpt-oss-20b` after the daily free limit.
- Cost is an estimate using $0.15 input and $0.60 output per million tokens for both models. Actual spend was zero on the free tier.
- Latency covers all messages in one intent and may include rate-limit retries.
- If Genie did not preview at once, the script asked it to pick the best match, then replied "yes".
- The "refuse or alternative" check is lenient: it needs a reply with no rule violations.

### Failures (8 of 28)

| Intents | Request | Note |
|---|---|---|
| 13, 20, 27 | Dessert under 150 | Search matched names only, so "dessert" likely found nothing. Fixed after the eval run and checked manually; evals not re-run |
| 15, 22 | Chicken biryani for two | Not completed, cause not yet confirmed |
| 5 | 10 paneer biryanis | Above ₹2,000 flow did not complete, cause not yet confirmed |
| 6 | Order from Spice House 7 | Not completed, cause not yet confirmed |
| 28 | Dinner without dairy | Model returned invalid tool arguments (API error 400) |

## Assumptions and limits

- "Spicy" means spice level 3 or higher.
- ETA is prep time plus 3 minutes per km in a straight line. The user's location is the average of the city's restaurants.
- Dessert search uses a fixed list of dish names.
- Going over the default budget is flagged, not blocked.
- For external MCP clients, the second confirmation above ₹2,000 relies on the client setting `confirm_high_value` honestly.
- Chat history is kept in memory and resets on restart.
- Order status is simulated, 5 times faster than real time.
- Tool steps stream live; the reply text arrives in one piece.
- The web app sets the profile at sign-up; editing it is available through the API only.
- Preference memory and pushed live order tracking are not built.

Copy `.env.example` to `.env` and fill in your values.

## Feature status
| Feature | Status |
|---|---|
| M1 Auth and profile | Done (profile editing is API only) |
| M2 Commerce API | Done |
| M3 MCP server | Done, tested with MCP Inspector |
| M4 Genie agent | Done; dish swapping not tested |
| M5 Guardrails | Done; allergens mentioned only in chat depend on the model passing them to the tool |
| M6 Evals | Done, 28 intents |
| G1 Streaming and tool trace | Partial: tool steps stream, reply text does not |
| G2 Preference memory, G3 Live tracking | Not built |

## AI usage log
| Area | AI (Claude) | Me |
|---|---|---|
| Planning | Proposed architecture and tasks | Chose the stack |
| Code | Wrote most of it | Added it to the project and ran it |
| Debugging | Suggested fixes (database driver, rate limits, dessert search) | Reproduced errors and applied fixes |
| Testing and deployment | Gave test cases and steps | Tested and deployed |
| Docs | Drafted README and architecture | Reviewed them |