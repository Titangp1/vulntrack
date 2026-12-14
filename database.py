import os
import sqlite3


def get_db(chemin):
    db = sqlite3.connect(chemin)
    db.row_factory = sqlite3.Row
    return db


def creer_tables(chemin):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    db = get_db(chemin)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS vulns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre VARCHAR(100) NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            gravite VARCHAR(10) NOT NULL
                CHECK (gravite IN ('faible', 'moyenne', 'haute', 'critique')),
            cible VARCHAR(100) NOT NULL,
            statut VARCHAR(10) NOT NULL DEFAULT 'ouverte'
                CHECK (statut IN ('ouverte', 'en_cours', 'corrigee'))
        )
        """
    )
    db.commit()
    db.close()
