import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import Agent, HISTORY_MESSAGES, LAB_DIR, lab02
from memory_store import MemoryStore


def assistant(content):
    return {"role": "assistant", "content": content}


def tool_call(name, **arguments):
    return {"role": "assistant", "tool_calls": [{"function": {"name": name, "arguments": arguments}}]}


class MemoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.store = MemoryStore(Path(directory.name) / "storage" / "user_memory.json")
        self.agent = Agent(self.store, show_tool_events=False)
        index = patch.object(lab02, "ensure_fresh_index", return_value={})
        retrieval = patch.object(lab02, "retrieve_relevant_chunks", return_value=[])
        index.start()
        retrieval.start()
        self.addCleanup(index.stop)
        self.addCleanup(retrieval.stop)

    def test_window_and_command_clear(self):
        with patch.object(self.agent, "call_ollama", return_value=assistant("Okay.")) as chat:
            for turn in range(7):
                self.agent.ask(f"Note {turn}")
            self.agent.ask("What's the most recent note?")
        messages = chat.call_args.args[0]
        self.assertEqual(len(self.agent.history), HISTORY_MESSAGES)
        self.assertNotIn("Note 0", [message["content"] for message in messages])
        self.assertIn("Note 6", [message["content"] for message in messages])
        self.assertFalse(self.store.path.exists())
        self.store.remember("The user prefers examples.")
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.agent.command("/history")
            self.agent.command("/new")
            self.agent.command("/memory")
            self.agent.command("/memory-clear")
        self.assertIn("Note 6", output.getvalue())
        self.assertIn("The user prefers examples.", output.getvalue())
        self.assertFalse(self.agent.history)
        self.assertEqual(self.store.load(), [])

    def test_save_reload_and_forget(self):
        preference = "The user prefers practical examples."
        with patch.object(self.agent, "call_ollama", return_value=tool_call("remember_user_memory", memory=preference)):
            self.assertEqual(self.agent.ask("Remember that I prefer practical examples."), f"Saved persistent memory: {preference}")
        entry, = json.loads(self.store.path.read_text())["memories"]
        self.assertEqual(entry["memory"], preference)
        self.assertEqual(self.store.remember("the user prefers practical examples")["id"], entry["id"])

        restarted = Agent(MemoryStore(self.store.path), show_tool_events=False)
        self.assertFalse(restarted.history)
        self.assertIn(preference, restarted.build_system_prompt())
        with patch.object(restarted, "call_ollama", return_value=tool_call("forget_user_memory", query=entry["id"])):
            self.assertEqual(restarted.ask("Forget that I prefer practical examples."), f"Forgot persistent memory: {preference}")
        self.assertNotIn(preference, restarted.build_system_prompt())

    def test_model_cannot_claim_it_saved_without_a_tool_call(self):
        with patch.object(self.agent, "call_ollama", return_value=assistant("Saved.")):
            with self.assertRaisesRegex(RuntimeError, "No memory change was made"):
                self.agent.ask("Remember that I prefer practical examples.")
        self.assertFalse(self.store.path.exists())

    def test_ordinary_chat_cannot_write_memory(self):
        with patch.object(self.agent, "call_ollama", side_effect=[
            tool_call("remember_user_memory", memory="The user studies networking."), assistant("Okay."),
        ]) as chat:
            self.agent.ask("I am studying networking.")
        self.assertNotIn("remember_user_memory", [item["function"]["name"] for item in chat.call_args.args[1]])
        messages = chat.call_args.args[0]
        self.assertFalse(json.loads(messages[3]["content"])["ok"])
        self.assertFalse(self.store.path.exists())

    def test_ambiguous_or_corrupt_memory_is_preserved(self):
        self.store.remember("The user prefers practical examples.")
        self.store.remember("The user prefers short examples.")
        with self.assertRaisesRegex(ValueError, "Multiple matches"):
            self.store.forget("examples")
        self.assertEqual(len(self.store.load()), 2)
        self.store.path.write_text("{")
        with self.assertRaisesRegex(ValueError, "Invalid memory JSON"):
            self.store.remember("The user prefers diagrams.")
        self.assertEqual(self.store.path.read_text(), "{")

    def test_memory_symlink_survives_atomic_writes(self):
        alias = self.store.path.parent.parent / "lab_memory.json"
        alias.symlink_to(self.store.path)
        via_link = MemoryStore(alias)
        entry = via_link.remember("The user prefers practical examples.")
        self.assertTrue(alias.is_symlink())
        self.assertEqual(self.store.load(), [entry])
        self.assertTrue(self.store.path.with_suffix(".json.lock").is_file())
        self.assertFalse(alias.with_suffix(".json.lock").exists())
        self.store.forget(entry["id"])
        self.assertEqual(via_link.load(), [])
        self.assertTrue(alias.is_symlink())

    def test_lab01_source_and_lab02_tools_are_reused(self):
        lab01_knowledge = LAB_DIR.parent / "01_local-llm-with-rag" / "data" / "knowledge.txt"
        self.assertEqual(lab01_knowledge.resolve(strict=True), lab02.DATA_FILE.resolve(strict=True))
        result = self.agent.execute_tool("calculator", {"expression": "245 * 37"}, None)
        self.assertEqual(result["data"]["result"], 9065)
        result = self.agent.execute_tool("current_time", {"timezone": "Asia/Kolkata"}, None)
        self.assertTrue(result["data"]["iso8601"].endswith("+05:30"))
        with patch.object(lab02, "ensure_fresh_index", return_value={}) as index, patch.object(
            lab02, "retrieve_relevant_chunks", return_value=[{"id": 0, "text": "Test fact", "score": 1.0}],
        ):
            result = self.agent.execute_tool("search_knowledge_file", {"query": "Find a fact"}, None)
        index.assert_called_once_with()
        self.assertEqual(result["data"]["matches"][0]["text"], "Test fact")

    def test_local_knowledge_is_available_before_model_requests_a_tool(self):
        question = "what is my name?"
        with patch.object(
            lab02, "retrieve_relevant_chunks", return_value=[{"id": 0, "text": "My name is Val.", "score": 0.23}],
        ) as retrieve, patch.object(self.agent, "call_ollama", return_value=assistant("Your name is Val.")) as chat:
            self.assertEqual(self.agent.ask(question), "Your name is Val.")
        retrieve.assert_called_once_with(question, {})
        chat.assert_called_once()
        self.assertIn("My name is Val.", chat.call_args.args[0][0]["content"])

    def test_explicit_chat_recall_does_not_search_local_knowledge(self):
        with patch.object(self.agent, "search_context") as search, patch.object(
            self.agent, "call_ollama", return_value=assistant("You haven't mentioned it."),
        ) as chat:
            self.agent.ask("What did I say I am studying today?")
        search.assert_not_called()
        self.assertEqual(chat.call_args.args[1], [])


if __name__ == "__main__":
    unittest.main()
