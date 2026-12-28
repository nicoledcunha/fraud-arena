"""Live dashboard and a small JSON API."""
import threading

from flask import Flask, jsonify, render_template, request

from arena.game import Arena


def create_app(**arena_options):
    app = Flask(__name__)
    lock = threading.Lock()  # one round at a time
    state = {"arena": None, "history": []}

    def arena():
        if state["arena"] is None:
            state["arena"] = Arena(**arena_options)
        return state["arena"]

    @app.before_request
    def json_only():
        # other websites cannot send JSON here without permission, so this blocks forged form posts
        if request.method == "POST" and not request.is_json:
            return jsonify(error="send JSON"), 415

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/api/history")
    def history():
        return jsonify(state["history"])

    @app.post("/api/round")
    def play_round():
        with lock:
            report = arena().step()
            state["history"].append(report)
        return jsonify(report)

    @app.post("/api/reset")
    def reset():
        with lock:
            state["arena"], state["history"] = None, []
        return jsonify(ok=True)

    @app.post("/api/score")
    def score():
        data = request.get_json(silent=True)
        try:
            customer, amount, hour = int(data["customer_id"]), float(data["amount"]), float(data["hour"])
            new_payee = data["new_payee"]
            valid = 0 < amount <= 1_000_000 and 0 <= hour < 24 and isinstance(new_payee, bool)
        except (KeyError, TypeError, ValueError):
            valid = False
        if not valid:
            return jsonify(error="need customer_id, amount > 0, hour 0-23 and new_payee true/false"), 400
        with lock:
            if customer not in arena().world.typical:
                return jsonify(error="unknown customer"), 404
            return jsonify(arena().score(customer, amount, hour, new_payee))

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000)
