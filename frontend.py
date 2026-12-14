import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API_BASE_URL = "http://127.0.0.1:8005"

st.set_page_config(
    page_title="CineVerse | Movie Web UI",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .hero-banner {
        background: linear-gradient(135deg, #09090b 0%, #581c87 55%, #9333ea 100%);
        padding: 1.8rem 2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 25px -5px rgba(147, 51, 234, 0.35);
    }
    .hero-banner h1 { margin: 0; font-size: 2rem; font-weight: 700; }
    .hero-banner p { margin: 0.4rem 0 0 0; color: #f3e8ff; font-size: 0.98rem; }

    .movie-card {
        background: rgba(24, 24, 27, 0.6);
        border: 1px solid rgba(168, 85, 247, 0.25);
        border-radius: 14px;
        padding: 0.9rem;
        margin-bottom: 1rem;
    }
    .badge {
        display: inline-block;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        background: rgba(168, 85, 247, 0.2);
        color: #d8b4fe;
        border: 1px solid rgba(168, 85, 247, 0.4);
    }
    .rating-pill {
        display: inline-block;
        padding: 0.18rem 0.6rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        background: rgba(250, 204, 21, 0.18);
        color: #fde047;
        border: 1px solid rgba(250, 204, 21, 0.4);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def api_get(endpoint: str):
    try:
        r = requests.get(f"{API_BASE_URL}{endpoint}", timeout=4)
        return (r.json(), None) if r.status_code == 200 else (None, "Error")
    except requests.exceptions.RequestException as e:
        return None, str(e)


def api_post(endpoint: str, payload: dict = None):
    try:
        r = requests.post(f"{API_BASE_URL}{endpoint}", json=payload, timeout=4)
        return (r.json(), None) if r.status_code in (200, 201) else (None, "Error")
    except requests.exceptions.RequestException as e:
        return None, str(e)


def api_delete(endpoint: str):
    try:
        r = requests.delete(f"{API_BASE_URL}{endpoint}", timeout=4)
        return (r.json(), None) if r.status_code == 200 else (None, "Error")
    except requests.exceptions.RequestException as e:
        return None, str(e)


with st.sidebar:
    st.markdown("## 🎬 CineVerse")
    st.caption("Figma MovieWebUI → Live App")
    health, health_err = api_get("/health")
    if health:
        st.success("● API Connected (Port 8005)")
    else:
        st.error("● API Offline")
    st.divider()
    page = st.radio(
        "Navigation",
        [
            "🍿 Discover Movies",
            "⭐ My Watchlist",
            "📊 Cinema Analytics",
            "➕ Add Movie",
        ],
        label_visibility="collapsed",
    )

st.markdown(
    """
    <div class="hero-banner">
        <h1>🎬 CineVerse — Movie Discovery & Streaming UI</h1>
        <p>Interactive Figma-Inspired Movie Hub • Live Watchlist • Audience Reviews & Analytics</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if health_err:
    st.warning("FastAPI backend is offline. Start it with `uvicorn api:app --port 8005`.")
    st.stop()

movies, _ = api_get("/movies")
watchlist, _ = api_get("/watchlist")
movies = movies or []
watchlist = watchlist or []
watchlist_ids = {m["movie_id"] for m in watchlist}


if page == "🍿 Discover Movies":
    c1, c2 = st.columns([2, 1])
    search = c1.text_input("🔍 Search movies or directors...", placeholder="e.g. Interstellar, Nolan...")
    genres = ["All"] + sorted(list({m["genre"] for m in movies}))
    sel_genre = c2.selectbox("🎭 Genre", genres)

    filtered = [
        m
        for m in movies
        if (sel_genre == "All" or m["genre"] == sel_genre)
        and (not search or search.lower() in m["title"].lower() or search.lower() in m["director"].lower())
    ]

    cols = st.columns(3)
    for i, m in enumerate(filtered):
        with cols[i % 3]:
            st.image(m["poster_url"], use_container_width=True)
            st.markdown(
                f"""
                <div class="movie-card">
                    <span class="badge">{m['genre']}</span>
                    <span class="rating-pill">⭐ {m['rating']}</span>
                    <h4 style="margin:0.5rem 0 0.2rem 0;">{m['title']} ({m['release_year']})</h4>
                    <p style="color:#94a3b8; font-size:0.85rem; margin:0 0 0.4rem 0;">🎬 {m['director']} • ⏱️ {m['duration']}</p>
                    <p style="font-size:0.85rem; color:#cbd5e1;">{m['synopsis'][:110]}...</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if m["movie_id"] in watchlist_ids:
                if st.button("✓ In Watchlist", key=f"rem_{m['movie_id']}", use_container_width=True):
                    api_delete(f"/watchlist/{m['movie_id']}")
                    st.rerun()
            else:
                if st.button("+ Add to Watchlist", key=f"add_{m['movie_id']}", type="primary", use_container_width=True):
                    api_post(f"/watchlist/{m['movie_id']}")
                    st.rerun()

    st.divider()
    st.subheader("💬 Audience Reviews")
    if movies:
        rev_movie_id = st.selectbox(
            "Select Movie to View/Add Reviews",
            options=[m["movie_id"] for m in movies],
            format_func=lambda mid: next((m["title"] for m in movies if m["movie_id"] == mid), str(mid)),
        )
        revs, _ = api_get(f"/movies/{rev_movie_id}/reviews")
        rc1, rc2 = st.columns([1.3, 1])
        with rc1:
            if revs:
                for rv in revs:
                    st.info(f"**{rv['reviewer']}** (⭐ {rv['rating']}/10): {rv['comment']}")
            else:
                st.caption("No reviews yet. Be the first to review!")
        with rc2:
            with st.form("add_rev", clear_on_submit=True):
                r_name = st.text_input("Your Name")
                r_score = st.slider("Rating", 1.0, 10.0, 8.5, 0.5)
                r_text = st.text_area("Comment")
                if st.form_submit_button("Post Review", type="primary", use_container_width=True):
                    api_post(f"/movies/{rev_movie_id}/reviews", {"reviewer": r_name, "rating": r_score, "comment": r_text})
                    st.success("Review posted!")
                    st.rerun()


elif page == "⭐ My Watchlist":
    st.subheader(f"⭐ Saved Movies ({len(watchlist)})")
    if not watchlist:
        st.info("Your watchlist is empty. Add movies from the Discover page!")
    else:
        cols = st.columns(3)
        for i, m in enumerate(watchlist):
            with cols[i % 3]:
                st.image(m["poster_url"], use_container_width=True)
                st.markdown(f"**{m['title']}** ({m['release_year']}) — ⭐ {m['rating']}")
                if st.button("🗑️ Remove", key=f"wl_rem_{m['movie_id']}", use_container_width=True):
                    api_delete(f"/watchlist/{m['movie_id']}")
                    st.rerun()


elif page == "📊 Cinema Analytics":
    if movies:
        df = pd.DataFrame(movies)
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("🎭 Movies by Genre")
            counts = df["genre"].value_counts().reset_index()
            counts.columns = ["Genre", "Count"]
            fig = px.pie(counts, names="Genre", values="Count", hole=0.45)
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            st.subheader("⭐ Top Rated Movies")
            fig2 = px.bar(df, x="title", y="rating", color="genre")
            fig2.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig2, use_container_width=True)


elif page == "➕ Add Movie":
    with st.form("add_movie_form", clear_on_submit=True):
        st.subheader("🎬 Add New Movie to Catalog")
        c1, c2 = st.columns(2)
        m_title = c1.text_input("Movie Title *", placeholder="Avatar: The Way of Water")
        m_genre = c2.selectbox("Genre", ["Sci-Fi", "Action", "Drama", "Thriller", "Animation", "Comedy"])
        c3, c4, c5 = st.columns(3)
        m_year = c3.number_input("Release Year", min_value=1900, max_value=2030, value=2024)
        m_rating = c4.number_input("Rating", min_value=0.0, max_value=10.0, value=8.0, step=0.1)
        m_dur = c5.text_input("Duration", value="2h 15m")
        m_dir = st.text_input("Director", placeholder="James Cameron")
        m_syn = st.text_area("Synopsis")
        m_img = st.text_input("Poster URL", value="https://image.tmdb.org/t/p/w500/t6HIqrRAclMCA60NsSmeqe9RmNV.jpg")
        if st.form_submit_button("Add Movie", type="primary", use_container_width=True):
            api_post("/movies", {"title": m_title, "genre": m_genre, "release_year": int(m_year), "rating": float(m_rating), "duration": m_dur, "director": m_dir, "synopsis": m_syn, "poster_url": m_img})
            st.success("Movie added!")
            st.rerun()
