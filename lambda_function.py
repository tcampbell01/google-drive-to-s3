import json
import boto3
import os
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from googleapiclient.http import MediaIoBaseDownload
import io

def lambda_handler(event, context):
    """Lambda function to sync Google Drive files to S3"""
    
    # Initialize clients
    s3 = boto3.client('s3')
    secrets_client = boto3.client('secretsmanager')
    ssm_client = boto3.client('ssm')
    
    try:
        # Get Google OAuth credentials from Secrets Manager
        secret_response = secrets_client.get_secret_value(SecretId='drivesync/google-oauth')
        secret_data = json.loads(secret_response['SecretString'])
        
        # Extract credentials from nested structure
        token_data = secret_data['token']
        oauth_data = secret_data['oauth_client']['installed']
        
        # Build credentials
        creds_info = {
            'refresh_token': token_data['refresh_token'],
            'token_uri': 'https://oauth2.googleapis.com/token',
            'client_id': oauth_data['client_id'],
            'client_secret': oauth_data['client_secret'],
            'scopes': ['https://www.googleapis.com/auth/drive.readonly']
        }
        
        creds = Credentials.from_authorized_user_info(creds_info)
        service = build('drive', 'v3', credentials=creds)
        
        bucket_name = 'google-drivesync-backup'
        drive_folder_name = 'Mac Backup'
        
        print(f"Starting sync from '{drive_folder_name}' to S3 bucket '{bucket_name}'")
    
        # Find the backup folder
        query = f"name='{drive_folder_name}' and mimeType='application/vnd.google-apps.folder'"
        results = service.files().list(q=query, fields='files(id, name)').execute()
        folders = results.get('files', [])
        
        if not folders:
            error_msg = f'Folder "{drive_folder_name}" not found in Google Drive'
            print(error_msg)
            return {
                'statusCode': 404,
                'body': json.dumps(error_msg)
            }
        
        folder_id = folders[0]['id']
        print(f"Found folder '{drive_folder_name}' with ID: {folder_id}")
        
        synced_count = 0
        skipped_count = 0
        
        def sync_folder_recursive(folder_id, s3_prefix="google-drive-backup"):
            """Recursively sync a folder and its contents"""
            nonlocal synced_count, skipped_count
            
            # Get all items in current folder
            query = f"'{folder_id}' in parents and trashed=false"
            results = service.files().list(
                q=query,
                fields='files(id, name, size, modifiedTime, mimeType)',
                pageSize=1000
            ).execute()
            
            items = results.get('files', [])
            
            for item in items:
                item_id = item['id']
                item_name = item['name']
                mime_type = item.get('mimeType', '')
                
                if mime_type == 'application/vnd.google-apps.folder':
                    # It's a folder - recurse into it
                    print(f"Processing folder: {item_name}")
                    new_prefix = f"{s3_prefix}/{item_name}"
                    sync_folder_recursive(item_id, new_prefix)
                else:
                    # It's a file - download and upload
                    file_size = item.get('size', 'unknown')
                    s3_key = f"{s3_prefix}/{item_name}"
                    
                    # Skip Google Workspace files
                    if mime_type.startswith('application/vnd.google-apps.'):
                        print(f"Skipping Google Workspace file: {item_name} ({mime_type})")
                        skipped_count += 1
                        continue
                    
                    print(f"Processing file: {item_name} ({file_size} bytes)")
                    
                    # Check if file already exists in S3
                    try:
                        s3.head_object(Bucket=bucket_name, Key=s3_key)
                        print(f"  Skipping {item_name} - already exists in S3")
                        skipped_count += 1
                        continue
                    except Exception as e:
                        print(f"  Downloading {item_name} from Google Drive...")
                    
                    # Download file from Google Drive
                    request = service.files().get_media(fileId=item_id)
                    file_io = io.BytesIO()
                    downloader = MediaIoBaseDownload(file_io, request)
                    
                    done = False
                    while done is False:
                        status, done = downloader.next_chunk()
                        if status:
                            print(f"    Download progress: {int(status.progress() * 100)}%")
                    
                    # Upload to S3
                    file_io.seek(0)
                    print(f"  Uploading {item_name} to S3 at {s3_key}...")
                    s3.upload_fileobj(
                        file_io,
                        bucket_name,
                        s3_key,
                        ExtraArgs={'ServerSideEncryption': 'AES256'}
                    )
                    
                    synced_count += 1
                    print(f"  Successfully synced: {item_name}")
        
        # Start recursive sync from the main folder
        sync_folder_recursive(folder_id)
        
        result_msg = f'Sync complete: {synced_count} files uploaded, {skipped_count} files skipped'
        print(result_msg)
        
        return {
            'statusCode': 200,
            'body': json.dumps(result_msg)
        }
        
    except Exception as e:
        error_msg = f"Error during sync: {str(e)}"
        print(error_msg)
        import traceback
        traceback.print_exc()
        return {
            'statusCode': 500,
            'body': json.dumps(error_msg)
        }