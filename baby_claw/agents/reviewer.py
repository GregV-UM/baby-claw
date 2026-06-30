#final check, compares executor results against the request before replying
from ollama_client import ask_ollama


class ReviewerAgent:
    def review_results(self, interpreted_request: str, plan: list, results: dict) -> str:
        #readable summary gives ollama full context for its judgement
        steps_summary = ""
        for i, step in enumerate(plan, start=1):
            result = results.get(i, "(no result)")
            steps_summary += f"Step {i}: {step}\nResult: {result}\n\n"

        prompt = f"""You are reviewing whether a task was completed
correctly.

Original request: {interpreted_request}

Steps taken and their results:
{steps_summary}

Write a short, friendly final response for the user that summarises
what was done and presents the result clearly. If something seems
incomplete or incorrect, mention that briefly.
"""
        final_response = ask_ollama(prompt)
        return final_response


#manual test
if __name__ == "__main__":
    reviewer = ReviewerAgent()

    test_plan = ["Find an interesting fact about dolphins", "Summarise it in one sentence"]
    test_results = {
        1: "Dolphins can recognise themselves in mirrors, showing self-awareness.",
        2: "Dolphins are self-aware animals, shown by mirror recognition."
    }

    response = reviewer.review_results(
        "tell me something cool about dolphins",
        test_plan,
        test_results
    )
    print("Final response:")
    print(response)
