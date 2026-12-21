import json
import os
import pymysql
from fastapi import HTTPException


def connect():
    return pymysql.connect(host=os.getenv("MYSQL_HOST","127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT","3306")), user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"], database=os.getenv("MYSQL_DATABASE","retail_agent"),
        charset="utf8mb4", connect_timeout=5, autocommit=False)


def initialize():
    with connect() as conn, conn.cursor() as cur:
        cur.execute("CREATE TABLE IF NOT EXISTS sessions (id CHAR(32) PRIMARY KEY, payload JSON NOT NULL) ENGINE=InnoDB")
        conn.commit()


def read_session(sid, cur, lock=False):
    cur.execute("SELECT payload FROM sessions WHERE id=%s" + (" FOR UPDATE" if lock else ""), (sid,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(404, "unknown session")
    return json.loads(row[0])


def save(sid, obj, cur):
    cur.execute("UPDATE sessions SET payload=%s WHERE id=%s", (json.dumps(obj), sid))



if __name__ == "__main__":
    initialize()
