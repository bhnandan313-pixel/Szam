"""Deterministic template generators for generated apps.

When no LLM key is configured (or the LLM output is incomplete), the Coder
falls back to these generators. Unlike the previous one-size-fits-all
fallback, each domain gets a genuinely interactive React app (real state:
todo lists, carts, filters, forms) plus a matching vanilla-JS
``preview.html`` so the preview works even before/without a real build.
"""

import json


def detect_domain(prompt: str, plan: dict = None) -> str:
    text = (prompt or "").lower()
    if plan:
        text += " " + " ".join(plan.get("components", [])).lower()
        text += " " + " ".join(plan.get("features", [])).lower()
        if plan.get("domain"):
            return plan["domain"]

    def has(*words):
        return any(w in text for w in words)

    if has("todo", "to-do", "task list", "checklist", "habit"):
        return "todo"
    if has("restaurant", "cafe", "coffee", "bakery", "bistro", "menu", "food"):
        return "restaurant"
    if has("shop", "store", "ecommerce", "e-commerce", "clothing", "shoes", "product", "cart"):
        return "shop"
    if has("portfolio", "resume", "developer", "designer", "photographer", "personal site"):
        return "portfolio"
    if has("dashboard", "analytics", "admin panel", "admin"):
        return "dashboard"
    if has("saas", "startup", "platform", "software", "tool"):
        return "saas"
    return "landing"


def _palette(theme: str, color: str) -> dict:
    if theme == "light":
        return {
            "__BG__": "#f8fafc", "__CARD__": "#ffffff", "__TEXT__": "#0f172a",
            "__SUB__": "#64748b", "__BORDER__": "#e2e8f0",
            "__PRIMARY__": color, "__INPUT__": "#ffffff",
        }
    return {
        "__BG__": "#0f172a", "__CARD__": "#1e293b", "__TEXT__": "#f1f5f9",
        "__SUB__": "#94a3b8", "__BORDER__": "#334155",
        "__PRIMARY__": color, "__INPUT__": "#0f172a",
    }


def _apply(text: str, palette: dict, title: str = "") -> str:
    for key, value in palette.items():
        text = text.replace(key, value)
    if title:
        text = text.replace("__TITLE__", title)
    return text


def _base_files(title: str) -> dict:
    package_json = json.dumps({
        "name": "generated-site",
        "private": True,
        "version": "1.0.0",
        "type": "module",
        "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
        "dependencies": {"react": "^19.0.0", "react-dom": "^19.0.0"},
        "devDependencies": {"vite": "^8.0.0", "@vitejs/plugin-react": "^5.0.0"},
    }, indent=2)

    vite_config = """import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' lets the built app be served from any sub-path (preview & publish).
export default defineConfig({
  base: './',
  plugins: [react()],
});
"""

    index_html = """<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
</head>
<body>
  <div id="root"></div>
  <script type="module" src="/src/main.jsx"></script>
</body>
</html>
""".replace("__TITLE__", title)

    main_jsx = """import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
"""

    return {
        "package.json": package_json,
        "vite.config.js": vite_config,
        "index.html": index_html,
        "src/main.jsx": main_jsx,
    }


_BASE_CSS = """*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Inter', system-ui, sans-serif; background: __BG__; color: __TEXT__; min-height: 100vh; }
a { color: inherit; }
.navbar { display:flex; justify-content:space-between; align-items:center; padding:16px 40px; background:__CARD__; border-bottom:1px solid __BORDER__; position:sticky; top:0; z-index:10; }
.brand { font-size:20px; font-weight:800; color:__PRIMARY__; }
.nav-links { display:flex; gap:22px; align-items:center; font-size:14px; font-weight:500; }
.nav-links a { text-decoration:none; color:__TEXT__; }
.hero { text-align:center; padding:84px 24px 56px; }
.badge { display:inline-block; padding:5px 14px; border-radius:999px; background:__CARD__; border:1px solid __BORDER__; color:__PRIMARY__; font-size:13px; font-weight:600; margin-bottom:18px; }
.hero h1 { font-size:52px; line-height:1.08; letter-spacing:-0.03em; margin-bottom:18px; }
.hero h1 span { background:linear-gradient(135deg,__PRIMARY__,#a855f7); -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent; }
.hero-sub { color:__SUB__; font-size:18px; max-width:640px; margin:0 auto 30px; line-height:1.6; }
.btn-primary { background:__PRIMARY__; color:#fff; border:none; padding:12px 24px; border-radius:8px; font-weight:600; cursor:pointer; font-size:14px; }
.btn-secondary { background:transparent; color:__TEXT__; border:1px solid __BORDER__; padding:12px 24px; border-radius:8px; font-weight:600; cursor:pointer; font-size:14px; }
.section { max-width:1120px; margin:0 auto; padding:56px 24px; }
.section h2 { font-size:34px; letter-spacing:-0.02em; text-align:center; margin-bottom:10px; }
.section-sub { text-align:center; color:__SUB__; margin-bottom:36px; }
.grid { display:flex; gap:20px; flex-wrap:wrap; justify-content:center; }
.card { background:__CARD__; border:1px solid __BORDER__; border-radius:14px; padding:26px; flex:1; min-width:240px; max-width:340px; }
.card .icon { font-size:26px; margin-bottom:12px; }
.card h3 { font-size:17px; margin-bottom:8px; }
.card p { color:__SUB__; font-size:14px; line-height:1.55; }
.stats { display:flex; justify-content:space-around; flex-wrap:wrap; gap:24px; text-align:center; padding:8px 0; }
.stat-num { font-size:38px; font-weight:800; color:__PRIMARY__; }
input, select, textarea { padding:11px 14px; border-radius:8px; border:1px solid __BORDER__; background:__INPUT__; color:__TEXT__; font-size:14px; font-family:inherit; }
.footer { padding:28px; text-align:center; border-top:1px solid __BORDER__; color:__SUB__; font-size:13px; }
.chip { padding:7px 16px; border-radius:999px; border:1px solid __BORDER__; background:__CARD__; cursor:pointer; font-size:13px; font-weight:600; color:__TEXT__; }
.chip.active { background:__PRIMARY__; color:#fff; border-color:__PRIMARY__; }
.badge-sm { font-size:11px; font-weight:700; padding:2px 8px; border-radius:999px; background:__PRIMARY__; color:#fff; }
__EXTRA_CSS__
"""


