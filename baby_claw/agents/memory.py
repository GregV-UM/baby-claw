#pure storage agent, no reasoning or ollama calls
#simple in memory dict is enough, no persistence needed at this scale
class MemoryAgent:
    def __init__(self):
        self.plan = []
        #keyed by step number
        self.results = {}
        #not cleared between tasks, unlike plan and results
        self.conversation_history = []

    def store_plan(self, plan: list):
        self.plan = plan
        self.results = {}  #reset results for the new task

    def get_plan(self) -> list:
        return self.plan

    def store_result(self, step_number: int, result: str):
        self.results[step_number] = result

    def get_result(self, step_number: int) -> str:
        return self.results.get(step_number, "")

    def get_all_results(self) -> dict:
        return self.results

    def add_conversation_turn(self, user_message: str, final_response: str):
        self.conversation_history.append({
            "user": user_message,
            "response": final_response
        })

    def get_conversation_history(self) -> list:
        return self.conversation_history

    def get_recent_conversation_text(self, max_turns: int = 5) -> str:
        #formatted for dropping straight into a prompt as context
        recent = self.conversation_history[-max_turns:]
        lines = []
        for turn in recent:
            lines.append(f"User: {turn['user']}")
            lines.append(f"Baby Claw: {turn['response']}")
        return "\n".join(lines)

    def clear(self):
        #conversation history kept, it persists across the whole session
        self.plan = []
        self.results = {}
