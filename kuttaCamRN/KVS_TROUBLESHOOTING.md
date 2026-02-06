# KVS Connection Timeout Troubleshooting

## The Error
`"Error: KVS Connection Timeout"`

This means the AWS Kinesis Video Streams SignalingClient didn't connect within 10 seconds.

## Quick Checklist

### 1. Verify Your `.env` File
Make sure your `.env` file has all values filled in (no empty fields):

```env
AWS_REGION=us-west-2
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AWS_KVS_CHANNEL_ARN=arn:aws:kinesisvideo:us-west-2:123456789012:channel/MyChannel/1234567890
```

### 2. Rebuild the App
After editing `.env`, you MUST rebuild:

```bash
# Kill the Metro bundler (Ctrl+C)
npm start -- --reset-cache

# In another terminal
npm run ios  # or npm run android
```

### 3. Check Console Logs
When you tap "Start Stream", look for these logs in the console:

**Expected logs:**
```
Attempting WAN (KVS) connection...
Channel ARN: arn:aws:kinesisvideo:...
Region: us-west-2
Access Key ID: AKIAXXXXXX...
Fetching channel endpoint...
Got endpoint: wss://...
Creating SignalingClient with endpoint: wss://...
Opening KVS connection...
✓ KVS signaling connected successfully
```

**If you see:**
```
Missing AWS configuration: { hasChannelArn: false, ... }
```
→ Your `.env` wasn't loaded. Rebuild the app.

**If you see:**
```
Failed to fetch endpoint: ...
```
→ Your AWS credentials or Channel ARN are invalid.

### 4. Verify AWS Credentials

Test your credentials using AWS CLI:

```bash
# Configure AWS CLI with your credentials
aws configure

# Test if you can describe the channel
aws kinesisvideo describe-signaling-channel \
  --channel-name MyChannelName \
  --region us-west-2
```

If this fails, your credentials are invalid.

### 5. Check IAM Permissions

Your IAM user needs these permissions:
- `kinesisvideo:DescribeSignalingChannel`
- `kinesisvideo:GetSignalingChannelEndpoint`
- `kinesisvideo:GetIceServerConfig`

Attach the `AmazonKinesisVideoStreamsFullAccess` policy to your IAM user.

### 6. Verify Channel Exists

```bash
# List all channels
aws kinesisvideo list-signaling-channels --region us-west-2

# Create a new channel if needed
aws kinesisvideo create-signaling-channel \
  --channel-name MyKuttaCamChannel \
  --region us-west-2
```

### 7. Common Issues

**Wrong Region**
- Make sure the region in `.env` matches where your channel was created
- Check the Channel ARN - it contains the region

**Channel ARN Format**
- Must be: `arn:aws:kinesisvideo:REGION:ACCOUNT:channel/NAME/ID`
- NOT the channel name alone

**Expired/Invalid Credentials**
- Credentials might have been rotated
- IAM user might be disabled
- Check AWS Console → IAM → Users

### 8. Test Endpoint Fetch Separately

You can test the endpoint fetch by checking the console logs. If you see:
```
Failed to fetch endpoint: ...
```

This means the AWS SDK call itself is failing, likely due to:
- Invalid credentials
- Invalid Channel ARN
- Network/firewall issues

### 9. Network Issues

If on a corporate network or VPN:
- Try disabling VPN
- Check if WebSocket connections are blocked
- Try on a different network (mobile hotspot)

## Still Not Working?

Share these console logs:
1. All logs from "Attempting WAN (KVS) connection..." onwards
2. Your AWS region
3. Whether you can access AWS Console with the same credentials
