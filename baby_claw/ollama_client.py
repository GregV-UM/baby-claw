#shared helper so every agent talks to ollama through one place
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "qwen2.5:3b"


def ask_ollama(prompt: str, model: str = DEFAULT_MODEL) -> str:
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False  #full response not a stream of chunks
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=120)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Could not connect to Ollama. Is it installed and running? "
            "Try running 'ollama run qwen2.5:3b' in a terminal first."
        )

    data = response.json()
    return data.get("response", "").strip()


#manual check that ollama is reachable
if __name__ == "__main__":
    test_prompt = "Say hello in one short sentence."
    print("Sending test prompt to Ollama...")
    reply = ask_ollama(test_prompt)
    print("Ollama replied:", reply)