def _preview_html(palette, title, hero_sub, cards, extra_body="", extra_script=""):
    cards_html = "".join(
        '<div class="card"><div class="icon">' + icon + '</div><h3>' + t + '</h3><p>' + d + '</p></div>'
        for icon, t, d in cards
    )
    tpl = """<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__TITLE__</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Inter',system-ui,sans-serif;background:__BG__;color:__TEXT__;min-height:100vh}
.navbar{display:flex;justify-content:space-between;align-items:center;padding:16px 40px;background:__CARD__;border-bottom:1px solid __BORDER__;position:sticky;top:0}
.brand{font-size:20px;font-weight:800;color:__PRIMARY__}
.hero{text-align:center;padding:80px 24px 48px}
.badge{display:inline-block;padding:5px 14px;border-radius:999px;background:__CARD__;border:1px solid __BORDER__;color:__PRIMARY__;font-size:13px;font-weight:600;margin-bottom:18px}
.hero h1{font-size:48px;line-height:1.08;letter-spacing:-0.03em;margin-bottom:16px}
.hero h1 span{background:linear-gradient(135deg,__PRIMARY__,#a855f7);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.hero-sub{color:__SUB__;font-size:17px;max-width:620px;margin:0 auto 28px;line-height:1.6}
.btn{background:__PRIMARY__;color:#fff;border:none;padding:12px 24px;border-radius:8px;font-weight:600;cursor:pointer;font-size:14px}
.section{max-width:1120px;margin:0 auto;padding:48px 24px}
.section h2{font-size:32px;text-align:center;margin-bottom:8px}
.section-sub{text-align:center;color:__SUB__;margin-bottom:32px}
.grid{display:flex;gap:20px;flex-wrap:wrap;justify-content:center}
.card{background:__CARD__;border:1px solid __BORDER__;border-radius:14px;padding:24px;flex:1;min-width:230px;max-width:330px}
.card .icon{font-size:24px;margin-bottom:10px}
.card h3{font-size:16px;margin-bottom:6px}
.card p{color:__SUB__;font-size:14px;line-height:1.55}
.footer{padding:26px;text-align:center;border-top:1px solid __BORDER__;color:__SUB__;font-size:13px}
input{padding:11px 14px;border-radius:8px;border:1px solid __BORDER__;background:__INPUT__;color:__TEXT__;font-size:14px}
__PREVIEW_EXTRA_CSS__
</style></head>
<body>
<nav class="navbar"><div class="brand">__TITLE__</div><button class="btn" onclick="document.getElementById('features').scrollIntoView({behavior:'smooth'})">Get Started</button></nav>
<header class="hero"><span class="badge">✨ Generated with Szam AI</span><h1>Welcome to <span>__TITLE__</span></h1><p class="hero-sub">__HERO_SUB__</p></header>
__EXTRA_BODY__
<section class="section" id="features"><h2>Highlights</h2><p class="section-sub">Everything you need, in one place.</p><div class="grid">__CARDS__</div></section>
<footer class="footer">© 2026 __TITLE__ — generated preview</footer>
<script>__EXTRA_SCRIPT__</script>
</body></html>"""
    html = tpl.replace("__TITLE__", title).replace("__HERO_SUB__", hero_sub).replace("__CARDS__", cards_html)
    html = html.replace("__EXTRA_BODY__", extra_body).replace("__EXTRA_SCRIPT__", extra_script)
    return _apply(html, palette)


# ---------------------------------------------------------------------------
# Domain apps (React)
# ---------------------------------------------------------------------------

