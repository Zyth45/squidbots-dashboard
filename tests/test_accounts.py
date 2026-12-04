"""A new account from the GM page (webapp/accounts.py): what is refused, and what reaches the server."""
import os
import secrets
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from webapp import access, accounts  # noqa: E402


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.now, self.rows, self.lines = 1000.0, {"PRIS": {"level": 0}}, []
        self.accounts = accounts.Accounts(self.query, lambda: ["COA\_BOT%", "COABOT%", "local", "AHBOT%"], clock=lambda: self.now)

    def query(self, sql):
        if sql.startswith("SELECT id"):
            name = sql.split("username = '")[1][:-1]
            return [[str(list(self.rows).index(name))]] if name in self.rows else []
        row = list(self.rows.values())[int(sql.rsplit("id = ", 1)[1])]
        if sql.startswith("UPDATE"):
            row["salt"], row["verifier"] = sql.split("0x")[1][:64], sql.split("0x")[2][:64]
            return []
        return [[row["salt"].upper(), row["verifier"].upper()]] if "HEX(salt)" in sql else [[str(row["level"])]]

    def console(self, line):
        self.lines.append(line)
        words = line.split()
        if words[1] == "create":
            self.rows[words[2]] = {"level": 0}
        else:
            self.rows[words[3]]["level"] = int(words[4])
        return "ok"

    def make(self, name="Nouveau1", password="Vague2026", level=0, **more):
        salt = secrets.token_bytes(32)
        v = access.verifier(name.upper(), password.upper(), salt)
        body = dict({"name": name, "salt": salt.hex(), "verifier": access.number(v), "level": level}, **more)
        return self.accounts.create("acore_auth", self.console, body) + (salt, v)

    def test_the_server_keeps_what_the_page_sent(self):
        ok, what, _answer, salt, v = self.make(level=2)
        self.assertTrue(ok)
        self.assertEqual(what, "account create NOUVEAU1 (Game master)")
        self.assertEqual(self.rows["NOUVEAU1"], {"level": 2, "salt": salt.hex(), "verifier": v.to_bytes(32, "little").hex()})
        self.assertEqual(self.lines[1], "account set gmlevel NOUVEAU1 2 -1")

    def test_refused(self):
        for more in ({"name": "ab"}, {"name": "a b c"}, {"name": "x' OR 1=1"}, {"name": "coabot12"}, {"name": "LOCAL"}, {"name": "pris"},
                     {"name": "Nouveau1", "password": "nouveau1"}, {"password": ""}, {"level": 4}, {"level": "2"}, {"level": True},
                     {"salt": "00"}, {"verifier": "0" * 64}, {"verifier": "f" * 64}):
            self.assertFalse(self.make(**more)[0], more)
        self.assertEqual(self.lines, [])

    def test_only_the_bots_names_are_beginnings(self):
        self.assertTrue(self.make("Localier")[0])

    def test_ten_an_hour(self):
        self.assertTrue(all(self.make("Compte%d" % i)[0] for i in range(10)))
        self.assertFalse(self.make("Compte10")[0])
        self.now += 3601
        self.assertTrue(self.make("Compte10")[0])

    def test_who_may(self):
        gate = access.Access(self.query, lambda: ())
        for level, asked, allowed in ((2, 0, False), (3, 0, True), (3, 2, True), (3, 3, False), (3, None, False)):
            body = {"action": "newaccount", "level": asked}
            if allowed:
                gate.check(("CHEF", level, 2), {}, 1, body)
            else:
                self.assertRaises(access.Refused, gate.check, ("CHEF", level, 2), {}, 1, body)
        self.assertEqual(access.levels({"accounts": 2})["accounts"], 3)


if __name__ == "__main__":
    unittest.main()
