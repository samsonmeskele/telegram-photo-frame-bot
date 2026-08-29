# Telegram Photo Frame Bot

A Telegram bot that lets users pick a decorative frame and get their photo
sent back composited neatly inside it — with automatic aspect-ratio-aware
cropping so photos aren't stretched or distorted to fit.

## How it works

1. User sends `/frame` and sees previews of available frames with inline
   selection buttons.
2. User taps a frame, then sends a photo.
3. The bot crops the photo to match the frame's aspect ratio (centered
   crop, not a stretch), resizes it to fit exactly, and composites the
   frame PNG on top using its own transparency as a mask.
4. The finished image is sent back as a photo.

## Tech used

Python, [python-telegram-bot](https://docs.python-telegram-bot.org/) for
the Telegram Bot API integration, and [Pillow](https://python-pillow.org/)
for image cropping, resizing, and compositing.

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Create a bot and get a token:**
   Message [@BotFather](https://t.me/BotFather) on Telegram, run `/newbot`,
   and follow the prompts to get your bot token.

3. **Configure your token:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and paste your real token. This file is gitignored, so it's
   never committed.

4. **Add frame images:**
   Place transparent-center PNG frames inside the `frames/` folder, and
   register them in the `AVAILABLE_FRAMES` dictionary in `bot.py`.

5. **Run the bot:**
   ```bash
   python bot.py
   ```

## License

MIT — see [LICENSE](LICENSE).
