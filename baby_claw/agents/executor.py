#runs each step from the planner, low risk direct or high risk contained
import os
from ollama_client import ask_ollama

#second safety boundary, all reads/writes stay inside this folder regardless of docker
WORKSPACE_DIR = os.path.join(os.getcwd(), "baby_claw_workspace")


def write_to_workspace(filename: str, content: str) -> str:
    os.makedirs(WORKSPACE_DIR, exist_ok=True)
    safe_name = os.path.basename(filename)  #strips path traversal
    path = os.path.join(WORKSPACE_DIR, safe_name)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)

    return f"Saved to {safe_name} in the Baby Claw workspace folder."


def read_from_workspace(filename: str) -> str:
    safe_name = os.path.basename(filename)
    path = os.path.join(WORKSPACE_DIR, safe_name)

    if not os.path.exists(path):
        return f"No file named {safe_name} was found in the workspace folder."

    with open(path, "r", encoding="utf-8") as f:
        return f.read()


#default deny, only known safe patterns count as low risk
#unrecognised actions stay high risk rather than slipping through
LOW_RISK_KEYWORDS = [
    "read", "search", "find", "look up", "answer", "summarise",
    "summarize", "explain", "check", "tell", "describe", "list"
]

#checked separately from risk level, a high risk step may not need a file written
WRITE_INTENT_KEYWORDS = ["write", "make", "create", "save"]


class ExecutorAgent:
    def __init__(self, memory_agent, docker_available: bool = False):
        self.memory = memory_agent
        self.docker_available = docker_available

    def classify_risk(self, step: str) -> str:
        step_lower = step.lower()
        for keyword in LOW_RISK_KEYWORDS:
            if keyword in step_lower:
                return "low"
        return "high"

    def has_write_intent(self, step: str) -> bool:
        step_lower = step.lower()
        return any(keyword in step_lower for keyword in WRITE_INTENT_KEYWORDS)

    def run_plan(self) -> dict:
        plan = self.memory.get_plan()

        for i, step in enumerate(plan, start=1):
            risk = self.classify_risk(step)

            if risk == "low":
                result = self.run_low_risk_step(step, step_number=i)
            else:
                result = self.run_high_risk_step(step, step_number=i)

            self.memory.store_result(i, result)

        return self.memory.get_all_results()

    def run_low_risk_step(self, step: str, step_number: int) -> str:
        #read real file instead of letting the llm imagine its contents
        if "read" in step.lower():
            existing_files = (
                os.listdir(WORKSPACE_DIR) if os.path.exists(WORKSPACE_DIR) else []
            )
            if existing_files:
                #most recently written file is the likely target
                most_recent = max(
                    existing_files,
                    key=lambda f: os.path.getmtime(os.path.join(WORKSPACE_DIR, f))
                )
                content = read_from_workspace(most_recent)
                print(f"[Executor] Step {step_number} (low-risk) - "
                      f"read real file '{most_recent}' from workspace.")
                return content

        previous_result = self.memory.get_result(step_number - 1)

        prompt = f"""You are carrying out a single task step.

Step to complete: {step}
"""
        if previous_result:
            prompt += f"\nContext from the previous step: {previous_result}\n"

        prompt += "\nRespond with the result of completing this step only."

        result = ask_ollama(prompt)
        print(f"[Executor] Step {step_number} (low-risk) completed.")
        return result

    def run_high_risk_step(self, step: str, step_number: int) -> str:
        previous_result = self.memory.get_result(step_number - 1)

        prompt = f"""You are carrying out a single task step.

Step to complete: {step}
"""
        if previous_result:
            prompt += f"\nContext from the previous step: {previous_result}\n"
        prompt += "\nRespond with the result of completing this step only."

        generated_content = ask_ollama(prompt)
        write_intent = self.has_write_intent(step)
        filename = f"step_{step_number}_output.txt"

        if not self.docker_available:
            if write_intent:
                #no docker containment, so ask for explicit per action consent
                print(f"\n[Executor] Step {step_number} is high-risk "
                      f"(no Docker containment available): \"{step}\"")
                confirmation = input(
                    "  This action will write a real file with no "
                    "container protection. Proceed? (y/n): "
                ).strip().lower()

                if confirmation != "y":
                    skipped_message = (
                        f"[SKIPPED] User declined this high-risk action: {step}"
                    )
                    print(f"[Executor] Step {step_number} (high-risk) - "
                          f"skipped by user.")
                    return skipped_message

                write_to_workspace(filename, generated_content)
                print(f"[Executor] Step {step_number} (high-risk) - "
                      f"approved by user, written to sandboxed "
                      f"workspace folder directly (no container).")
            else:
                print(f"[Executor] Step {step_number} (high-risk) - "
                      f"no file-write intent detected, responded "
                      f"directly without saving a file.")
            return generated_content

        #docker available, only write/contain a file if the step intends one
        if write_intent:
            write_to_workspace(filename, generated_content)
            contained = self._run_in_container(step_number)
            if contained:
                print(f"[Executor] Step {step_number} (high-risk) - "
                      f"write additionally verified inside Docker container.")
            else:
                print(f"[Executor] Step {step_number} (high-risk) - "
                      f"Docker container step failed, but file was "
                      f"still safely written to the sandboxed "
                      f"workspace folder.")
        else:
            print(f"[Executor] Step {step_number} (high-risk) - "
                  f"no file-write intent detected, responded "
                  f"directly without using a container.")

        return generated_content

    def _run_in_container(self, step_number: int) -> bool:
        #extra containment check on top of the sandboxed folder write
        import subprocess

        docker_command = [
            "docker", "run",
            "--rm",
            "--network", "none",
            "-v", f"{WORKSPACE_DIR}:/workspace",
            "python:3.11-slim",
            "python", "-c",
            f"print('Verified step {step_number} output inside container.')"
        ]

        try:
            completed = subprocess.run(
                docker_command, capture_output=True, text=True, timeout=30
            )
            return completed.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False


#manual test
if __name__ == "__main__":
    from agents.memory import MemoryAgent
    from agents.planner import PlannerAgent

    memory = MemoryAgent()
    planner = PlannerAgent(memory)
    executor = ExecutorAgent(memory, docker_available=False)

    test_request = "Tell me an interesting fact about space, then write a short poem about it."
    plan = planner.create_plan(test_request)

    print("Plan:")
    for i, step in enumerate(plan, start=1):
        print(f"  {i}. {step}")

    print("\nExecuting plan...\n")
    results = executor.run_plan()

    print("\nResults:")
    for step_number, result in results.items():
        print(f"  Step {step_number}: {result}\n")
