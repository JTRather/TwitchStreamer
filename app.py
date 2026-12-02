"""Twitch Streamer — a simple game picker for your next stream.

This small app uses ideas from the Python 4600 notes:

    Week 2   variables and f-strings
    Week 3   if / elif / else
    Week 4   for loops
    Week 5   lists, dictionaries, and sets
    Week 6   functions
    Week 8   classes
    Week 10  pandas and CSV files
    Week 11  requests and a public web API

Run it with:
    streamlit run app.py
"""

from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests
import streamlit as st

# ------------------------------------------------------------------ page setup
st.set_page_config(
    page_title="Twitch Streamer",
    page_icon="🎮",
    layout="wide",
)

# A few small style rules make the pictures and numbers look nicer.
st.markdown(
    """
    <style>
    .block-container { padding-top: 1.5rem; max-width: 1200px; }
    img { border-radius: 14px; }
    div[data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 10px 14px;
        border-radius: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DATA_FILE = Path(__file__).with_name("steam_games.csv")
LIVE_PLAYERS_URL = (
    "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
)
COVER_URL = "https://cdn.cloudflare.steamstatic.com/steam/apps/{}/header.jpg"
STEAM_APP_URL = "https://store.steampowered.com/app/{}"


# ------------------------------------------------------------------ functions
def clean_name(name):
    """Remove trademark symbols that can look messy on the page."""
    return (
        str(name)
        .replace("®", "")
        .replace("™", "")
        .replace("©", "")
        .replace("�", "")
        .strip()
    )


def format_number(value):
    """Shorten big numbers so the metric cards do not get cut off."""
    value = int(value)
    if value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,}"


def get_genres(df):
    """Collect every genre into one sorted list for the sidebar."""
    genres = set()
    for text in df["genres"].dropna():
        for genre in text.split(","):
            genres.add(genre.strip())
    return ["All genres"] + sorted(genres)


def weights_for(focus):
    """Choose the scoring weights from the sidebar choice."""
    if focus == "Popular right now":
        return {
            "popularity": 0.60,
            "rating": 0.20,
            "staying": 0.10,
            "fresh": 0.10,
        }
    elif focus == "Highly rated":
        return {
            "popularity": 0.15,
            "rating": 0.65,
            "staying": 0.10,
            "fresh": 0.10,
        }
    elif focus == "Long playtime":
        return {
            "popularity": 0.15,
            "rating": 0.15,
            "staying": 0.60,
            "fresh": 0.10,
        }
    else:
        return {
            "popularity": 0.35,
            "rating": 0.35,
            "staying": 0.20,
            "fresh": 0.10,
        }


@st.cache_data(ttl=120)
def get_live_players(appid):
    """Week 11 API example: ask Steam how many people are playing now.

    The five API steps:
        1. Find the URL and parameters.
        2. Send the request with requests.get().
        3. Check that the status code is 200.
        4. Convert the response to Python with response.json().
        5. Pull out the player count.
    """
    try:
        response = requests.get(
            LIVE_PLAYERS_URL,
            params={"appid": appid},
            timeout=10,
        )
        if response.status_code == 200:
            data = response.json()
            return data["response"]["player_count"]
    except Exception:
        # If the internet or the API is down, just show no number.
        return None
    return None


def by_score(game):
    """Used by sorted() to put the highest match score first."""
    return game.match_score


# ------------------------------------------------------------------ the class
class Game:
    """One row from the Steam table, plus the score we give it."""

    def __init__(self, row):
        self.appid = int(row["appid"])
        self.name = clean_name(row["name"])
        self.genres = row["genres"]
        self.year = int(row["release_year"])
        self.price = float(row["price"])
        self.peak = int(row["peak_ccu"])
        self.rating = float(row["pct_pos_total"])
        self.playtime = float(row["avg_playtime_hours"])
        self.description = str(row["short_description"])
        self.developer = str(row["developers"])
        self.cover = COVER_URL.format(self.appid)
        self.store_url = STEAM_APP_URL.format(self.appid)
        self.twitch_url = "https://www.twitch.tv/search?term=" + quote(self.name)
        self.match_score = 0.0

    def match(self, weights):
        """Turn four signals into one score from 0 to 100."""
        popularity = min(self.peak / 1_000_000, 1) * 100
        staying = min(self.playtime / 100, 1) * 100
        fresh = min(max((self.year - 2015) / 10, 0), 1) * 100

        score = (
            popularity * weights["popularity"]
            + self.rating * weights["rating"]
            + staying * weights["staying"]
            + fresh * weights["fresh"]
        )
        return round(score, 1)

    def price_label(self):
        """Show 'Free' instead of $0.00."""
        if self.price == 0:
            return "Free"
        return f"${self.price:.2f}"


def pick_games(df, genre, max_price, focus, count):
    """Filter the table, score every game, and return the best ones."""
    rows = df[df["price"] <= max_price]

    if genre != "All genres":
        rows = rows[rows["genres"].str.contains(genre, regex=False, na=False)]

    # Games without playtime data cannot get a fair score.
    rows = rows[rows["avg_playtime_hours"] > 0]

    weights = weights_for(focus)
    ranked = []

    for _, row in rows.iterrows():
        game = Game(row)
        game.match_score = game.match(weights)
        ranked.append(game)

    ranked.sort(key=by_score, reverse=True)
    return ranked[:count]


# ------------------------------------------------------------------ load data
@st.cache_data
def load_games():
    """Week 10: read a CSV file into a DataFrame."""
    return pd.read_csv(DATA_FILE)


df = load_games()
genres = get_genres(df)
price_max = int(round(df["price"].max()))


# ------------------------------------------------------------------ sidebar
st.sidebar.header("🎛️ Make it yours")
genre = st.sidebar.selectbox("Genre", genres)
max_price = st.sidebar.slider("Maximum price", 0, price_max, price_max, format="$%d")
focus = st.sidebar.selectbox(
    "What matters most?",
    ["Balanced", "Popular right now", "Highly rated", "Long playtime"],
)
count = st.sidebar.slider("How many picks?", 3, 9, 6)
show_live = st.sidebar.checkbox("Show live Steam players (top pick)", value=True)

st.sidebar.divider()
st.sidebar.caption("Steam data: March 2025 snapshot")
st.sidebar.caption("Live player counts refresh every 2 minutes.")


# ------------------------------------------------------------------ title
st.title("🎮 Twitch Streamer")
st.write(
    "Find a Steam game for your next Twitch or YouTube stream. "
    "Choose a genre, set a budget, and let the data pick."
)
st.caption(
    "A small Streamlit app built with pandas, functions, a class, and a public web API."
)
st.divider()


# ------------------------------------------------------------------ pick games
top_picks = pick_games(df, genre, max_price, focus, count)

if not top_picks:
    st.warning("No games match those filters. Try a higher price or another genre.")
    st.stop()

top_game = top_picks[0]


# ------------------------------------------------------------------ top pick
st.header("🏆 Tonight's pick")

with st.container(border=True):
    image_column, info_column = st.columns([1, 1.25], gap="large")

    with image_column:
        st.image(top_game.cover, width="stretch")
        st.link_button("Open in Steam", top_game.store_url, width="stretch")
        st.link_button("Find on Twitch", top_game.twitch_url, width="stretch")

    with info_column:
        st.subheader(top_game.name)
        st.caption(
            f"{top_game.genres} · {top_game.year} · {top_game.developer}"
        )

        description = top_game.description
        if len(description) > 300:
            description = description[:300].rstrip() + "..."
        st.write(description)

        metric_columns = st.columns(3)
        with metric_columns[0]:
            st.metric("Peak players", format_number(top_game.peak))
        with metric_columns[1]:
            st.metric("Positive reviews", f"{top_game.rating:.0f}%")
        with metric_columns[2]:
            st.metric("Average playtime", f"{top_game.playtime:.1f} h")

        st.progress(
            min(top_game.match_score / 100, 1.0),
            text=f"Match score: {top_game.match_score:.0f}/100",
        )

        if show_live:
            live_count = get_live_players(top_game.appid)
            if live_count is None:
                st.caption("Live player count is not available right now.")
            else:
                st.metric("Playing on Steam right now", format_number(live_count))


# ------------------------------------------------------------------ more picks
rest = top_picks[1:]

if rest:
    st.header("🎁 More good choices")
    columns = st.columns(3, gap="medium")

    for index, game in enumerate(rest):
        with columns[index % 3]:
            with st.container(border=True):
                st.image(game.cover, width="stretch")
                st.subheader(game.name)
                st.caption(f"{game.genres} · {game.year}")

                st.write(f"👥 **{format_number(game.peak)}** peak players")
                st.write(f"👍 **{game.rating:.0f}%** positive reviews")
                st.write(f"⏱️ **{game.playtime:.0f}** hours average")
                st.write(f"💵 **{game.price_label()}**")

                st.progress(
                    min(game.match_score / 100, 1.0),
                    text=f"Match score: {game.match_score:.0f}/100",
                )

                st.markdown(
                    f"[Open in Steam]({game.store_url}) · "
                    f"[Find on Twitch]({game.twitch_url})"
                )


# ------------------------------------------------------------------ chart
st.header("📊 Compare the picks")

chart_data = pd.DataFrame(
    {"Peak players": [game.peak for game in top_picks]},
    index=[game.name for game in top_picks],
)
st.bar_chart(
    chart_data,
    horizontal=True,
    sort=False,
    color="#A970FF",
    height=320,
)
st.caption(
    "Peak concurrent players from the Steam snapshot. "
    "Longer bars mean a bigger audience."
)


# ------------------------------------------------------------------ table
st.header("🔎 Explore the picks")

table = pd.DataFrame(
    {
        "Game": [game.name for game in top_picks],
        "Genre": [game.genres for game in top_picks],
        "Year": [game.year for game in top_picks],
        "Peak players": [game.peak for game in top_picks],
        "Positive %": [round(game.rating) for game in top_picks],
        "Avg hours": [round(game.playtime, 1) for game in top_picks],
        "Price": [game.price_label() for game in top_picks],
        "Match score": [game.match_score for game in top_picks],
    }
)

st.dataframe(table, hide_index=True, width="stretch", height=280)

st.download_button(
    "⬇️ Download these picks as a CSV",
    data=table.to_csv(index=False),
    file_name="twitch_streamer_picks.csv",
    mime="text/csv",
)


# ------------------------------------------------------------------ notes
with st.expander("🧠 How the score works"):
    st.write("Every game gets a score out of 100. The score blends four signals:")
    st.markdown(
        """
        | Signal | What it measures |
        |---|---|
        | Popularity | Peak concurrent players on Steam |
        | Rating | Percent of positive reviews |
        | Staying power | Average hours played |
        | Freshness | How recently the game came out |
        """
    )
    st.write(
        "The **What matters most?** choice changes the weights. "
        "For example, *Popular right now* gives popularity 60% of the score."
    )
    st.caption(
        "Games without playtime data are skipped. The CSV is a March 2025 snapshot."
    )

with st.expander("🌐 Where the data comes from"):
    st.markdown(
        """
        - **Game data:** `steam_games.csv` (1,000 Steam games, March 2025 snapshot).
        - **Cover pictures:** Steam's public image CDN.
        - **Live players:** Steam's public `GetNumberOfCurrentPlayers` API (no key).
        - **Twitch link:** opens a Twitch search for the game.
        """
    )

st.divider()
st.caption(
    "Twitch Streamer · a simple class project · "
    "not affiliated with Steam or Twitch."
)
