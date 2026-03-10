
import tkinter as tk
from tkinter import Label, Button, Frame
from PIL import Image, ImageTk
import random
from collections import Counter
import json
from pathlib import Path

# ----------------------------
# Config
# ----------------------------
TEAM_CAP = 3  # per-team injury cap

# Welsh cap configuration (existing logic)
WELSH_CAP_DEFAULT = 1
SPECIAL_WELSH_CAP = {
    "Tenby Rums": 2,
    "Nantgaredig Nighthawks": 2,
}

def get_welsh_cap(team: str) -> int:
    return SPECIAL_WELSH_CAP.get(team, WELSH_CAP_DEFAULT)

# Keeper cap configuration (new)
KEEPER_CAP_DEFAULT = 1
SPECIAL_KEEPER_CAP = {
    "Aberystwyth Arrows": 2,
    "Bala Barbarians": 3,
    "Caernarfon Casuals": 2,
    "Colwyn Bay Centurions": 2,
    "Cardiff Crocodiles": 3,
}

def get_keeper_cap(team: str) -> int:
    return SPECIAL_KEEPER_CAP.get(team, KEEPER_CAP_DEFAULT)

# Fixed layout widths
LEFT_WIDTH = 420
CENTER_WIDTH = 980
RIGHT_WIDTH = 520
WINDOW_WIDTH = LEFT_WIDTH + CENTER_WIDTH + RIGHT_WIDTH
WINDOW_HEIGHT = 1080

# ----------------------------
# Data loading helpers
# ----------------------------

def to_bool(val: str) -> bool:
    """Robust bool parser for isKeeper: accepts True/False, 1/0, yes/no (case-insensitive)."""
    if val is None:
        return False
    s = val.strip().lower()
    return s in ("true", "1", "yes", "y")


def load_players(file_path):
    """
    Supports:
    - 'name,team,nationality'
    - 'name,team,nationality,isKeeper'
    Defaults isKeeper=False if missing or malformed.
    """
    players = []
    with open(file_path, 'r', encoding='utf-8') as file:
        for line in file:
            parts = [p.strip() for p in line.strip().split(',')]
            if len(parts) >= 3:
                name, team, nationality = parts[:3]
                is_keeper = False
                if len(parts) >= 4:
                    is_keeper = to_bool(parts[3])
                players.append({'name': name, 'team': team, 'nationality': nationality, 'isKeeper': is_keeper})
    return players


def load_reasons(file_path):
    """Reads one reason per line, returns a list of strings."""
    reasons = []
    with open(file_path, 'r', encoding='utf-8') as file:
        for line in file:
            reason = line.strip()
            if reason:
                reasons.append(reason)
    return reasons


