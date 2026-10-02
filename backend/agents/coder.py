import json
import re

from services.llm_service import (
    llm_chat,
    LLMError
)
from services.file_service import FileService


class CoderAgent:

    SYSTEM_PROMPT = """
You are the Coder Agent of an AI website builder.

Generate a small, complete React website from the supplied plan.

Return ONLY valid JSON in this exact structure:

{
  "files": {
    "package.json": "...",
    "index.html": "...",
    "src/main.jsx": "...",
    "src/App.jsx": "...",
    "src/index.css": "...",
    "preview.html": "..."
  }
}

Rules:
- Use React for all src/ files.
- Keep the project small but complete.
- Do not use backend code.
- Do not include markdown outside the JSON.
- Do not create .env files.

CRITICAL - preview.html:
- Must be a FULLY self-contained single HTML file.
- Reproduces the full visual design using only plain HTML,
  inline <style> tags, and vanilla JavaScript (no imports).
- No module scripts, no external JS files, no JSX.
- CDN links for Google Fonts are allowed.
- Must render perfectly when set as an iframe srcdoc.
- Match the colors, fonts, layout and content from the plan.
- Make it look visually impressive and complete.
"""

    def generate(
        self,
        project_id: str,
        plan: dict,
        feedback: str = ""
    ) -> dict:

        user_prompt = f"""
PROJECT PLAN:

{json.dumps(plan, indent=2)}

REVIEW FEEDBACK:

{feedback or "No previous feedback. Generate the initial project."}
"""

        try:
            response = llm_chat(
                self.SYSTEM_PROMPT,
                user_prompt
            )

            files = self._parse_files(response)

        except (LLMError, json.JSONDecodeError):
            files = self._fallback_files(plan)

        written_files = []

        for path, content in files.items():
            try:
                FileService.write_file(
                    project_id,
                    path,
                    content
                )
                written_files.append(path)
            except ValueError:
                continue

        return {
            "success": True,
            "files": written_files
        }

    @staticmethod
    def _parse_files(text: str) -> dict:
        text = text.strip()

        text = re.sub(
            r"^```(?:json)?",
            "",
            text,
            flags=re.IGNORECASE
        )

        text = re.sub(r"```$", "", text)

        data = json.loads(text.strip())

        files = data.get("files")

        if not isinstance(files, dict):
            raise ValueError(
                "Coder response does not contain files."
            )

        return files

    @staticmethod
    def _fallback_files(plan: dict) -> dict:
        project_name = plan.get("project_name", "AI Website")
        primary_color = plan.get("style", {}).get("primary_color", "#3b82f6")
        theme = plan.get("style", {}).get("theme", "dark")

        bg_color = "#0f172a" if theme == "dark" else "#f8fafc"
        text_color = "#f1f5f9" if theme == "dark" else "#0f172a"
        card_bg = "#1e293b" if theme == "dark" else "#ffffff"
        border_color = "#334155" if theme == "dark" else "#e2e8f0"
        subtitle_color = "#94a3b8" if theme == "dark" else "#64748b"

        components = [c.lower() for c in plan.get("components", ["Hero", "Features", "Footer"])]
        features = plan.get("features", ["Modern Architecture", "Fast Performance", "Mobile Responsive"])

        components_html = ""

        # 1. Navbar
        if "navbar" in components:
            components_html += f"""
  <nav style="display:flex;justify-content:space-between;align-items:center;
              padding:18px 48px;background:{card_bg};border-bottom:1px solid {border_color};position:sticky;top:0;z-index:100;">
    <div style="font-size:20px;font-weight:800;color:{primary_color};letter-spacing:-0.02em;">{project_name}</div>
    <div style="display:flex;gap:28px;align-items:center;">
      <a href="#features" style="color:{text_color};text-decoration:none;font-size:14px;font-weight:500;">Features</a>
      <a href="#showcase" style="color:{text_color};text-decoration:none;font-size:14px;font-weight:500;">Showcase</a>
      <a href="#contact" style="color:{text_color};text-decoration:none;font-size:14px;font-weight:500;">Contact</a>
      <a href="#cta" style="background:{primary_color};color:#fff;padding:8px 18px;border-radius:6px;text-decoration:none;font-size:13px;font-weight:600;">Get Started</a>
    </div>
  </nav>"""

        # 2. Hero
        if "hero" in components or True:
            components_html += f"""
  <header style="min-height:75vh;display:flex;align-items:center;justify-content:center;
                 text-align:center;padding:80px 24px;">
    <div style="max-width:800px;">
      <div style="display:inline-block;padding:6px 16px;border-radius:20px;background:rgba(59,130,246,0.12);
                  color:{primary_color};font-size:13px;font-weight:600;margin-bottom:24px;border:1px solid rgba(59,130,246,0.25);">
        ✨ Powered by Multi-Agent AI
      </div>
      <h1 style="font-size:54px;font-weight:800;line-height:1.15;margin-bottom:20px;letter-spacing:-0.03em;">
        Welcome to <span style="background:linear-gradient(135deg,{primary_color},#a855f7);-webkit-background-clip:text;-webkit-text-fill-color:transparent;">{project_name}</span>
      </h1>
      <p style="font-size:19px;color:{subtitle_color};max-width:620px;margin:0 auto 36px;line-height:1.6;">
        Designed and engineered with modular React components, tailored themes, and interactive preview.
      </p>
      <div style="display:flex;gap:16px;justify-content:center;">
        <a href="#features" style="background:{primary_color};color:#fff;padding:14px 32px;
                   border-radius:8px;text-decoration:none;font-weight:600;font-size:15px;box-shadow:0 10px 15px -3px rgba(0,0,0,0.3);">
          Explore Features
        </a>
        <a href="#contact" style="background:{card_bg};color:{text_color};padding:14px 28px;
                   border-radius:8px;text-decoration:none;font-weight:600;font-size:15px;border:1px solid {border_color};">
          Get in Touch
        </a>
      </div>
    </div>
  </header>"""

        # 3. Features / Cards
        feat_cards = "".join(
            f"""<div style="background:{card_bg};border:1px solid {border_color};border-radius:12px;padding:32px;flex:1;min-width:260px;max-width:360px;">
              <div style="width:40px;height:40px;border-radius:8px;background:rgba(59,130,246,0.15);display:flex;align-items:center;justify-content:center;color:{primary_color};font-size:20px;margin-bottom:18px;">⚡</div>
              <h3 style="font-size:18px;font-weight:700;margin:0 0 10px;color:{text_color};">{f}</h3>
              <p style="color:{subtitle_color};font-size:14px;line-height:1.5;margin:0;">High-performance solution built specifically for modern web workflows and seamless user experiences.</p>
            </div>"""
            for f in features
        )
        components_html += f"""
  <section id="features" style="padding:80px 48px;max-width:1200px;margin:0 auto;">
    <div style="text-align:center;margin-bottom:50px;">
      <h2 style="font-size:36px;font-weight:800;letter-spacing:-0.02em;margin-bottom:12px;">Core Capabilities</h2>
      <p style="color:{subtitle_color};font-size:16px;">Everything you need to launch and scale effortlessly.</p>
    </div>
    <div style="display:flex;gap:24px;flex-wrap:wrap;justify-content:center;">
      {feat_cards}
    </div>
  </section>"""

        # 4. Interactive Showcase / Stats Section
        components_html += f"""
  <section id="showcase" style="padding:60px 48px;background:{card_bg};border-top:1px solid {border_color};border-bottom:1px solid {border_color};">
    <div style="max-width:1100px;margin:0 auto;display:flex;justify-content:space-around;flex-wrap:wrap;gap:30px;text-align:center;">
      <div>
        <div style="font-size:42px;font-weight:800;color:{primary_color};">99.9%</div>
        <div style="color:{subtitle_color};font-size:14px;margin-top:4px;">Uptime & Performance</div>
      </div>
      <div>
        <div style="font-size:42px;font-weight:800;color:{primary_color};">&lt; 100ms</div>
        <div style="color:{subtitle_color};font-size:14px;margin-top:4px;">Sub-second Response</div>
      </div>
      <div>
        <div style="font-size:42px;font-weight:800;color:{primary_color};">100%</div>
        <div style="color:{subtitle_color};font-size:14px;margin-top:4px;">Customizable React Code</div>
      </div>
    </div>
  </section>"""

        # 5. Contact / CTA Section
        components_html += f"""
  <section id="contact" style="padding:80px 24px;text-align:center;">
    <div style="max-width:600px;margin:0 auto;background:{card_bg};padding:40px;border-radius:16px;border:1px solid {border_color};">
      <h2 style="font-size:28px;font-weight:700;margin-bottom:10px;">Ready to Get Started?</h2>
      <p style="color:{subtitle_color};font-size:15px;margin-bottom:24px;">Join thousands of satisfied creators using {project_name}.</p>
      <div style="display:flex;gap:12px;max-width:440px;margin:0 auto;">
        <input type="email" placeholder="Enter your email..." style="flex:1;padding:12px 16px;border-radius:8px;border:1px solid {border_color};background:{bg_color};color:{text_color};outline:none;font-size:14px;" />
        <button style="background:{primary_color};color:#fff;border:none;padding:12px 20px;border-radius:8px;font-weight:600;cursor:pointer;">Subscribe</button>
      </div>
    </div>
  </section>"""

        # 6. Footer
        components_html += f"""
  <footer style="padding:32px 48px;text-align:center;border-top:1px solid {border_color};color:{subtitle_color};font-size:13px;">
    <div>© 2026 {project_name}. Crafted with AI Website Builder.</div>
  </footer>"""

        preview_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{project_name}</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Inter', -apple-system, sans-serif;
      background: {bg_color};
      color: {text_color};
      min-height: 100vh;
      line-height: 1.5;
    }}
  </style>
