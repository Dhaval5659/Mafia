# 🕵️‍♂️ Party & Mafia Game Manager

A unified, responsive local Flask dashboard for offline party game hosts/moderators supporting three games from one place:
- **Mafia** (`ALLOW_REVEAL = False`: strict zero-reveal guarantee—the host can NEVER see roles)
- **Spyfall** (`ALLOW_REVEAL = True`: includes optional End Game & Reveal + random starter player)
- **Undercover** (`ALLOW_REVEAL = True`: includes Civilians vs Undercover vs Mr. White + End Game & Reveal)

---

## ✨ Key Features

1. **One-Click Game Mode Switcher**:
   - Switch between **Mafia**, **Spyfall**, and **Undercover** right from the dashboard.
   - Each game dynamically renders its own settings and live **counts-only** breakdown.
2. **Dark Noir & White Theme Toggle**:
   - Uses Mafia's Dark Noir theme by default, with a **White Theme / Dark Theme** toggle button in the top navbar (saved in `localStorage`).
3. **100-Second Discussion Timer (Stopwatch)**:
   - Built-in countdown timer defaulting to **100 seconds** (`01:40`).
   - **Reset** always restores the default **100 seconds**.
   - Includes presets (`60s`, `100s`, `120s`, `180s`), custom seconds input, `-10s`/`+30s`/`+60s` quick buttons, offline Web Audio chime, and a fullscreen Focus Modal (`⛶`, Spacebar to Start/Pause, `R` to Reset).
4. **Shared SQLite Player Roster (`mafia.db`)**:
   - Stores only `id`, `name`, `email`, `in_game` (ON/OFF), and `created_at` — **never** stores roles, words, or locations.
   - Auto-imports from `data/players.json` if `mafia.db` is empty.
5. **Discreet Mobile-Safe Mafia Emails**:
   - Mafia emails use neutral borders and compact `16px` role text (no bright colored background badge) so nearby players cannot peek at someone's phone.

---

## 📁 Project Structure

```
├── app.py                     # Unified Flask server & REST API
├── database.py                # SQLite player roster storage (mafia.db)
├── mailer.py                  # Gmail SMTP delivery, batch sending & retry logic
├── games/
│   ├── __init__.py            # Dynamic game module loader
│   ├── mafia.py               # Mafia rules, discreet email HTML & strict no-reveal
│   ├── spyfall.py             # Spyfall rules, locations & reveal
│   └── undercover.py          # Undercover rules, word pairs & reveal
├── data/
│   ├── spyfall_locations.json # Built-in Spyfall locations & roles
│   └── undercover_words.json  # Built-in Undercover word pairs
├── templates/
│   └── index.html             # Unified responsive dashboard & modals
├── static/
│   ├── css/style.css          # Mafia Dark Noir + White theme + Timer styles
│   └── js/app.js              # Game switcher, roster, timer, theme toggle & modals
├── test_mafia.py              # Automated test suite (14 tests)
├── .env.example               # Gmail SMTP configuration template
└── requirements.txt           # Flask & python-dotenv
```

---

## 🚀 Setup & Run

1. Copy `.env.example` to `.env` and fill in your `GMAIL_ADDRESS` and 16-character `GMAIL_APP_PASSWORD` (requires 2-Step Verification enabled on Google).
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Run the server:
   ```powershell
   python app.py
   ```
4. Open `http://localhost:5000` in your browser.

---

## 🧪 Run Automated Tests

```powershell
python -m unittest test_mafia.py -v
```
