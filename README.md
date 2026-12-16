# Telegram Imgur Bot

Telegram bot that switches into image-upload mode with `/imgur`. While the mode is enabled, photos and image documents are uploaded to Imgur and the resulting link is sent back to the chat. Use `/cancel` to disable the mode.

## 1. Create a Telegram bot

1. Open Telegram and talk to [@BotFather](https://t.me/BotFather).
2. Run `/newbot` and follow the instructions.
3. Copy the bot token and keep it private.

## 2. Get an Imgur Client ID

1. Sign in to Imgur and open the [Imgur API application page](https://api.imgur.com/oauth2/addclient).
2. Register an application. This bot uses anonymous image uploads with Client-ID authorization.
3. Copy the **Client ID**, not the Client Secret.

## 3. Deploy on Render

1. In Render, choose **New + → Blueprint** and connect this GitHub repository.
2. Render reads `render.yaml` and creates the web service.
3. In the service's **Environment** settings, add:
   - `BOT_TOKEN`: token from BotFather
   - `IMGUR_CLIENT_ID`: Imgur Client ID
   - `WEBHOOK_SECRET`: a long random secret (Render may generate one from the blueprint)
4. Deploy the service and copy its public URL, for example `https://your-service.onrender.com`.

Never commit secrets to GitHub or send them in chat.

## 4. Set the Telegram webhook

Open this URL in a browser, replacing the placeholders:

```
https://api.telegram.org/bot<BOT_TOKEN>/setWebhook?url=https://<YOUR-RENDER-SERVICE>.onrender.com/telegram/<WEBHOOK_SECRET>
```

Telegram should return JSON containing `"ok":true`.

## 5. Use the bot

- Send `/start` to see help.
- Send `/imgur` to enable image-upload mode.
- Send photos or image documents; the bot replies with an Imgur link.
- Send `/cancel` to disable image-upload mode.

## Notes

- Telegram's standard Bot API file-download limit is 20 MB.
- The free Render service may sleep when idle and take a little time to wake up.
- Enabled-chat state is held in memory and clears when the service restarts. Send `/imgur` again after a restart.
