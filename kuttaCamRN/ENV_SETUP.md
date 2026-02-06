# Environment Variable Setup

## Quick Start

1. **Copy the example file:**
   ```bash
   cp .env.example .env
   ```

2. **Edit `.env` and add your credentials:**
   ```env
   AWS_REGION=us-west-2
   AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
   AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
   AWS_KVS_CHANNEL_ARN=arn:aws:kinesisvideo:us-west-2:123456789012:channel/MyChannel/1234567890
   LAN_IP=192.168.1.15
   ```

3. **Install pods (iOS only):**
   ```bash
   cd ios && pod install && cd ..
   ```

4. **Rebuild the app:**
   ```bash
   # For iOS
   npm run ios

   # For Android
   npm run android
   ```

## Important Notes

- **`.env` is gitignored** - Your credentials will NOT be committed to Git
- **`.env.example`** is safe to commit and shows the structure
- The app will use environment variables as **default values** in the Settings modal
- You can still override these values in the app's Settings UI

## Getting AWS Credentials

### 1. Create an IAM User
1. Go to AWS Console > IAM > Users
2. Click "Create user"
3. Give it a name like `kuttacam-user`
4. Attach policies: `AmazonKinesisVideoStreamsFullAccess`

### 2. Create Access Keys
1. Select the user
2. Go to "Security credentials" tab
3. Click "Create access key"
4. Choose "Application running outside AWS"
5. Copy the Access Key ID and Secret Access Key

### 3. Create a Signaling Channel
```bash
aws kinesisvideo create-signaling-channel --channel-name MyKuttaCamChannel --region us-west-2
```

Copy the Channel ARN from the output.

## Troubleshooting

### Environment variables not loading?
- Make sure you rebuilt the app after editing `.env`
- For iOS: Run `cd ios && pod install && cd ..`
- Clear the Metro cache: `npm start -- --reset-cache`

### Still showing empty fields?
- Check that variable names in `.env` match exactly (case-sensitive)
- Verify the file is named `.env` (not `.env.txt`)
- Make sure there are no spaces around the `=` sign
