"""The Loot tab's simulated finds: dungeon runs ("dungeonsim") and, from CoA Bots 3.6.0, the evening raids ("raidsim")."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from webapp import vivant  # noqa: E402


class Ctx:
    db = {"characters": "c", "world": "w", "auth": "a"}
    bot_like = "RNDBOT%"


class SimulatedLoot(unittest.TestCase):
    def make(self, rows):
        v = vivant.Vivant.__new__(vivant.Vivant)
        v.ctx, v.dbc, v.simloot, v.asked = Ctx(), None, (0, []), []
        v.query = lambda sql: v.asked.append(sql) or rows
        return v

    def test_raid_and_dungeon_finds(self):
        v = self.make([(1000, "Bot1", 1, 60, "Sword", 17076, 4, 70, 409, "raidsim"),
                       (900, "Bot2", 2, 60, "Ring", 1234, 3, 60, 33, "dungeonsim")])
        rows = v._simulated_loot(10_000)
        self.assertIn("o.source IN ('dungeonsim', 'raidsim')", v.asked[0])
        by = {r["bot"]: r for r in rows}
        self.assertEqual((by["Bot1"]["where"], by["Bot1"]["kind"], by["Bot1"]["map"]), ("raid", "raid", 409))
        self.assertEqual((by["Bot2"]["where"], by["Bot2"]["kind"]), ("dungeon", "dungeon"))
        self.assertTrue(all(r["sim"] for r in rows))

    def test_no_table(self):
        v = self.make([])
        v.query = lambda sql: (_ for _ in ()).throw(RuntimeError("no table"))
        self.assertEqual(v._simulated_loot(10_000), [])


if __name__ == "__main__":
    unittest.main()
