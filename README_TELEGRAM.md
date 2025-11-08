# FIDO Life Simulator - Telegram Bot

**Version:** 3.1 ✅
**Status:** 100% Feature Complete

A Python 3 port of the classic FidoNet life simulator game, adapted for Telegram.

📚 **[Documentation Index](DOCS_INDEX.md)** - Navigate all project documentation

## About

Experience life in the FidoNet era (1990s)! Progress from a simple User to a Network Coordinator (NC) by:
- Managing your computer equipment
- Reading and participating in echo conferences
- Working to earn money
- Managing your reputation and skills
- Dealing with hardware failures and daily life challenges

## Original Game

This is a Python 3 conversion of the original C++ game "FIDO v1.8" by Yuri Nesterenko.
Original game files are in the `c_src/` directory.

## Installation

### Prerequisites

- Python 3.7 or higher
- A Telegram Bot Token (get one from [@BotFather](https://t.me/botfather))

### Setup

1. **Clone or download this repository**

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Create your Telegram bot:**
   - Open Telegram and search for [@BotFather](https://t.me/botfather)
   - Send `/newbot` command
   - Follow instructions to create a bot
   - Copy the bot token

4. **Set your bot token:**

**On Linux/Mac:**
```bash
export TELEGRAM_BOT_TOKEN='your_token_here'
```

**On Windows (Command Prompt):**
```cmd
set TELEGRAM_BOT_TOKEN=your_token_here
```

**On Windows (PowerShell):**
```powershell
$env:TELEGRAM_BOT_TOKEN='your_token_here'
```

5. **Run the bot:**
```bash
python run_bot.py
```

## How to Play

### Starting the Game

1. Find your bot in Telegram
2. Send `/start` to begin
3. Click **🆕 Новая игра** button
4. Follow the prompts to:
   - Choose your city (23 cities available: Moscow, Saint Petersburg, and 21 more)
   - Select country stability (stable/unstable)
   - Enter your player name

### Game Interface

The bot uses **button-based interface** for easy interaction:

**Main Menu Buttons:**
```
📊 Статус     💻 BBS
📚 Учёба      🔧 Улучшения
💾 Софт       👥 Друзья
💼 Работа     😴 Спать
🎮 Развлечься ⏭ След. день
```

**Available Commands:**
- `/start` - Start the bot and show main menu
- `/status` - View detailed player status
- `/bbs` - Call a BBS to upload/download files
- `/study` - Enroll in university or courses
- `/upgrade` - Upgrade computer equipment
- `/soft` - Software management (install OS, check viruses, buy software)
- `/friends` - Borrow money from friends
- `/work` - Find or quit job
- `/sleep` - Sleep to restore energy
- `/entertainment` - Boost mood by having fun
- `/endday` - End current day (auto-saves)
- `/save` - Manually save your game
- `/load` - Load your saved game

### Game Mechanics

**Status Progression:**
- User (start) → Point (reputation 32+) → Node (128+) → NC (1000+)

**Resources:**
- **Money:** Earned through work, spent on equipment and living expenses
- **Time:** 20 hours per day to allocate between activities
- **Mood:** Keep it high to avoid depression (game over at 0%)
- **Fatigue:** Sleep at least 6 hours to avoid penalties
- **Reputation:** Increases through echo participation and achievements

**Skills (3 Professional Areas):**
- **Programming** - from SU.SOFTW echo, programming jobs, and software for work
- **Hardware** - from SU.HARDW echo, hardware jobs, better equipment reliability
- **Trading** - from trading jobs and PVT.EXCH echoes, better upgrade prices

**Echo Conferences (11 Types):**
- **NETMAIL** - Private mail (increases mood, gains friends)
- **LOCAL.PVT** - Local messages
- **\*POINT** - Point administration (for Nodes to manage points)
- **PVT.EXCH.COMPUTER** - Hardware trading (increases trading skill)
- **PVT.EXCH.BLACK.LOG** - Black market (shows equipment reliability)
- **RU.ANEKDOT** - Jokes (boosts mood, risk of [+] from moderator)
- **\*JOB** - Job opportunities (search for work)
- **VERY.COOL** - Useful tips (saves time or earns money)
- **SU.HARDW** - Hardware discussions (increases hardware skill)
- **SU.SOFTW** - Programming discussions (increases programming skill)
- **File echoes** - Software and antivirus downloads

**BBS System (10 BBS):**
- Call BBS to connect
- Upload your software (earn reputation)
- Download new software (watch upload/download ratio!)
- Read echo conferences from BBS
- Avoid uploading viruses (instant ban!)

**Work System:**
- Find jobs through \*JOB echo (1-6 random offers)
- Interview based on your skills
- Work daily (except weekends) to earn salary
- Salary paid monthly
- Random bonuses/penalties based on performance
- Special offers at high reputation (USA, shop jobs)

**Study System:**
- **University:** 4 years, needs skill 30+, stipend $30-50/month, deferment from army
- **Courses:** 3 months, costs $100/month, quick skill growth
- Study intensity: 10%-200% (affects grades and time spent)
- Exams and sessions twice per year
- Can be expelled for poor grades (average < 3.0)

**Army System (for males):**
- Automatic draft in January/June (if >2 months since last check)
- Military office call in April/October (1/7 chance)
- Options to avoid: bribe ($500) or ask friends for help
- University gives 4-year deferment
- Stable country: mandatory draft, unstable: can avoid

**Software System:**
- **6 Operating Systems:** MSDOS, Windows 3.11, Windows 95, Windows NT, OS/2, Linux
- **Install OS:** Takes time, can fail (based on skill)
- **Antivirus:** Check and clean viruses (effectiveness depends on antivirus age)
- **Buy Software:** Antivirus ($10), work software (increases skill), games (increases mood)

**Economic System:**
- **Country Stability** affects gameplay:
  - **Stable:** No crises, fixed software prices, mandatory draft
  - **Unstable:** Random crises, variable prices, can avoid draft
- **Economic Crises** (unstable country only):
  - Financial crisis (1/60): lose up to 50% of money
  - Unemployment crisis (1/50): lose job
  - Salary reduction (1/40): salary decreases 1-50%

**Social System:**
- **Friends:** Gain/lose based on communication style
  - Read-only (Style=0): slow friend gain
  - Active (Style=1-2): moderate friend gain
  - Flame (Style=3): fast skill gain, but lose friends
- **Borrow money:** From friends until end of month
- **Moderator [+]:** Can get banned for 92 days after 3 [+]
- **Life events:** Random loans, debt repayment

**Equipment:**
- **Computers:** 286 → 386DX40 → 486DX2/66 → 486DX100 → Pentium-133 → Pentium-166 → Pentium Pro 200
- **Modems:** 2400 → 9600 → 14400 → 21600 → 28800 → 33600 bps
- **HDDs:** 20MB → 40MB → 120MB → 540MB → 850MB → 1.2GB → 2.5GB
- Equipment wears out over time (can fail)

**Tips:**
- Sleep at least 6 hours per day to avoid fatigue
- Read echoes to increase reputation and skills
- Upgrade equipment to read echoes faster
- Keep your mood above 30% to avoid depression
- Don't let debt exceed $5000 (game over!)
- Weekend is Sunday - no work or university classes
- BBS removes bans on New Year's Day
- Save only on Sundays to avoid reputation penalty

## ✅ Implemented Features (100%)

**ALL features from the original FIDO v1.8 are fully implemented!**

### Core Systems
- ✅ Complete game mechanics (time, money, mood, fatigue)
- ✅ 4 status levels: User → Point → Node → NC
- ✅ 3 professional skills with progression
- ✅ Equipment wear and upgrades

### Communication
- ✅ 11 echo conferences with unique effects
- ✅ 10 BBS with upload/download and virus system
- ✅ Full ASCII art BBS welcome screens (up to 2000 characters)

### Progression
- ✅ Full work system (job search, interview, salary, events)
- ✅ **Special job offers** (USA job, shop business) - v2.2
- ✅ Complete study system (university and courses)
- ✅ Full army system (draft, military office, deferments)
- ✅ **Point management system** (for Point+ players) - v3.0 NEW!

### Software & Equipment
- ✅ 6 operating systems with installation
- ✅ Software shop (antivirus, work software, games)
- ✅ Antivirus and virus checking

### Events & Economy
- ✅ Economic crises in unstable countries
- ✅ Social system (friends, loans, [+] from moderators)
- ✅ Random life events (theft, findings, loans)
- ✅ Work events (bonuses, penalties)

### Technical
- ✅ Save/load system (per-user, auto-save)
- ✅ Russian language interface with inline keyboards
- ✅ User isolation (independent games)
- ✅ Full Telegram bot integration

### Game Endings
- ✅ 3 Good endings: USA job, Shop business, NC status
- ✅ 3 Bad endings: Army draft, Depression, Debt

## Project Structure

```
fido/
├── models.py           # Core data models (Person, Echo, BBS, Date)
├── game_logic.py       # Game logic (~1650 lines, all mechanics)
├── telegram_bot.py     # Telegram bot interface (~1300 lines)
├── run_bot.py          # Launcher script
├── requirements.txt    # Python dependencies
├── c_src/              # Original C++ source files
│   ├── FIDO.CPP       # Original game logic
│   ├── DATE.CPP       # Date handling
│   └── WNDS.C         # Original UI code
├── *.BBS               # BBS welcome screens (ASCII art)
└── saves/              # Save files (created automatically)
```

## Save System

Games are automatically saved:
- When ending the day (`/endday` or **⏭ След. день** button)
- Can be manually saved with `/save` or **💾 Сохранить** button
- Saved to `saves/game_{user_id}.pkl` using Python's pickle
- Each Telegram user has their own independent save file
- Load with `/load` or **📂 Загрузить игру** button

## Credits

- **Original game:** Yuri Nesterenko (YuN) - FIDO v1.8 (1997-1998)
- **Python/Telegram conversion:** This project (2025)
- **Version:** 3.1
- **Code:** ~5,500+ lines of Python
- **Tests:** 81 unit tests (100% passing)
- **Documentation:** 12 comprehensive .md files
- **Cities:** 23 (22 from original + Dzerzhinsk)
- **Status:** 100% Feature Complete ✅

## License

This is a fan conversion of freeware software. The original game was distributed freely.
Please respect the original author's work.

## Documentation

📚 **[DOCS_INDEX.md](DOCS_INDEX.md)** - Complete documentation index

**Key Documents:**
- **[PROJECT_COMPLETE.md](PROJECT_COMPLETE.md)** - Final project status (100% complete!)
- **[CHANGELOG.md](CHANGELOG.md)** - Version history
- **[НЕРЕАЛИЗОВАННЫЙ_ФУНКЦИОНАЛ.md](НЕРЕАЛИЗОВАННЫЙ_ФУНКЦИОНАЛ.md)** - Feature tracking (Russian)
- **[TECHNICAL_NOTES.md](TECHNICAL_NOTES.md)** - Technical solutions and fixes
- **[ENV_SETUP.md](ENV_SETUP.md)** - Setup instructions
- **[TESTING.md](TESTING.md)** - Testing guide

## Support

If you encounter issues:
1. Check that your bot token is correctly set
2. Ensure Python 3.7+ is installed
3. Verify dependencies are installed: `pip install -r requirements.txt`
4. Check the console for error messages
5. Make sure to run `python run_bot.py` (not telegram_bot.py directly)

Enjoy your FidoNet journey! 🎮📞💾
