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


if __name__ == "__main__":
    unittest.main()
