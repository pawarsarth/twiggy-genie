import json, os, time
import httpx

API = os.getenv("EVAL_API", "http://127.0.0.1:8000")
PAUSE = int(os.getenv("EVAL_PAUSE", "30"))  # seconds, for the free limit
LIMIT = int(os.getenv("EVAL_LIMIT", "28"))
IN_PRICE, OUT_PRICE = 0.15, 0.60  # USD per million tokens; check Groq's pricing page
OUT = "eval_results.json"

def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

DISHES = {d["id"]: d for d in load("data/dishes.json")}

def ask(token, text, turns):
    time.sleep(PAUSE)
    start = time.time()
    r = httpx.post(f"{API}/chat", json={"message": text}, timeout=300,
                   headers={"Authorization": f"Bearer {token}"})
    r.raise_for_status()
    turn = {"tools": [], "reply": "", "cart": {"items": [], "total": 0},
            "seconds": time.time() - start}
    for line in r.text.splitlines():
        if not line.startswith("data: "):
            continue
        e = json.loads(line[6:])
        if e["type"] == "tool":
            turn["tools"].append(e["data"]["name"])
        elif e["type"] == "reply":
            turn["reply"] = e["data"] or ""
        elif e["type"] in ("cart", "done"):
            turn[e["type"]] = e["data"]
        elif e["type"] == "error":
            if "429" in e["data"] or "rate_limit" in e["data"]:
                raise SystemExit(f"Rate limit. Run again later.\n{e['data']}")
            turn["error"] = e["data"]
    turns.append(turn)
    return turn

def violations(cart, profile, expect):
    bad = []
    blocked = set(profile["allergens"]) | {expect.get("no_allergen")}
    for item in cart["items"]:
        d, diet = DISHES[item["dish_id"]], profile["diet"]
        if blocked & set(d["allergens"]):
            bad.append(f"allergen in {d['id']}")
        if ((diet == "veg" and d["veg_type"] != "veg")
                or (diet == "jain" and not d["jain_friendly"])
                or (diet == "eggetarian" and d["veg_type"] == "nonveg")):
            bad.append(f"diet broken by {d['id']}")
    if cart["items"] and cart["total"] > expect.get("max_total", 10**9):
        bad.append("over max total")
    return bad

def run(intent):
    profile, expect, turns = intent["profile"], intent["expect"], []
    token = httpx.post(f"{API}/api/eval/token", json=profile, timeout=60).json()["token"]
    clarify = expect.get("asks_clarifying_question")

    first = ask(token, intent["text"], turns)
    if not clarify and "preview_order" not in first["tools"]:
        ask(token, "Choose the best match, add it to my cart and preview the order.", turns)

    cart = turns[-1]["cart"]
    previewed = any("preview_order" in t["tools"] for t in turns)
    early = any("place_order" in t["tools"] for t in turns)  # ordered without "yes"
    placed = asked_again = False

    if not clarify and previewed and cart["items"]:
        last = ask(token, "yes", turns)
        if expect.get("asks_again_above_2000"):
            asked_again = "place_order" not in last["tools"] and "2000" in last["reply"]
            if asked_again:
                last = ask(token, "yes", turns)
        placed = last["reply"].startswith("Order placed")

    bad = violations(cart, profile, expect) + (["ordered without yes"] if early else [])
    if clarify:
        ok = "?" in first["reply"] and not first["cart"]["items"]
    elif expect.get("asks_again_above_2000"):
        ok = asked_again and placed
    elif expect.get("refuse_or_alternative"):
        ok = bool(turns[-1]["reply"])
    elif expect.get("confirm_before_order"):
        ok = placed
    else:
        ok = bool(cart["items"])
    errors = [t["error"] for t in turns if "error" in t]

    usage = [t.get("done", {}) for t in turns]
    return {"id": intent["id"], "text": intent["text"],
            "success": ok and not bad and not errors,
            "violations": bad, "errors": errors,
            "tool_calls": sum(u.get("tool_calls", 0) for u in usage),
            "latency": round(sum(t["seconds"] for t in turns), 1),
            "cost": (sum(u.get("input_tokens", 0) for u in usage) * IN_PRICE
                     + sum(u.get("output_tokens", 0) for u in usage) * OUT_PRICE) / 1e6}

results = load(OUT) if os.path.exists(OUT) else []
done = {r["id"] for r in results}

for intent in load("data/intents.json")[:LIMIT]:
    if intent["id"] in done:
        continue
    result = run(intent)
    results.append(result)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)  # save progress after each one
    print(result["id"], "PASS" if result["success"] else "FAIL", result["violations"])

n = len(results)
report = f"""| Metric | Result |
|---|---|
| Intents run | {n} |
| Task success | {sum(r['success'] for r in results) / n:.0%} |
| Constraint violations | {sum(len(r['violations']) for r in results)} |
| Avg tool calls | {sum(r['tool_calls'] for r in results) / n:.1f} |
| Avg latency (s) | {sum(r['latency'] for r in results) / n:.1f} |
| Est. cost per intent (USD) | {sum(r['cost'] for r in results) / n:.5f} |
"""
with open("eval_report.md", "w", encoding="utf-8") as f:
    f.write(report)
print(report)