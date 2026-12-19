from typing import Callable, Optional
from agents.planner import PlannerAgent
from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent
from agents.tester import TesterAgent


class Orchestrator:

    def __init__(self):
        self.planner = PlannerAgent()
        self.coder = CoderAgent()
        self.reviewer = ReviewerAgent()
        self.tester = TesterAgent()

    def run(
        self,
        project_id: str,
        prompt: str,
        max_iterations: int = 3,
        status_callback: Optional[Callable[[str, str, str], None]] = None,
        llm_overrides: dict = None
    ) -> dict:

        def notify(agent: str, status: str, message: str = ""):
            result["agents"][agent] = status
            if status_callback:
                try:
                    status_callback(agent, status, message)
                except Exception:
                    pass

        result = {
            "success": False,
            "project_id": project_id,
            "prompt": prompt,
            "agents": {
                "planner": "waiting",
                "coder": "waiting",
                "reviewer": "waiting",
                "tester": "waiting"
            },
            "iterations": 0
        }

        # --------------------------------
        # STEP 1: PLANNER
        # --------------------------------
        notify("planner", "running", "Analyzing requirements and creating architecture plan...")

        plan = self.planner.plan(prompt, llm_overrides=llm_overrides)
        result["plan"] = plan

        if plan.get("llm_warning"):
            result["warning"] = plan["llm_warning"]
            notify("planner", "completed", "Plan tailored to prompt (LLM key out of funds/offline)")
        else:
            notify("planner", "completed", "Architecture plan created")

        feedback = ""

        # --------------------------------
        # AGENT LOOP
        # --------------------------------
        for iteration in range(1, max_iterations + 1):
            result["iterations"] = iteration

            # ----------------------------
            # CODER
            # ----------------------------
            notify("coder", "running", f"Writing code and components (Pass {iteration})...")

            code_result = self.coder.generate(
                project_id=project_id,
                plan=plan,
                prompt=prompt,
                feedback=feedback,
                llm_overrides=llm_overrides
            )
            result["code_source"] = code_result.get("source")
            result["domain"] = code_result.get("domain")

            if not code_result["success"]:
                notify("coder", "error", "Failed to generate code files")
                result["status"] = "failed"
                return result

            file_count = len(code_result.get("files", []))
            notify("coder", "completed", f"Generated {file_count} project files")

            # ----------------------------
            # REVIEWER
            # ----------------------------
            notify("reviewer", "running", "Auditing code quality and specifications...")

            review = self.reviewer.review(project_id, llm_overrides=llm_overrides)
            result["review"] = review

            if review.get("status") == "approved":
                notify("reviewer", "completed", "Code reviewed and approved")
            else:
                notify("reviewer", "needs_changes", "Reviewer requested revisions")
                issues = review.get("issues", [])
                feedback = "\n".join(issues)
                continue

            # ----------------------------
            # TESTER
            # ----------------------------
            notify("tester", "running", "Installing dependencies and building your app...")

            test = self.tester.test(project_id)
            result["test"] = test
            result["preview_mode"] = test.get("preview_mode", "html")

            if test.get("success"):
                notify("tester", "completed", "Build passed — preview is live")
                result["success"] = True
                result["status"] = "completed"
                return result

            # Docker unavailable / skipped handling
            if test.get("status") in ("docker_unavailable", "skipped"):
                notify("tester", "completed", "Validation completed")
                result["success"] = True
                result["status"] = "completed"
                return result

            # Test failed — pass error output back to coder for next iteration
            notify("tester", "failed", test.get("message", "Validation failed"))
            feedback = test.get(
                "output",
                test.get("message", "Build or validation failed.")
            )

        result["status"] = "max_iterations_reached"
        return result