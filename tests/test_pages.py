"""What each page carries: View as and this machine's tools never reach the public site or the shared page."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import squidbots  # noqa: E402


def page(files):
    text = files["index.html"]
    return text.decode("utf-8") if isinstance(text, bytes) else text


class PagesTest(unittest.TestCase):
    def test_view_as_stays_on_this_machine(self):
        for files in (squidbots.public_files(), squidbots.shared_files()):
            self.assertNotIn("viewas", page(files))
            self.assertNotIn("static/viewas.js", files)

    def test_public_site_has_no_staff_group(self):
        text = page(squidbots.public_files())
        for group in ('data-group="moderator"', 'data-group="gm"', 'data-group="admin"', 'href="#armory"'):
            self.assertNotIn(group, text)

    def test_shared_page_groups_start_hidden(self):
        text = page(squidbots.shared_files())
        for level in ("1", "2", "3"):
            self.assertRegex(text, r'class="nav-group"[^>]*data-level="%s"[^>]*hidden' % level)

    def test_shared_page_builds_from_crlf_files(self):
        """The Builder, 05/12: the package ships the files in CRLF, and the shared page was not built from them."""
        import shutil
        import tempfile
        here = tempfile.mkdtemp()
        source = os.path.dirname(squidbots.__file__)
        shutil.copytree(os.path.join(source, "static"), os.path.join(here, "static"))
        shutil.copy(os.path.join(source, "index.html"), here)
        for name in ["index.html"] + ["static/" + n for n in os.listdir(os.path.join(here, "static")) if n.endswith((".js", ".css"))]:
            path = os.path.join(here, *name.split("/"))
            body = open(path, "rb").read().replace(b"\r\n", b"\n")
            with open(path, "wb") as out:
                out.write(body.replace(b"\n", b"\r\n"))
        old_here, old_shared = squidbots.HERE, dict(squidbots._SHARED)
        try:
            squidbots.HERE = here
            squidbots._SHARED.update(key=None, files=None)
            text = page(squidbots.shared_files())
        finally:
            squidbots.HERE = old_here
            squidbots._SHARED.clear()
            squidbots._SHARED.update(old_shared)
            shutil.rmtree(here, ignore_errors=True)
        self.assertIn('data-group="gm"', text.replace("\r\n", "\n"))

    def test_shared_scripts_call_nothing_the_shared_page_lacks(self):
        """Minds was empty on the shared page (05/12): it called botLangShown, a private part of dashboard.js."""
        import re
        files = squidbots.shared_files()
        full = open(os.path.join(os.path.dirname(squidbots.__file__), "static", "dashboard.js"), encoding="utf-8").read()
        declared = re.compile(r"^(?:async\s+)?(?:function\s+(\w+)|(?:const|let|var)\s+(\w+))", re.M)
        names = lambda text: {a or b for a, b in declared.findall(text)}  # noqa: E731
        shared = "".join(v.decode("utf-8") for k, v in files.items() if k.endswith(".js"))
        missing = names(full) - names(shared)
        shared = re.sub(r'typeof \w+ === "function"\)( \w+\()?', "", shared)    # a call guarded by its typeof is fine
        self.assertEqual(sorted(n for n in missing if re.search(r"\b%s\b" % n, shared)), [])

    def test_chat_link_only_on_this_machine(self):
        """Most talkative moved to Living world (the user, 05/12): no Chat link where there is no live feed."""
        for files in (squidbots.public_files(), squidbots.shared_files()):
            self.assertNotIn('href="#chat"', page(files))
            self.assertNotIn('id="chat"', page(files))          # Living world draws it now
        self.assertIn('href="#armory"', page(squidbots.shared_files()))
        self.assertIn('id="chat"', squidbots.shared_files()["static/vivant.js"].decode("utf-8"))

    def test_armory_tops_for_a_visitor(self):
        from webapp import access
        bot = {"name": "B", "bot": True, "level": 60, "class": "C", "zone": "Z", "value": 70}
        player = {"name": "P", "bot": False, "level": 60, "class": "C", "online": True, "hours": 9, "value": 80}
        top = {"at": 1, "every": 600, "unit": "points", "itemLevel": {"all": [player, bot], "players": [player], "bots": [bot]},
               "achievements": {"all": [player], "players": [player], "bots": []}}
        seen = access.public_armory(top)
        self.assertEqual([c["name"] for c in seen["achievements"]["all"]], ["P"])   # the user, 05/12: visitors see them
        self.assertEqual([c["name"] for c in seen["itemLevel"]["all"]], ["P", "B"])
        self.assertNotIn("hours", seen["itemLevel"]["all"][0])     # a player's time played stays private
        hidden = access.public_armory(top, players=False)
        self.assertEqual([c["name"] for c in hidden["itemLevel"]["all"]], ["B"])
        self.assertEqual(hidden["itemLevel"]["players"], [])
        self.assertEqual(hidden["achievements"]["all"], [])          # players hidden: their achievements too


if __name__ == "__main__":
    unittest.main()
