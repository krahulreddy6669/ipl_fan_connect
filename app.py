import streamlit as st
from snowflake.snowpark.context import get_active_session
import datetime
import random
import time
import pandas as pd

# ──────────────────────────────────────────────────────────────
# IPL FAN CONNECT 2025
# ──────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="IPL Fan Connect 2025",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

session = get_active_session()
DB = "IPL_FAN_CONNECT.APP"

# ── IPL Team Config ──
TEAMS = {
    "CSK": {"name": "Chennai Super Kings", "color": "#D4A017", "war_cry": "Whistle Podu!", "icon": "🦁"},
    "MI":  {"name": "Mumbai Indians",      "color": "#004BA0", "war_cry": "Duniya Hila Denge!", "icon": "🛡️"},
    "RCB": {"name": "Royal Challengers Bengaluru", "color": "#CC1C24", "war_cry": "Ee Sala Cup Namde!", "icon": "👑"},
    "KKR": {"name": "Kolkata Knight Riders","color": "#3A225D", "war_cry": "Korbo Lorbo Jeetbo!", "icon": "⚔️"},
    "DC":  {"name": "Delhi Capitals",      "color": "#004C93", "war_cry": "Roar Macha!", "icon": "🐯"},
    "PBKS":{"name": "Punjab Kings",        "color": "#CC1B24", "war_cry": "Sadda Punjab!", "icon": "🦅"},
    "RR":  {"name": "Rajasthan Royals",    "color": "#C4197D", "war_cry": "Halla Bol!", "icon": "🏰"},
    "SRH": {"name": "Sunrisers Hyderabad", "color": "#E8652A", "war_cry": "Orange Army!", "icon": "☀️"},
    "GT":  {"name": "Gujarat Titans",      "color": "#1C3C5C", "war_cry": "Aava De!", "icon": "🔱"},
    "LSG": {"name": "Lucknow Super Giants","color": "#7B2056", "war_cry": "Super Giants!", "icon": "🦸"},
}

REACTIONS = {"🔥": "Fire", "💥": "Sixer", "🎯": "Wicket", "😢": "Sad", "❤️": "Love", "👏": "Clap"}

# ── SQL Helpers ──
def q(query):
    return session.sql(query).collect()

def qdf(query):
    return session.sql(query).to_pandas()

# ── Session State ──
for key, default in [("fan_id", None), ("fan_name", None), ("fan_team", None), ("fan_emoji", "🏏"), ("page", "Home")]:
    if key not in st.session_state:
        st.session_state[key] = default


# ── Ball Simulator for LIVE matches ──
PBKS_BATSMEN = ["Prabhsimran Singh", "Shikhar Dhawan", "Jonny Bairstow", "Sam Curran", "Liam Livingstone", "Jitesh Sharma"]
RR_BOWLERS = ["Trent Boult", "Sandeep Sharma", "Yuzvendra Chahal", "Ravichandran Ashwin", "Shimron Hetmyer"]
RR_BATSMEN = ["Jos Buttler", "Yashasvi Jaiswal", "Sanju Samson", "Shimron Hetmyer", "Riyan Parag", "Dhruv Jurel"]
PBKS_BOWLERS = ["Arshdeep Singh", "Sam Curran", "Kagiso Rabada", "Rahul Chahar", "Liam Livingstone"]

COMMENTARY_TEMPLATES = {
    0: ["{batsman} defends solidly", "Dot ball, good length from {bowler}", "Played and missed outside off",
        "Tight line from {bowler}, no run", "{batsman} blocks it back to {bowler}"],
    1: ["Quick single taken by {batsman}", "Pushed to mid-off for one", "Worked off the pads for a single",
        "Tapped to point, they run one", "Smart rotation by {batsman}"],
    2: ["Driven to deep cover for two", "Good running between the wickets", "Flicked to the leg side, they come back for two",
        "Pulled to deep square for a couple", "Two more added by {batsman}"],
    3: ["Three runs! Good placement by {batsman}", "Misfield! They run three", "Driven to the gap, three taken"],
    4: ["FOUR! {batsman} drives through covers!", "FOUR! Cut past point, brilliant timing!",
        "FOUR! Pulled to the midwicket boundary!", "FOUR! Edged past the keeper for four",
        "FOUR! Flicked off the pads to fine leg!"],
    6: ["SIX! {batsman} launches it over the stands!", "SIX! Massive hit by {batsman}!",
        "SIX! Over long-on, what power!", "SIX! {batsman} clears the ropes with ease!",
        "SIX! Scooped over fine leg! Incredible shot!"],
    "W": ["WICKET! {batsman} is caught at slip!", "WICKET! Clean bowled by {bowler}!",
           "WICKET! {batsman} edges behind to the keeper!", "WICKET! LBW! {bowler} strikes!",
           "WICKET! Caught at deep midwicket!"],
}