def _todo_files(palette, title):
    tasks = [
        {"id": 1, "text": "Design the homepage layout", "done": True, "cat": "Work"},
        {"id": 2, "text": "Buy groceries for the week", "done": False, "cat": "Personal"},
        {"id": 3, "text": "Prepare presentation slides", "done": False, "cat": "Work"},
        {"id": 4, "text": "Morning workout — 30 minutes", "done": False, "cat": "Health"},
    ]
    app = """import React, { useState } from 'react';
import './index.css';

const INITIAL = __TASKS_JSON__;
const CATS = ['All', 'Work', 'Personal', 'Health'];

export default function App() {
  const [tasks, setTasks] = useState(INITIAL);
  const [input, setInput] = useState('');
  const [cat, setCat] = useState('Work');
  const [filter, setFilter] = useState('All');
  const nextId = React.useRef(5);

  const addTask = (e) => {
    e.preventDefault();
    if (!input.trim()) return;
    setTasks([{ id: nextId.current++, text: input.trim(), done: false, cat }, ...tasks]);
    setInput('');
  };
  const visible = tasks.filter((t) =>
    (filter === 'All' || t.cat === filter) &&
    (filter !== 'Active' ? true : !t.done) &&
    (filter !== 'Done' ? true : t.done)
  );
  const remaining = tasks.filter((t) => !t.done).length;

  return (
    <div>
      <nav className="navbar"><div className="brand">__TITLE__</div><span className="badge-sm">{remaining} left</span></nav>
      <main className="wrap">
        <h1>__TITLE__</h1>
        <p className="sub">Plan your day, stay on top of everything.</p>
        <form className="add-row" onSubmit={addTask}>
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Add a new task..." />
          <select value={cat} onChange={(e) => setCat(e.target.value)}>
            <option>Work</option><option>Personal</option><option>Health</option>
          </select>
          <button className="btn-primary" type="submit">Add</button>
        </form>
        <div className="chip-row">
          {['All', 'Active', 'Done', ...CATS.slice(1)].map((f) => (
            <button key={f} className={filter === f ? 'chip active' : 'chip'} onClick={() => setFilter(f)}>{f}</button>
          ))}
        </div>
        <div className="task-list">
          {visible.length === 0 && <p className="empty">No tasks here — enjoy the calm 🎉</p>}
          {visible.map((t) => (
            <div key={t.id} className={t.done ? 'task done' : 'task'}>
              <input type="checkbox" checked={t.done} onChange={() => setTasks(tasks.map((x) => x.id === t.id ? { ...x, done: !x.done } : x))} />
              <span className="task-text">{t.text}</span>
              <span className="chip static-chip">{t.cat}</span>
              <button className="del" onClick={() => setTasks(tasks.filter((x) => x.id !== t.id))}>✕</button>
            </div>
          ))}
        </div>
        <p className="sub center">{remaining} of {tasks.length} tasks remaining</p>
      </main>
      <footer className="footer">© 2026 __TITLE__</footer>
    </div>
  );
}
""".replace("__TASKS_JSON__", json.dumps(tasks)).replace("__TITLE__", title)

    extra_css = """.wrap{max-width:720px;margin:0 auto;padding:48px 24px}
.wrap h1{font-size:40px;letter-spacing:-0.02em}
.sub{color:__SUB__;margin:8px 0 24px}
.sub.center{text-align:center;margin-top:18px}
.add-row{display:flex;gap:10px;flex-wrap:wrap}
.add-row input{flex:1;min-width:200px}
.chip-row{display:flex;gap:8px;flex-wrap:wrap;margin:20px 0}
.static-chip{cursor:default}
.task-list{display:flex;flex-direction:column;gap:10px}
.task{display:flex;align-items:center;gap:12px;background:__CARD__;border:1px solid __BORDER__;border-radius:10px;padding:14px 16px}
.task.done .task-text{text-decoration:line-through;color:__SUB__}
.task-text{flex:1;font-size:15px}
.del{background:none;border:none;color:#ef4444;cursor:pointer;font-size:15px}
.empty{text-align:center;color:__SUB__;padding:28px}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)

    extra_body = """<section style="max-width:720px;margin:0 auto;padding:0 24px 8px">
<form id="todo-form" style="display:flex;gap:10px;flex-wrap:wrap">
<input id="todo-input" placeholder="Add a new task..." style="flex:1;min-width:200px" />
<button class="btn" type="submit">Add</button></form>
<div id="todo-list" style="display:flex;flex-direction:column;gap:10px;margin-top:18px"></div>
<p id="todo-count" style="text-align:center;color:var(--sub,#94a3b8);margin-top:14px"></p></section>"""
    script = (
        "var TASKS=" + json.dumps(tasks) + ";var nid=100;"
        "function renderTodo(){var w=document.getElementById('todo-list');w.innerHTML='';"
        "TASKS.forEach(function(t){var d=document.createElement('div');"
        "d.style.cssText='display:flex;gap:10px;align-items:center;background:rgba(128,128,128,0.12);border-radius:10px;padding:12px 14px';"
        "d.innerHTML='<input type=checkbox '+(t.done?'checked':'')+'><span style=\"flex:1;'+(t.done?'text-decoration:line-through;opacity:.6':'')+'\">'+t.text+'</span><b>'+t.cat+'</b>';"
        "d.querySelector('input').onchange=function(){t.done=!t.done;renderTodo()};w.appendChild(d)});"
        "document.getElementById('todo-count').textContent=TASKS.filter(function(t){return !t.done}).length+' of '+TASKS.length+' tasks remaining'}"
        "document.getElementById('todo-form').onsubmit=function(e){e.preventDefault();var i=document.getElementById('todo-input');"
        "if(i.value.trim()){TASKS.unshift({text:i.value.trim(),done:false,cat:'Work'});i.value='';renderTodo()}};renderTodo();"
    )
    preview = _preview_html(palette, title, "Plan your day and stay on top of everything.",
                            [("✅", "Track tasks", "Add, complete and filter tasks by category."),
                             ("🎯", "Stay focused", "See exactly what is left at a glance."),
                             ("📅", "Organized days", "Work, personal and health — all in one list.")],
                            extra_body, script)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def _shop_files(palette, title):
    products = [
        {"id": 1, "name": "Aurora Headphones", "price": 249, "cat": "Audio", "emoji": "🎧", "desc": "Studio sound, 40h battery."},
        {"id": 2, "name": "Minimal Sneakers", "price": 129, "cat": "Fashion", "emoji": "👟", "desc": "Everyday comfort essentials."},
        {"id": 3, "name": "Ceramic Pour-Over Set", "price": 59, "cat": "Home", "emoji": "☕", "desc": "Barista-grade coffee ritual."},
        {"id": 4, "name": "Smart Speaker Mini", "price": 89, "cat": "Audio", "emoji": "🔊", "desc": "Room-filling voice control."},
        {"id": 5, "name": "Canvas Tote Bag", "price": 39, "cat": "Fashion", "emoji": "👜", "desc": "Heavy-duty everyday carry."},
        {"id": 6, "name": "Desk Lamp Pro", "price": 79, "cat": "Home", "emoji": "💡", "desc": "Warm, glare-free light."},
    ]
    app = """import React, { useState } from 'react';