</head>
<body>
{components_html}
</body>
</html>"""

        feature_cards_jsx = "\n          ".join(
            f'<div key="{i}" className="feature-card"><h3>{f}</h3><p>Engineered for high performance and responsiveness.</p></div>'
            for i, f in enumerate(features)
        )

        app_jsx = """import React, { useState } from 'react';
import './index.css';

export default function App() {
  const [email, setEmail] = useState('');
  const [subscribed, setSubscribed] = useState(false);

  const handleSubscribe = (e) => {
    e.preventDefault();
    if (email) setSubscribed(true);
  };

  return (
    <div className="app-container">
      <nav className="navbar">
        <div className="brand">__PROJECT_NAME__</div>
        <div className="nav-links">
          <a href="#features">Features</a>
          <a href="#showcase">Showcase</a>
          <button className="btn-primary">Get Started</button>
        </div>
      </nav>

      <header className="hero">
        <span className="badge">AI-Generated React Application</span>
        <h1>__PROJECT_NAME__</h1>
        <p className="hero-subtitle">
          Built with custom React components, tailored themes, and interactive states.
        </p>
        <div className="cta-group">
          <button className="btn-primary">Explore Platform</button>
          <button className="btn-secondary">View Documentation</button>
        </div>
      </header>

      <section id="features" className="features-section">
        <h2>Key Capabilities</h2>
        <div className="features-grid">
          __FEATURE_CARDS__
        </div>
      </section>

      <section className="cta-section">
        <h2>Stay Connected</h2>
        {subscribed ? (
          <p className="success-msg">Thank you for subscribing!</p>
        ) : (
          <form onSubmit={handleSubscribe} className="subscribe-form">
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
              required
            />
            <button type="submit" className="btn-primary">Subscribe</button>
          </form>
        )}
      </section>

      <footer className="footer">
        <p>© 2026 __PROJECT_NAME__. Generated by AI Website Builder.</p>
      </footer>
    </div>
  );
}
""".replace("__PROJECT_NAME__", project_name).replace("__FEATURE_CARDS__", feature_cards_jsx)

        app_css = f"""*, *::before, *::after {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}}

