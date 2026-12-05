"""The live chat (moderators) and the server's logs (administrators), the user's wish of 05/12."""
import os
import shutil
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import squidbots  # noqa: E402
from webapp import access  # noqa: E402

CHAT = [
    "2026-12-05 10:00:00 Player Ana says (language 7): hello all",
    "2026-12-05 10:00:01 Player Bob Bot says in guild: Just accepted a quest",
    "2026-12-05 10:00:02 Player Ana whisper Carl: a secret",
    "2026-12-05 10:00:03 Player Bob Bot tells channel General - Elwynn Forest: anyone?",
]


class ZonesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def write(self, name, lines):
        with open(os.path.join(self.dir, name), "w", encoding="utf-8", newline="\r\n") as out:
            out.write("\n".join(lines) + "\n")

    def test_players_only_and_whispers(self):
        self.write("Chat.log", CHAT)
        path = os.path.join(self.dir, "Chat.log")
        every = squidbots.chat_feed(path=path, private=True)["lines"]
        self.assertEqual([line["speaker"] for line in every], ["Bob Bot", "Ana", "Bob Bot", "Ana"])
        self.assertEqual(every[2]["kind"], "guild")                       # "says in guild": the bots' own guild lines
        players = squidbots.chat_feed(path=path, hide={"Bob Bot"}, private=True)["lines"]
        self.assertEqual([line["text"] for line in players], ["a secret", "hello all"])
        answer = squidbots.chat_feed(path=path, private=False)
        self.assertNotIn("whisper", [line["kind"] for line in answer["lines"]])
        self.assertFalse(answer["whispers"])

    def test_whispers_level(self):
        self.assertEqual(access.levels({})["whispers"], 3)
        self.assertEqual(access.levels({"whispers": 1})["whispers"], 1)
        self.assertEqual(access.levels({"whispers": 0})["whispers"], 3)

    def test_server_logs(self):
        self.write("Server.log", ["start", "ERROR: no map 881", "Loaded 10 items", "WARN: slow"])
        self.write("Errors.log", ["x"])
        with open(os.path.join(self.dir, "notes.txt"), "w") as out:
            out.write("not a log")
        ctx = types.SimpleNamespace(realm=types.SimpleNamespace(logs=self.dir))
        out = squidbots.server_logs(ctx, {})
        self.assertEqual([f["name"] for f in out["files"]], ["Errors.log", "Server.log"])
        self.assertEqual((out["file"], out["lines"]), ("Server.log", ["WARN: slow", "Loaded 10 items", "ERROR: no map 881", "start"]))
        self.assertEqual(squidbots.server_logs(ctx, {"only": ["bad"]})["lines"], ["WARN: slow", "ERROR: no map 881"])
        self.assertEqual(squidbots.server_logs(ctx, {"q": ["items"], "limit": ["5"]})["lines"], ["Loaded 10 items"])
        for name in ("../Server.log", "notes.txt", os.path.join(self.dir, "Server.log"), "C:/Windows/win.ini"):
            self.assertEqual(squidbots.server_logs(ctx, {"file": [name]})["lines"], [], name)    # only the listed names

    def test_shared_routes(self):
        self.assertEqual(squidbots.SharedHandler.GET["/api/chat"], (1, "chat"))
        self.assertEqual(squidbots.SharedHandler.GET["/api/serverlogs"], (3, "server_logs"))
        page = squidbots.shared_files()["index.html"].decode("utf-8")
        self.assertIn('href="#livechat"', page)


if __name__ == "__main__":
    unittest.main()
