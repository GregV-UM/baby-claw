#entry point, run with python main.py
from agents.memory import MemoryAgent
from agents.planner import PlannerAgent
from agents.executor import ExecutorAgent
from agents.reviewer import ReviewerAgent
from agents.coordinator import CoordinatorAgent


def check_docker_available() -> bool:
    #asked once at startup, work/sensitive use opts into containment
    answer = input(
        "Is this a work device, or will you be giving Baby Claw access "
        "to sensitive data? (y/n): "
    ).strip().lower()
    return answer == "y"


def main():
    print("=" * 50)
    print(" Baby Claw - Lightweight Local Multi-Agent System")
    print("=" * 50)

    docker_available = check_docker_available()
    if docker_available:
        print("High-risk actions will run inside Docker containers.")
        #actual docker setup/check happens in executor.py
    else:
        print("Running in lightweight mode (no Docker). "
              "High-risk actions will run directly.")

    memory = MemoryAgent()
    planner = PlannerAgent(memory)
    executor = ExecutorAgent(memory, docker_available=docker_available)
    reviewer = ReviewerAgent()
    coordinator = CoordinatorAgent(planner, executor, reviewer, memory)

    print("\nBaby Claw is ready. Type a request, or 'quit' to exit.\n")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit"):
            print("Goodbye!")
            break
        if not user_input:
            continue

        response = coordinator.handle_request(user_input)
        print(f"\nBaby Claw: {response}\n")


if __name__ == "__main__":
    main()
