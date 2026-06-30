#entry and exit point, interprets the request then hands off to planner/executor/reviewer
from ollama_client import ask_ollama


class CoordinatorAgent:
    def __init__(self, planner_agent, executor_agent, reviewer_agent, memory_agent):
        self.planner = planner_agent
        self.executor = executor_agent
        self.reviewer = reviewer_agent
        self.memory = memory_agent

    def interpret_request(self, raw_request: str) -> str:
        #history included so follow ups like "make it shorter" make sense
        history_text = self.memory.get_recent_conversation_text()

        prompt = (
            "Your ONLY job is to rewrite the user's latest message as "
            "a single, clear instruction sentence describing what "
            "they want done. You must NOT answer the request, write "
            "any content for it, or include any factual information. "
            "Only output the rewritten instruction sentence, nothing "
            "else.\n\n"
            "Example:\n"
            "Recent conversation:\n"
            "User: Tell me a fact about the moon\n"
            "Baby Claw: The moon is Earth's only natural satellite.\n"
            "New user message: Now write that as a short poem and save it\n"
            "Correct output: Write a short poem about the moon "
            "mentioned earlier and save it to a file.\n"
            "(Incorrect output would be an actual poem about the moon "
            "- that is NOT what this step is for.)\n\n"
        )

        if history_text:
            prompt += f"Recent conversation:\n{history_text}\n\n"

        prompt += (
            f"New user message: {raw_request}\n"
            f"Rewritten instruction sentence (and nothing else):"
        )

        interpreted = ask_ollama(prompt)
        return interpreted

    def handle_request(self, raw_request: str) -> str:
        print(f"\n[Coordinator] Received request: {raw_request}")

        interpreted = self.interpret_request(raw_request)
        print(f"[Coordinator] Interpreted as: {interpreted}")

        plan = self.planner.create_plan(interpreted)
        print(f"[Coordinator] Plan created with {len(plan)} step(s):")
        for i, step in enumerate(plan, start=1):
            print(f"    {i}. {step}")

        results = self.executor.run_plan()
        print(f"[Coordinator] Execution finished.")

        review = self.reviewer.review_results(interpreted, plan, results)
        print(f"[Coordinator] Review complete.")

        self.memory.add_conversation_turn(raw_request, review)

        return review


#manual test
if __name__ == "__main__":
    from agents.memory import MemoryAgent
    from agents.planner import PlannerAgent
    from agents.executor import ExecutorAgent
    from agents.reviewer import ReviewerAgent

    memory = MemoryAgent()
    planner = PlannerAgent(memory)
    executor = ExecutorAgent(memory, docker_available=False)
    reviewer = ReviewerAgent()

    coordinator = CoordinatorAgent(planner, executor, reviewer, memory)

    test_request = "tell me something cool about the ocean"
    final_response = coordinator.handle_request(test_request)

    print("\nFinal response to user:")
    print(final_response)
