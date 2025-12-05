# Gmail Cleaner

A Dockerized Python tool to bulk delete Gmail emails by date range and category.

## What It Does

- Connects to your Gmail account via Google API
- Filters emails by category (inbox, promotions, updates, or all)
- Deletes emails within a specified date range
- Runs in an isolated Docker container for security

## Quick Start

### 1. Get Google API Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Gmail API
4. Create OAuth 2.0 Client ID for "Desktop application"
5. Download as `credentials.json` and place in `config/` folder

### 2. Run the Application

```bash
# Build and run
docker-compose build
docker-compose run gmail-cleaner
```

## How It Works

1. **First run**: Opens browser for Google OAuth authentication
2. **Authentication**: Saves tokens locally for future use
3. **Interactive**: Prompts you to select category and date range
4. **Safe**: Requires confirmation before deleting emails

## Email Categories

- `inbox` - Main inbox emails only
- `promotions` - Marketing/promotional emails
- `updates` - Notifications and updates
- `all` - All emails regardless of category

## Project Structure

```
gmail-cleaner/
├── config/
│   └── credentials.json    # Your Google API credentials
├── tokens/                 # Auto-generated auth tokens
├── scripts/
│   └── gmail_cleaner.py   # Main Python script
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Important Notes

⚠️ **Safety**: Deleted emails go to Trash (permanently deleted after 30 days)

🔒 **Security**: Keep your `credentials.json` file secure and never commit it

🧪 **Testing**: Test with a future date first to verify functionality

💾 **Persistence**: Authentication tokens are saved between runs