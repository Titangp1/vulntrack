from flask import Flask, jsonify

from config import Config

monSite = Flask(__name__)
monSite.config.from_object(Config)


@monSite.route("/health")
def sante():
    return jsonify({"statut": "ok"})


if __name__ == "__main__":
    monSite.run(host="127.0.0.1", port=5000)
