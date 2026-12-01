"""StreamPick web app (Streamlit version of the MIST 4600 notebook).

My app helps Twitch and YouTube creators decide which Steam game to stream next by
ranking games based on concurrent players, average playtime, release date, and player ratings.

The Twitch keys are read from Streamlit secrets (TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET),
never typed into the code.
"""

import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="StreamPick", page_icon="🎮", layout="wide")

SEARCH_URL = "https://api.twitch.tv/helix/search/categories"
STREAMS_URL = "https://api.twitch.tv/helix/streams"


# ---------------------------------------------------------------- scoring functions
def crowd_points(peak_players):
    """0 to 1 points for players online at once. 20,000 players or more earns full points."""
    if peak_players >= 20000:
        return 1
    return peak_players / 20000


def playtime_points(hours):
    """0 to 1 points for average hours played. 200 hours or more earns full points."""
    if hours >= 200:
        return 1
    return hours / 200


def rating_points(pct_positive):
    """0 to 1 points for the percent of positive reviews. 70% or less earns 0 points."""
    if pct_positive <= 70:
        return 0
    return (pct_positive - 70) / 30


def freshness_points(year):
    """0 to 1 points for release year. 2015 or older earns 0, 2025 earns 1."""
    if year <= 2015:
        return 0
    if year >= 2025:
        return 1
    return (year - 2015) / 10


def clean_title(name):
    """Remove the (R), (TM) and (C) symbols so the title can be searched on Twitch."""
    return name.replace("®", "").replace("™", "").replace("©", "").strip()


# ---------------------------------------------------------------- the class
class StreamPickRecommender:
    """Holds the Steam data and ranks games for a streamer."""

    def __init__(self, games):
        self.games = games.copy()
        self.games["clean_name"] = self.games["name"].apply(clean_title)

    def q1_crowds(self, n=5):
        """Sub-question 1: which games have the most players online at once?"""
        popular = self.games.sort_values("peak_ccu", ascending=False)
        return popular[["name", "peak_ccu"]].head(n)

    def q2_staying_power(self, n=5):
        """Sub-question 2: which games keep players playing the longest?"""
        engaging = self.games[self.games["avg_playtime_hours"] > 0]   # 0 means no data
        engaging = engaging.sort_values("avg_playtime_hours", ascending=False)
        return engaging[["name", "avg_playtime_hours"]].head(n)

    def strongest_games(self, n=20):
        """Score every eligible game on the Steam data and return the top n."""
        df = self.games[self.games["avg_playtime_hours"] > 0]
        df = df[df["num_reviews_total"] >= 100].copy()

        df["crowd"] = df["peak_ccu"].apply(crowd_points)
        df["staying"] = df["avg_playtime_hours"].apply(playtime_points)
        df["rating"] = df["pct_pos_total"].apply(rating_points)
        df["fresh"] = df["release_year"].apply(freshness_points)

        df["steam_score"] = (df["crowd"] * 0.30 + df["staying"] * 0.25
                             + df["rating"] * 0.25 + df["fresh"] * 0.20)
        df = df.sort_values("steam_score", ascending=False)
        return df.head(n)


# ---------------------------------------------------------------- Twitch API functions
def get_twitch_headers():
    """Log in to Twitch with the keys in Streamlit secrets and return the request headers."""
    client_id = st.secrets["TWITCH_CLIENT_ID"]
    client_secret = st.secrets["TWITCH_CLIENT_SECRET"]
    login = {"client_id": client_id,
             "client_secret": client_secret,
             "grant_type": "client_credentials"}

    response = requests.post("https://id.twitch.tv/oauth2/token", data=login)
    if response.status_code != 200:
        return {}

    token = response.json()["access_token"]
    return {"Client-Id": client_id, "Authorization": "Bearer " + token}


def get_streams(game_name, headers):
    """Return the list of live Twitch streams (up to 100) for one game name."""
    search = requests.get(SEARCH_URL, headers=headers,
                          params={"query": game_name, "first": 1})
    if search.status_code != 200:
        return []
    categories = search.json()["data"]
    if len(categories) == 0:
        return []

    game_id = categories[0]["id"]
    response = requests.get(STREAMS_URL, headers=headers,
                            params={"game_id": game_id, "first": 100})
    if response.status_code != 200:
        return []
    return response.json()["data"]


def get_twitch_game_name(streams):
    """Return the Twitch category name from a list of streams ('' if nobody is streaming)."""
    if len(streams) == 0:
        return ""
    return streams[0]["game_name"]


def count_channels(streams):
    """How many channels are live?"""
    return len(streams)


def count_viewers(streams):
    """Add up the viewers of every live stream."""
    total = 0
    for stream in streams:
        total += stream["viewer_count"]
    return total