body {{
  font-family: 'Inter', system-ui, sans-serif;
  background-color: {bg_color};
  color: {text_color};
  min-height: 100vh;
}}

.navbar {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 40px;
  background-color: {card_bg};
  border-bottom: 1px solid {border_color};
}}

.brand {{
  font-size: 20px;
  font-weight: 800;
  color: {primary_color};
}}

.nav-links {{
  display: flex;
  gap: 20px;
  align-items: center;
}}

.nav-links a {{
  color: {text_color};
  text-decoration: none;
  font-size: 14px;
}}

.hero {{
  text-align: center;
  padding: 80px 24px 60px;
}}

.badge {{
  display: inline-block;
  padding: 4px 14px;
  border-radius: 20px;
  background: rgba(59, 130, 246, 0.12);
  color: {primary_color};
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 16px;
}}

.hero h1 {{
  font-size: 48px;
  margin-bottom: 16px;
}}

.hero-subtitle {{
  color: {subtitle_color};
  font-size: 18px;
  max-width: 600px;
  margin: 0 auto 30px;
}}

.cta-group {{
  display: flex;
  gap: 16px;
  justify-content: center;
}}

.btn-primary {{
  background-color: {primary_color};
  color: #fff;
  border: none;
  padding: 12px 24px;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
}}

