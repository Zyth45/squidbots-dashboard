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


class RaidWeek(unittest.TestCase):
    def make(self, answers):
        v = vivant.Vivant.__new__(vivant.Vivant)
        v.ctx, v.dbc, v.raidsim, v.asked = Ctx(), None, (0, None), []

        def query(sql):
            v.asked.append(sql)
            for key, rows in answers.items():
                if key in sql:
                    return rows
            return []
        v.query = query
        return v

    def test_days_follow_the_module(self):
        # Monday 14/12/2026 and Sunday 20/12 share a raid week; Monday 21/12 starts the next one
        import time
        week = lambda y, m, d: vivant.sim_days(time.mktime((y, m, d, 12, 0, 0, 0, 0, -1)))[1]
        self.assertEqual(week(2026, 12, 14), week(2026, 12, 20))
        self.assertEqual(week(2026, 12, 21), week(2026, 12, 20) + 1)
        day = vivant.sim_days(time.mktime((2026, 12, 20, 21, 0, 0, 0, 0, -1)))[0]
        self.assertEqual(vivant.day_date(day), "2026-12-20")

    def test_counts_only(self):
        now = 1_800_000_000
        today = vivant.sim_days(now)[0]
        v = self.make({"guid > 0": [(409, 0, 12, today), (409, 1, 10, today), (309, 0, 10, today - 3), (229, 0, 4, today)],
                       "guid = 0": [(409, today), (309, today - 3)],
                       "coa_world_sim_daily": [(1, 40), (2, 25), (3, 9), (4, 1)]})
        out = v._raid_week(now)
        self.assertTrue(all("COUNT(*)" in q or "guid = 0" in q for q in v.asked))
        mc = [r for r in out["raids"] if r["map"] == 409][0]
        self.assertEqual((mc["alliance"], mc["horde"], mc["tonight"], mc["name"]), (12, 10, True, "Molten Core"))
        zg = [r for r in out["raids"] if r["map"] == 309][0]
        self.assertEqual((zg["alliance"], zg["horde"], zg["tonight"]), (10, 0, False))
        self.assertEqual(out["runs60"], {"1": 40, "2": 25, "3": 10})
        going = [r for r in out["raids"] if r["map"] == 229][0]   # still going: no raid row yet, its raiders say tonight
        self.assertEqual((going["alliance"], going["tonight"], going["last"]), (4, True, vivant.day_date(today)))
        self.assertNotIn("name", {k for r in out["raids"] for k in r} - {"name"})
        self.assertIs(v._raid_week(now + 10), out)   # read again after 5 min only

    def test_before_360(self):
        v = self.make({})
        v.query = lambda sql: (_ for _ in ()).throw(RuntimeError("no table"))
        self.assertIsNone(v._raid_week(1_800_000_000))


if __name__ == "__main__":
    unittest.main()
