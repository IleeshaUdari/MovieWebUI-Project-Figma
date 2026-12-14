import os
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "movies.db")

app = FastAPI(title="CineVerse Movie Web API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS movies (
            movie_id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genre TEXT NOT NULL,
            release_year INTEGER NOT NULL,
            rating REAL NOT NULL,
            duration TEXT NOT NULL,
            director TEXT NOT NULL,
            synopsis TEXT NOT NULL,
            poster_url TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER UNIQUE NOT NULL
        );
        CREATE TABLE IF NOT EXISTS reviews (
            review_id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER NOT NULL,
            reviewer TEXT NOT NULL,
            rating REAL NOT NULL,
            comment TEXT NOT NULL
        );
        """
    )

    if cur.execute("SELECT COUNT(*) FROM movies").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO movies (title, genre, release_year, rating, duration, director, synopsis, poster_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                ("Interstellar", "Sci-Fi", 2014, 8.7, "2h 49m", "Christopher Nolan", "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.", "https://image.tmdb.org/t/p/w500/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg"),
                ("Inception", "Sci-Fi", 2010, 8.8, "2h 28m", "Christopher Nolan", "A thief who steals corporate secrets through dream-sharing technology is given the inverse task of planting an idea.", "https://image.tmdb.org/t/p/w500/9gk7adHYeDvHkCSEqAvQNLV5Uge.jpg"),
                ("The Dark Knight", "Action", 2008, 9.0, "2h 32m", "Christopher Nolan", "When the menace known as the Joker wreaks havoc on Gotham, Batman must accept one of the greatest psychological tests.", "https://image.tmdb.org/t/p/w500/qJ2tW6WMUDux911r6m7haRef0WH.jpg"),
                ("Dune: Part Two", "Sci-Fi", 2024, 8.6, "2h 46m", "Denis Villeneuve", "Paul Atreides unites with Chani and the Fremen while on a warpath of revenge against the conspirators.", "https://image.tmdb.org/t/p/w500/1pdfLvkbY9ohJlCjQH2CZjjYVvJ.jpg"),
                ("Oppenheimer", "Drama", 2023, 8.4, "3h 00m", "Christopher Nolan", "The story of American scientist J. Robert Oppenheimer and his role in the development of the atomic bomb.", "https://image.tmdb.org/t/p/w500/8Gxv8gSFCU0XGDykEGv7zR1n2ua.jpg"),
                ("Spider-Man: Across the Spider-Verse", "Animation", 2023, 8.6, "2h 20m", "Joaquim Dos Santos", "Miles Morales catapults across the Multiverse, where he encounters a team of Spider-People.", "https://image.tmdb.org/t/p/w500/8Vt6mWEReuy4Of61Lnj5Xj704m8.jpg"),
            ],
        )
    conn.commit()
    conn.close()


init_db()


class MovieIn(BaseModel):
    title: str = Field(..., min_length=1)
    genre: str
    release_year: int = Field(..., ge=1900, le=2030)
    rating: float = Field(..., ge=0.0, le=10.0)
    duration: str
    director: str
    synopsis: str
    poster_url: str = "https://image.tmdb.org/t/p/w500/gEU2QniE6E77NI6lCU6MxlNBvIx.jpg"


class ReviewIn(BaseModel):
    reviewer: str = Field(..., min_length=1)
    rating: float = Field(..., ge=1.0, le=10.0)
    comment: str = Field(..., min_length=1)


@app.get("/health")
def health():
    return {"status": "ok", "service": "CineVerse Movie Web API"}


@app.get("/movies")
def get_movies():
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM movies ORDER BY rating DESC").fetchall()]
    conn.close()
    return rows


@app.post("/movies", status_code=201)
def create_movie(payload: MovieIn):
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO movies (title, genre, release_year, rating, duration, director, synopsis, poster_url) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (payload.title, payload.genre, payload.release_year, payload.rating, payload.duration, payload.director, payload.synopsis, payload.poster_url),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return {"movie_id": new_id, **payload.model_dump()}


@app.get("/watchlist")
def get_watchlist():
    conn = get_conn()
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT m.* FROM watchlist w JOIN movies m ON w.movie_id = m.movie_id ORDER BY w.id DESC"
        ).fetchall()
    ]
    conn.close()
    return rows


@app.post("/watchlist/{movie_id}", status_code=201)
def add_watchlist(movie_id: int):
    conn = get_conn()
    try:
        conn.execute("INSERT INTO watchlist (movie_id) VALUES (?)", (movie_id,))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()
    return {"added": True}


@app.delete("/watchlist/{movie_id}")
def remove_watchlist(movie_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM watchlist WHERE movie_id = ?", (movie_id,))
    conn.commit()
    conn.close()
    return {"removed": True}


@app.get("/movies/{movie_id}/reviews")
def get_reviews(movie_id: int):
    conn = get_conn()
    rows = [dict(r) for r in conn.execute("SELECT * FROM reviews WHERE movie_id = ? ORDER BY review_id DESC", (movie_id,)).fetchall()]
    conn.close()
    return rows


@app.post("/movies/{movie_id}/reviews", status_code=201)
def add_review(movie_id: int, payload: ReviewIn):
    conn = get_conn()
    conn.execute(
        "INSERT INTO reviews (movie_id, reviewer, rating, comment) VALUES (?, ?, ?, ?)",
        (movie_id, payload.reviewer, payload.rating, payload.comment),
    )
    conn.commit()
    conn.close()
    return payload.model_dump()
