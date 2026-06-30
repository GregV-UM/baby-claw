#breaks an interpreted request into an ordered list of steps via ollama
#kept separate from the executor so deciding what to do stays transparent
from ollama_client import ask_ollama


class PlannerAgent:
    def __init__(self, memory_agent):
        #plan lives in shared memory so the executor can read it back
        self.memory = memory_agent

    def create_plan(self, interpreted_request: str) -> list:
        prompt = f"""You are a planning assistant. Break the following
request into a short numbered list of clear, simple steps needed to
complete it. Keep the list as short as possible (1-5 steps). Only
output the numbered list, nothing else.

Important: only use the words "write", "save", "create", or "make"
in a step if that step genuinely means saving something to a file.
For steps that just produce an answer, an explanation, or a spoken
response (without saving anything), use words like "answer",
"explain", "tell", or "describe" instead.

Request: {interpreted_request}
"""
        raw_response = ask_ollama(prompt)
        steps = self._parse_steps(raw_response)

        self.memory.store_plan(steps)
        return steps

    def _parse_steps(self, raw_response: str) -> list:
        #turns "1. step one\n2. step two" into ["step one", "step two"]
        steps = []
        for line in raw_response.split("\n"):
            line = line.strip()
            if not line:
                continue
            #strip a leading number like "1." or "2)"
            cleaned = line
            for sep in [".", ")"]:
                if sep in cleaned[:4]:
                    cleaned = cleaned.split(sep, 1)[1].strip()
                    break
            if cleaned:
                steps.append(cleaned)
        return steps


#manual test
if __name__ == "__main__":
    from agents.memory import MemoryAgent

    memory = MemoryAgent()
    planner = PlannerAgent(memory)

    test_request = "Find out what the weather is like today and save it to a file."
    plan = planner.create_plan(test_request)

    print("Generated plan:")
    for i, step in enumerate(plan, start=1):
        print(f"  {i}. {step}")
