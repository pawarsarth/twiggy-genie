# Twiggy Genie
Food ordering by chat, with a commerce API, an MCP server and a web agent.
Diet and allergen rules are enforced in code, not only in the prompt.
Built with FastAPI, Neon Postgres, the MCP Python SDK, Groq and Next.js.

- App:https://twiggy-genie-ruby-nine.vercel.app/
- API docs: https://twiggy-genie-wt78.onrender.com/docs
- MCP: https://twiggy-genie-wt78.onrender.com/mcp

## Get a test token
```
POST /api/eval/token
{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}
```
In MCP Inspector, choose Streamable HTTP and add the header
`Authorization: Bearer <token>`.

## Run locally
1. `pip install -r requirements.txt`
2. In `.env`, set `DATABASE_URL`, `GROQ_API_KEY`, `LLM_MODEL`
3. `python seed.py`
4. `python -m uvicorn app.main:app --reload`
5. In `frontend`, set `NEXT_PUBLIC_API_URL`, then `npm install` and `npm run dev`

## Safety
- Allergen and diet checks on add, preview and order
- Orders need a single-use confirmation id that expires in 5 minutes
- Genie's model has no `place_order` tool; code calls it after "yes"
- Totals above ₹2,000 need a second confirmation in Genie
- Restaurant descriptions are never sent to the model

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
- Cost is an estimate from tokens at $0.15 input and $0.60 output per million
  for both models. Actual spend was zero on the free tier.
- Latency covers all messages in one intent and may include rate-limit retries.

### Failures (8 of 28)
| Intents | Request | Note |
|---|---|---|
| 13, 20, 27 | Dessert under 150 | Not completed. Suspected: search matches dish or restaurant names, not categories like "dessert" |
| 15, 22 | Chicken biryani for two | Not completed, cause not yet confirmed |
| 5 | 10 paneer biryanis | Above-₹2,000 flow did not complete in the eval, cause not yet confirmed |
| 6 | Order from Spice House 7 | Not completed, cause not yet confirmed |
| 28 | Dinner without dairy | The model returned invalid tool arguments (API error 400) |

### Next improvements
- When nothing matches, suggest the closest safe alternative
- Test more multi-turn requests, such as swapping a dish

## Assumptions and limits
- Spicy means spice level 3+; ETA uses straight-line distance
- Chat history is in memory and resets on restart
- Order status is simulated, 5x faster than real time
- Tool steps stream live; the reply text arrives at once
- Preference memory and pushed live tracking are not built

## AI use
I built this with Claude's guidance, including most of the code.
I set it up, tested it and debugged it.
(Add: one problem you hit and how you solved it.)