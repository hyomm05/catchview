

# API_URL = "https://api.catchview.kr/v2/campaign?page=1&limit=30&filter=%7B%22type%22:%22%EC%87%BC%ED%95%91%22%7D&sort=%7B%22isClosed%22:1,%22missionProcessStartDate%22:-1,%22createdAt%22:-1%7D&isJoinable=false"
WEBHOOK_URL = "https://hooks.slack.com/services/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"

from flask import Flask
import requests
import time
import json
import os
from datetime import datetime
import threading

app = Flask(__name__)

API_URL = "https://api.catchview.kr/v2/campaign?page=1&limit=30&filter=%7B%22type%22:%22%EC%87%BC%ED%95%91%22%7D&sort=%7B%22isClosed%22:1,%22missionProcessStartDate%22:-1,%22createdAt%22:-1%7D&isJoinable=false"
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")

SAVE_FILE = "saved_ids.json"
saved_ids = None


def send_slack(text):
    print(text)
    res = requests.post(WEBHOOK_URL, json={"text": text})
    print("Slack:", res.status_code)


def get_campaigns():
    headers = {"User-Agent": "Mozilla/5.0"}
    res = requests.get(API_URL, headers=headers)
    res.raise_for_status()
    return res.json()["data"]


def load_saved_ids():
    if os.path.exists(SAVE_FILE):
        with open(SAVE_FILE, "r") as f:
            return set(json.load(f))
    return None


def save_ids(ids):
    with open(SAVE_FILE, "w") as f:
        json.dump(list(ids), f)


def background_job():
    global saved_ids

    # 첫 실행시 파일 삭제 (원래 코드 유지)
    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)

    saved_ids = load_saved_ids()

    while True:
        try:
            campaigns = get_campaigns()

            active_campaigns = [
                item for item in campaigns
                if item["isClosed"] is False
            ]

            current_ids = {item["_id"] for item in active_campaigns}

            if saved_ids is None:
                if active_campaigns:
                    print("\n===== 현재 모집중 캠페인 =====")
                    for item in active_campaigns:
                        print("-", item["displayName"])
                    print("================================\n")

                    message = "*현재 모집중 캠페인 목록*\n"
                    for item in active_campaigns:
                        message += f"- {item['displayName']}\n"
                    send_slack(message)

                saved_ids = current_ids
                save_ids(saved_ids)

            else:
                new_ids = current_ids - saved_ids

                for item in active_campaigns:
                    if item["_id"] in new_ids:
                        message = f"신규 캠페인: {item['displayName']}"
                        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        print(f"[{now}] {message}")
                        send_slack(message)

                saved_ids = current_ids
                save_ids(saved_ids)

            time.sleep(30)

        except Exception as e:
            print("에러:", e)
            time.sleep(30)


@app.route("/")
def home():
    return "Bot Running"


# 서버 시작 시 백그라운드 스레드 실행
threading.Thread(target=background_job).start()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)