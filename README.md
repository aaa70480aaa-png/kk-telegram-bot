# KK Telegram Support Bot (Render Free)

一對一客服機器人：
- 客戶私訊 Bot → 自動轉發到你的「管理群」
- 管理群對該訊息 **按「回覆」** → Bot 轉回客戶
- 支援文字 / 圖片 / 文件 / 語音 / 影片 / 貼圖
- 內建 `/start`、`/groupid`、`/whoami` 指令

## 部署步驟（Render）

1. 建立 Telegram Bot（@BotFather → `/newbot`）取得 **BOT_TOKEN**  
2. 建一個 Telegram 群組（管理群），把三位客服與 Bot 都加入
3. 在 Render 建立 **Web Service**，把這個 repo 連上或上傳
4. 設定環境變數：
   - `BOT_TOKEN` = 你的 BotFather token
   - `ADMIN_GROUP_ID` = 管理群的 chat_id（先暫填，等會用 `/groupid` 拿真值）
   - `APP_BASE_URL` = 你的 Render 網址（部署後可補上，例如 `https://kk-telegram-bot.onrender.com`）
   - `WEBHOOK_SECRET` = 隨意字串（e.g. `kkbot-2025`）
   - （可選）`ALLOWED_ADMINS` = 管理員的數字 ID，逗號分隔
5. 部署完成後，在 **管理群** 輸入 `/groupid` → 取得正確的群組 ID，回 Render 更新 `ADMIN_GROUP_ID` 並 Restart
6. 測試：私訊 Bot → 管理群應收到轉發；群內回覆 → Bot 回到該客戶

## 指令
- `/start`：啟動
- `/groupid`：在群內回傳群 ID
- `/whoami`：回傳自己的 Telegram 數字 ID

## 安全
- **不要**把 BOT_TOKEN 寫進程式，用環境變數
- 管理群建議設為私密
- 推薦設定 `ALLOWED_ADMINS` 白名單