import numpy as np

from app import create_app
from arena.attacker import money_stolen
from arena.world import World

NEW_PAYEE = 6  # column number of the new_payee feature


def test_features_do_not_see_the_future():
    world = World(customers=3, seed=1)
    first = (40 * 1440, 50.0, 999999)
    later = (41 * 1440, 900.0, 999999)
    alone, = world.attempt_features([(0, [first])])
    followed, = world.attempt_features([(0, [first, later])])
    assert np.allclose(alone[0], followed[0])


def test_payee_is_only_new_once():
    world = World(customers=3, seed=1)
    x, = world.attempt_features([(0, [(40 * 1440, 50.0, 999999), (40 * 1440 + 5, 50.0, 999999)])])
    assert x[0, NEW_PAYEE] == 1 and x[1, NEW_PAYEE] == 0


def test_account_freezes_after_first_block():
    payments = [(1, 10.0, 7), (2, 20.0, 7), (3, 30.0, 7)]
    assert money_stolen(payments, [False, True, False]) == 10.0


def test_round_and_scoring_api():
    client = create_app(customers=60, generations=1).test_client()
    report = client.post("/api/round", json={}).get_json()
    assert report["round"] == 1 and 0 <= report["retraining"]["caught"] <= 1
    good = {"customer_id": 1, "amount": 40, "hour": 13, "new_payee": False}
    assert client.post("/api/score", json=good).status_code == 200
    assert client.post("/api/score", json={"amount": -5}).status_code == 400
    assert client.post("/api/score", data="x").status_code == 415
