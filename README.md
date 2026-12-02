# TwitchStreamer – Steam Game Discovery for Streamers

> A course project for **MIST 4600: Computer Programming in Business** at the University of Georgia's Terry College of Business (Fall 2026).

## Problem

Twitch and YouTube creators must constantly decide which game to play to attract and keep an audience. A very popular game may have lots of competing streamers, while a lesser-known game may have little audience interest.

**My app helps Twitch and YouTube creators decide which Steam game to stream next by ranking games based on concurrent players, average playtime, release date, and player ratings.**

## What it does

The app breaks the decision into four sub-questions and answers each one with the data:

| # | Sub-question | What the app tells the user | Own idea? |
|---|---|---|---|
| 1 | **Crowds:** Which games have the most players online at once? | The top games by peak concurrent players (`peak_ccu`). | Menu |
| 2 | **Staying power:** Which games keep players playing the longest? | The top games by average playtime (`avg_playtime_hours`), which means many episodes of content. | Menu |
| 3 | **Competition:** How crowded is each strong game on Twitch right now? | For the 20 best-scoring games, the live viewers, live channels, and **viewers per channel**, using the Twitch Helix API. | ✅ Yes |
| 4 | **Recommendation:** Which game should I stream next? | A final top-5 list that combines crowds, staying power, ratings, freshness (release year), and low Twitch competition, plus a one-sentence recommendation. | ✅ Yes |

**How the final score works:** each Steam measure is turned into points from 0 to 1 by a small function (for example, 20,000 or more players earns full crowd points, so one giant game does not dominate). Steam score = 30% crowds + 25% staying power + 25% ratings + 20% freshness. Final score = 80% Steam score + 20% Twitch opportunity (viewers per channel).

## How to run it

1. Open the notebook in Google Colab by clicking the **Open in Colab** badge at the top of this page (or open `Twitch_Streamer.ipynb` from this repository in Colab).
2. **Data:** nothing to do. `steam_games.csv` is in this repository, and the notebook loads it automatically (from the same folder if the file is there, otherwise from GitHub).
3. **Twitch keys (needed only for the live Twitch part, sub-questions 3 and 4):**
   1. Register a free app at <https://dev.twitch.tv/console> to get a Client ID and a Client Secret.
   2. In Colab, click the 🔑 **Secrets** icon in the left sidebar.
   3. Add two secrets named exactly `TWITCH_CLIENT_ID` and `TWITCH_CLIENT_SECRET`, paste in your values, and turn on **Notebook access** for both.
4. Click **Runtime → Run all**.

To run **without** Twitch (for example, if you have no keys), change `USE_TWITCH = True` to `USE_TWITCH = False` in the Twitch cell. The notebook then skips sub-question 3 and ranks games using the Steam data only. API keys are never typed into the code.

## Example output

Real output from the notebook:

**Sub-question 1: games with the most players online at once**

```
                     name  peak_ccu
0        Counter-Strike 2   1212356
181  Monster Hunter Wilds    703236
1     PUBG: BATTLEGROUNDS    616738
2                  Dota 2    555977
911         Split Fiction    201694
```

**Sub-question 2: games with the longest average playtime**

```
                         name  avg_playtime_hours
254  FINAL FANTASY XIV Online               837.6
2                      Dota 2               717.2
0            Counter-Strike 2               553.2
220           Killing Floor 2               546.2
7                        Rust               353.2
```

**Sub-question 4: recommendation (Steam data only, with `USE_TWITCH = False`)**

```
                name  release_year  peak_ccu  avg_playtime_hours  pct_pos_total  final_score
16   Baldur's Gate 3          2023     48021               156.4             96        0.872
12        ELDEN RING          2022     46121               196.1             92        0.868
98          Factorio          2020     16739               228.7             97        0.826
255   Cookie Clicker          2021     13198               308.7             96        0.785
59     7 Days to Die          2024     25426               107.6             88        0.765

Recommendation: stream Baldur's Gate 3 next.
```

**Sub-questions 3 and 4 with live Twitch data**

<!-- TODO (Justin): run the notebook in Colab WITH your Twitch secrets, then paste the real
     "LIVE TWITCH COMPETITION" table and the "TOP 5 GAMES TO STREAM NEXT" table here, and delete this comment. -->

## Data