.btn-secondary {{
  background-color: transparent;
  color: {text_color};
  border: 1px solid {border_color};
  padding: 12px 24px;
  border-radius: 6px;
  font-weight: 600;
  cursor: pointer;
}}

.features-section {{
  max-width: 1000px;
  margin: 0 auto;
  padding: 60px 24px;
  text-align: center;
}}

.features-grid {{
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
  justify-content: center;
  margin-top: 30px;
}}

.feature-card {{
  background: {card_bg};
  border: 1px solid {border_color};
  border-radius: 10px;
  padding: 24px;
  flex: 1;
  min-width: 240px;
  max-width: 300px;
  text-align: left;
}}

.feature-card h3 {{
  margin-bottom: 8px;
  font-size: 16px;
}}

.feature-card p {{
  color: {subtitle_color};
  font-size: 14px;
}}

.cta-section {{
  text-align: center;
  padding: 60px 24px;
  background: {card_bg};
  border-top: 1px solid {border_color};
}}

.subscribe-form {{
  display: flex;
  gap: 10px;
  justify-content: center;
  margin-top: 20px;
}}

.subscribe-form input {{
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid {border_color};
  background: {bg_color};
  color: {text_color};
}}

.footer {{
  text-align: center;
  padding: 24px;
  color: {subtitle_color};
  font-size: 13px;
}}
"""

        return {
            "package.json": json.dumps(
                {
                    "name": "generated-site",
                    "private": True,
                    "version": "1.0.0",
                    "type": "module",
                    "scripts": {
                        "dev": "vite",
                        "build": "vite build"
                    },
                    "dependencies": {
                        "react": "^19.0.0",
                        "react-dom": "^19.0.0"
                    },
                    "devDependencies": {
                        "vite": "^8.0.0",
                        "@vitejs/plugin-react": "^5.0.0"
                    }
                },
                indent=2
            ),
            "index.html": f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{project_name}</title>
</head>
<body>
  <div id="root"></div>
  <script type="module" src="/src/main.jsx"></script>
</body>
</html>
""",
            "src/main.jsx": """import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
""",
            "src/App.jsx": app_jsx,
            "src/index.css": app_css,
            "preview.html": preview_html,
        }