def simulate_ball(match_id, team1, team2):
    """Generate and insert a single simulated ball for a LIVE match."""
    last_balls = q(f"""
        SELECT INNINGS_NUM, OVER_NUM, BALL_NUM, CUMULATIVE_SCORE, WICKETS_FALLEN, BATTING_TEAM, BOWLING_TEAM
        FROM {DB}.MATCH_BALL_FEED WHERE MATCH_ID = {match_id}
        ORDER BY BALL_ID DESC LIMIT 1
    """)
    if not last_balls:
        return False

    lb = last_balls[0]
    innings = int(lb["INNINGS_NUM"])
    over_num = int(lb["OVER_NUM"])
    ball_num = int(lb["BALL_NUM"])
    cum_score = str(lb["CUMULATIVE_SCORE"])
    wickets = int(lb["WICKETS_FALLEN"])
    batting = lb["BATTING_TEAM"]
    bowling = lb["BOWLING_TEAM"]

    # Parse cumulative score
    parts = cum_score.split("/")
    total_runs_so_far = int(parts[0]) if parts[0].isdigit() else 0
    total_wickets = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0

    # Check if innings is over (20 overs or 10 wickets)
    total_balls = (over_num - 1) * 6 + ball_num
    if total_balls >= 120 or total_wickets >= 10:
        if innings == 1:
            # Start innings 2
            inn2_batting = team2 if batting == team1 else team1
            inn2_bowling = batting
            inn2_batsmen = RR_BATSMEN if inn2_batting == "RR" else PBKS_BATSMEN
            inn2_bowlers = PBKS_BOWLERS if inn2_bowling == "PBKS" else RR_BOWLERS
            batsman = inn2_batsmen[0]
            bowler = inn2_bowlers[0]
            commentary = f"Innings 2 begins! {inn2_batting} need {total_runs_so_far + 1} to win"
            session.sql(f"""INSERT INTO {DB}.MATCH_BALL_FEED
                (MATCH_ID, INNINGS_NUM, OVER_NUM, BALL_NUM, BATTING_TEAM, BOWLING_TEAM,
                 BATSMAN, BOWLER, RUNS, IS_WICKET, IS_BOUNDARY, IS_SIX, EXTRAS, TOTAL_RUNS, WICKETS_FALLEN, CUMULATIVE_SCORE, COMMENTARY)
                VALUES ({match_id}, 2, 1, 1, '{inn2_batting}', '{inn2_bowling}',
                 '{batsman}', '{bowler}', 0, FALSE, FALSE, FALSE, 0, 0, 0, '0/0', '{commentary}')
            """).collect()
            return True
        else:
            # Match over - determine winner
            inn1_score_row = q(f"""SELECT CUMULATIVE_SCORE FROM {DB}.MATCH_BALL_FEED
                WHERE MATCH_ID = {match_id} AND INNINGS_NUM = 1 ORDER BY BALL_ID DESC LIMIT 1""")
            inn1_total = int(inn1_score_row[0]["CUMULATIVE_SCORE"].split("/")[0]) if inn1_score_row else 0
            inn2_total = total_runs_so_far

            if inn2_total > inn1_total:
                winner = batting
                margin = f"{10 - total_wickets} wickets"
            elif inn1_total > inn2_total:
                winner = bowling
                margin = f"{inn1_total - inn2_total} runs"
            else:
                winner = batting
                margin = "Super Over"

            t1_score = f"{inn1_total}/{q(f'SELECT MAX(WICKETS_FALLEN) as W FROM {DB}.MATCH_BALL_FEED WHERE MATCH_ID={match_id} AND INNINGS_NUM=1')[0]['W']}"
            t2_score = cum_score
            if batting == team1:
                t1_score, t2_score = cum_score, t1_score

            winner_name = TEAMS.get(winner, {}).get("name", winner)
            session.sql(f"""UPDATE {DB}.IPL_MATCHES_2025
                SET STATUS = 'COMPLETED', WINNER = '{winner_name}', WIN_MARGIN = '{margin}',
                    TEAM1_SCORE = '{t1_score if batting == team2 else t2_score}',
                    TEAM2_SCORE = '{t2_score if batting == team2 else t1_score}'
                WHERE MATCH_ID = {match_id}""").collect()
            return True

    # Calculate next ball number
    if ball_num >= 6:
        next_over = over_num + 1
        next_ball = 1
    else:
        next_over = over_num
        next_ball = ball_num + 1

    # Generate random outcome - weighted for realism
    outcome_roll = random.random()
    is_wicket = False
    is_boundary = False
    is_six = False
    if outcome_roll < 0.05:
        runs = 0; is_wicket = True
    elif outcome_roll < 0.35:
        runs = 0
    elif outcome_roll < 0.55:
        runs = 1
    elif outcome_roll < 0.65:
        runs = 2
    elif outcome_roll < 0.67:
        runs = 3
    elif outcome_roll < 0.82:
        runs = 4; is_boundary = True
    else:
        runs = 6; is_six = True

    new_wickets = total_wickets + (1 if is_wicket else 0)
    new_runs = total_runs_so_far + runs
    new_score = f"{new_runs}/{new_wickets}"

    # Pick batsman/bowler
    if batting == "PBKS":
        batsman = random.choice(PBKS_BATSMEN)
        bowler = random.choice(RR_BOWLERS)
    else:
        batsman = random.choice(RR_BATSMEN)
        bowler = random.choice(PBKS_BOWLERS)

    # Commentary
    if is_wicket:
        commentary = random.choice(COMMENTARY_TEMPLATES["W"]).format(batsman=batsman, bowler=bowler)
    else:
        commentary = random.choice(COMMENTARY_TEMPLATES.get(runs, COMMENTARY_TEMPLATES[0])).format(batsman=batsman, bowler=bowler)

    commentary = commentary.replace("'", "''")

    session.sql(f"""INSERT INTO {DB}.MATCH_BALL_FEED
        (MATCH_ID, INNINGS_NUM, OVER_NUM, BALL_NUM, BATTING_TEAM, BOWLING_TEAM,
         BATSMAN, BOWLER, RUNS, IS_WICKET, IS_BOUNDARY, IS_SIX, EXTRAS, TOTAL_RUNS, WICKETS_FALLEN, CUMULATIVE_SCORE, COMMENTARY)
        VALUES ({match_id}, {innings}, {next_over}, {next_ball}, '{batting}', '{bowling}',
         '{batsman}', '{bowler}', {runs}, {is_wicket}, {is_boundary}, {is_six}, 0, {runs}, {new_wickets}, '{new_score}', '{commentary}')
    """).collect()

    # Check if innings 2 completed and batting team chased the target
    if innings == 2:
        inn1_score_row = q(f"""SELECT CUMULATIVE_SCORE FROM {DB}.MATCH_BALL_FEED
            WHERE MATCH_ID = {match_id} AND INNINGS_NUM = 1 ORDER BY BALL_ID DESC LIMIT 1""")
        inn1_total = int(inn1_score_row[0]["CUMULATIVE_SCORE"].split("/")[0]) if inn1_score_row else 0
        if new_runs > inn1_total:
            winner = batting
            margin = f"{10 - new_wickets} wickets"
            winner_name = TEAMS.get(winner, {}).get("name", winner)
            inn1_cum = inn1_score_row[0]["CUMULATIVE_SCORE"]
            if team1 == batting:
                session.sql(f"""UPDATE {DB}.IPL_MATCHES_2025
                    SET STATUS='COMPLETED', WINNER='{winner_name}', WIN_MARGIN='{margin}',
                    TEAM1_SCORE='{new_score}', TEAM2_SCORE='{inn1_cum}'
                    WHERE MATCH_ID={match_id}""").collect()
            else:
                session.sql(f"""UPDATE {DB}.IPL_MATCHES_2025
                    SET STATUS='COMPLETED', WINNER='{winner_name}', WIN_MARGIN='{margin}',
                    TEAM1_SCORE='{inn1_cum}', TEAM2_SCORE='{new_score}'
                    WHERE MATCH_ID={match_id}""").collect()

    return True