import './index.css';

const PRODUCTS = __PRODUCTS_JSON__;
const CATS = ['All', 'Audio', 'Fashion', 'Home'];

export default function App() {
  const [cat, setCat] = useState('All');
  const [cart, setCart] = useState({});
  const [ordered, setOrdered] = useState(false);
  const visible = PRODUCTS.filter((p) => cat === 'All' || p.cat === cat);
  const count = Object.values(cart).reduce((a, b) => a + b, 0);
  const total = Object.entries(cart).reduce((s, [id, q]) => s + PRODUCTS.find((p) => p.id === Number(id)).price * q, 0);
  const add = (id) => setCart({ ...cart, [id]: (cart[id] || 0) + 1 });
  const remove = (id) => { const n = { ...cart }; delete n[id]; setCart(n); };

  return (
    <div>
      <nav className="navbar"><div className="brand">__TITLE__</div><span className="badge-sm">🛒 {count} · ${total}</span></nav>
      <header className="hero">
        <span className="badge">New season drop</span>
        <h1>Shop the <span>collection</span></h1>
        <p className="hero-sub">Beautiful everyday products, thoughtfully made.</p>
        <div className="chip-row center">
          {CATS.map((c) => <button key={c} className={cat === c ? 'chip active' : 'chip'} onClick={() => setCat(c)}>{c}</button>)}
        </div>
      </header>
      <section className="section">
        <div className="grid">
          {visible.map((p) => (
            <div className="card product" key={p.id}>
              <div className="emoji">{p.emoji}</div>
              <h3>{p.name}</h3><p>{p.desc}</p>
              <div className="row"><b>${p.price}</b><button className="btn-primary" onClick={() => add(p.id)}>Add to cart</button></div>
            </div>
          ))}
        </div>
        {count > 0 && (
          <div className="cart-box">
            <h3>Your cart</h3>
            {Object.entries(cart).map(([id, q]) => { const p = PRODUCTS.find((x) => x.id === Number(id)); return (
              <div className="row" key={id}><span>{p.emoji} {p.name} × {q}</span><span><b>${p.price * q}</b> <button className="del" onClick={() => remove(p.id)}>✕</button></span></div>); })}
            <div className="row total"><span>Total</span><b>${total}</b></div>
            {ordered ? <p className="ok">🎉 Order placed! Thank you for shopping.</p>
                     : <button className="btn-primary wide" onClick={() => setOrdered(true)}>Checkout · ${total}</button>}
          </div>
        )}
      </section>
      <footer className="footer">© 2026 __TITLE__</footer>
    </div>
  );
}
""".replace("__PRODUCTS_JSON__", json.dumps(products)).replace("__TITLE__", title)

    extra_css = """.chip-row{display:flex;gap:8px;flex-wrap:wrap;margin-top:20px}
