#!/usr/bin/env python3

import json
from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes for Google Drive API
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']

def get_refresh_token():
    # You'll need to download your OAuth client credentials JSON file
    # from Google Cloud Console and put it in this directory
    credentials_file = 'client_credentials.json'  # Put your downloaded JSON file here
    
    flow = InstalledAppFlow.from_client_secrets_file(
        credentials_file, SCOPES)
    
    # This will open a browser window for authorization
    creds = flow.run_local_server(port=0)
    
    # Extract the credentials info
    token_info = {
        "token": {
            "refresh_token": creds.refresh_token,
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "token_uri": "https://oauth2.googleapis.com/token",
            "scopes": SCOPES
        }
    }
    
    print("Copy this JSON to AWS Secrets Manager:")
    print(json.dumps(token_info, indent=2))
    
    # Also save to file
    with open('aws_secret.json', 'w') as f:
        json.dump(token_info, f, indent=2)
    print("\nAlso saved to aws_secret.json file")
    
    return token_info

if __name__ == '__main__':
    get_refresh_token()