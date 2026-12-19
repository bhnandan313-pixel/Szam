import json
import re

from services.llm_service import (
    llm_chat,
    LLMError
)


class PlannerAgent:

    SYSTEM_PROMPT = """
You are the Planner Agent of an AI website builder.

Your job is to convert a user's website request into a
structured implementation plan.

Return ONLY valid JSON.

Required JSON structure:

{
  "project_name": "string",
  "framework": "React",
  "pages": [],
  "components": [],
  "features": [],
  "style": {
    "theme": "string",
    "primary_color": "string",
    "layout": "string"
  }
}

Keep the project reasonably small for an MVP.
Do not include explanations outside the JSON.
"""

    def plan(self, prompt: str, llm_overrides: dict = None) -> dict:

        try:
            response = llm_chat(
                self.SYSTEM_PROMPT,
                prompt,
                **(llm_overrides or {})
            )

            plan = self._parse_json(response)
            plan["llm_generated"] = True
            if not plan.get("domain"):
                from agents.templates import detect_domain
                plan["domain"] = detect_domain(prompt, plan)
            return plan

        except (LLMError, json.JSONDecodeError) as e:
            return self._smart_prompt_plan(prompt, str(e))

    def _smart_prompt_plan(self, prompt: str, error_reason: str) -> dict:
        """
        Dynamically derives a customized website plan from the user's prompt
        when LLM API is out of credits or unavailable.
        """
        p_lower = prompt.lower()

        # Determine theme
        theme = "dark"
        if "light" in p_lower and "dark" not in p_lower:
            theme = "light"

        # Determine color
        primary_color = "#3b82f6"
        if any(w in p_lower for w in ["purple", "violet", "ai", "crypto"]):
            primary_color = "#8b5cf6"
        elif any(w in p_lower for w in ["green", "emerald", "finance", "eco", "health"]):
            primary_color = "#10b981"
        elif any(w in p_lower for w in ["orange", "amber", "food", "restaurant", "cafe", "coffee"]):
            primary_color = "#f59e0b"
        elif any(w in p_lower for w in ["rose", "pink", "fashion", "beauty"]):
            primary_color = "#f43f5e"

        # Determine domain and project name
        domain = "landing"
        if any(w in p_lower for w in ["todo", "to-do", "task list", "checklist", "habit"]):
            domain = "todo"
            project_name = self._extract_title(prompt, "TaskFlow")
            components = ["Navbar", "TaskList", "AddTaskForm", "Filters", "Footer"]
            features = ["Add, complete & delete tasks", "Category filters", "Progress counter"]
        elif any(w in p_lower for w in ["dashboard", "analytics", "admin panel", "admin"]):
            domain = "dashboard"
            project_name = self._extract_title(prompt, "Mission Control")
            components = ["Sidebar", "StatCards", "Chart", "DataTable"]
            features = ["KPI stat cards", "Weekly performance chart", "Customer table"]
        elif any(w in p_lower for w in ["portfolio", "resume", "cv", "developer", "engineer", "designer"]):
            domain = "portfolio"
            project_name = self._extract_title(prompt, "Creative Portfolio")
            components = ["Navbar", "Hero", "Projects", "Skills", "Contact", "Footer"]
            features = ["Featured Project Showcase", "Technical Skill Matrix", "Direct Contact Form"]
        elif any(w in p_lower for w in ["shop", "store", "ecommerce", "e-commerce", "clothing", "shoes", "product", "cart"]):
            domain = "shop"
            project_name = self._extract_title(prompt, "Modern Store")
            components = ["Navbar", "Hero", "FeaturedProducts", "Categories", "Reviews", "Footer"]
            features = ["Interactive Product Grid", "Add to Cart Experience", "Customer Reviews"]
        elif any(w in p_lower for w in ["restaurant", "cafe", "coffee", "food", "bakery", "bistro", "menu"]):
            domain = "restaurant"
            project_name = self._extract_title(prompt, "Artisan Cafe & Kitchen")
            components = ["Navbar", "Hero", "MenuHighlights", "ChefSpecials", "Reservation", "Footer"]
            features = ["Full Visual Menu", "Online Table Booking", "Customer Testimonials"]
        elif any(w in p_lower for w in ["saas", "startup", "tool", "software", "platform", "app"]):
            domain = "saas"
            project_name = self._extract_title(prompt, "NextGen SaaS")
            components = ["Navbar", "Hero", "Features", "Pricing", "Testimonials", "Footer"]
            features = ["Interactive Pricing Tiers", "Feature Analytics", "Live Product Demo"]
        else:
            project_name = self._extract_title(prompt, "Modern Web App")
            components = ["Navbar", "Hero", "Features", "Showcase", "CTA", "Footer"]
            features = ["Responsive Grid Layout", "Interactive UI Elements", "Modern Glassmorphism"]

        return {
            "project_name": project_name,
            "domain": domain,
            "prompt_summary": prompt[:120],
            "framework": "React",
            "pages": ["Home"],
            "components": components,
            "features": features,
            "style": {
                "theme": theme,
                "primary_color": primary_color,
                "layout": "modern"
            },
            "llm_generated": False,
            "llm_warning": error_reason
        }

    @staticmethod
    def _extract_title(prompt: str, fallback: str) -> str:
        # Try to find quoted text like 'My Site' or "Cool Brand"
        match = re.search(r'["\']([^"\']{3,30})["\']', prompt)
        if match:
            return match.group(1).title()

        words = [w for w in prompt.split() if len(w) > 2 and w.lower() not in {"build", "create", "make", "website", "with", "that", "page", "for", "the", "and", "a"}]
        if words:
            return " ".join(words[:3]).title()

        return fallback

    @staticmethod
    def _parse_json(text: str) -> dict:
        text = text.strip()
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```$", "", text)
        return json.loads(text.strip())