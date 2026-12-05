"""Exercise the CLI in two real processes while keeping smoke-test memory separate."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


LAB_DIR = Path(__file__).resolve().parents[1]


def session(memory_file, *turns):
    process = subprocess.run(
        [str(LAB_DIR / "06-run-agent.sh")],
        env={**os.environ, "USER_MEMORY_FILE": str(memory_file)},
        input="\n".join([*turns, "exit", ""]),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    print(process.stdout, end="")
    if process.returncode or re.search(r"^(?:You: )?Error:", process.stdout, flags=re.MULTILINE):
        raise RuntimeError("Live Lab 03 session failed.")
    return process.stdout


def require(condition, description):
    if not condition:
        raise RuntimeError(f"Live check failed: {description}")


def answers(output):
    return re.findall(r"^.*?Agent: (.*)$", output, flags=re.MULTILINE)


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "user_memory.json"
        output = session(
            path,
            "I am studying Kubernetes networking today.",
            "What did I say I am studying today?",
            "/history",
            "/new",
            "/history",
            "What did I say I am studying today?",
            "Remember that I prefer practical examples when learning technical topics.",
            "/memory",
        )
        replies = answers(output)
        require(len(replies) == 4 and "kubernetes networking" in replies[1].lower(), "short-term follow-up")
        require("Short-term conversation history:\n(empty)" in output, "/new clears conversation")
        require("kubernetes networking" not in replies[2].lower(), "cleared topic no longer recalled")
        require("[tool] remember_user_memory" in output, "remember tool selected")
        require(
            path.exists() and "practical examples" in json.loads(path.read_text())["memories"][0]["memory"].lower(),
            "preference saved to disk",
        )
        output = session(
            path,
            "/history",
            "How do I prefer technical topics to be explained?",
            "/new",
            "what is the sky colour in autumn?",
            "what is my name?",
            "Where does Val work and what is Val's job?",
            "/new",
            "What is 245 * 37?",
            "/new",
            "What time is it in Asia/Kolkata?",
            "/new",
            "Forget that I prefer practical examples when learning technical topics.",
            "/memory",
        )
        require("Short-term conversation history:\n(empty)" in output, "empty history after restart")
        replies = answers(output)
        require(len(replies) == 7, "all questions received answers after restart")
        require("practical examples" in replies[0].lower(), "saved preference recalled after restart")
        require("opal" in replies[1].lower(), "autumn sky colour comes from the knowledge file")
        require(re.search(r"\bVal\b", replies[2], re.IGNORECASE), "user name comes from the knowledge file")
        require("[tool] search_knowledge_file (automatic)" in output and "GQ2" in replies[3], "shared RAG knowledge")
        require("[tool] calculator" in output and "9065" in replies[4].replace(",", ""), "calculator")
        require("[tool] current_time" in output and "+05:30" in output, "Asia/Kolkata timezone")
        require(
            "[tool] forget_user_memory" in output
            and replies[6].startswith("Forgot persistent memory:")
            and json.loads(path.read_text())["memories"] == [],
            "forget tool",
        )
        print("Live checks passed for chat, restart, RAG, calculator, time, and forgetting.")


if __name__ == "__main__":
    main()