def load_flag_image(country):
    try:
        image_path = f"flags/{country}.png"
        image = Image.open(image_path)
        image = image.resize((500, 300), Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(image)
    except Exception as e:
        print(f"Error loading image for {country}: {e}")
        return None

# NEW: eliminated teams loader (JSON list or .txt fallback)

def load_eliminated_teams(filepath_json: str = 'eliminated_teams.json', filepath_txt: str = 'eliminated_teams.txt') -> list:
    jf = Path(filepath_json)
    if jf.exists():
        try:
            data = json.loads(jf.read_text(encoding='utf-8'))
            if isinstance(data, list):
                return [str(x).strip() for x in data if str(x).strip()]
        except Exception:
            pass
    tf = Path(filepath_txt)
    if tf.exists():
        try:
            return [line.strip() for line in tf.read_text(encoding='utf-8').splitlines() if line.strip()]
        except Exception:
            pass
    return []

# ----------------------------
# Helpers
# ----------------------------

def remove_all_instances_of_player(name):
    """Remove all entries for a player name from available_players."""
    global available_players
    available_players = [p for p in available_players if p['name'] != name]


def render_team_sidebar():
    """
    Build the left sidebar labels for all teams present at run start.
    Only shows 'injured_count/3' for each team.
    """
    for w in left_list_frame.winfo_children():
        w.destroy()
    team_labels.clear()
    team_pool = Counter(p['team'] for p in available_players)
    for team in sorted(team_pool.keys()):
        lbl = Label(
            left_list_frame,
            text=f"{team}: 0/{TEAM_CAP}",
            font=("Helvetica", 18),
            anchor="w",
            justify="left",
            wraplength=LEFT_WIDTH-20
        )
        lbl.pack(fill="x", padx=10, pady=2)
        team_labels[team] = lbl


def update_team_sidebar():
    """Update left sidebar to show only 'injured/3' per team."""
    all_teams = sorted(set(list(team_labels.keys()) + list(team_injury_counts.keys())))
    for team in all_teams:
        injured = team_injury_counts.get(team, 0)
        text = f"{team}: {injured}/{TEAM_CAP}"
        if team in team_labels:
            team_labels[team].config(text=text)
        else:
            lbl = Label(
                left_list_frame,
                text=text,
                font=("Helvetica", 18),
                anchor="w",
                justify="left",
                wraplength=LEFT_WIDTH-20
            )
            lbl.pack(fill="x", padx=10, pady=2)
            team_labels[team] = lbl


def append_injury_to_right_panel(player, reason):
    """Add the revealed injury to the right-hand list (Team on one line, Player on next, then Reason)."""
    right_text.config(state="normal")
    right_text.insert("end", f"{player['team']}\n")
    right_text.insert("end", f"{player['name']}\n")
    right_text.insert("end", f"Reason: {reason}\n\n")
    right_text.see("end")
    right_text.config(state="disabled")

# ----------------------------
# App setup (layout: left/center/right)
# ----------------------------
root = tk.Tk()
root.title("Ouch-o-Matic 3000")
root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")

# LEFT (fixed width)
left_frame = Frame(root, width=LEFT_WIDTH, height=WINDOW_HEIGHT)
left_frame.pack(side="left", fill="y")
left_frame.pack_propagate(False)
left_title = Label(left_frame, text="Team injuries", font=("Helvetica", 22))
left_title.pack(pady=(10, 0))
left_list_frame = Frame(left_frame)
left_list_frame.pack(fill="both", expand=True, padx=10, pady=10)
team_labels = {}  # team -> Label

# CENTER (fixed width)
center_frame = Frame(root, width=CENTER_WIDTH, height=WINDOW_HEIGHT)
center_frame.pack(side="left", fill="both", expand=False)
center_frame.pack_propagate(False)
status_label = Label(center_frame, text="Press Start to begin", font=("Helvetica", 28),
                     wraplength=CENTER_WIDTH-40, justify="center")
status_label.pack(pady=10)
flag_label = Label(center_frame)
flag_label.pack(pady=10)
team_label = Label(center_frame, text="", font=("Helvetica", 42),
                   wraplength=CENTER_WIDTH-40, justify="center")
team_label.pack(pady=8)
player_label = Label(center_frame, text="", font=("Helvetica", 72),
                     wraplength=CENTER_WIDTH-40, justify="center")
player_label.pack(pady=8)
reason_label = Label(center_frame, text="", font=("Helvetica", 24),
                     justify="center", wraplength=CENTER_WIDTH-60)
reason_label.pack(pady=10)

# RIGHT (fixed width)
right_frame = Frame(root, width=RIGHT_WIDTH, height=WINDOW_HEIGHT)
right_frame.pack(side="right", fill="y")
right_frame.pack_propagate(False)
right_title = Label(right_frame, text="Injured players", font=("Helvetica", 22),
                    wraplength=RIGHT_WIDTH-20, justify="left")
right_title.pack(pady=(10, 0))
right_text = tk.Text(
    right_frame,
    font=("Helvetica", 16),
    width=1,
    height=30,
    wrap="word",
    state="disabled"
)
right_text.pack(padx=10, pady=10, fill="both", expand=True)
right_scroll = tk.Scrollbar(right_frame, command=right_text.yview)
right_text.config(yscrollcommand=right_scroll.set)
right_scroll.pack(side="right", fill="y")

# Buttons (center)
button_frame = Frame(center_frame)
button_frame.pack(pady=10)
start_button = Button(button_frame, text="Start (Groups)", font=("Helvetica", 26))
start_button.pack(side="left", padx=10)
knockout_button = Button(button_frame, text="Start (Knockouts)", font=("Helvetica", 26))
knockout_button.pack(side="left", padx=10)
next_button = Button(button_frame, text="Next", font=("Helvetica", 26), state="disabled")
# Keep Next hidden at start; pack later when needed

# ----------------------------
# Globals
# ----------------------------
players = load_players('Players.txt')
reasons = load_reasons('Reasons.txt')
available_players = []  # per run
available_reasons = []  # per run
selected_player = None
selected_reason = None
injured_count = 0
shown_count = 0
busy = False  # prevents overlapping sequences
team_injury_counts = {}  # total injuries per team in current run
team_welsh_injuries = {}  # Welsh injuries per team in current run
team_keeper_injuries = {}  # Keeper injuries per team in current run (NEW)

# Knockout controls
is_knockout_mode = False
eliminated_teams = []

# ----------------------------
# Selection helpers with Welsh & Keeper caps
# ----------------------------

def is_player_eligible(p) -> bool:
    """Check the team cap (3), Welsh cap, and Keeper cap for the candidate."""
    team = p['team']
    # Total injuries per team
    if team_injury_counts.get(team, 0) >= TEAM_CAP:
        return False
    # Welsh cap
    if p['nationality'] == 'Wales':
        if team_welsh_injuries.get(team, 0) >= get_welsh_cap(team):
            return False
    # Keeper cap
    if p.get('isKeeper', False):
        if team_keeper_injuries.get(team, 0) >= get_keeper_cap(team):
            return False
    return True


def compute_max_possible_with_caps(max_daily: int = 20) -> int:
    """
    Compute the maximum possible injuries we could reveal today,
    respecting:
      - TEAM_CAP (3 per team)
      - Welsh cap (1 per team, except specials = 2)
      - Keeper cap (1 per team, except listed specials)
    and the number of reasons and the hard daily limit (max_daily).

    Per team upper bound uses:
      min(
         TEAM_CAP,
         team_total,
         allowed_welsh + non_welsh_count,
         allowed_keepers + non_keeper_count
      )
    """
    team_total = Counter(p['team'] for p in available_players)
    team_welsh = Counter(p['team'] for p in available_players if p['nationality'] == 'Wales')
    team_non_welsh = {t: team_total[t] - team_welsh[t] for t in team_total}
    team_keepers = Counter(p['team'] for p in available_players if p.get('isKeeper', False))
    team_non_keepers = {t: team_total[t] - team_keepers[t] for t in team_total}

    max_by_team = 0
    for t in team_total:
        allowed_welsh = min(team_welsh[t], get_welsh_cap(t))
        allowed_keepers = min(team_keepers[t], get_keeper_cap(t))
        upper = min(
            TEAM_CAP,
            team_total[t],
            allowed_welsh + team_non_welsh[t],
            allowed_keepers + team_non_keepers[t]
        )
        max_by_team += upper

    return min(max_daily, max_by_team, len(available_reasons))

# ----------------------------
# Sequence functions
# ----------------------------

def display_flags_sequence(correct_country, index=0, max_index=50):
    """Show fast random flags, then correct flag, then reveal reason/team/player."""
    global busy
    if index < max_index:
        random_country = random.choice([p['nationality'] for p in players]) if players else correct_country
        img = load_flag_image(random_country)
        if img:
            flag_label.config(image=img)
            flag_label.image = img
        root.after(20, lambda: display_flags_sequence(correct_country, index + 1, max_index))
    else:
        img = load_flag_image(correct_country)
        if img:
            flag_label.config(image=img)
            flag_label.image = img
        
        root.after(2000, lambda: reason_label.config(
            text="Reason:\n" + (selected_reason or "No reason available")
        ))
        root.after(4000, lambda: team_label.config(text=selected_player['team'] if selected_player else ""))
        root.after(8000, lambda: player_label.config(text=selected_player['name'] if selected_player else ""))
        # Finish sequence after last reveal (update team counts then)
        root.after(9000, finish_sequence)


def start_reveal_for_one_player():
    """Pick a random eligible player & reason, remove all instances, and run the reveal."""
    global selected_player, selected_reason, busy, shown_count
    if busy:
        return
    if shown_count >= injured_count:
        return

    # Build the eligible set according to all caps
    eligible_players = [p for p in available_players if is_player_eligible(p)]

    if not eligible_players or not available_reasons:
        status_label.config(
            text=f"Revealed {shown_count} of {injured_count}. No eligible players or reasons left."
        )
        next_button.pack_forget()
        start_button.pack(side="left", padx=10)
        knockout_button.pack(side="left", padx=10)
        start_button.config(state="normal", text="Start (Groups)")
        knockout_button.config(state="normal", text="Start (Knockouts)")
        return

    busy = True
    next_button.config(state="disabled")

    # Clear center text areas
    flag_label.config(image="")
    flag_label.image = None
    team_label.config(text="")
    player_label.config(text="")
    reason_label.config(text="")

    # Choose eligible player and reason
    selected_player = random.choice(eligible_players)
    selected_reason = available_reasons.pop(random.randrange(len(available_reasons)))

    # Remove ALL INSTANCES of this player from the pool (no repeats this run)
    remove_all_instances_of_player(selected_player['name'])

    # IMPORTANT: Update counters only after reveal (in finish_sequence)
    correct_country = selected_player['nationality']
    display_flags_sequence(correct_country)


def finish_sequence():
    """After reveal, update team count/sidebar, Welsh & Keeper counts, append to right list, handle buttons."""
    global busy, shown_count, injured_count, selected_player, selected_reason
    busy = False
    shown_count += 1

    # Update per-team injuries AFTER reveal
    if selected_player:
        team = selected_player['team']
        # Total injuries per team
        team_injury_counts[team] = team_injury_counts.get(team, 0) + 1
        # Welsh-specific count AFTER reveal
        if selected_player['nationality'] == 'Wales':
            team_welsh_injuries[team] = team_welsh_injuries.get(team, 0) + 1
        # Keeper-specific count AFTER reveal (NEW)
        if selected_player.get('isKeeper', False):
            team_keeper_injuries[team] = team_keeper_injuries.get(team, 0) + 1

    update_team_sidebar()

    # Append to right-hand list (Team, Player, Reason)
    if selected_player and selected_reason:
        append_injury_to_right_panel(selected_player, selected_reason)

    remaining = max(injured_count - shown_count, 0)
    status_label.config(
        text=f"Revealed {shown_count} of {injured_count} "
             f"{'' if remaining > 0 else 'All injuries revealed!'}"
    )

    if shown_count < injured_count:
        next_button.config(state="normal", text=f"Next ({remaining} left)")
        if not next_button.winfo_ismapped():
            next_button.pack(side="left", padx=10)
    else:
        next_button.pack_forget()
        start_button.pack(side="left", padx=10)
        knockout_button.pack(side="left", padx=10)
        start_button.config(state="normal", text="Start (Groups)")
        knockout_button.config(state="normal", text="Start (Knockouts)")
        status_label.config(text=f"All {injured_count} injuries revealed. Press a Start button to run a gameweek.")

# ----------------------------
# Flow control: Start & Next
# ----------------------------

def start_day(is_knockout: bool):
    global injured_count, shown_count, busy, available_players, available_reasons
    global team_injury_counts, team_welsh_injuries, team_keeper_injuries
    global is_knockout_mode, eliminated_teams

    is_knockout_mode = is_knockout

    # Disable & hide both start buttons while calculating
    start_button.config(state="disabled", text="Starting...")
    knockout_button.config(state="disabled", text="Starting...")
    start_button.pack_forget()
    knockout_button.pack_forget()
    next_button.pack_forget()
    next_button.config(state="disabled")

    busy = False
    shown_count = 0
    injured_count = 0

    # Fresh copies for the run
    base_pool = players.copy()

    # If in knockout mode, exclude eliminated teams
    if is_knockout_mode:
        if not eliminated_teams:
            eliminated_teams = load_eliminated_teams()
        if eliminated_teams:
            filtered = [p for p in base_pool if p['team'] not in set(eliminated_teams)]
        else:
            filtered = base_pool
        available_players = filtered
    else:
        available_players = base_pool

    available_reasons = reasons.copy()

    team_injury_counts = {}
    team_welsh_injuries = {}
    team_keeper_injuries = {}

    # Clear center and right areas
    flag_label.config(image="")
    flag_label.image = None
    team_label.config(text="")
    player_label.config(text="")
    reason_label.config(text="")
    status_label.config(text="Calculating injuries...")
    right_text.config(state="normal")
    right_text.delete("1.0", "end")
    right_text.config(state="disabled")

    # Render left sidebar from current pool (initially all 0/3)
    render_team_sidebar()

    def announce_injuries():
        global injured_count
        max_daily = 12 if is_knockout_mode else 20
        max_possible = compute_max_possible_with_caps(max_daily=max_daily)

        if max_possible == 0:
            if is_knockout_mode and eliminated_teams:
                status_text = "No eligible players or reasons left after excluding eliminated teams."
            else:
                status_text = "No eligible players or reasons available. Please check your data files."
            status_label.config(text=status_text)
            start_button.pack(side="left", padx=10)
            knockout_button.pack(side="left", padx=10)
            start_button.config(state="normal", text="Start (Groups)")
            knockout_button.config(state="normal", text="Start (Knockouts)")
            return

        injured_count = random.randint(1, max_possible)

        mode_label = "knockouts" if is_knockout_mode else "group stage"
        status_label.config(
            text=f"{injured_count} players are injured this gameweek ({mode_label}; "
                 f"team cap: {TEAM_CAP}, Welsh/keeper caps applied)."
        )
        next_button.config(state="normal", text=f"Next ({injured_count} left)")
        next_button.pack(side="left", padx=10)
        start_button.config(text="Start (Groups)")
        knockout_button.config(text="Start (Knockouts)")

    # Delay to mirror original UX
    root.after(5000, announce_injuries)


def on_start_groups():
    start_day(False)


def on_start_knockouts():
    start_day(True)


def on_next_clicked():
    start_reveal_for_one_player()

start_button.config(command=on_start_groups)
knockout_button.config(command=on_start_knockouts)
next_button.config(command=on_next_clicked)

# ----------------------------
# Auto-wrap on center resize (keeps middle text tidy if window changes)
# ----------------------------

def on_center_resize(event):
    w = event.width
    status_label.config(wraplength=w-40)
    team_label.config(wraplength=w-40)
    player_label.config(wraplength=w-40)
    reason_label.config(wraplength=w-60)

center_frame.bind("<Configure>", on_center_resize)

# ----------------------------
# Load data *after* functions so helpers exist
# ----------------------------
# (Moved from earlier location to avoid NameError if files missing during import)
# Note: In the original script these were already executed earlier; retaining here as well

# ----------------------------
# Run the app
# ----------------------------
root.mainloop()
