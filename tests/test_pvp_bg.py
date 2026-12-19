"""Battlegrounds of the PvP page: every type the core writes in pvpstats_battlegrounds has its line and its objectives."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools"))
import pvp_build  # noqa: E402


def joueur(gagne, race, kb, attr):
    return {"gagne": gagne, "race": race, "classe": "Warrior", "kb": kb, "morts": 1, "attr": attr, "guid": 1}


class BattlegroundTypes(unittest.TestCase):
    def test_akhen_is_a_capture_the_flag_like_warsong(self):
        self.assertEqual(pvp_build.BG_TYPES[836], "akhen")
        self.assertEqual(pvp_build.BG_OBJECTIFS["akhen"], pvp_build.BG_OBJECTIFS["warsong"])

    def test_trial_types(self):
        self.assertEqual(pvp_build.BG_TYPES[35], "warsong_hiver")
        self.assertEqual(pvp_build.BG_TYPES[7], "oeil")
        self.assertEqual(pvp_build.BG_OBJECTIFS["oeil"], [("captures", 1)])

    def test_keys_are_vocabulary(self):
        for cle in pvp_build.BG_TYPES.values():
            self.assertRegex(cle, r"^[a-z0-9_]+$")
            self.assertIn(cle, pvp_build.BG_OBJECTIFS)

    def test_akhen_game_counts_flags_per_side(self):
        # one Akhen game won by the Alliance (winner_faction 1): attr_1 flags captured, attr_2 flags returned
        parties = [(10, 1, 836, "2026-12-19 22:00:00")]
        joueurs = {10: [joueur(True, 1, 4, [2, 1, 0, 0, 0]), joueur(True, 3, 1, [1, 0, 0, 0, 0]),
                        joueur(False, 2, 3, [0, 2, 0, 0, 0])]}
        b = pvp_build.bilan_bg(parties, joueurs, "akhen")
        self.assertEqual(b["parties"], 1)
        self.assertEqual(b["coups_fatals"], {"alliance": 5, "horde": 3})
        obj = {o["cle"]: o for o in b["objectifs"]}
        self.assertEqual((obj["captures"]["alliance"], obj["captures"]["horde"]), (3, 0))
        self.assertEqual((obj["drapeaux_rendus"]["alliance"], obj["drapeaux_rendus"]["horde"]), (1, 2))

    def test_zero_game_line(self):
        b = pvp_build.bilan_bg([], {}, "akhen")
        self.assertEqual(b["parties"], 0)
        self.assertEqual([o["total"] for o in b["objectifs"]], [0, 0])

    def test_page_has_a_line_and_both_labels_for_each_type(self):
        with open(os.path.join(HERE, "static", "dashboard.js"), encoding="utf-8") as f:
            js = f.read()
        lignes = re.search(r"const bgRows = \[([^\]]*)\]", js).group(1)
        for cle in pvp_build.BG_TYPES.values():
            self.assertIn('"%s"' % cle, lignes)
            self.assertEqual(len(re.findall(r"\b%s: \"" % cle, js)), 2, cle)   # English and French


if __name__ == "__main__":
    unittest.main()
