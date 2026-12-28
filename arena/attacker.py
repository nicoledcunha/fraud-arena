"""The attacker bot. It only learns whether a payment was blocked, never how the model works."""
import math
import random

WARMUPS = [0, 1, 3, 7, 14]  # days between a tiny "test" payment and the theft


def _log_uniform(r, low, high):
    return math.exp(r.uniform(math.log(low), math.log(high)))


def random_tactic(r):
    return {"size": _log_uniform(r, 0.3, 30), "count": r.randint(1, 8), "gap": _log_uniform(r, 1, 1440),
            "hour": r.uniform(0, 24), "warmup": r.choice(WARMUPS)}


def smash_and_grab(r):
    """The kind of fraud the bank has already seen: large, fast, at night."""
    return {"size": r.uniform(6, 30), "count": r.randint(2, 6), "gap": r.uniform(1, 10),
            "hour": r.uniform(0, 5), "warmup": 0}


def mutate(t, r):
    return {
        "size": min(30, max(0.3, t["size"] * math.exp(r.gauss(0, 0.3)))),
        "count": min(8, max(1, t["count"] + r.choice([-1, 0, 0, 1]))),
        "gap": min(1440, max(1, t["gap"] * math.exp(r.gauss(0, 0.6)))),
        "hour": (t["hour"] + r.gauss(0, 2)) % 24,
        "warmup": r.choice(WARMUPS) if r.random() < 0.2 else t["warmup"],
    }


def plan(tactic, customer, typical, r):
    """Turn a tactic into dated payments from one victim to a brand-new account."""
    payee = 10_000_000 + r.randrange(10**9)
    start = r.randrange(35, 50) * 1440 + int(tactic["hour"] * 60)  # inside the 60 days of history
    payments = []
    if tactic["warmup"]:
        payments.append((start - tactic["warmup"] * 1440, round(r.uniform(1, 5), 2), payee))
    for i in range(tactic["count"]):
        amount = round(typical * tactic["size"] * r.uniform(0.9, 1.1), 2)
        payments.append((start + int(i * tactic["gap"]), amount, payee))
    return customer, payments


def money_stolen(payments, blocked):
    """Money that got through before the first block froze the account."""
    total = 0.0
    for (_, amount, _), stop in zip(payments, blocked):
        if stop:
            break
        total += amount
    return total


class Attacker:
    """Evolutionary search: keep the tactics that steal most, then vary them."""

    def __init__(self, seed, size=60):
        self.rng = random.Random(seed)
        self.tactics = [random_tactic(self.rng) for _ in range(size)]

    def evolve(self, world, detector, victims, generations):
        size, keep = len(self.tactics), len(self.tactics) // 5
        for _ in range(generations):
            targets = self.rng.sample(victims, 5)
            attempts = [plan(t, c, world.typical[c], self.rng) for t in self.tactics for c in targets]
            scores = [money_stolen(p, detector.blocks(x))
                      for (_, p), x in zip(attempts, world.attempt_features(attempts))]
            totals = [sum(scores[i * 5:i * 5 + 5]) for i in range(size)]
            best = [self.tactics[i] for i in sorted(range(size), key=totals.__getitem__, reverse=True)[:keep]]
            newcomers = [random_tactic(self.rng) for _ in range(keep // 2)]
            children = [mutate(self.rng.choice(best), self.rng) for _ in range(size - keep - len(newcomers))]
            self.tactics = best + children + newcomers
        return best
