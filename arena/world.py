"""A simulated bank: customers, their payment history, and features computed in SQL."""
import random
import sqlite3
from pathlib import Path

import numpy as np

FEATURE_SQL = (Path(__file__).parent / "features.sql").read_text()
HISTORY_DAYS = 60
SKIP_FIRST = 15  # a customer's first payments have too little history to train on


class World:
    def __init__(self, customers=300, payments=120, seed=0):
        self.rng = random.Random(seed)
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.executescript("""
            CREATE TABLE payments (customer_id INTEGER, ts INTEGER, amount REAL, payee INTEGER);
            CREATE TABLE stream (stream_id INTEGER, ts INTEGER, amount REAL, payee INTEGER, is_attempt INTEGER);
        """)
        self.typical = {}  # customer id -> typical payment in dollars
        self.payees = {}   # customer id -> regular payees
        self._last_payee = 0
        for cid in range(customers):
            self._add_customer(cid, payments)
        self.db.execute("CREATE INDEX by_customer ON payments (customer_id, ts)")

    def _new_payee(self):
        self._last_payee += 1
        return self._last_payee

    def _add_customer(self, cid, count):
        r = self.rng
        typical = r.lognormvariate(3.7, 0.6)  # about $40
        usual_hour = r.uniform(10, 19)
        payees = [self._new_payee() for _ in range(r.randint(4, 9))]
        rows = []
        while len(rows) < count:
            ts = r.randrange(HISTORY_DAYS) * 1440 + int((r.gauss(usual_hour, 2.8) % 24) * 60)
            burst = r.randint(2, 4) if r.random() < 0.04 else 1  # a shopping trip
            for i in range(burst):
                amount = typical * r.lognormvariate(0, 0.55)
                if r.random() < 0.02:
                    amount *= r.uniform(3, 10)  # rent, flights: big but honest
                if r.random() < 0.06:
                    payee = self._new_payee()
                    if r.random() < 0.5:
                        payees.append(payee)
                    if r.random() < 0.3:  # honest repeat payments to someone new
                        for _ in range(r.randint(1, 3)):
                            later = ts + r.randint(5, 3000)
                            rows.append((cid, later, round(typical * r.lognormvariate(0, 0.55), 2), payee))
                else:
                    payee = r.choice(payees)
                rows.append((cid, ts + i * r.randint(3, 20), round(amount, 2), payee))
        self.typical[cid], self.payees[cid] = typical, payees
        self.db.executemany("INSERT INTO payments VALUES (?,?,?,?)", rows)

    def _query(self):
        a = np.array(self.db.execute(FEATURE_SQL).fetchall(), dtype=float)
        stream, attempt, n, amount, usual, hours_off, last_hour, day_spend, gap, new, age = a.T
        x = np.column_stack([
            np.log1p(amount), np.log(amount / usual), last_hour, np.log(day_spend / usual),
            np.log1p(gap), hours_off, new, np.log1p(age),
        ]).astype(np.float32)
        return x, stream.astype(int), attempt.astype(bool), n

    def normal_features(self, customers):
        self.db.execute("DELETE FROM stream")
        marks = ",".join("?" * len(customers))
        self.db.execute(f"INSERT INTO stream SELECT *, 0 FROM payments WHERE customer_id IN ({marks})",
                        list(customers))
        x, _, _, n = self._query()
        return x[n > SKIP_FIRST]

    def attempt_features(self, attempts):
        """attempts: [(customer_id, [(ts, amount, payee), ...])]. Returns one feature matrix per attempt."""
        self.db.execute("DELETE FROM stream")
        # the victim keeps spending normally while the theft happens
        self.db.executemany(
            "INSERT INTO stream SELECT ?, ts, amount, payee, 0 FROM payments "
            "WHERE customer_id = ? AND ts BETWEEN ? AND ?",
            [(i, cid, p[0][0] - 25 * 1440, p[-1][0]) for i, (cid, p) in enumerate(attempts)])
        self.db.executemany("INSERT INTO stream VALUES (?,?,?,?,1)",
                            [(i, *p) for i, (_, payments) in enumerate(attempts) for p in payments])
        x, _, is_attempt, _ = self._query()
        sizes = [len(payments) for _, payments in attempts]
        return np.split(x[is_attempt], np.cumsum(sizes)[:-1])
