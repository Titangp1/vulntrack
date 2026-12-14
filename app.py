from flask import Flask, jsonify

from config import Config
from database import creer_tables

monSite = Flask(__name__)
monSite.config.from_object(Config)


@monSite.route("/health")
def sante():
    return jsonify({"statut": "ok"})


creer_tables(monSite.config["DATABASE"])

if __name__ == "__main__":
    monSite.run(host="127.0.0.1", port=5000)
