# Lab 03 · Memory and Conversations

Lab 03 adds recent conversation and persistent user memory to the local Ollama agent.

## Run

From the repository root, with Lab 02 already set up and Ollama running:

```bash
make lab-03-start
```

For first-time setup, run `make lab-03`. This runs Lab 02’s host checks and setup scripts, creates Lab 02’s virtual environment if needed, runs Lab 03’s offline checks, and starts the interactive agent. Use `exit`, `quit`, or Ctrl+C to end the session, or run `make lab-03-stop` from another terminal. Ollama stays available to the other labs.

The launcher also accepts `--question` for a single turn and `--quiet-tools` to hide tool events.

```bash
./labs/03_memory-and-chat/06-run-agent.sh --question "What is 245 * 37?"
```

Lab 03 uses the same default models as Labs 01 and 02, `qwen3:1.7b` for chat and `qwen3-embedding:0.6b` for retrieval. The runtime honors `OLLAMA_BASE_URL`, `LLM_MODEL`, and `EMBEDDING_MODEL`. Set `USER_MEMORY_FILE` to use a different memory JSON file.

## How the labs connect

| Context | Source | When the agent uses it |
| --- | --- | --- |
| Knowledge from Lab 01 | `shared/data/labs-0x-knowledge.txt`, through Lab 02’s `data/knowledge.txt` symlink and `storage/index.json` | Lab 03 runs Lab 02’s `search_knowledge_file` before answering ordinary chat turns. Lab 01 builds its own index from the same source. |
| Tools from Lab 02 | `labs/02_add-tool-calling/app.py` and `rag_engine.py` | Lab 03 uses their tool schemas, tool implementations, validation, model checks, and Ollama HTTP client. Lab 02 remains independently runnable. |
| Recent conversation | Last 12 completed user and assistant messages in RAM | Lab 03 sends them with the current question. Tool calls and tool results are available during the turn that produced them. |
| Saved memory | `shared/storage/user_memory.json`, through Lab 03’s `storage/user_memory.json` symlink | Lab 03 loads the latest 20 entries into each turn’s prompt. `/memory` lists all entries and their IDs. |

`memory_store.py` writes versioned JSON with an ID and UTC timestamps per entry. The memory file and its lock live in `shared/storage` and are ignored by Git. Writes lock and atomically replace the shared JSON file. Equivalent duplicate entries ignore capitalization and punctuation. A forget request matches an ID or a unique phrase from a saved entry. Use the ID from `/memory` if a phrase matches multiple entries.

Start a request with `Remember …` or `Forget …` to make the corresponding tool available to the model. Polite forms such as `Please remember …` also work. The Python app executes the tool and confirms successful changes from the saved record. The model can draw on the saved context every time it answers.

Ask `What is my name?` or `What is the sky colour in autumn?` directly. Lab 03 retrieves relevant excerpts before asking Ollama for a reply. The terminal shows `[tool] search_knowledge_file (automatic)` with the search result. Questions explicitly asking what you said in chat use the conversation history.

## Try the workflow

1. Say `I am studying Kubernetes networking today.` Then ask `What did I say I am studying today?`.
2. Run `/history`, then `/new`, then `/history` again. Ask the same question to see how clearing chat affects recall.
3. Say `Remember that I prefer practical examples when learning technical topics.` Look for `[tool] remember_user_memory`. Run `/memory` to see the entry.
4. Exit and start again. Run `/history` to see the empty chat. Ask `How do I prefer technical topics to be explained?` and look for the saved preference in the answer.
5. Ask `Where does Val work and what is Val’s job?`. The repository fixture gives GQ2 and quantum computing architect.
6. Ask `What is 245 * 37?` and `What time is it in Asia/Kolkata?`. Look for the calculator result `9065` and the time tool’s `+05:30` offset.
7. Say `Forget that I prefer practical examples when learning technical topics.` Check `/memory` again. If the preference came up in the current conversation, `/new` clears it from recent chat too.

| Command | Effect |
| --- | --- |
| `/history` | Display the recent chat window. |
| `/new` | Clear recent chat. |
| `/memory` | Display saved entries and IDs. |
| `/memory-clear` | Delete all saved entries. |
| `/help` | Display available commands. |

## Verify

```bash
make lab-03-verify
make lab-03-verify-live
```

`lab-03-verify` runs deterministic tests of history, JSON persistence, clearing and forgetting, and the link to the earlier labs. `lab-03-verify-live` also runs two real CLI processes against Ollama with a temporary memory file. It checks chat context, recall after restart, RAG, calculation, time, and deletion. The live checks depend on the selected model’s tool routing and wording.
