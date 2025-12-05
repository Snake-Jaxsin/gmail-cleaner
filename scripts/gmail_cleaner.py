import os
import pickle
import base64
import urllib.parse as urlparse
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from datetime import datetime, timedelta
import re

# Gmail API scope - modify permission includes delete
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

# Path configuration for Docker
CONFIG_DIR = '/app/config'
TOKENS_DIR = '/app/tokens'

def ensure_directories():
    """Ensure necessary directories exist"""
    os.makedirs(TOKENS_DIR, exist_ok=True)

def get_user_email():
    """Get user email for token file naming"""
    email = input("Enter your Gmail address (or press Enter for default): ").strip()
    if not email:
        return "default"
    # Sanitize email for filename
    return email.replace('@', '_at_').replace('.', '_dot_')

def get_gmail_service(user_email):
    """Authenticate and return Gmail service for specific user"""
    creds = None
    
    # User-specific token file
    token_file = os.path.join(TOKENS_DIR, f'token_{user_email}.pickle')
    credentials_file = os.path.join(CONFIG_DIR, 'credentials.json')
    
    # Token file stores the user's access and refresh tokens
    if os.path.exists(token_file):
        with open(token_file, 'rb') as token:
            creds = pickle.load(token)
    
    # If there are no valid credentials, let the user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_file):
                print(f"ERROR: credentials.json not found at {credentials_file}")
                print("Please mount your credentials.json file to the container.")
                return None
                
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_file, SCOPES)
            
            # Set redirect URI for installed app
            flow.redirect_uri = 'urn:ietf:wg:oauth:2.0:oob'
            
            print("\nAuthentication required. Please follow these steps:")
            print("1. Open the following URL in your browser:")
            
            # Get authorization URL with proper redirect
            auth_url, _ = flow.authorization_url(prompt='consent')
            print(f"\n{auth_url}\n")
            
            print("2. After authorizing, you'll see an authorization code.")
            print("3. Copy the authorization code and paste it below.")
            
            # Get authorization code from user
            auth_code = input("\nPaste the authorization code here: ").strip()
            
            if not auth_code:
                print("Error: No authorization code provided.")
                return None
            
            # Exchange code for token
            flow.fetch_token(code=auth_code)
            creds = flow.credentials
        
        # Save credentials for next run
        with open(token_file, 'wb') as token:
            pickle.dump(creds, token)
    
    return build('gmail', 'v1', credentials=creds)

