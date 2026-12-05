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
