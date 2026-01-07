# Google Drive to S3 Backup Lambda

AWS Lambda function that monitors Google Drive for changes and backs up files to S3.

## Features

- 🔄 Incremental sync using Google Drive Changes API
- 📄 Converts Google Docs/Sheets/Slides to Office formats
- 🗂️ Maintains folder structure in S3
- 🔐 Secure credential storage in AWS Secrets Manager
- 📊 State tracking via AWS SSM Parameter Store

## AWS Services Used

- **Lambda**: Function execution
- **S3**: File storage (`google-drivesync-backup` bucket)
- **Secrets Manager**: OAuth credentials (`drivesync/google-oauth`)
- **SSM Parameter Store**: Sync state (`/drivesync/startPageToken`)
- **CloudWatch**: Logging and scheduling

## Deployment

1. **Package the function**:
   ```bash
   zip -r drive-to-s3-backup.zip drive_to_s3_backup.py
   ```

2. **Create Lambda function** in AWS Console:
   - Runtime: Python 3.9+
   - Upload the zip file
   - Set timeout to 15 minutes
   - Add environment variables (see below)

3. **Set up AWS resources**:
   - Create S3 bucket: `google-drivesync-backup`
   - Store Google OAuth credentials in Secrets Manager
   - Configure IAM role with necessary permissions

## Environment Variables

```
SECRET_ID = "drivesync/google-oauth"
SSM_PARAM = "/drivesync/startPageToken"
S3_BUCKET = "google-drivesync-backup"
S3_PREFIX = "drivesync"
```

## Google OAuth Credentials Format

Store in AWS Secrets Manager as JSON:
```json
{
  "token": {
    "refresh_token": "your_refresh_token",
    "client_id": "your_client_id",
    "client_secret": "your_client_secret",
    "token_uri": "https://oauth2.googleapis.com/token",
    "scopes": ["https://www.googleapis.com/auth/drive.readonly"]
  }
}
```

## Scheduling

Set up CloudWatch Events to trigger the Lambda:
- **Rate**: `rate(1 hour)` for hourly sync
- **Cron**: `cron(0 */6 * * ? *)` for every 6 hours

## Monitoring

- **CloudWatch Logs**: Function execution logs
- **CloudWatch Metrics**: Invocation count, duration, errors
- **Return Values**: `{"status": "ok", "uploaded": 5, "skipped": 12}`

## Related Repositories

This is part of a larger file management system:

- **[mac-to-google-drive](https://github.com/tcampbell01/mac-to-google-drive)** - Syncs Mac files to Google Drive
- **[synagogue-file-search](https://github.com/tcampbell01/synagogue-file-search)** - Web interface to search files

## License

MIT License