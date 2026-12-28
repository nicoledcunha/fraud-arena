# Fraud Arena

An attacker bot learns to steal from simulated bank accounts while a PyTorch detector tries to stop it.
Who wins when the fraudster keeps changing tactics?

![Money stolen per round](docs/results.svg)

## How it works
1. **Simulated bank** (`arena/world.py`): 300 customers with their own habits, stored in SQLite.
2. **SQL features** (`arena/features.sql`): window functions compare each payment with that customer's past.
3. **Detector** (`arena/detector.py`): a small neural network, tuned to block about 1% of honest payments.
4. **Attacker** (`arena/attacker.py`): an evolutionary search over amount, timing, number of payments and
   "test payment first". It only sees whether a payment was blocked.
5. **Arena** (`arena/game.py`): one detector stays fixed, another retrains on reported theft after each round.

## Results
Simulated data. Average of 5 random worlds, rounds 2 to 8 (round 1 is the same for both defenders).

Known night-time fraud caught at the start: 100%

Against an attacker that has just adapted to the defender:

| Defender | Attacks blocked at least once | Stolen per victim | Honest payments blocked |
|---|---|---|---|
| Never retrained | 20% | $10,480 | 1.1% |
| Retrained every round | 48% | $412 | 1.1% |

Retrained model, on the tactics it has just learned: 90% caught.
Retrained model, on the original fraud: 100% caught.

Retraining sharply reduced the money lost, but small, slow payments often still got through.

## Run it
Needs Python 3.10 or newer.

    bash run.sh              # dashboard at http://127.0.0.1:5000
    bash run.sh test
    bash run.sh experiment   # rebuilds results.md

Windows PowerShell:

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python app.py

## API
`POST /api/score` with JSON `{"customer_id": 1, "amount": 900, "hour": 3, "new_payee": true}`
returns the risk score and whether the payment would be blocked.

## Limitations
- All data comes from my own simulator, so this says nothing about accuracy at a real bank.
- The fixed detector has only seen one kind of fraud, which makes it an easy opponent.
- The attacker is limited to 8 payments of at most 30x the victim's usual amount.
- Retraining assumes every theft is reported immediately and labelled correctly.
- Local demo only, not production software.