# ---------------------------------------------------------------- sub-questions 3 and 4
def q3_streaming_competition(shortlist, headers):
    """Sub-question 3: how crowded is each strong game on Twitch right now?"""
    result = shortlist.copy()
    result["streams"] = result["clean_name"].apply(get_streams, args=(headers,))
    result["twitch_game"] = result["streams"].apply(get_twitch_game_name)
    result["live_channels"] = result["streams"].apply(count_channels)
    result["live_viewers"] = result["streams"].apply(count_viewers)

    # The +1 keeps us from dividing by zero when nobody is streaming.
    result["viewers_per_channel"] = round(
        result["live_viewers"] / (result["live_channels"] + 1), 1)
    return result


def q4_recommend(shortlist, use_twitch, n=5):
    """Sub-question 4: combine everything into a final top-n list for the streamer."""
    final = shortlist.copy()

    if use_twitch:
        best = final["viewers_per_channel"].max()
        if best > 0:
            final["opportunity"] = final["viewers_per_channel"] / best
        else:
            final["opportunity"] = 0
        final["final_score"] = final["steam_score"] * 0.80 + final["opportunity"] * 0.20
    else:
        final["final_score"] = final["steam_score"]

    final["final_score"] = round(final["final_score"], 3)
    final = final.sort_values("final_score", ascending=False)

    columns = ["name", "release_year", "peak_ccu", "avg_playtime_hours", "pct_pos_total"]
    if use_twitch:
        columns.append("live_channels")
        columns.append("viewers_per_channel")
    columns.append("final_score")
    return final[columns].head(n)


# ---------------------------------------------------------------- cached data loading
@st.cache_data
def load_games():
    """Read steam_games.csv (it sits next to app.py in the repository)."""
    return pd.read_csv("steam_games.csv")


@st.cache_data(ttl=300, show_spinner="Asking Twitch who is live right now...")
def load_twitch_table(n_candidates):
    """Ask Twitch about the strongest games. Cached for 5 minutes so the app stays fast."""
    recommender = StreamPickRecommender(load_games())
    shortlist = recommender.strongest_games(n_candidates)
    headers = get_twitch_headers()
    if len(headers) == 0:
        return None
    return q3_streaming_competition(shortlist, headers)


# ---------------------------------------------------------------- the page
st.title("🎮 StreamPick")
st.write("**My app helps Twitch and YouTube creators decide which Steam game to stream next "
         "by ranking games based on concurrent players, average playtime, release date, "
         "and player ratings.**")



def twitch_keys_available():
    """True if both Twitch keys are saved in Streamlit secrets."""
    try:
        return "TWITCH_CLIENT_ID" in st.secrets and "TWITCH_CLIENT_SECRET" in st.secrets
    except Exception:
        return False   # no secrets file at all


has_keys = twitch_keys_available()

st.sidebar.header("Settings")
top_n = st.sidebar.slider("How many games to show", 3, 10, 5)
n_candidates = st.sidebar.slider("Strong games to check on Twitch", 10, 30, 20)
use_twitch = st.sidebar.checkbox("Use live Twitch data", value=has_keys, disabled=not has_keys)
if not has_keys:
    st.sidebar.info("No Twitch keys found in Streamlit secrets, so only Steam data is used.")

recommender = StreamPickRecommender(load_games())

st.header("1 · Crowds: most players online at once")
q1 = recommender.q1_crowds(top_n)
col1, col2 = st.columns(2)
col1.dataframe(q1, hide_index=True, width="stretch")
col2.bar_chart(q1.set_index("name")["peak_ccu"])

st.header("2 · Staying power: longest average playtime")
q2 = recommender.q2_staying_power(top_n)
col3, col4 = st.columns(2)
col3.dataframe(q2, hide_index=True, width="stretch")
col4.bar_chart(q2.set_index("name")["avg_playtime_hours"])

shortlist = recommender.strongest_games(n_candidates)

st.header("3 · Competition: how crowded is each strong game on Twitch right now?")
if use_twitch:
    twitch_table = load_twitch_table(n_candidates)
    if twitch_table is None:
        st.warning("Could not log in to Twitch, so the app is using Steam data only.")
        use_twitch = False
    else:
        shortlist = twitch_table
        by_viewers = twitch_table.sort_values("viewers_per_channel", ascending=False)
        st.dataframe(
            by_viewers[["name", "twitch_game", "live_channels", "live_viewers",
                        "viewers_per_channel"]],
            hide_index=True, width="stretch")
        st.caption("Twitch returns at most 100 streams per game, so live_channels stops at 100. "
                   "If twitch_game is blank, nobody was streaming it or Twitch has no category "
                   "with that name.")
else:
    st.info("Live Twitch data is switched off, so this step is skipped.")

st.header("4 · Recommendation: which game should I stream next?")
final = q4_recommend(shortlist, use_twitch, top_n)
for name in final.head(1)["name"]:
    st.success(f"Recommendation: stream **{name}** next.")
st.dataframe(final, hide_index=True, width="stretch")
st.caption("Final score = 80% Steam score (30% crowds, 25% staying power, 25% ratings, "
           "20% freshness) + 20% Twitch opportunity (viewers per channel). "
           "Steam data is a March 2025 snapshot; Twitch data is live.")