.chip-row.center{justify-content:center}
.product .emoji{font-size:44px;margin-bottom:12px}
.row{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:14px}
.cart-box{max-width:560px;margin:36px auto 0;background:__CARD__;border:1px solid __BORDER__;border-radius:14px;padding:24px}
.cart-box h3{margin-bottom:12px}
.cart-box .row{margin-top:8px}
.total{border-top:1px solid __BORDER__;padding-top:12px;margin-top:12px}
.wide{width:100%;margin-top:16px}
.ok{color:#22c55e;font-weight:600;margin-top:14px;text-align:center}
.del{background:none;border:none;color:#ef4444;cursor:pointer}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)
    cards = [(p["emoji"], p["name"], p["desc"] + " — $" + str(p["price"])) for p in products[:3]]
    script = ("var P=" + json.dumps(products) + ";var cart={};"
              "function renderCart(){var n=Object.values(cart).reduce(function(a,b){return a+b},0);document.getElementById('cart-count').textContent='🛒 '+n}")
    preview = _preview_html(palette, title, "Beautiful everyday products, thoughtfully made.", cards,
                            '<div style="text-align:center"><span id="cart-count" class="badge">🛒 0</span></div>', script)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def _restaurant_files(palette, title):
    menu = {
        "Starters": [("Burrata & Heirloom Tomato", "Creamy burrata, basil oil, aged balsamic.", 16),
                     ("Crispy Calamari", "Lemon aioli, smoked paprika.", 14),
                     ("Roasted Tomato Soup", "San Marzano tomatoes, whipped feta.", 12)],
        "Mains": [("Grilled Salmon", "Charred lemon, seasonal vegetables.", 28),
                  ("Truffle Pasta", "Handmade tagliatelle, parmesan.", 24),
                  ("Herb Chicken", "Free-range chicken, jus, greens.", 25)],
        "Desserts": [("Basque Cheesecake", "Caramelized top, macerated plums.", 11),
                     ("Chocolate Fondant", "Molten center, vanilla gelato.", 13)],
        "Drinks": [("Fresh Lemonade", "Hand-pressed daily.", 6),
                   ("Cold Brew Tonic", "Bright, botanical, refreshing.", 8)],
    }
    app = """import React, { useState } from 'react';
import './index.css';

const MENU = __MENU_JSON__;
const CATS = Object.keys(MENU);

export default function App() {
  const [cat, setCat] = useState('Mains');
  const [name, setName] = useState('');
  const [date, setDate] = useState('');
  const [guests, setGuests] = useState('2');
  const [booked, setBooked] = useState(false);

  return (
    <div>
      <nav className="navbar"><div className="brand">__TITLE__</div>
        <div className="nav-links"><a href="#menu">Menu</a><a href="#reserve">Reserve</a></div></nav>
      <header className="hero">
        <span className="badge">Farm to table</span>
        <h1>Welcome to <span>__TITLE__</span></h1>
        <p className="hero-sub">Seasonal dishes, warm hospitality, unforgettable evenings.</p>
      </header>
      <section className="section" id="menu">
        <h2>Our Menu</h2><p className="section-sub">Fresh every day, made to order.</p>
        <div className="chip-row center">
          {CATS.map((c) => <button key={c} className={cat === c ? 'chip active' : 'chip'} onClick={() => setCat(c)}>{c}</button>)}
        </div>
        <div className="menu-list">
          {MENU[cat].map(([n, d, p]) => (
            <div className="menu-item" key={n}><div><h3>{n}</h3><p>{d}</p></div><b>${p}</b></div>
          ))}
        </div>
      </section>
      <section className="section" id="reserve">
        <div className="reserve-box">
          <h2>Reserve a table</h2>
          {booked ? <p className="ok">🎉 Table reserved{ name ? ' for ' + name : '' }! We look forward to seeing you.</p> : (
            <form onSubmit={(e) => { e.preventDefault(); setBooked(true); }}>
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" required />
              <input type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
              <select value={guests} onChange={(e) => setGuests(e.target.value)}>
                <option>1</option><option>2</option><option>3</option><option>4</option><option>5+</option>
              </select>
              <button className="btn-primary" type="submit">Book table for {guests}</button>
            </form>
          )}
        </div>
      </section>
      <footer className="footer">© 2026 __TITLE__</footer>
    </div>
  );
}
""".replace("__MENU_JSON__", json.dumps(menu)).replace("__TITLE__", title)

    extra_css = """.chip-row{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-bottom:28px}
.menu-list{max-width:680px;margin:0 auto;display:flex;flex-direction:column;gap:12px}
.menu-item{display:flex;justify-content:space-between;gap:16px;background:__CARD__;border:1px solid __BORDER__;border-radius:12px;padding:18px 20px}
.menu-item p{color:__SUB__;font-size:14px;margin-top:4px}
.reserve-box{max-width:640px;margin:0 auto;background:__CARD__;border:1px solid __BORDER__;border-radius:16px;padding:32px;text-align:center}
.reserve-box form{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin-top:20px}
.ok{color:#22c55e;font-weight:600;margin-top:16px}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)
    cards = [("🍝", "Seasonal menu", "Dishes inspired by the market, every single day."),
             ("👨‍🍳", "Chef specials", "Signature plates crafted with local ingredients."),
             ("📅", "Easy reservations", "Book your table in under a minute.")]
    preview = _preview_html(palette, title, "Seasonal dishes, warm hospitality, unforgettable evenings.", cards)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def _portfolio_files(palette, title, plan):
    projects = [
        {"title": "Nebula Dashboard", "cat": "Web App", "emoji": "🚀", "desc": "Real-time analytics platform with live charts."},
        {"title": "ShopSphere", "cat": "Web App", "emoji": "🛍️", "desc": "E-commerce experience with cart & checkout."},
        {"title": "FitTrack Mobile", "cat": "Mobile", "emoji": "📱", "desc": "Fitness tracking app with social challenges."},
        {"title": "Brand Identity Kit", "cat": "Design", "emoji": "🎨", "desc": "Complete visual identity for a startup."},
        {"title": "ChatWave", "cat": "Web App", "emoji": "💬", "desc": "Real-time messaging with channels & threads."},
        {"title": "Poster Series", "cat": "Design", "emoji": "🖌️", "desc": "Editorial poster collection, print-ready."},
    ]
    skills = [("React & TypeScript", 95), ("Python & APIs", 88), ("UI/UX Design", 85), ("Cloud & DevOps", 78)]
    app = """import React, { useState } from 'react';
import './index.css';

const PROJECTS = __PROJECTS_JSON__;
const SKILLS = __SKILLS_JSON__;
const CATS = ['All', 'Web App', 'Mobile', 'Design'];

export default function App() {
  const [cat, setCat] = useState('All');
  const [email, setEmail] = useState('');
  const [name, setName] = useState('');
  const [sent, setSent] = useState(false);
  const visible = PROJECTS.filter((p) => cat === 'All' || p.cat === cat);

  return (
    <div>
      <nav className="navbar"><div className="brand">__TITLE__</div>
        <div className="nav-links"><a href="#work">Work</a><a href="#skills">Skills</a><a href="#contact">Contact</a></div></nav>
      <header className="hero">
        <span className="badge">👋 Available for new projects</span>
        <h1>Building digital <span>experiences</span></h1>
        <p className="hero-sub">Designer & developer crafting fast, beautiful products for the web.</p>
        <a href="#work" className="btn-primary inline-btn">View my work</a>
      </header>
      <section className="section" id="work">
        <h2>Selected Work</h2><p className="section-sub">A few things I have designed and built.</p>
        <div className="chip-row center">
          {CATS.map((c) => <button key={c} className={cat === c ? 'chip active' : 'chip'} onClick={() => setCat(c)}>{c}</button>)}
        </div>
        <div className="grid">
          {visible.map((p) => (
            <div className="card" key={p.title}><div className="icon">{p.emoji}</div><h3>{p.title}</h3><p>{p.desc}</p><span className="badge-sm">{p.cat}</span></div>
          ))}
        </div>
      </section>
      <section className="section" id="skills">
        <h2>Skills</h2><p className="section-sub">Tools I reach for every day.</p>
        <div className="skills">
          {SKILLS.map(([s, v]) => (
            <div className="skill" key={s}><div className="row"><span>{s}</span><b>{v}%</b></div><div className="bar"><div className="fill" style={{ width: v + '%' }} /></div></div>
          ))}
        </div>
      </section>
      <section className="section" id="contact">
        <div className="reserve-box">
          <h2>Let's work together</h2>
          {sent ? <p className="ok">🎉 Message sent — I will reply within 24 hours.</p> : (
            <form onSubmit={(e) => { e.preventDefault(); setSent(true); }}>
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" required />
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email address" required />
              <button className="btn-primary" type="submit">Send message</button>
            </form>
          )}
        </div>
      </section>
      <footer className="footer">© 2026 __TITLE__</footer>
    </div>
  );
}
""".replace("__PROJECTS_JSON__", json.dumps(projects)).replace("__SKILLS_JSON__", json.dumps(skills)).replace("__TITLE__", title)

    extra_css = """.inline-btn{display:inline-block;text-decoration:none}
.chip-row{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-bottom:28px}
.row{display:flex;justify-content:space-between;align-items:center}
.skills{max-width:640px;margin:0 auto;display:flex;flex-direction:column;gap:16px}
.bar{height:8px;border-radius:999px;background:__BORDER__;margin-top:6px;overflow:hidden}
.fill{height:100%;background:__PRIMARY__;border-radius:999px}
.reserve-box{max-width:640px;margin:0 auto;background:__CARD__;border:1px solid __BORDER__;border-radius:16px;padding:32px;text-align:center}
.reserve-box form{display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin-top:20px}
.ok{color:#22c55e;font-weight:600;margin-top:16px}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)
    cards = [(p["emoji"], p["title"], p["desc"]) for p in projects[:3]]
    preview = _preview_html(palette, title, "Designer & developer crafting fast, beautiful products for the web.", cards)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def _saas_files(palette, title, plan):
    features = plan.get("features") or ["Powerful analytics dashboard", "Team collaboration tools", "Bank-grade security"]
    faqs = [("Is there a free plan?", "Yes — start free and upgrade anytime as you grow."),
            ("Can I cancel anytime?", "Absolutely. No lock-in, cancel in two clicks."),
            ("Do you offer support?", "24/7 support on paid plans, community support on free.")]
    app = """import React, { useState } from 'react';
import './index.css';

const FEATURES = __FEATURES_JSON__;
const FAQS = __FAQS_JSON__;

export default function App() {
  const [yearlyBilling, setYearlyBilling] = useState(true);
  const [openFaq, setOpenFaq] = useState(0);
  const [email, setEmail] = useState('');
  const [joined, setJoined] = useState(false);
  const price = (m, y) => yearlyBilling ? y : m;

  return (
    <div>
      <nav className="navbar"><div className="brand">__TITLE__</div>
        <div className="nav-links"><a href="#features">Features</a><a href="#pricing">Pricing</a><a href="#faq">FAQ</a>
        <button className="btn-primary small">Start free</button></div></nav>
      <header className="hero">
        <span className="badge">🚀 Loved by modern teams</span>
        <h1>Work smarter, <span>not harder</span></h1>
        <p className="hero-sub">__TITLE__ brings your team's tools together in one fast, beautiful workspace.</p>
        {joined ? <p className="ok">🎉 Welcome aboard! Check your inbox to get started.</p> : (
          <form className="cta-form" onSubmit={(e) => { e.preventDefault(); setJoined(true); }}>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Work email" required />
            <button className="btn-primary" type="submit">Get started</button>
          </form>)}
        <p className="tiny">Free 14-day trial · No credit card required</p>
      </header>
      <section className="section" id="features">
        <h2>Everything you need</h2><p className="section-sub">Powerful features, zero complexity.</p>
        <div className="grid">{FEATURES.map((f, i) => (
          <div className="card" key={f}><div className="icon">{['⚡', '🤝', '🔒', '📊'][i % 4]}</div><h3>{f}</h3><p>Designed to help your team ship faster with less busywork.</p></div>
        ))}</div>
      </section>
      <section className="section" id="pricing">
        <h2>Simple pricing</h2><p className="section-sub">Start free, upgrade when you scale.</p>
        <div className="chip-row center">
          <button className={!yearlyBilling ? 'chip active' : 'chip'} onClick={() => setYearlyBilling(false)}>Monthly</button>
          <button className={yearlyBilling ? 'chip active' : 'chip'} onClick={() => setYearlyBilling(true)}>Yearly −20%</button>
        </div>
        <div className="grid">
          {[['Starter', 0, 0, 'For personal projects'], ['Pro', 12, 9, 'For growing teams'], ['Enterprise', 49, 39, 'For serious scale']].map(([n, m, y, d]) => (
            <div className="card price-card" key={n}><h3>{n}</h3><p>{d}</p><div className="price">${price(m, y)}<span>/mo</span></div><button className={n === 'Pro' ? 'btn-primary wide' : 'btn-secondary wide'}>Choose {n}</button></div>
          ))}
        </div>
      </section>
      <section className="section" id="faq">
        <h2>FAQ</h2><p className="section-sub">Quick answers to common questions.</p>
        <div className="faq-list">
          {FAQS.map(([q, a], i) => (
            <div className="faq-item" key={q}>
              <button onClick={() => setOpenFaq(openFaq === i ? -1 : i)}>{q}<span>{openFaq === i ? '−' : '+'}</span></button>
              {openFaq === i && <p>{a}</p>}
            </div>
          ))}
        </div>
      </section>
      <footer className="footer">© 2026 __TITLE__</footer>
    </div>
  );
}
""".replace("__FEATURES_JSON__", json.dumps(features)).replace("__FAQS_JSON__", json.dumps(faqs)).replace("__TITLE__", title)

    extra_css = """.btn-primary.small{padding:9px 18px}
.cta-form{display:flex;gap:10px;justify-content:center;flex-wrap:wrap}
.tiny{color:__SUB__;font-size:12px;margin-top:12px}
.ok{color:#22c55e;font-weight:600}
.chip-row{display:flex;gap:8px;justify-content:center;margin-bottom:28px}
.price-card{text-align:center}
.price{font-size:42px;font-weight:800;margin:14px 0 18px}
.price span{font-size:14px;color:__SUB__;font-weight:500}
.wide{width:100%}
.faq-list{max-width:680px;margin:0 auto;display:flex;flex-direction:column;gap:10px}
.faq-item{background:__CARD__;border:1px solid __BORDER__;border-radius:12px;padding:16px 18px}
.faq-item button{width:100%;display:flex;justify-content:space-between;background:none;border:none;color:__TEXT__;font-size:15px;font-weight:600;cursor:pointer;font-family:inherit}
.faq-item p{color:__SUB__;margin-top:10px;font-size:14px;line-height:1.55}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)
    icons = ["⚡", "🤝", "🔒", "📊"]
    cards = [(icons[i % 4], f, "Designed to help your team ship faster with less busywork.") for i, f in enumerate(features[:3])]
    preview = _preview_html(palette, title, "Work smarter, not harder — everything your team needs in one workspace.", cards)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def _dashboard_files(palette, title, plan):
    stats = [("Total Revenue", "$48,290", "+12.5%", "💰"), ("Active Users", "8,421", "+8.2%", "👥"),
             ("Conversion", "3.24%", "+0.8%", "🎯"), ("Avg. Session", "4m 32s", "+18s", "⏱️")]
    bars = [62, 78, 54, 90, 71, 85, 66]
    rows = [("Acme Corp", "Enterprise", "$12,400", "Paid"), ("Globex", "Pro", "$3,900", "Paid"),
            ("Initech", "Starter", "$540", "Trial"), ("Umbrella", "Pro", "$2,150", "Paid")]
    app = """import React, { useState } from 'react';
import './index.css';

const STATS = __STATS_JSON__;
const BARS = __BARS_JSON__;
const ROWS = __ROWS_JSON__;

export default function App() {
  const [tab, setTab] = useState('Overview');
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">__TITLE__</div>
        {['Overview', 'Revenue', 'Users', 'Settings'].map((t) => (
          <button key={t} className={tab === t ? 'side-btn active' : 'side-btn'} onClick={() => setTab(t)}>{t}</button>
        ))}
      </aside>
      <main className="main">
        <h1>{tab}</h1>
        <div className="grid stats-grid">
          {STATS.map(([label, value, delta, icon]) => (
            <div className="card" key={label}><div className="icon">{icon}</div><p className="stat-label">{label}</p><div className="stat-value">{value}</div><span className="delta">{delta}</span></div>
          ))}
        </div>
        <div className="card chart-card">
          <h3>Weekly performance</h3>
          <div className="chart">{BARS.map((h, i) => <div key={i} className="bar-col" style={{ height: h + '%' }} title={h + '%'} />)}</div>
        </div>
        <div className="card table-card">
          <h3>Recent customers</h3>
          <table><thead><tr><th>Customer</th><th>Plan</th><th>Revenue</th><th>Status</th></tr></thead>
          <tbody>{ROWS.map(([c, p, r, s]) => <tr key={c}><td>{c}</td><td>{p}</td><td>{r}</td><td><span className="badge-sm">{s}</span></td></tr>)}</tbody></table>
        </div>
      </main>
    </div>
  );
}
""".replace("__STATS_JSON__", json.dumps(stats)).replace("__BARS_JSON__", json.dumps(bars)).replace("__ROWS_JSON__", json.dumps(rows)).replace("__TITLE__", title)

    extra_css = """.layout{display:flex;min-height:100vh}
.sidebar{width:220px;flex-shrink:0;background:__CARD__;border-right:1px solid __BORDER__;padding:24px 16px;display:flex;flex-direction:column;gap:8px}
.side-btn{text-align:left;background:none;border:none;color:__TEXT__;padding:10px 14px;border-radius:8px;cursor:pointer;font-size:14px;font-weight:500;font-family:inherit}
.side-btn.active{background:__PRIMARY__;color:#fff}
.main{flex:1;padding:32px;min-width:0}
.main h1{font-size:28px;margin-bottom:22px}
.stats-grid{justify-content:flex-start}
.stat-label{color:__SUB__;font-size:13px}
.stat-value{font-size:28px;font-weight:800;margin:4px 0}
.delta{color:#22c55e;font-weight:700;font-size:13px}
.chart-card,.table-card{margin-top:20px;max-width:none;flex:none}
.chart{display:flex;align-items:flex-end;gap:10px;height:160px;margin-top:18px}
.bar-col{flex:1;background:linear-gradient(180deg,__PRIMARY__,#a855f7);border-radius:6px 6px 0 0;min-height:8px}
table{width:100%;border-collapse:collapse;margin-top:14px;font-size:14px}
th{text-align:left;color:__SUB__;font-weight:600;padding:8px 6px;border-bottom:1px solid __BORDER__}
td{padding:10px 6px;border-bottom:1px solid __BORDER__}
@media (max-width:760px){.sidebar{display:none}.main{padding:20px}}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)
    cards = [(icon, label, value + " (" + delta + ")") for label, value, delta, icon in stats[:3]]
    preview = _preview_html(palette, title, "Live overview of revenue, users and performance.", cards)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def _generic_files(palette, title, plan):
    features = plan.get("features") or ["Modern Architecture", "Fast Performance", "Mobile Responsive"]
    icons = ["⚡", "🎨", "📱", "🔒", "🚀", "💡"]
    app = """import React, { useState } from 'react';
import './index.css';

const FEATURES = __FEATURES_JSON__;
const ICONS = __ICONS_JSON__;

export default function App() {
  const [email, setEmail] = useState('');
  const [joined, setJoined] = useState(false);
  return (
    <div>
      <nav className="navbar"><div className="brand">__TITLE__</div>
        <div className="nav-links"><a href="#features">Features</a><a href="#contact">Contact</a><button className="btn-primary small">Get Started</button></div></nav>
      <header className="hero">
        <span className="badge">✨ Generated with Szam AI</span>
        <h1>Welcome to <span>__TITLE__</span></h1>
        <p className="hero-sub">Built with modern React components, tailored to your brief — edit the code or ask Szam for changes in chat.</p>
        <div className="cta-row"><a href="#features" className="btn-primary inline-btn">Explore Features</a><a href="#contact" className="btn-secondary inline-btn">Get in Touch</a></div>
      </header>
      <section className="section" id="features">
        <h2>Key Capabilities</h2><p className="section-sub">Everything you need to launch and scale effortlessly.</p>
        <div className="grid">
          {FEATURES.map((f, i) => (
            <div className="card" key={f}><div className="icon">{ICONS[i % ICONS.length]}</div><h3>{f}</h3><p>High-performance solution built specifically for modern web workflows and seamless user experiences.</p></div>
          ))}
        </div>
        <div className="stats">
          <div><div className="stat-num">99.9%</div><p>Uptime</p></div>
          <div><div className="stat-num">&lt;100ms</div><p>Response</p></div>
          <div><div className="stat-num">100%</div><p>Customizable</p></div>
        </div>
      </section>
      <section className="section" id="contact">
        <div className="cta-box">
          <h2>Stay connected</h2>
          {joined ? <p className="ok">🎉 You are on the list — welcome!</p> : (
            <form onSubmit={(e) => { e.preventDefault(); setJoined(true); }}>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Enter your email" required />
              <button className="btn-primary" type="submit">Subscribe</button>
            </form>
          )}
        </div>
      </section>
      <footer className="footer">© 2026 __TITLE__ — Generated by Szam AI</footer>
    </div>
  );
}
""".replace("__FEATURES_JSON__", json.dumps(features)).replace("__ICONS_JSON__", json.dumps(icons)).replace("__TITLE__", title)

    extra_css = """.btn-primary.small{padding:9px 18px}
.inline-btn{display:inline-block;text-decoration:none}
.cta-row{display:flex;gap:14px;justify-content:center;flex-wrap:wrap}
.stats{display:flex;justify-content:space-around;flex-wrap:wrap;gap:24px;text-align:center;margin-top:56px;color:__SUB__}
.stat-num{font-size:36px;font-weight:800;color:__PRIMARY__}
.cta-box{max-width:600px;margin:0 auto;background:__CARD__;border:1px solid __BORDER__;border-radius:16px;padding:38px;text-align:center}
.cta-box form{display:flex;gap:10px;justify-content:center;flex-wrap:wrap;margin-top:20px}
.ok{color:#22c55e;font-weight:600;margin-top:18px}
"""
    css = _apply(_BASE_CSS.replace("__EXTRA_CSS__", extra_css), palette)
    cards = [(icons[i % len(icons)], f, "High-performance solution built for modern web workflows.") for i, f in enumerate(features[:3])]
    preview = _preview_html(palette, title, "Built with modern React components, tailored to your brief.", cards)
    preview = preview.replace("__PREVIEW_EXTRA_CSS__", "")
    return {"src/App.jsx": app, "src/index.css": css, "preview.html": preview}


def generate_files(plan: dict, prompt: str = "") -> dict:
    """Generate a complete, runnable project from a plan + prompt."""
    title = (plan.get("project_name") or "AI Website").strip() or "AI Website"
    style = plan.get("style", {}) if isinstance(plan.get("style"), dict) else {}
    theme = style.get("theme", "dark")
    color = style.get("primary_color", "#3b82f6")
    palette = _palette(theme, color)
    domain = detect_domain(prompt, plan)

    builders = {
        "todo": lambda: _todo_files(palette, title),
        "shop": lambda: _shop_files(palette, title),
        "restaurant": lambda: _restaurant_files(palette, title),
        "portfolio": lambda: _portfolio_files(palette, title, plan),
        "dashboard": lambda: _dashboard_files(palette, title, plan),
        "saas": lambda: _saas_files(palette, title, plan),
    }
    domain_files = builders.get(domain, lambda: _generic_files(palette, title, plan))()

    files = _base_files(title)
    files.update(domain_files)
    files["__domain__"] = domain
    return files
