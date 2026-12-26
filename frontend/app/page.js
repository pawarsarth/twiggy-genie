"use client";
import { useEffect, useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL;

export default function Home() {
  const [token, setToken] = useState("");
  const [chat, setChat] = useState([]);
  const [cart, setCart] = useState(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const [error, setError] = useState("");

  const auth = (t) => ({ Authorization: `Bearer ${t}`, "Content-Type": "application/json" });
  const add = (role, content) => setChat((old) => [...old, { role, content }]);

  async function start(t) {
    const res = await fetch(`${API}/api/cart`, { headers: auth(t) });
    if (!res.ok) return localStorage.removeItem("token");
    setCart(await res.json());
    setToken(t);
  }

  useEffect(() => {
    const saved = localStorage.getItem("token");
    if (saved) start(saved);
  }, []);

  async function login(e) {
    e.preventDefault();
    const action = e.nativeEvent.submitter.value; // "login" or "signup"
    const f = Object.fromEntries(new FormData(e.target));
    f.budget = Number(f.budget);
    f.allergens = f.allergens.split(",").map((a) => a.trim()).filter(Boolean);
    const res = await fetch(`${API}/api/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(f),
    });
    const data = await res.json();
    if (!res.ok) return setError(JSON.stringify(data.detail));
    localStorage.setItem("token", data.token);
    setError("");
    start(data.token);
  }

  function show({ type, data }) {
    if (type === "tool") {
      add("tool", `🔧 ${data.name} ${JSON.stringify(data.args)}`);
      if (data.name === "preview_order") setConfirm(true);
      if (data.name === "place_order") setConfirm(false);
    }
    if (type === "reply") add("genie", data);
    if (type === "error") add("genie", `Error: ${data}`);
    if (type === "cart") setCart(data);
  }

  async function send(message) {
    if (!message.trim() || busy) return;
    add("you", message);
    setText("");
    setBusy(true);
    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: auth(token),
        body: JSON.stringify({ message }),
      });
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop(); // keep the unfinished piece
        parts.forEach((p) => p.startsWith("data: ") && show(JSON.parse(p.slice(6))));
      }
    } catch {
      add("genie", "Network error. Please try again.");
    }
    setBusy(false);
  }

  if (!token)
    return (
      <form className="card login" onSubmit={login}>
        <h1>Twiggy Genie</h1>
        <input name="email" type="email" placeholder="Email" required />
        <input name="password" type="password" placeholder="Password" required />
        <p>The fields below are used for sign up only.</p>
        <select name="diet">
          {["veg", "jain", "eggetarian", "nonveg"].map((d) => <option key={d}>{d}</option>)}
        </select>
        <select name="city">
          {["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"].map((c) => <option key={c}>{c}</option>)}
        </select>
        <input name="allergens" placeholder="Allergens, e.g. peanut, gluten" />
        <input name="address" placeholder="Address" />
        <input name="budget" type="number" defaultValue="500" />
        <button value="signup">Sign up</button>
        <button value="login">Log in</button>
        <p>{error}</p>
      </form>
    );

  return (
    <main>
      <section className="card">
        <h2>Genie</h2>
        {chat.map((m, i) => <div key={i} className={m.role}>{m.content}</div>)}
        {busy && <p>Thinking...</p>}
        {confirm && !busy && <button onClick={() => send("yes")}>Yes, confirm order</button>}
        <form onSubmit={(e) => { e.preventDefault(); send(text); }}>
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Something spicy under 300..." />
          <button disabled={busy}>Send</button>
        </form>
      </section>
      <aside className="card">
        <h2>Cart</h2>
        {cart?.items.map((i) => <p key={i.dish_id}>{i.quantity} × {i.name} (₹{i.price})</p>)}
        <b>Total: ₹{cart?.total}</b>
        <button onClick={() => { localStorage.removeItem("token"); location.reload(); }}>Log out</button>
      </aside>
    </main>
  );
}