# ══════════════════════════════════════════════════════════════
# IPL THEME CSS
# ══════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── IPL Dark Theme ── */
.stApp, [data-testid="stAppViewContainer"] {
    background: linear-gradient(180deg, #0d1b2a 0%, #1b2838 100%);
    color: #e8e8e8;
}
[data-testid="stHeader"] {
    background: transparent;
}
h1, h2, h3, h4, h5, h6 { color: #f0f0f0 !important; }
p, span, div, li, td, th, label { color: #d8d8d8; }
.stMarkdown p { color: #d0d0d0; }

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0a1628 0%, #162447 50%, #1f4068 100%);
    border-right: 2px solid #e8652a;
}
section[data-testid="stSidebar"] * { color: #e0e0e0; }
section[data-testid="stSidebar"] .stRadio { display: none; }

/* ── Navigation Buttons ── */
.nav-btn {
    display: block;
    width: 100%;
    padding: 10px 16px;
    margin: 3px 0;
    border: 1px solid #2a3f5f;
    border-radius: 8px;
    background: rgba(30, 55, 90, 0.5);
    color: #d0d8e8 !important;
    font-size: 0.92em;
    font-weight: 500;
    cursor: pointer;
    text-decoration: none;
    text-align: left;
    transition: all 0.2s ease;
}
.nav-btn:hover {
    background: rgba(232, 101, 42, 0.2);
    border-color: #e8652a;
    color: #fff !important;
}
.nav-btn.active {
    background: linear-gradient(135deg, #e8652a, #d4531c);
    border-color: #ff7b3a;
    color: #fff !important;
    font-weight: 700;
    box-shadow: 0 2px 12px rgba(232, 101, 42, 0.3);
}

/* ── Metrics ── */
[data-testid="stMetricValue"] { color: #f8a427 !important; font-weight: 700; }
[data-testid="stMetricLabel"] { color: #a0b0c0 !important; }

/* ── Page Header ── */
.ipl-header {
    background: linear-gradient(135deg, #162447 0%, #1f4068 60%, #e8652a 100%);
    padding: 24px 28px;
    border-radius: 12px;
    margin-bottom: 20px;
    border: 1px solid #2a3f5f;
}
.ipl-header h2 { margin: 0; color: #fff !important; font-size: 1.8em; }
.ipl-header p { margin: 4px 0 0 0; color: #c0cfe0 !important; font-size: 0.95em; }

/* ── Cards ── */
.ipl-card {
    background: rgba(22, 36, 71, 0.6);
    border: 1px solid #2a3f5f;
    border-radius: 10px;
    padding: 16px;
    margin: 8px 0;
    transition: border-color 0.2s;
}
.ipl-card:hover { border-color: #e8652a; }
.ipl-card .status-live { color: #ff4444; font-weight: 700; }
.ipl-card .status-completed { color: #4caf50; font-weight: 600; }
.ipl-card .status-upcoming { color: #42a5f5; font-weight: 600; }
.ipl-card .teams { font-size: 1.08em; font-weight: 600; color: #e8e8e8; }
.ipl-card .meta { font-size: 0.82em; color: #8898aa; margin-top: 3px; }
.ipl-card .score { font-size: 1.15em; font-weight: 800; color: #f8a427; margin-top: 5px; }
.ipl-card .result { font-size: 0.9em; color: #4caf50; margin-top: 3px; }

/* ── Team Dot ── */
.tdot { display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:5px; vertical-align:middle; }

/* ── Live Badge ── */
.live-badge {
    display: inline-block;
    background: #ff4444;
    color: #fff;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.78em;
    font-weight: 700;
    animation: livePulse 2s infinite;
}
@keyframes livePulse {
    0%, 100% { box-shadow: 0 0 4px rgba(255,68,68,0.4); }
    50% { box-shadow: 0 0 12px rgba(255,68,68,0.7); }
}

/* ── Score Display ── */
.live-score {
    font-size: 2.2em;
    font-weight: 800;
    color: #f8a427;
    text-align: center;
    padding: 8px 0;
}

/* ── Ball Commentary ── */
.ball-item {
    padding: 8px 12px;
    border-left: 3px solid #2a3f5f;
    margin: 3px 0;
    font-size: 0.9em;
    border-radius: 0 6px 6px 0;
    background: rgba(22, 36, 71, 0.4);
    color: #d0d0d0;
}
.ball-item strong { color: #f8a427; }
.ball-item.boundary { border-left-color: #4caf50; background: rgba(76,175,80,0.1); }
.ball-item.six { border-left-color: #f8a427; background: rgba(248,164,39,0.1); }
.ball-item.wicket { border-left-color: #ff4444; background: rgba(255,68,68,0.1); }

/* ── Discussion ── */
.disc-msg {
    padding: 10px 14px;
    border-left: 3px solid #2a3f5f;
    margin: 4px 0;
    border-radius: 0 8px 8px 0;
    background: rgba(22, 36, 71, 0.4);
    color: #d0d0d0;
}
.disc-msg strong { color: #e8e8e8; }

/* ── Bars ── */
.mood-bar { height: 28px; border-radius: 14px; overflow: hidden; display: flex; border: 1px solid #2a3f5f; }
.mood-seg { height: 100%; display: flex; align-items: center; justify-content: center; font-size: 0.72em; font-weight: 600; color: #fff; }
.comp-bar { height: 32px; border-radius: 16px; overflow: hidden; display: flex; border: 1px solid #2a3f5f; }
.comp-seg { height: 100%; display: flex; align-items: center; justify-content: center; font-size: 0.78em; font-weight: 600; color: #fff; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] { gap: 4px; }
.stTabs [data-baseweb="tab"] {
    background: rgba(22, 36, 71, 0.6);
    border-radius: 8px 8px 0 0;
    color: #c0cfe0;
    border: 1px solid #2a3f5f;
    border-bottom: none;
}
.stTabs [aria-selected="true"] {
    background: rgba(232, 101, 42, 0.2);
    border-color: #e8652a;
    color: #fff !important;
}

/* ── Containers ── */
[data-testid="stExpander"] { border-color: #2a3f5f; }
[data-testid="stExpander"] summary { color: #c0cfe0; }
div[data-testid="stVerticalBlockBorderWrapper"] > div { border-color: #2a3f5f !important; }

/* ── Inputs ── */
.stTextInput > div > div, .stTextArea > div > div, .stSelectbox > div > div {
    background: rgba(22, 36, 71, 0.6);
    border-color: #2a3f5f;
    color: #e0e0e0;
}
input, textarea { color: #e0e0e0 !important; }

/* ── Buttons ── */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #e8652a, #d4531c);
    border: none;
    color: #fff;
}
.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #ff7b3a, #e8652a);
}

/* ── Dataframe ── */
[data-testid="stDataFrame"] { border-color: #2a3f5f; }

/* ── Divider ── */
hr { border-color: #2a3f5f !important; margin: 0.8rem 0; }

/* ── Captions ── */
.stCaption, .stCaption p { color: #8898aa !important; }

/* ── Sidebar User Card ── */
.sidebar-user {
    background: rgba(30, 55, 90, 0.6);
    border: 1px solid #2a3f5f;
    border-radius: 10px;
    padding: 12px;
    text-align: center;
    margin: 8px 0;
}
.sidebar-user .name { font-weight: 700; color: #f0f0f0; font-size: 1em; }
.sidebar-user .team { color: #8898aa; font-size: 0.82em; margin-top: 2px; }

/* ── Logo ── */
.sidebar-logo {
    text-align: center;
    padding: 16px 0 8px 0;
}
.sidebar-logo .title {
    font-size: 1.4em;
    font-weight: 800;
    background: linear-gradient(90deg, #f8a427, #e8652a);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.sidebar-logo .sub { color: #8898aa; font-size: 0.75em; letter-spacing: 3px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# SIDEBAR - IPL themed with button navigation
# ══════════════════════════════════════════════════════════════
NAV_ITEMS = [
    ("Home", "🏠"),
    ("Fan Zone", "👤"),
    ("Live Match", "📺"),
    ("Discussions", "💬"),
    ("Predictions", "🎯"),
    ("Leaderboard", "🏆"),
    ("Team Hub", "🏟"),
    ("Fan Finder", "🤝"),
]

with st.sidebar:
    st.markdown("""
    <div class="sidebar-logo">
        <div style="font-size:2.4em;">🏏</div>
        <div class="title">IPL Fan Connect</div>
        <div class="sub">SEASON 2025</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    # User card
    if st.session_state.fan_id:
        tc = TEAMS.get(st.session_state.fan_team, {})
        st.markdown(f"""
        <div class="sidebar-user">
            <div style="font-size:1.6em;">{st.session_state.fan_emoji}</div>
            <div class="name">{st.session_state.fan_name}</div>
            <div class="team">{tc.get('name', '')} &middot; {tc.get('war_cry', '')}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="sidebar-user">
            <div style="font-size:1.4em;">👤</div>
            <div class="team">Join the Fan Army</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)

    # Button-style navigation
    for nav_name, nav_icon in NAV_ITEMS:
        is_active = st.session_state.page == nav_name
        if st.button(
            f"{nav_icon}  {nav_name}",
            key=f"nav_{nav_name}",
            use_container_width=True,
            type="primary" if is_active else "secondary",
        ):
            st.session_state.page = nav_name
            st.rerun()

    st.markdown("<hr>", unsafe_allow_html=True)
    st.caption("Built with Snowflake + Streamlit")

page = st.session_state.page


# ══════════════════════════════════════════════════════════════
# HOME
# ══════════════════════════════════════════════════════════════
if page == "Home":
    st.markdown('<div class="ipl-header"><h2>🏏 IPL Fan Connect</h2><p>React. Discuss. Predict. Connect with fans who live and breathe cricket.</p></div>', unsafe_allow_html=True)

    stats = q(f"""
        SELECT
            (SELECT COUNT(*) FROM {DB}.FANS) as FANS,
            (SELECT COUNT(*) FROM {DB}.IPL_MATCHES_2025) as MATCHES,
            (SELECT COUNT(*) FROM {DB}.FAN_REACTIONS) as REACTIONS,
            (SELECT COUNT(*) FROM {DB}.MATCH_DISCUSSIONS) as DISCUSSIONS,
            (SELECT COUNT(*) FROM {DB}.MATCH_PREDICTIONS) as PREDICTIONS
    """)[0]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Registered Fans", stats["FANS"])
    c2.metric("Matches", stats["MATCHES"])
    c3.metric("Reactions", stats["REACTIONS"])
    c4.metric("Messages", stats["DISCUSSIONS"])
    c5.metric("Predictions", stats["PREDICTIONS"])

    st.divider()

    # Live Score Ticker (auto-refresh)
    @st.experimental_fragment(run_every="10s")
    def home_live_ticker():
        live_matches = qdf(f"SELECT * FROM {DB}.IPL_MATCHES_2025 WHERE STATUS = 'LIVE'")
        if len(live_matches) > 0:
            for _, lm in live_matches.iterrows():
                lmid = int(lm["MATCH_ID"])
                lt1, lt2 = lm["TEAM1_SHORT"], lm["TEAM2_SHORT"]
                ltc1, ltc2 = TEAMS.get(lt1, {}), TEAMS.get(lt2, {})
                # Simulate a ball
                simulate_ball(lmid, lt1, lt2)
                # Get latest score
                ls = q(f"SELECT CUMULATIVE_SCORE, BATTING_TEAM, OVER_NUM, BALL_NUM FROM {DB}.MATCH_BALL_FEED WHERE MATCH_ID = {lmid} ORDER BY BALL_ID DESC LIMIT 1")
                if ls:
                    st.markdown(f"""
                    <div class="ipl-card" style="border-color:#ff4444;text-align:center;">
                        <span class="live-badge">LIVE</span>
                        <div style="margin-top:8px;">
                            <span class="teams">{ltc1.get('icon','')} <strong>{lm['TEAM1_NAME']}</strong>
                            <span style="color:#8898aa;margin:0 8px;">vs</span>
                            <strong>{lm['TEAM2_NAME']}</strong> {ltc2.get('icon','')}</span>
                        </div>
                        <div class="live-score">{ls[0]['BATTING_TEAM']}: {ls[0]['CUMULATIVE_SCORE']}</div>
                        <div style="color:#8898aa;">Over {ls[0]['OVER_NUM']}.{ls[0]['BALL_NUM']}</div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.caption("No live matches right now.")

    home_live_ticker()

    st.divider()

    # Fan Mood Meter
    st.subheader("Fan Mood Meter")
    mood_data = qdf(f"SELECT REACTION_TYPE, COUNT(*) as CNT FROM {DB}.FAN_REACTIONS GROUP BY REACTION_TYPE ORDER BY CNT DESC")
    if len(mood_data) > 0:
        total = mood_data["CNT"].sum()
        colors = {"🔥": "#e65100", "💥": "#f8a427", "🎯": "#ff4444", "😢": "#42a5f5", "❤️": "#e91e63", "👏": "#4caf50"}
        segments = ""
        for _, r in mood_data.iterrows():
            pct = (r["CNT"] / total) * 100
            c = colors.get(r["REACTION_TYPE"], "#666")
            segments += f'<div class="mood-seg" style="width:{pct}%;background:{c};">{r["REACTION_TYPE"]} {pct:.0f}%</div>'
        st.markdown(f'<div class="mood-bar">{segments}</div>', unsafe_allow_html=True)
    else:
        st.caption("No reactions yet.")

    st.divider()

    # Match Center
    st.subheader("Match Center")
    matches = qdf(f"SELECT * FROM {DB}.IPL_MATCHES_2025 ORDER BY CASE STATUS WHEN 'LIVE' THEN 1 WHEN 'UPCOMING' THEN 2 ELSE 3 END, MATCH_DATE")
    for _, m in matches.iterrows():
        status = m["STATUS"]
        t1, t2 = m["TEAM1_SHORT"], m["TEAM2_SHORT"]
        tc1, tc2 = TEAMS.get(t1, {}), TEAMS.get(t2, {})
        status_class = {"LIVE": "status-live", "COMPLETED": "status-completed", "UPCOMING": "status-upcoming"}.get(status, "")
        status_label = {"LIVE": "LIVE", "COMPLETED": "Completed", "UPCOMING": "Upcoming"}.get(status, status)

        score_html = ""
        if m["TEAM1_SCORE"]:
            score_html = f'<div class="score">{t1} {m["TEAM1_SCORE"]} &mdash; {t2} {m["TEAM2_SCORE"]}</div>'
        winner_html = ""
        if m["WINNER"]:
            winner_html = f'<div class="result">{m["WINNER"]} won by {m["WIN_MARGIN"]}</div>'

        st.markdown(f"""
        <div class="ipl-card">
            <div style="display:flex;justify-content:space-between;align-items:center;">
                <div class="teams">
                    <span class="tdot" style="background:{tc1.get('color','#999')};"></span>{m['TEAM1_NAME']}
                    <span style="color:#8898aa;margin:0 6px;">vs</span>
                    {m['TEAM2_NAME']}<span class="tdot" style="background:{tc2.get('color','#999')};margin-left:5px;"></span>
                </div>
                <span class="{status_class}">{status_label}</span>
            </div>
            <div class="meta">Match #{m['MATCH_NUMBER']} &middot; {m['VENUE']} &middot; {m['MATCH_DATE']}</div>
            {score_html}{winner_html}
        </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
# FAN ZONE
# ══════════════════════════════════════════════════════════════
elif page == "Fan Zone":
    st.markdown('<div class="ipl-header"><h2>👤 Fan Zone</h2><p>Join the community. Pick your team. Show your loyalty.</p></div>', unsafe_allow_html=True)

    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        fans = qdf(f"SELECT FAN_ID, USERNAME, DISPLAY_NAME, FAVORITE_TEAM_ID, AVATAR_EMOJI FROM {DB}.FANS ORDER BY USERNAME")
        if len(fans) > 0:
            fan_map = {}
            for _, r in fans.iterrows():
                tid = int(r["FAVORITE_TEAM_ID"])
                tinfo = q(f"SELECT SHORT_NAME FROM {DB}.IPL_TEAMS WHERE TEAM_ID = {tid}")
                ts = tinfo[0]["SHORT_NAME"] if tinfo else ""
                label = f"{r['DISPLAY_NAME']} (@{r['USERNAME']}) - {ts}"
                fan_map[label] = (r, ts)
            picked = st.selectbox("Select your profile", list(fan_map.keys()))
            if st.button("Login", type="primary", use_container_width=True):
                fan_row, team_short = fan_map[picked]
                st.session_state.fan_id = int(fan_row["FAN_ID"])
                st.session_state.fan_name = fan_row["DISPLAY_NAME"]
                st.session_state.fan_team = team_short
                st.session_state.fan_emoji = fan_row["AVATAR_EMOJI"]
                st.rerun()

    with tab_register:
        teams_df = qdf(f"SELECT TEAM_ID, TEAM_NAME, SHORT_NAME FROM {DB}.IPL_TEAMS ORDER BY TEAM_NAME")
        team_opts = {r['TEAM_NAME']: r for _, r in teams_df.iterrows()}
        c1, c2 = st.columns(2)
        with c1:
            new_user = st.text_input("Username", max_chars=50, placeholder="e.g. csk_fan_07")
            new_name = st.text_input("Display Name", max_chars=100, placeholder="e.g. Dhoni Fan")
        with c2:
            sel_team = st.selectbox("Your IPL Team", list(team_opts.keys()))
            new_bio = st.text_area("Bio", max_chars=300, placeholder="What does IPL mean to you?")
        avatars = ["🏏", "🦁", "🛡️", "👑", "⚔️", "🐯", "🦅", "🏰", "☀️", "🔱", "🦸", "⭐"]
        new_avatar = st.selectbox("Avatar", avatars)
        if st.button("Register", type="primary", use_container_width=True):
            if new_user and new_name and sel_team:
                td = team_opts[sel_team]
                try:
                    session.sql(f"""INSERT INTO {DB}.FANS (USERNAME, DISPLAY_NAME, FAVORITE_TEAM_ID, AVATAR_EMOJI, BIO)
                        VALUES ('{new_user.replace("'","''")}', '{new_name.replace("'","''")}', {td['TEAM_ID']}, '{new_avatar}', '{new_bio.replace("'","''")}')""").collect()
                    fr = q(f"SELECT FAN_ID FROM {DB}.FANS WHERE USERNAME = '{new_user.replace(chr(39), chr(39)+chr(39))}'")
                    fid = fr[0]["FAN_ID"]
                    session.sql(f"INSERT INTO {DB}.FAN_TEAM_LOYALTY (FAN_ID, TEAM_ID, IS_PRIMARY) VALUES ({fid}, {td['TEAM_ID']}, TRUE)").collect()
                    session.sql(f"INSERT INTO {DB}.FAN_LEADERBOARD (FAN_ID) VALUES ({fid})").collect()
                    st.session_state.fan_id = int(fid)
                    st.session_state.fan_name = new_name
                    tinfo = q(f"SELECT SHORT_NAME FROM {DB}.IPL_TEAMS WHERE TEAM_ID = {td['TEAM_ID']}")
                    st.session_state.fan_team = tinfo[0]["SHORT_NAME"] if tinfo else ""
                    st.session_state.fan_emoji = new_avatar
                    st.success(f"Welcome to IPL Fan Connect, {new_name}!")
                    st.rerun()
                except Exception as e:
                    if "duplicate" in str(e).lower() or "unique" in str(e).lower():
                        st.error("Username already taken. Try another.")
                    else:
                        st.error(f"Registration failed: {e}")
            else:
                st.warning("Please fill in all required fields.")

    if st.session_state.fan_id:
        st.divider()
        st.subheader("Your Profile")
        profile = qdf(f"""SELECT f.*, t.TEAM_NAME, t.SHORT_NAME FROM {DB}.FANS f
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID = t.TEAM_ID WHERE f.FAN_ID = {st.session_state.fan_id}""")
        if len(profile) > 0:
            p = profile.iloc[0]
            tc = TEAMS.get(p["SHORT_NAME"], {})
            lb = q(f"SELECT * FROM {DB}.FAN_LEADERBOARD WHERE FAN_ID = {st.session_state.fan_id}")
            lb = lb[0] if lb else {}
            pc1, pc2 = st.columns([1, 2])
            with pc1:
                st.markdown(f"### {p['AVATAR_EMOJI']} {p['DISPLAY_NAME']}")
                st.caption(f"@{p['USERNAME']}")
                st.markdown(f"**Team:** {tc.get('name', p['TEAM_NAME'])}")
                if p['BIO']:
                    st.markdown(f"*{p['BIO']}*")
            with pc2:
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Reactions", lb.get("TOTAL_REACTIONS", 0))
                m2.metric("Discussions", lb.get("TOTAL_DISCUSSIONS", 0))
                m3.metric("Predictions", f"{lb.get('CORRECT_PREDICTIONS',0)}/{lb.get('TOTAL_PREDICTIONS',0)}")
                m4.metric("Fan Score", lb.get("FAN_SCORE", 0))


# ══════════════════════════════════════════════════════════════
# LIVE MATCH
# ══════════════════════════════════════════════════════════════
elif page == "Live Match":
    st.markdown('<div class="ipl-header"><h2>📺 Live Match Center</h2><p>Ball-by-ball action with real-time fan reactions</p></div>', unsafe_allow_html=True)

    matches = qdf(f"SELECT * FROM {DB}.IPL_MATCHES_2025 ORDER BY CASE STATUS WHEN 'LIVE' THEN 1 WHEN 'COMPLETED' THEN 2 ELSE 3 END, MATCH_DATE")
    if len(matches) == 0:
        st.info("No matches available yet.")
    else:
        labels = []
        for _, m in matches.iterrows():
            tag = {"LIVE": "🔴 LIVE", "COMPLETED": "Completed", "UPCOMING": "Upcoming"}.get(m["STATUS"], "")
            labels.append(f"#{m['MATCH_NUMBER']}: {m['TEAM1_SHORT']} vs {m['TEAM2_SHORT']} ({tag})")
        sel = st.selectbox("Select Match", range(len(labels)), format_func=lambda i: labels[i])
        match = matches.iloc[sel]
        mid = int(match["MATCH_ID"])
        t1, t2 = match["TEAM1_SHORT"], match["TEAM2_SHORT"]
        tc1, tc2 = TEAMS.get(t1, {}), TEAMS.get(t2, {})
        is_live = match["STATUS"] == "LIVE"

        if match["STATUS"] == "UPCOMING":
            st.info("Match hasn't started yet. Check back on match day.")
        elif is_live:
            # Auto-refreshing live fragment
            @st.experimental_fragment(run_every="12s")
            def live_match_view():
                # Simulate a new ball
                simulate_ball(mid, t1, t2)

                # Re-fetch match status (might have completed)
                current = q(f"SELECT STATUS, WINNER, WIN_MARGIN, TEAM1_SCORE, TEAM2_SCORE FROM {DB}.IPL_MATCHES_2025 WHERE MATCH_ID = {mid}")
                cm = current[0] if current else None

                if cm and cm["STATUS"] == "COMPLETED":
                    st.success(f"Match Over! {cm['WINNER']} won by {cm['WIN_MARGIN']}")
                    st.markdown(f"**{t1}** {cm['TEAM1_SCORE']} vs **{t2}** {cm['TEAM2_SCORE']}")
                else:
                    st.markdown('<span class="live-badge">LIVE</span>', unsafe_allow_html=True)

                # Fetch all ball data
                feed = qdf(f"SELECT * FROM {DB}.MATCH_BALL_FEED WHERE MATCH_ID = {mid} ORDER BY INNINGS_NUM, OVER_NUM, BALL_NUM")
                if len(feed) > 0:
                    innings_nums = sorted(feed["INNINGS_NUM"].unique())

                    for inn in innings_nums:
                        inn_data = feed[feed["INNINGS_NUM"] == inn]
                        last = inn_data.iloc[-1]
                        batting = last["BATTING_TEAM"]
                        btc = TEAMS.get(batting, {})

                        st.markdown(f"""
                        <div style="text-align:center;padding:10px 0;">
                            <div style="color:#8898aa;">Innings {inn} &middot; {batting} batting</div>
                            <div class="live-score">{last['CUMULATIVE_SCORE']}</div>
                            <div style="color:#8898aa;">Over {last['OVER_NUM']}.{last['BALL_NUM']}</div>
                        </div>
                        """, unsafe_allow_html=True)

                        # Momentum chart
                        momentum = []
                        cumul = 0
                        for _, b in inn_data.iterrows():
                            cumul += int(b["RUNS"]) + int(b.get("EXTRAS", 0))
                            momentum.append(cumul)
                        chart_df = pd.DataFrame({"Ball": range(1, len(momentum) + 1), "Runs": momentum})
                        st.area_chart(chart_df.set_index("Ball"), color=btc.get("color", "#e8652a"))

                        # Last 6 balls
                        st.caption("Recent Balls")
                        recent = inn_data.iloc[-6:].iloc[::-1] if len(inn_data) >= 6 else inn_data.iloc[::-1]
                        for _, b in recent.iterrows():
                            css_class = "ball-item"
                            tag = ""
                            if b["IS_WICKET"]:
                                css_class += " wicket"; tag = " W"
                            elif b["IS_SIX"]:
                                css_class += " six"; tag = " SIX"
                            elif b["IS_BOUNDARY"]:
                                css_class += " boundary"; tag = " FOUR"
                            elif b["RUNS"] > 0:
                                tag = f" +{b['RUNS']}"
                            st.markdown(f"""<div class="{css_class}">
                                <strong>{b['OVER_NUM']}.{b['BALL_NUM']}</strong>{tag}
                                &middot; {b['BATSMAN']} vs {b['BOWLER']}
                                &mdash; {b['COMMENTARY']}
                            </div>""", unsafe_allow_html=True)

                        with st.expander("Full Commentary"):
                            for _, b in inn_data.iloc[::-1].iterrows():
                                css_class = "ball-item"
                                tag = ""
                                if b["IS_WICKET"]:
                                    css_class += " wicket"; tag = " W"
                                elif b["IS_SIX"]:
                                    css_class += " six"; tag = " SIX"
                                elif b["IS_BOUNDARY"]:
                                    css_class += " boundary"; tag = " FOUR"
                                elif b["RUNS"] > 0:
                                    tag = f" +{b['RUNS']}"
                                st.markdown(f"""<div class="{css_class}">
                                    <strong>{b['OVER_NUM']}.{b['BALL_NUM']}</strong>{tag}
                                    &middot; {b['BATSMAN']} vs {b['BOWLER']}
                                    &mdash; {b['COMMENTARY']}
                                </div>""", unsafe_allow_html=True)

            live_match_view()
        else:
            # Completed match - static view
            with st.container(border=True):
                hc1, hc2, hc3 = st.columns([2, 1, 2])
                with hc1:
                    st.markdown(f"**{match['TEAM1_NAME']}**")
                    if match["TEAM1_SCORE"]:
                        st.markdown(f"### {match['TEAM1_SCORE']}")
                with hc2:
                    st.markdown(f"**{match['STATUS']}**")
                with hc3:
                    st.markdown(f"**{match['TEAM2_NAME']}**")
                    if match["TEAM2_SCORE"]:
                        st.markdown(f"### {match['TEAM2_SCORE']}")
                st.caption(f"{match['VENUE']} &middot; {match['MATCH_DATE']}")
                if match["WINNER"]:
                    st.success(f"{match['WINNER']} won by {match['WIN_MARGIN']}")

            feed = qdf(f"SELECT * FROM {DB}.MATCH_BALL_FEED WHERE MATCH_ID = {mid} ORDER BY INNINGS_NUM, OVER_NUM, BALL_NUM")
            if len(feed) > 0:
                innings_nums = sorted(feed["INNINGS_NUM"].unique())
                tabs = st.tabs([f"Innings {i}" for i in innings_nums])
                for idx, inn in enumerate(innings_nums):
                    with tabs[idx]:
                        inn_data = feed[feed["INNINGS_NUM"] == inn]
                        last = inn_data.iloc[-1]
                        sc1, sc2, sc3 = st.columns(3)
                        sc1.metric("Batting", last['BATTING_TEAM'])
                        sc2.metric("Score", last['CUMULATIVE_SCORE'])
                        sc3.metric("Overs", f"{last['OVER_NUM']}.{last['BALL_NUM']}")

                        momentum = []
                        cumul = 0
                        for _, b in inn_data.iterrows():
                            cumul += int(b["RUNS"]) + int(b.get("EXTRAS", 0))
                            momentum.append(cumul)
                        chart_df = pd.DataFrame({"Ball": range(1, len(momentum) + 1), "Runs": momentum})
                        st.area_chart(chart_df.set_index("Ball"), color=tc1.get("color", "#e8652a") if inn == 1 else tc2.get("color", "#e8652a"))

                        with st.expander("Ball-by-ball Commentary"):
                            for _, b in inn_data.iloc[::-1].iterrows():
                                css_class = "ball-item"
                                tag = ""
                                if b["IS_WICKET"]:
                                    css_class += " wicket"; tag = " W"
                                elif b["IS_SIX"]:
                                    css_class += " six"; tag = " SIX"
                                elif b["IS_BOUNDARY"]:
                                    css_class += " boundary"; tag = " FOUR"
                                elif b["RUNS"] > 0:
                                    tag = f" +{b['RUNS']}"
                                st.markdown(f"""<div class="{css_class}">
                                    <strong>{b['OVER_NUM']}.{b['BALL_NUM']}</strong>{tag}
                                    &middot; {b['BATSMAN']} vs {b['BOWLER']}
                                    &mdash; {b['COMMENTARY']}
                                </div>""", unsafe_allow_html=True)

        # Reactions
        st.divider()
        st.subheader("React to this Match")
        if st.session_state.fan_id:
            cols = st.columns(len(REACTIONS))
            for i, (emoji, name) in enumerate(REACTIONS.items()):
                with cols[i]:
                    cnt = q(f"SELECT COUNT(*) as C FROM {DB}.FAN_REACTIONS WHERE MATCH_ID={mid} AND REACTION_TYPE='{emoji}'")[0]["C"]
                    if st.button(f"{emoji} {cnt}", key=f"r_{mid}_{i}", use_container_width=True):
                        session.sql(f"INSERT INTO {DB}.FAN_REACTIONS (FAN_ID, MATCH_ID, REACTION_TYPE) VALUES ({st.session_state.fan_id},{mid},'{emoji}')").collect()
                        session.sql(f"UPDATE {DB}.FAN_LEADERBOARD SET TOTAL_REACTIONS=TOTAL_REACTIONS+1, FAN_SCORE=FAN_SCORE+1 WHERE FAN_ID={st.session_state.fan_id}").collect()
                        st.rerun()
        else:
            st.info("Login to react to matches.")


# ══════════════════════════════════════════════════════════════
# DISCUSSIONS
# ══════════════════════════════════════════════════════════════
elif page == "Discussions":
    st.markdown('<div class="ipl-header"><h2>💬 Match Discussions</h2><p>Share your thoughts with fellow fans</p></div>', unsafe_allow_html=True)

    matches = qdf(f"SELECT * FROM {DB}.IPL_MATCHES_2025 WHERE STATUS IN ('LIVE','COMPLETED') ORDER BY MATCH_DATE DESC")
    if len(matches) == 0:
        st.info("No matches to discuss yet.")
    else:
        labels = [f"#{m['MATCH_NUMBER']}: {m['TEAM1_SHORT']} vs {m['TEAM2_SHORT']} ({m['STATUS']})" for _, m in matches.iterrows()]
        sel = st.selectbox("Match Thread", range(len(labels)), format_func=lambda i: labels[i])
        mid = int(matches.iloc[sel]["MATCH_ID"])

        if st.session_state.fan_id:
            c1, c2 = st.columns([4, 1])
            with c1:
                new_msg = st.text_input("Your message", max_chars=500, placeholder="Share your thoughts...", key="disc_input", label_visibility="collapsed")
            with c2:
                post_btn = st.button("Post", type="primary", use_container_width=True)
            if post_btn and new_msg:
                session.sql(f"INSERT INTO {DB}.MATCH_DISCUSSIONS (MATCH_ID, FAN_ID, MESSAGE) VALUES ({mid},{st.session_state.fan_id},'{new_msg.replace(chr(39),chr(39)+chr(39))}')").collect()
                session.sql(f"UPDATE {DB}.FAN_LEADERBOARD SET TOTAL_DISCUSSIONS=TOTAL_DISCUSSIONS+1, FAN_SCORE=FAN_SCORE+2 WHERE FAN_ID={st.session_state.fan_id}").collect()
                st.rerun()
        else:
            st.info("Login to join the discussion.")

        st.divider()

        team_filter = st.selectbox("Filter by team", ["All Teams"] + list(TEAMS.keys()))
        where_team = f"AND t.SHORT_NAME = '{team_filter}'" if team_filter != "All Teams" else ""
        disc = qdf(f"""SELECT d.*, f.DISPLAY_NAME, f.AVATAR_EMOJI, f.USERNAME, t.SHORT_NAME as TEAM_SHORT
            FROM {DB}.MATCH_DISCUSSIONS d JOIN {DB}.FANS f ON d.FAN_ID=f.FAN_ID
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID=t.TEAM_ID
            WHERE d.MATCH_ID={mid} {where_team} ORDER BY d.CREATED_AT DESC""")

        if len(disc) > 0:
            for _, d in disc.iterrows():
                tc = TEAMS.get(d["TEAM_SHORT"], {})
                st.markdown(f"""<div class="disc-msg" style="border-left-color:{tc.get('color','#2a3f5f')};">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div>
                            <strong>{d['AVATAR_EMOJI']} {d['DISPLAY_NAME']}</strong>
                            <span style="color:#8898aa;font-size:0.85em;margin-left:4px;">{d['TEAM_SHORT']}</span>
                        </div>
                        <span style="color:#8898aa;font-size:0.78em;">{str(d['CREATED_AT'])[:16]}</span>
                    </div>
                    <div style="margin-top:4px;color:#d0d0d0;">{d['MESSAGE']}</div>
                </div>""", unsafe_allow_html=True)
        else:
            st.caption("No messages yet. Start the conversation.")


# ══════════════════════════════════════════════════════════════
# PREDICTIONS
# ══════════════════════════════════════════════════════════════
elif page == "Predictions":
    st.markdown('<div class="ipl-header"><h2>🎯 Match Predictions</h2><p>Predict outcomes and climb the leaderboard</p></div>', unsafe_allow_html=True)

    tab_make, tab_results = st.tabs(["Make Predictions", "My Results"])

    with tab_make:
        pred_matches = qdf(f"SELECT * FROM {DB}.IPL_MATCHES_2025 WHERE STATUS IN ('LIVE','UPCOMING') ORDER BY MATCH_DATE")
        if len(pred_matches) == 0:
            st.info("No upcoming matches to predict.")
        else:
            for _, m in pred_matches.iterrows():
                mp = int(m["MATCH_ID"])
                t1, t2 = m["TEAM1_SHORT"], m["TEAM2_SHORT"]

                with st.container(border=True):
                    st.markdown(f"**{m['TEAM1_NAME']}** vs **{m['TEAM2_NAME']}**")
                    st.caption(f"{m['VENUE']} &middot; {m['MATCH_DATE']}")

                    if st.session_state.fan_id:
                        existing = {e["PREDICTION_TYPE"]: e["PREDICTION_VALUE"] for e in q(f"SELECT PREDICTION_TYPE, PREDICTION_VALUE FROM {DB}.MATCH_PREDICTIONS WHERE FAN_ID={st.session_state.fan_id} AND MATCH_ID={mp}")}
                        pc1, pc2 = st.columns(2)
                        with pc1:
                            if "WINNER" in existing:
                                st.success(f"Winner prediction: {existing['WINNER']}")
                            else:
                                pick = st.radio(f"Winner (Match #{m['MATCH_NUMBER']})?", [t1, t2], horizontal=True, key=f"pw_{mp}")
                                if st.button("Predict Winner", key=f"bw_{mp}"):
                                    session.sql(f"INSERT INTO {DB}.MATCH_PREDICTIONS (FAN_ID,MATCH_ID,PREDICTION_TYPE,PREDICTION_VALUE) VALUES ({st.session_state.fan_id},{mp},'WINNER','{pick}')").collect()
                                    st.rerun()
                        with pc2:
                            if "TOTAL_RUNS" in existing:
                                st.success(f"Runs prediction: {existing['TOTAL_RUNS']}")
                            else:
                                runs = st.select_slider(f"Total runs (Match #{m['MATCH_NUMBER']})?", ["Under 300", "300-330", "330-360", "360-400", "400+"], key=f"pr_{mp}")
                                if st.button("Predict Runs", key=f"br_{mp}"):
                                    session.sql(f"INSERT INTO {DB}.MATCH_PREDICTIONS (FAN_ID,MATCH_ID,PREDICTION_TYPE,PREDICTION_VALUE) VALUES ({st.session_state.fan_id},{mp},'TOTAL_RUNS','{runs}')").collect()
                                    st.rerun()
                    else:
                        st.info("Login to make predictions.")

    with tab_results:
        if st.session_state.fan_id:
            preds = qdf(f"""SELECT p.*, m.TEAM1_SHORT, m.TEAM2_SHORT, m.MATCH_NUMBER
                FROM {DB}.MATCH_PREDICTIONS p JOIN {DB}.IPL_MATCHES_2025 m ON p.MATCH_ID=m.MATCH_ID
                WHERE p.FAN_ID={st.session_state.fan_id} ORDER BY p.CREATED_AT DESC""")
            if len(preds) > 0:
                correct = len(preds[preds["IS_CORRECT"] == True])
                total_judged = len(preds[preds["IS_CORRECT"].notna()])
                st.metric("Accuracy", f"{correct}/{total_judged}" if total_judged > 0 else "Pending")
                result_data = []
                for _, p in preds.iterrows():
                    status = {True: "Correct", False: "Wrong"}.get(p["IS_CORRECT"], "Pending") if pd.notna(p["IS_CORRECT"]) else "Pending"
                    result_data.append({
                        "Match": f"#{p['MATCH_NUMBER']} {p['TEAM1_SHORT']} vs {p['TEAM2_SHORT']}",
                        "Type": p["PREDICTION_TYPE"],
                        "Prediction": p["PREDICTION_VALUE"],
                        "Result": status,
                        "Points": int(p["POINTS_EARNED"]) if pd.notna(p["POINTS_EARNED"]) else 0,
                    })
                st.dataframe(pd.DataFrame(result_data), use_container_width=True, hide_index=True)
            else:
                st.caption("No predictions yet.")
        else:
            st.info("Login to see your prediction results.")


# ══════════════════════════════════════════════════════════════
# LEADERBOARD
# ══════════════════════════════════════════════════════════════
elif page == "Leaderboard":
    st.markdown('<div class="ipl-header"><h2>🏆 Fan Leaderboard</h2><p>Who is the ultimate IPL super fan?</p></div>', unsafe_allow_html=True)

    tab_fans, tab_teams = st.tabs(["Top Fans", "Team Rankings"])

    with tab_fans:
        lb = qdf(f"""SELECT l.*, f.DISPLAY_NAME, f.AVATAR_EMOJI, f.USERNAME, t.SHORT_NAME as TS, t.TEAM_NAME
            FROM {DB}.FAN_LEADERBOARD l JOIN {DB}.FANS f ON l.FAN_ID=f.FAN_ID
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID=t.TEAM_ID ORDER BY l.FAN_SCORE DESC""")
        if len(lb) > 0:
            lb_display = []
            for idx, r in lb.iterrows():
                rank = idx + 1
                medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"#{rank}")
                lb_display.append({
                    "Rank": medal,
                    "Fan": f"{r['AVATAR_EMOJI']} {r['DISPLAY_NAME']}",
                    "Team": r["TS"],
                    "Reactions": int(r["TOTAL_REACTIONS"]),
                    "Discussions": int(r["TOTAL_DISCUSSIONS"]),
                    "Predictions": f"{r['CORRECT_PREDICTIONS']}/{r['TOTAL_PREDICTIONS']}",
                    "Score": int(r["FAN_SCORE"]),
                })
            st.dataframe(pd.DataFrame(lb_display), use_container_width=True, hide_index=True)
        else:
            st.caption("No leaderboard data yet.")

    with tab_teams:
        tlb = qdf(f"""SELECT t.TEAM_NAME, t.SHORT_NAME, COUNT(f.FAN_ID) as FANS,
            COALESCE(SUM(l.FAN_SCORE),0) as SCORE, COALESCE(SUM(l.TOTAL_REACTIONS),0) as REACTS,
            COALESCE(SUM(l.TOTAL_DISCUSSIONS),0) as MSGS
            FROM {DB}.IPL_TEAMS t LEFT JOIN {DB}.FANS f ON t.TEAM_ID=f.FAVORITE_TEAM_ID
            LEFT JOIN {DB}.FAN_LEADERBOARD l ON f.FAN_ID=l.FAN_ID
            GROUP BY t.TEAM_NAME, t.SHORT_NAME ORDER BY SCORE DESC""")
        if len(tlb) > 0:
            team_display = []
            for idx, r in tlb.iterrows():
                team_display.append({
                    "Rank": idx + 1,
                    "Team": r["TEAM_NAME"],
                    "Fans": int(r["FANS"]),
                    "Reactions": int(r["REACTS"]),
                    "Posts": int(r["MSGS"]),
                    "Total Score": int(r["SCORE"]),
                })
            st.dataframe(pd.DataFrame(team_display), use_container_width=True, hide_index=True)
        else:
            st.caption("No team data yet.")


# ══════════════════════════════════════════════════════════════
# TEAM HUB
# ══════════════════════════════════════════════════════════════
elif page == "Team Hub":
    st.markdown('<div class="ipl-header"><h2>🏟 Team Hub</h2><p>Explore IPL teams and their fan communities</p></div>', unsafe_allow_html=True)

    teams_df = qdf(f"SELECT * FROM {DB}.IPL_TEAMS ORDER BY TEAM_NAME")
    team_opts = {r['TEAM_NAME']: r for _, r in teams_df.iterrows()}
    sel = st.selectbox("Select Team", list(team_opts.keys()))
    team = team_opts[sel]
    ts = team["SHORT_NAME"]
    tc = TEAMS.get(ts, {})

    with st.container(border=True):
        oc1, oc2 = st.columns([1, 3])
        with oc1:
            st.markdown(f"### {tc.get('icon', '🏏')}")
        with oc2:
            st.markdown(f"### {team['TEAM_NAME']}")
            st.caption(f"{team['HOME_CITY']} &middot; Est. {team['FOUNDED_YEAR']} &middot; {tc.get('war_cry', '')}")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Trophy Cabinet")
        trophies = qdf(f"SELECT * FROM {DB}.IPL_WINNERS WHERE WINNER = '{team['TEAM_NAME']}'")
        if len(trophies) > 0:
            st.metric("Titles Won", len(trophies))
            for _, t in trophies.iterrows():
                st.markdown(f"- **{t['SEASON_YEAR']}** at {t['VENUE']}")
        else:
            st.caption("No titles yet.")
        ru = qdf(f"SELECT * FROM {DB}.IPL_WINNERS WHERE RUNNER_UP = '{team['TEAM_NAME']}'")
        if len(ru) > 0:
            st.caption(f"Runner-up: {len(ru)} time(s)")

    with c2:
        st.subheader("Fan Community")
        tfans = qdf(f"SELECT DISPLAY_NAME, AVATAR_EMOJI, USERNAME, BIO FROM {DB}.FANS WHERE FAVORITE_TEAM_ID = {team['TEAM_ID']} ORDER BY JOINED_AT DESC")
        st.metric("Registered Fans", len(tfans))
        if len(tfans) > 0:
            fan_list = []
            for _, f in tfans.iterrows():
                fan_list.append({
                    "Fan": f"{f['AVATAR_EMOJI']} {f['DISPLAY_NAME']}",
                    "Username": f"@{f['USERNAME']}",
                    "Bio": f['BIO'] or "",
                })
            st.dataframe(pd.DataFrame(fan_list), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("IPL Finals History")
    finals = qdf(f"SELECT * FROM {DB}.IPL_FINAL_SCORES WHERE TEAM_1='{team['TEAM_NAME']}' OR TEAM_2='{team['TEAM_NAME']}' ORDER BY SEASON_YEAR DESC")
    if len(finals) > 0:
        finals_display = []
        for _, f in finals.iterrows():
            finals_display.append({
                "Season": int(f["SEASON_YEAR"]),
                "Team 1": f["TEAM_1"],
                "Score 1": f["TEAM_1_SCORE"],
                "Team 2": f["TEAM_2"],
                "Score 2": f["TEAM_2_SCORE"],
                "Winner": f["WINNER"],
                "Margin": f["WIN_MARGIN"],
            })
        st.dataframe(pd.DataFrame(finals_display), use_container_width=True, hide_index=True)
    else:
        st.caption("No IPL final appearances found.")


# ══════════════════════════════════════════════════════════════
# FAN FINDER
# ══════════════════════════════════════════════════════════════
elif page == "Fan Finder":
    st.markdown('<div class="ipl-header"><h2>🤝 Fan Finder</h2><p>Discover fans who share your team loyalty and match passion</p></div>', unsafe_allow_html=True)

    if not st.session_state.fan_id:
        st.info("Login first to find fans who match your interests.")
    else:
        my_team = st.session_state.fan_team
        tc = TEAMS.get(my_team, {})

        with st.container(border=True):
            st.markdown(f"**Your Team:** {tc.get('icon', '')} {tc.get('name', '')} &middot; *{tc.get('war_cry', '')}*")

        st.subheader("Your Team's Fans")
        fellow = qdf(f"""
            SELECT f.DISPLAY_NAME, f.AVATAR_EMOJI, f.USERNAME, f.BIO,
                   COALESCE(l.FAN_SCORE,0) as SCORE, COALESCE(l.TOTAL_REACTIONS,0) as REACTS, COALESCE(l.TOTAL_DISCUSSIONS,0) as MSGS
            FROM {DB}.FANS f LEFT JOIN {DB}.FAN_LEADERBOARD l ON f.FAN_ID=l.FAN_ID
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID=t.TEAM_ID
            WHERE t.SHORT_NAME='{my_team}' AND f.FAN_ID != {st.session_state.fan_id}
            ORDER BY SCORE DESC
        """)
        if len(fellow) > 0:
            fellow_display = []
            for _, f in fellow.iterrows():
                fellow_display.append({
                    "Fan": f"{f['AVATAR_EMOJI']} {f['DISPLAY_NAME']}",
                    "Username": f"@{f['USERNAME']}",
                    "Bio": f['BIO'] or "",
                    "Reactions": int(f['REACTS']),
                    "Posts": int(f['MSGS']),
                    "Score": int(f['SCORE']),
                })
            st.dataframe(pd.DataFrame(fellow_display), use_container_width=True, hide_index=True)
        else:
            st.caption("You're the first fan of this team. Spread the word!")

        st.divider()
        st.subheader("Rivalry Corner")
        st.caption("Compare your team's fan engagement against a rival")
        rival_team = st.selectbox("Pick a rival team", [t for t in TEAMS.keys() if t != my_team],
                                   format_func=lambda t: f"{TEAMS[t]['name']}")
        rtc = TEAMS.get(rival_team, {})

        rivals = qdf(f"""
            SELECT f.DISPLAY_NAME, f.AVATAR_EMOJI, f.USERNAME, COALESCE(l.FAN_SCORE,0) as SCORE
            FROM {DB}.FANS f LEFT JOIN {DB}.FAN_LEADERBOARD l ON f.FAN_ID=l.FAN_ID
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID=t.TEAM_ID
            WHERE t.SHORT_NAME='{rival_team}' ORDER BY SCORE DESC
        """)
        if len(rivals) > 0:
            st.markdown(f"**{len(rivals)}** {rtc.get('name', '')} fans")
            rival_display = []
            for _, r in rivals.iterrows():
                rival_display.append({
                    "Fan": f"{r['AVATAR_EMOJI']} {r['DISPLAY_NAME']}",
                    "Username": f"@{r['USERNAME']}",
                    "Score": int(r['SCORE']),
                })
            st.dataframe(pd.DataFrame(rival_display), use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Fan Battle")
        st.caption(f"{tc.get('name', my_team)} vs {rtc.get('name', rival_team)} - Total Fan Engagement")

        my_score = q(f"""SELECT COALESCE(SUM(l.FAN_SCORE),0) as S FROM {DB}.FANS f
            JOIN {DB}.FAN_LEADERBOARD l ON f.FAN_ID=l.FAN_ID
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID=t.TEAM_ID WHERE t.SHORT_NAME='{my_team}'""")[0]["S"]
        rival_score = q(f"""SELECT COALESCE(SUM(l.FAN_SCORE),0) as S FROM {DB}.FANS f
            JOIN {DB}.FAN_LEADERBOARD l ON f.FAN_ID=l.FAN_ID
            JOIN {DB}.IPL_TEAMS t ON f.FAVORITE_TEAM_ID=t.TEAM_ID WHERE t.SHORT_NAME='{rival_team}'""")[0]["S"]

        bc1, bc2 = st.columns(2)
        bc1.metric(f"{my_team}", f"{my_score} pts")
        bc2.metric(f"{rival_team}", f"{rival_score} pts")

        total_s = max(my_score + rival_score, 1)
        my_pct = (my_score / total_s) * 100
        rival_pct = (rival_score / total_s) * 100
        st.markdown(f"""
        <div class="comp-bar">
            <div class="comp-seg" style="width:{my_pct}%;background:{tc.get('color','#666')};">{my_team} {my_pct:.0f}%</div>
            <div class="comp-seg" style="width:{rival_pct}%;background:{rtc.get('color','#666')};">{rival_team} {rival_pct:.0f}%</div>
        </div>
        """, unsafe_allow_html=True)
