# Gmail Cleaner

[![Tests](https://github.com/Snake-Jaxsin/gmail-cleaner/workflows/Tests/badge.svg)](https://github.com/Snake-Jaxsin/gmail-cleaner/actions)
[![Python](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A Dockerized Python tool to automate Gmail email deletion by category and date range.

## Motivation

I got tired of manually deleting promotional emails, updates, and old messages from my Gmail inbox. This tool automates the process safely and efficiently, allowing me to clean up thousands of emails with just a few commands.

## What It Does

- **Safe Deletion**: Moves emails to trash (recoverable for 30 days)
- **Category Filtering**: Target specific email types (promotions, updates, social, spam)
- **Date-Based Cleanup**: Delete emails older than X days or within date ranges
- **Gmail API Integration**: Uses official Google APIs with OAuth authentication
- **Docker Containerized**: Runs in isolated environment, no local Python setup needed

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
make build
make run

# Or manually:
docker-compose build
docker-compose run gmail-cleaner
```

### 3. First Time Setup

1. The app will show a Google OAuth URL
2. Open the URL in your browser and authorize the app
3. Copy the authorization code back to the terminal
4. Choose email category and deletion criteria
5. Confirm deletion after preview

## Usage Examples

**Delete promotional emails older than 30 days:**
- Select "Promotions" category
- Choose "Delete emails older than X days"
- Enter "30"

**Clean up old notifications:**
- Select "Updates" category  
- Choose "Delete emails older than X days"
- Enter "7" (for 1 week old)

**Delete emails from specific date range:**
- Select any category
- Choose "Delete emails between dates"
- Enter start and end dates

## Email Categories

- **Inbox** - Primary inbox emails (excludes categorized emails)
- **Promotions** - Marketing and promotional emails
- **Updates** - Notifications, receipts, and updates
- **Social** - Social network notifications
- **Spam** - Spam/junk emails

## Development

```bash
# Run tests
make test

# Run with debug logging
make debug

# Clean up Docker resources
make clean
```

## Project Structure

```
gmail-cleaner/
├── config/
│   └── credentials.json    # Your Google API credentials (not included)
├── scripts/
│   ├── gmail_cleaner_api.py    # Main script (simple interface)
│   └── gmail_cleaner.py        # Advanced script (more options)
├── tests/                      # Unit tests
├── docker-compose.yml
├── Dockerfile
├── Makefile
└── requirements.txt
```

## Safety Features

✅ **Moves to Trash**: Emails go to Gmail trash, not permanently deleted

✅ **Preview Before Deletion**: Shows sample emails before confirming

✅ **Confirmation Required**: Must explicitly confirm before any deletion

✅ **Logging**: All actions are logged for transparency

## Troubleshooting

**"No emails found"**: Check if you're using the right category and date range

**Authentication errors**: Ensure `credentials.json` is in the `config/` folder

**Emails still visible**: Gmail web interface may cache results, check trash folder or refresh

**Debug mode**: Run `make debug` to see detailed logging

## Requirements

- Docker and Docker Compose
- Google Cloud Project with Gmail API enabled
- OAuth 2.0 credentials file

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes and add tests
4. Run tests: `make test`
5. Commit your changes: `git commit -am 'Add feature'`
6. Push to the branch: `git push origin feature-name`
7. Submit a pull request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

**Jesse Hernandez** - [Snake-Jaxsin](https://github.com/Snake-Jaxsin)

---

⭐ **Star this repo if it helped you clean up your Gmail!**