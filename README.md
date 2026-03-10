# TeleScout

A fast, self-hosted job-hunting pipeline that monitors your Telegram groups, instantly scores every message using a local keyword engine, and displays results on a clean, responsive dashboard—all with **zero API costs** for classification.

## Features

- **Local AI Pipeline**: Collects and scores Telegram messages locally. No third-party API keys required for classification.
- **Smart Job Matching**: 
  - **S-Tier**: Perfect matches for your specific roles.
  - **A-Tier**: Strong keyword matches within your industry.
  - **B-Tier**: General job postings to explore.
- **Configurable Keywords**: Edit S-Tier, A-Tier, and detection keywords easily from the UI Settings page.
- **Advanced Dashboard**: Filter jobs by industry, source group, skill tags, time period, and match tier.
- **Zero Configuration Run**: Real-time message streaming with a one-command startup script.

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Telegram API credentials from [my.telegram.org/apps](https://my.telegram.org/apps)

### Automatic Setup (Recommended)

1. Clone the repository and navigate to the directory:
   ```bash
   git clone https://github.com/yourusername/TeleScout.git
   cd TeleScout
   ```

2. Create a virtual environment:
   ```bash
   python -m venv .venv
   ```

3. Activate it:
   - **Windows**: `.venv\Scripts\activate`
   - **macOS/Linux**: `source .venv/bin/activate`

4. Run the starter script:
   ```bash
   python start.py
   ```
   *On first run, you will be prompted to enter your Telegram credentials in the terminal and the app will configure itself automatically.*

## Security and Privacy

TeleScout is built for privacy:
- Your credentials (`.env`) are explicitly git-ignored.
- All session and database files remain local.
- Classification happens locally so your data isn't shared with 3rd-party services.

## License

This project is open-source and available under the [MIT License](LICENSE).
