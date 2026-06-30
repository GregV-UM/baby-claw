# Baby Claw

A lightweight, local, multi-agent AI system built for the Baby Claw assignment.
Baby Claw runs entirely on your own machine using [Ollama](https://ollama.com)
to power a small language model, with no cloud API keys required.

## What Baby Claw Does

You type a request (e.g. "tell me something interesting about space"), and
Baby Claw works through it using five cooperating agents:

1. **Coordinator Agent** — receives your request, interprets it clearly
   (using recent conversation history as context for follow-up requests),
   and returns the final response.
2. **Planner Agent** — breaks the request into a clear sequence of steps.
3. **Memory Agent** — stores the current task's plan and step results, and
   also keeps a running conversation history for the session, so follow-up
   requests like "now save that as a poem" are understood correctly.
4. **Executor Agent** — carries out each step. Every step is classified as
   low-risk (e.g. reading, answering, searching — runs directly) or
   high-risk (e.g. writing/saving — anything not clearly recognised as
   low-risk is treated as high-risk by default, following a "default deny"
   safety principle).
5. **Reviewer Agent** — checks the final results against your original
   request before responding, catching anything incomplete or incorrect.

This design was based on a comparative study of three existing lightweight
agent systems (NanoBot, NanoClaw, PicoClaw — see the Part 1 report) and
specifically addresses three weaknesses identified in those systems
(see the Part 2 report): unsafe tool execution, heavy installation
requirements, and the lack of a dedicated planning step.

## Safety Design

Baby Claw uses two independent, layered safety mechanisms for high-risk
actions:

1. **Sandboxed workspace folder** — any real file read/write is restricted
   to a single folder (`baby_claw_workspace`), created automatically in the
   project directory. Baby Claw can never read or write files anywhere else
   on your system, regardless of whether Docker is available.
2. **Docker containment (optional)** — if the user indicates a high-risk
   use case at startup (e.g. a work device or sensitive data), high-risk
   actions are additionally verified inside a Docker container, the
   strongest layer of containment. This has been tested and confirmed
   working: verified using `docker ps` while the system was running, which
   showed a real `python:3.11-slim` container being created and
   automatically removed for each high-risk step.

If Docker is not available, high-risk actions still run safely within the
sandboxed workspace folder, but the user is asked to explicitly confirm
each individual high-risk action before it proceeds — rather than relying
on a single blanket "yes" given once at startup.

Only steps that genuinely intend to produce a saved file (matching
keywords like "write", "save", "create", or "make") result in an actual
file being written. Steps that are high-risk but don't involve saving
anything (an unusual or unrecognised action) are still answered directly,
without unnecessarily creating a file.

## Project Structure

```
baby_claw/
├── main.py              # entry point — run this to start Baby Claw
├── ollama_client.py      # shared helper for talking to the local LLM
├── requirements.txt      # Python dependencies
├── README.md             # this file
├── baby_claw_workspace/  # created automatically — sandboxed file storage
└── agents/
    ├── __init__.py
    ├── coordinator.py     # Coordinator Agent
    ├── planner.py         # Planner Agent
    ├── memory.py          # Memory Agent
    ├── executor.py        # Executor Agent
    └── reviewer.py        # Reviewer Agent
```

## How to Run Baby Claw

### 1. Install Ollama and a model

Download and install Ollama from [ollama.com](https://ollama.com), then pull
a small model:

```
ollama pull qwen2.5:3b
```

(If you have more available RAM, `qwen2.5:7b` will give better quality
responses — 3b is recommended for machines with around 8GB RAM.)

### 2. Install Python dependencies

From inside the `baby_claw` folder:

```
pip install -r requirements.txt
```

### 3. (Optional) Install Docker

If you want high-risk actions to run with full container isolation, install
[Docker Desktop](https://www.docker.com/products/docker-desktop/) and make
sure it is running before starting Baby Claw. Docker is not required —
Baby Claw works without it, using the sandboxed workspace folder and
per-action user confirmation instead.

### 4. Run Baby Claw

```
python main.py
```

You'll be asked one question at startup — whether this is a work device or
involves sensitive data. Answer honestly:

- **"y"** — Baby Claw will expect Docker to be available, and will route
  high-risk actions through containerised execution.
- **"n"** — Baby Claw runs in lightweight mode; high-risk actions run
  directly within the sandboxed workspace folder, with per-action
  confirmation requested before each one.

After that, just type requests in plain English. Baby Claw remembers the
conversation within the session, so you can refer back to earlier
requests. Type `quit` to exit.

## Example Session

```
You: Tell me a fact about the moon
Baby Claw: The Moon is Earth's only natural satellite...

You: Now write that as a short poem and save it
  This action will write a real file with no container protection.
  Proceed? (y/n): y
Baby Claw: [a short poem about the moon, saved to baby_claw_workspace/]
```