The [Steam Games Dataset](https://www.kaggle.com/datasets/artermiloff/steam-games-dataset) on Kaggle, collected in March 2025, shared under the MIT License by its creator, artermiloff. This repository uses `steam_games.csv`, a smaller file made for the course: the 1,000 games with the most reviews.

Columns used: `appid`, `name`, `release_year`, `peak_ccu`, `avg_playtime_hours`, `pct_pos_total`, `num_reviews_total`.

**Data limitations:** Steam player counts are a March 2025 snapshot, while Twitch numbers are live, so they come from different times. Steam concurrent players do not directly measure Twitch or YouTube viewership. Twitch returns only the top 100 streams per game, and some Steam names do not match a Twitch category exactly.

## Built with

- **Python** and **pandas** for data cleaning, scoring, and ranking
- **Twitch API** (through the `requests` package) for live viewers and channels
- **Google Colab** as the development environment and **GitHub** for version control

## Repository contents

- `Twtich_Streamer.ipynb`: the project notebook (runs top to bottom)
- `steam_games.csv`: the data file
- `README.md`: this page



Twitch Streamer — newbie version
A single-file Streamlit app that helps a Twitch or YouTube creator choose a Steam game to stream next. It is the beginner-friendly companion to the full app in the parent folder.

Twitch Streamer preview

Why this version exists
The full app is intentionally large: multiple pages, Twitch OAuth, live stream thumbnails, custom cards, and advanced charts. This version takes the same idea and keeps only what a first Streamlit project needs:

one Python file, app.py
one page with a sidebar
no Twitch login or API keys
only the Python ideas from the Python 4600 notes
game cover pictures, cards, metrics, a chart, and a table
It is a good starting point before moving on to the full app.

What it does
Reads 1,000 Steam games from steam_games.csv.
Filters by genre and maximum price.
Scores each game from 0 to 100.
Shows the top pick with cover art, a description, and key numbers.
Shows the rest of the shortlist as picture cards.
Fetches the current Steam player count for the top pick from a public API.
Draws a simple bar chart of peak players.
Shows a data table and a CSV download button.
Links every pick to its Steam page and a Twitch search.
Try it
Install the three packages:

python -m pip install -r requirements.txt
Run it from this folder:

streamlit run app.py
Or run it from the parent folder:

streamlit run newbie/app.py
On a Windows laptop where python is not on the path, use py instead:

py -m pip install -r requirements.txt
py -m streamlit run app.py
Streamlit prints a local address, usually http://localhost:8501. If that port is busy, choose another one:

streamlit run app.py --server.port 8505
How to use it
Genre — choose one genre, or leave it on All genres.
Maximum price — drag the slider down to see only cheaper or free games.
What matters most? — choose the scoring style:
Balanced — a mix of audience size, reviews, and playtime
Popular right now — gives peak players the biggest weight
Highly rated — gives positive reviews the biggest weight
Long playtime — gives average hours the biggest weight
How many picks? — choose 3 to 9 games.
Read Tonight's pick at the top.
Browse the More good choices cards.
Compare the picks in the bar chart.
Explore the table, or download it as a CSV.
The Show live Steam players (top pick) checkbox controls the one live API request. Turning it off makes the page a little faster.

How the score works
Every game gets four signals, each scaled to 0–100:

Signal	How it is calculated
Popularity	min(peak_ccu / 1,000,000, 1) × 100
Rating	pct_pos_total (already a percentage)
Staying power	min(avg_playtime_hours / 100, 1) × 100
Freshness	min(max((release_year - 2015) / 10, 0), 1) × 100
The final score is a weighted average:

score = popularity × w1
      + rating     × w2
      + staying    × w3
      + freshness  × w4
The sidebar choice sets the weights:

Focus	Popularity	Rating	Staying	Freshness
Balanced	35%	35%	20%	10%
Popular right now	60%	20%	10%	10%
Highly rated	15%	65%	10%	10%
Long playtime	15%	15%	60%	10%
Example: Counter-Strike 2 has 1.21M peak players, 86% positive reviews, 553 average hours, and a 2012 release year. Its balanced score is:

100 × 0.35 + 86 × 0.35 + 100 × 0.20 + 0 × 0.10 = 85.1
Games without average-playtime data are skipped because the staying-power signal would be undefined. The score is meant to start a conversation, not to be a perfect prediction — you still make the final call.

What the numbers mean
Peak players — the highest number of concurrent players in the Steam snapshot.
Positive reviews — the percentage of Steam reviews that are positive.
Average playtime — average hours played by reviewers.
Playing on Steam right now — live count from Steam's public API for the top pick only.
Match score — the 0–100 score produced by the four signals and weights.
Course ideas used
Week	Idea	Where it appears
2	Variables, f-strings	format_number(), card text
3	if / elif / else	weights_for()
4	for loops	get_genres(), pick_games(), card grid
5	Lists, dictionaries, sets	genres, weights, top_picks
6	Functions	clean_name(), pick_games(), get_live_players()
8	Classes	Game with match() and price_label()
10	pandas and CSV files	pd.read_csv(), filtering, to_csv()
11	Web API	requests.get(), status code, .json()
—	Streamlit UI	st.title, st.image, st.columns, st.metric, st.dataframe
Project files
File	Purpose
app.py	The whole Streamlit app
requirements.txt	streamlit, pandas, and requests
steam_games.csv	A copy of the 1,000-game Steam snapshot
screenshot.png	The preview image above
.streamlit/config.toml	A dark purple Streamlit theme
README.md	This guide
## AI Use Disclosure

<!-- Edit the brackets so every line is true for you. -->

- **Tools used:** Gemini, Deepseek API / OpenCode Agent
- **What I asked:** I asked the AI to review my notebook against the project rubric, to help me organize my code into a class with one method per sub-question, to help me connect the Twitch API to my Steam rankings, and to help improve my README and code comments. I asked deepseek's API to create a more complex streamlit ux that goes beyond the charts.
- **What I changed:** [Describe what you edited, tested, or rejected, for example the score weights, the number of games checked on Twitch, or the wording of the text cells.]
- **What I wrote myself:** [Describe your own work, for example choosing the topic and the sub-questions, the first versions of `top_popular`, `top_engaging`, and the Twitch connection code, and the Colab Secrets setup.]
- **Do I understand every line?**  No.

## Author

Justin Rather · University of Georgia, Terry College of Business · MIST 4600, Fall 2026