def parse_date(date_str, format_hint=None):
    """Parse date string in multiple formats"""
    formats = [
        '%Y-%m-%d',      # 2024-11-30
        '%m-%d-%Y',      # 11-30-2024
        '%m/%d/%Y',      # 11/30/2024
        '%Y/%m/%d',      # 2024/11/30
        '%m-%d-%y',      # 11-30-24
        '%m/%d/%y',      # 11/30/24
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    print(f"Invalid date format: {date_str}")
    print("Supported formats: YYYY-MM-DD, MM-DD-YYYY, MM/DD/YYYY, etc.")
    return None

def display_date_options():
    """Display date format options to user"""
    print("\nDate Format Options:")
    print("1. MM-DD-YYYY (e.g., 11-30-2024)")
    print("2. YYYY-MM-DD (e.g., 2024-11-30)")
    print("3. MM/DD/YYYY (e.g., 11/30/2024)")
    choice = input("Choose date format (1-3, default=1): ").strip()
    
    formats = {
        '1': '%m-%d-%Y',
        '2': '%Y-%m-%d', 
        '3': '%m/%d/%Y'
    }
    return formats.get(choice, '%m-%d-%Y')

def get_deletion_scope():
    """Get deletion scope - quantity or date range"""
    print("\nDeletion Scope:")
    print("1. Delete specific QUANTITY (e.g., 50, 100 emails)")
    print("2. Delete by DATE RANGE (from X to Y)")
    print("3. Delete ALL emails from date FORWARD")
    
    choice = input("Choose option (1-3, default=1): ").strip()
    return choice

def get_quantity_option():
    """Get quantity to delete"""
    print("\nQuantity Options:")
    print("1. Delete specific number (e.g., 50, 100)")
    print("2. Delete in batches (e.g., delete 100 at a time)")
    
    choice = input("Choose option (1-2, default=1): ").strip()
    
    if choice == '2':
        batch_size = input("Enter batch size (default=100): ").strip()
        max_batches = input("Enter maximum number of batches (default=10): ").strip()
        return {
            'type': 'batch',
            'batch_size': int(batch_size) if batch_size.isdigit() else 100,
            'max_batches': int(max_batches) if max_batches.isdigit() else 10
        }
    else:
        quantity = input("Enter number of emails to delete: ").strip()
        return {
            'type': 'fixed',
            'quantity': int(quantity) if quantity.isdigit() else 50
        }

def get_date_range():
    """Get date range from user with flexible options"""
    print("\nDate Range Selection:")
    print("1. Delete emails OLDER than X days (recommended)")
    print("2. Delete emails BETWEEN two specific dates")
    print("3. Delete emails UP TO a specific date (older emails)")
    
    choice = input("Choose option (1-3, default=1): ").strip()
    
    if choice == '1':
        # Delete emails older than X days
        days_str = input("Enter number of days (delete emails older than this): ").strip()
        try:
            days = int(days_str)
            if days <= 0:
                print("Days must be a positive number")
                return None, None, None
            
            # Calculate cutoff date (emails older than this will be deleted)
            cutoff_date = datetime.now() - timedelta(days=days)
            # Set start to very old date, end to cutoff date
            start_date = datetime(2000, 1, 1)
            end_date = cutoff_date
            
            print(f"Will delete emails older than {cutoff_date.strftime('%Y-%m-%d')}")
            return start_date, end_date, 'older_than'
            
        except ValueError:
            print("Invalid number of days")
            return None, None, None
    
    date_format = display_date_options()
    
    if choice == '2':
        # Between two dates
        start_str = input(f"Enter START date ({datetime.now().strftime(date_format)}): ").strip()
        end_str = input(f"Enter END date ({datetime.now().strftime(date_format)}): ").strip()
        
        start_date = parse_date(start_str, date_format) if start_str else datetime.now()
        end_date = parse_date(end_str, date_format) if end_str else datetime.now()
        
        if not start_date or not end_date:
            return None, None, None
        
        return start_date, end_date, 'range'
        
    elif choice == '3':
        # Up to a specific date
        end_str = input(f"Enter END date (delete emails UP TO this date): ").strip()
        end_date = parse_date(end_str, date_format) if end_str else datetime.now()
        
        if not end_date:
            return None, None, None
            
        # Set start date to a very old date
        start_date = datetime(2000, 1, 1)
        return start_date, end_date, 'up_to'
        
    else:
        return get_date_range()  # Try again

def get_email_categories():
    """Allow user to select multiple email categories"""
    print("\nAvailable Email Categories:")
    print("NOTE: Gmail automatically categorizes emails. Choose the category you want to clean:")
    email_categories = [
        ('inbox', 'Primary Inbox (main emails)'),
        ('promotions', 'Promotions (marketing emails)'),
        ('updates', 'Updates (notifications, receipts)'),
        ('social', 'Social (social networks, forums)'),
        ('spam', 'Spam/Junk'),
        ('all', 'All Categories')
    ]
    
    # Display categories with numbers
    for i, (code, name) in enumerate(email_categories, 1):
        print(f"{i}. {name}")
    
    print("\nYou can select multiple categories by separating numbers with commas")
    print("Examples: '1', '1,3', '2,4,5', or '6' for all categories")
    
    while True:
        choice_input = input(f"Choose Email Category (1-{len(email_categories)}): ").strip()
        
        if not choice_input:
            print("Please select at least one category.")
            continue
        
        # Handle "all" selection
        if choice_input == '6':
            return ['all']
        
        try:
            # Parse multiple selections
            selected_numbers = [num.strip() for num in choice_input.split(',')]
            selected_categories = []
            
            for num in selected_numbers:
                if not num.isdigit():
                    raise ValueError(f"Invalid input: {num}")
                
                index = int(num) - 1
                if index < 0 or index >= len(email_categories):
                    raise ValueError(f"Number out of range: {num}")
                
                category_code = email_categories[index][0]
                # Don't add 'all' if other categories are selected
                if category_code != 'all':
                    selected_categories.append(category_code)
            
            if not selected_categories:
                print("Please select at least one valid category.")
                continue
            
            # Remove duplicates
            selected_categories = list(set(selected_categories))
            
            # Get display names for confirmation
            selected_names = []
            for code in selected_categories:
                for cat_code, cat_name in email_categories:
                    if cat_code == code:
                        selected_names.append(cat_name)
                        break
            
            print(f"\nSelected Email Categories: {', '.join(selected_names)}")
            confirm = input("Is this correct? (y/n): ").lower()
            if confirm == 'y':
                return selected_categories
            else:
                print("Let's try again...")
                
        except ValueError as e:
            print(f"Invalid input: {e}")
            print("Please enter numbers separated by commas (e.g., 1,3,5)")

def build_query(categories, start_date=None, end_date=None):
    """Build Gmail search query based on multiple Email Categories and optional date range"""
    query_parts = []
    
    # Date range filter (if provided) - FIXED LOGIC
    if start_date and end_date:
        # For emails older than X days, we want emails BEFORE the cutoff date
        if start_date.year == 2000:  # This indicates "older than" or "up to" logic
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
        else:
            # For date ranges, use both after and before
            query_parts.append(f"after:{start_date.strftime('%Y/%m/%d')}")
            query_parts.append(f"before:{end_date.strftime('%Y/%m/%d')}")
    
    # Handle multiple Email Categories - CORRECT GMAIL SYNTAX
    if 'all' in categories:
        # No category filter for 'all' - search everything
        pass
    else:
        # Build category filter using Gmail's actual search syntax
        if len(categories) == 1:
            category = categories[0]
            if category == 'promotions':
                query_parts.append("label:promotions")
            elif category == 'updates':
                query_parts.append("label:updates")
            elif category == 'social':
                query_parts.append("label:social")
            elif category == 'inbox':
                query_parts.append("in:inbox")
            elif category == 'spam':
                query_parts.append("in:spam")
        else:
            # Multiple categories - use OR logic with parentheses
            category_parts = []
            for category in categories:
                if category == 'promotions':
                    category_parts.append("label:promotions")
                elif category == 'updates':
                    category_parts.append("label:updates")
                elif category == 'social':
                    category_parts.append("label:social")
                elif category == 'inbox':
                    category_parts.append("in:inbox")
                elif category == 'spam':
                    category_parts.append("in:spam")
            
            if category_parts:
                # Gmail OR syntax: (query1 OR query2 OR query3)
                query_parts.append(f"({' OR '.join(category_parts)})")
    
    return " ".join(query_parts)

def get_category_display_names(categories):
    """Convert category codes to display names"""
    name_map = {
        'inbox': 'Inbox',
        'promotions': 'Promotions',
        'updates': 'Updates',
        'social': 'Social',
        'spam': 'Spam',
        'all': 'All Categories'
    }
    
    display_names = []
    for category in categories:
        if category in name_map:
            display_names.append(name_map[category])
    
    return display_names

def preview_emails(service, query, max_preview=5):
    """Preview emails that will be deleted"""
    try:
        results = service.users().messages().list(
            userId='me', 
            q=query,
            maxResults=max_preview
        ).execute()
        
        messages = results.get('messages', [])
        
        if not messages:
            print("No emails found matching your criteria.")
            return 0
        
        print(f"\nPreview of {len(messages)} emails:")
        print("-" * 60)
        
        # Show preview of emails
        for i, message in enumerate(messages):
            try:
                msg = service.users().messages().get(
                    userId='me', 
                    id=message['id'],
                    format='metadata',
                    metadataHeaders=['Subject', 'From', 'Date']
                ).execute()
                
                headers = {h['name']: h['value'] for h in msg.get('payload', {}).get('headers', [])}
                subject = headers.get('Subject', 'No Subject')[:50] + "..." if len(headers.get('Subject', '')) > 50 else headers.get('Subject', 'No Subject')
                from_email = headers.get('From', 'Unknown Sender')[:30] + "..." if len(headers.get('From', '')) > 30 else headers.get('From', 'Unknown Sender')
                date = headers.get('Date', 'Unknown Date')
                
                print(f"{i+1}. From: {from_email}")
                print(f"   Subject: {subject}")
                print(f"   Date: {date}")
                print()
                
            except Exception as e:
                print(f"{i+1}. Error retrieving email details: {str(e)}")
                print()
        
        return len(messages)
        
    except Exception as e:
        print(f"An error occurred while previewing: {str(e)}")
        return 0

def count_emails(service, query):
    """Count total emails matching query"""
    try:
        results = service.users().messages().list(
            userId='me', 
            q=query,
            maxResults=1
        ).execute()
        
        total_count = results.get('resultSizeEstimate', 0)
        return total_count
    except Exception as e:
        print(f"Error counting emails: {str(e)}")
        return 0

def delete_emails_by_quantity(service, query, quantity_config):
    """Delete specific quantity of emails"""
    try:
        if quantity_config['type'] == 'fixed':
            return delete_fixed_quantity(service, query, quantity_config['quantity'])
        else:
            return delete_in_batches(service, query, quantity_config['batch_size'], quantity_config['max_batches'])
            
    except Exception as e:
        print(f"An error occurred during deletion: {str(e)}")
        return 0

def delete_fixed_quantity(service, query, quantity):
    """Delete fixed quantity of emails"""
    deleted_count = 0
    
    while deleted_count < quantity:
        batch_size = min(100, quantity - deleted_count)
        
        try:
            results = service.users().messages().list(
                userId='me', 
                q=query,
                maxResults=batch_size
            ).execute()
            
            messages = results.get('messages', [])
            
            if not messages:
                break
            
            for message in messages:
                try:
                    service.users().messages().trash(
                        userId='me', 
                        id=message['id']
                    ).execute()
                    deleted_count += 1
                    print(f"Moved to trash email {deleted_count}/{quantity}")
                    
                    if deleted_count >= quantity:
                        break
                        
                except Exception as e:
                    print(f"Error deleting email: {str(e)}")
                    
        except Exception as e:
            print(f"Error retrieving messages: {str(e)}")
            break
    
    return deleted_count

def delete_in_batches(service, query, batch_size, max_batches):
    """Delete emails in batches with user confirmation between batches"""
    deleted_count = 0
    batch_number = 0
    
    while batch_number < max_batches:
        try:
            results = service.users().messages().list(
                userId='me', 
                q=query,
                maxResults=batch_size
            ).execute()
            
            messages = results.get('messages', [])
            
            if not messages:
                print("No more emails to delete.")
                break
            
            print(f"\nBatch {batch_number + 1}/{max_batches}: Found {len(messages)} emails")
            
            # Preview batch
            preview_emails(service, query, 3)
            
            confirm = input(f"Delete this batch of {len(messages)} emails? (y/n/stop): ").lower()
            if confirm == 'stop' or confirm == 'n':
                if confirm == 'n':
                    print("Skipping to next batch...")
                    continue
                else:
                    print("Stopping deletion.")
                    break
            
            # Delete batch
            batch_deleted = 0
            for message in messages:
                try:
                    service.users().messages().trash(
                        userId='me', 
                        id=message['id']
                    ).execute()
                    batch_deleted += 1
                    deleted_count += 1
                    print(f"  Moved to trash {batch_deleted}/{len(messages)} in batch")
                    
                except Exception as e:
                    print(f"  Error deleting email: {str(e)}")
            
            print(f"Batch {batch_number + 1} complete: {batch_deleted} emails deleted")
            batch_number += 1
            
            if len(messages) < batch_size:
                print("No more emails to delete.")
                break
                
        except Exception as e:
            print(f"Error processing batch: {str(e)}")
            break
    
    return deleted_count

def delete_emails_by_date(service, query, total_count):
    """Delete all emails matching date criteria"""
    try:
        batch_size = 100
        deleted_count = 0
        
        while deleted_count < total_count:
            # Get next batch of messages
            results = service.users().messages().list(
                userId='me', 
                q=query,
                maxResults=batch_size
            ).execute()
            
            messages = results.get('messages', [])
            
            if not messages:
                break
            
            # Delete messages in current batch
            for message in messages:
                try:
                    service.users().messages().trash(
                        userId='me', 
                        id=message['id']
                    ).execute()
                    deleted_count += 1
                    print(f"Moved to trash email {deleted_count}/{total_count}")
                except Exception as e:
                    print(f"Error deleting email: {str(e)}")
        
        return deleted_count
        
    except Exception as e:
        print(f"An error occurred during deletion: {str(e)}")
        return 0

def main():
    print("Gmail Email Deleter (Advanced Control)")
    print("=" * 50)
    
    # Ensure directories exist
    ensure_directories()
    
    # Get user email for multi-user support
    user_email = get_user_email()
    
    # Get multiple Email Categories
    selected_categories = get_email_categories()
    category_display_names = get_category_display_names(selected_categories)
    
    # Get deletion scope
    scope_choice = get_deletion_scope()
    
    quantity_config = None
    start_date, end_date = None, None
    date_range_type = None
    
    if scope_choice == '1':
        # Quantity-based deletion
        quantity_config = get_quantity_option()
        query = build_query(selected_categories)  # No date filter for quantity-based
    else:
        # Date-based deletion
        result = get_date_range()
        if not result or len(result) != 3:
            return
        start_date, end_date, date_range_type = result
        if not start_date or not end_date:
            return
        query = build_query(selected_categories, start_date, end_date)
    
    # Authenticate and get Gmail service
    try:
        service = get_gmail_service(user_email)
        if not service:
            return
        print("Successfully authenticated with Gmail.")
    except Exception as e:
        print(f"Authentication failed: {str(e)}")
        return
    
    # Build final query and get count
    print(f"Search query: {query}")
    
    total_count = count_emails(service, query)
    print(f"Total emails matching criteria: {total_count}")
    
    if total_count == 0:
        print("No emails to delete.")
        return
    
    # Preview emails
    preview_emails(service, query, 5)
    
    # Confirm deletion based on scope
    categories_text = ", ".join(category_display_names)
    
    if scope_choice == '1':
        # Quantity-based confirmation
        if quantity_config['type'] == 'fixed':
            confirm_msg = f"Delete {quantity_config['quantity']} emails from {categories_text} Email Categories?"
        else:
            confirm_msg = f"Delete emails from {categories_text} Email Categories in batches of {quantity_config['batch_size']} (max {quantity_config['max_batches']} batches)?"
    else:
        # Date-based confirmation
        date_msg = f"from {start_date.strftime('%m-%d-%Y')} to {end_date.strftime('%m-%d-%Y')}" if date_range_type == 'range' else f"from {start_date.strftime('%m-%d-%Y')} forward"
        confirm_msg = f"Delete ALL {total_count} emails from {categories_text} Email Categories {date_msg}?"
    
    confirm = input(f"\n{confirm_msg} (y/n): ").lower()
    if confirm != 'y':
        print("Deletion cancelled.")
        return
    
    # Perform deletion based on scope
    if scope_choice == '1':
        # Quantity-based deletion
        deleted_count = delete_emails_by_quantity(service, query, quantity_config)
    else:
        # Date-based deletion
        deleted_count = delete_emails_by_date(service, query, total_count)
    
    print(f"\nOperation complete: {deleted_count} emails moved to trash from {categories_text} Email Categories.")

if __name__ == '__main__':
    main()