from flask import Flask, request, abort
from linebot.v3 import WebhookHandler
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.messaging import Configuration, ApiClient, MessagingApi, ReplyMessageRequest, TextMessage
from linebot.v3.webhooks import MessageEvent, TextMessageContent
import google.generativeai as genai
import os

app = Flask(__name__)

# ==========================================
# 1. 把你的三把鑰匙貼在這裡（請保留單引號）
# ==========================================
CHANNEL_ACCESS_TOKEN = os.environ.get('LINE_ACCESS_TOKEN')
CHANNEL_SECRET = os.environ.get('LINE_CHANNEL_SECRET')
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

# ==========================================
# 2. 設定 Line Bot 與 Gemini AI
# ==========================================
configuration = Configuration(access_token=CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(CHANNEL_SECRET)

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash') # 這是目前反應最快、最適合做聊天機器人的模型

# ==========================================
# 3. 建立接收 Line 訊息的網址路由 (Webhook)
# ==========================================
@app.route("/callback", methods=['POST'])
def callback():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return 'OK'

# ==========================================
# 4. 收到訊息後的處理邏輯
# ==========================================
@handler.add(MessageEvent, message=TextMessageContent)
def handle_message(event):
    user_message = event.message.text # 這是使用者傳來的文字

    try:
        # 把使用者的文字傳給 Gemini，請它思考並回答
        response = model.generate_content(user_message)
        reply_text = response.text
    except Exception as e:
        print(f"發生錯誤：{e}") # 把真正的錯誤印在終端機給我們看
        reply_text = "抱歉，我的大腦好像卡住了，請稍後再試！"

    # 把 AI 算好的答案，回傳給 Line 的使用者
    with ApiClient(configuration) as api_client:
        line_bot_api = MessagingApi(api_client)
        line_bot_api.reply_message(
            ReplyMessageRequest(
                reply_token=event.reply_token,
                messages=[TextMessage(text=reply_text)]
            )
        )

# 啟動伺服器

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)