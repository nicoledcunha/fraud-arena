"""Rounds of attacker against defender, for a fixed model and a retraining one."""
import random

import numpy as np

from .attacker import Attacker, money_stolen, plan, smash_and_grab
from .detector import Detector
from .world import World


class Arena:
    def __init__(self, seed=0, customers=300, generations=8):
        self.seed, self.generations, self.round = seed, generations, 0
        self.rng = random.Random(seed + 1)
        self.world = World(customers=customers, seed=seed)
        a, b = int(customers * 0.6), int(customers * 0.8)
        # separate customers for training, attacker practice/threshold, and testing
        self.train_ids, self.practice_ids, self.test_ids = list(range(a)), list(range(a, b)), list(range(b, customers))
        self.normal = self.world.normal_features(self.train_ids)
        self.normal_check = self.world.normal_features(self.practice_ids)
        self.normal_test = self.world.normal_features(self.test_ids)

        known = [smash_and_grab(self.rng) for _ in range(20)]
        self.known_fraud = self._features(self._plans(known, self.train_ids, 25))
        self.old_test = self._plans(known, self.test_ids, 10)
        base = self._train(self.known_fraud)
        self.sides = {name: {"detector": base, "attacker": Attacker(seed + 2), "fraud": self.known_fraud}
                      for name in ("fixed", "retraining")}
        self.start = self._measure(base, self.old_test)

    def _plans(self, tactics, ids, victims_each):
        return [plan(t, c, self.world.typical[c], self.rng)
                for t in tactics for c in self.rng.choices(ids, k=victims_each)]

    def _features(self, attempts):
        return np.vstack(self.world.attempt_features(attempts))

    def _train(self, fraud):
        return Detector(self.normal, self.normal_check, fraud, seed=self.seed)

    def _measure(self, detector, attempts):
        results = [(p, detector.blocks(x)) for (_, p), x in zip(attempts, self.world.attempt_features(attempts))]
        return {
            "caught": float(np.mean([b.any() for _, b in results])),
            "stolen": float(np.mean([money_stolen(p, b) for p, b in results])),
            "false_alarms": float(detector.blocks(self.normal_test).mean()),
        }

    def step(self):
        self.round += 1
        report = {"round": self.round}
        for name, side in self.sides.items():
            best = side["attacker"].evolve(self.world, side["detector"], self.practice_ids, self.generations)
            test = self._plans(best, self.test_ids, 10)
            result = self._measure(side["detector"], test)  # attacker has adapted, defender has not yet
            result["tactic"] = best[0]
            if name == "retraining":
                # victims report the theft, so the bank now has labelled examples
                reported = self._features(self._plans(best, self.train_ids, 25))
                side["fraud"] = np.vstack([side["fraud"], reported])
                side["detector"] = self._train(side["fraud"])
                after = self._measure(side["detector"], test)
                result.update(caught_after=after["caught"], stolen_after=after["stolen"],
                              false_alarms=after["false_alarms"],
                              old_fraud_caught=self._measure(side["detector"], self.old_test)["caught"])
            report[name] = result
        return report

    def score(self, customer, amount, hour, new_payee):
        payee = 10_000_000 if new_payee else self.world.payees[customer][0]
        ts = 50 * 1440 + int(hour * 60)
        detector = self.sides["retraining"]["detector"]
        x = self.world.attempt_features([(customer, [(ts, amount, payee)])])[0]
        return {"blocked": bool(detector.blocks(x)[0]), "risk": float(detector.risk(x)[0]),
                "threshold": detector.threshold}
