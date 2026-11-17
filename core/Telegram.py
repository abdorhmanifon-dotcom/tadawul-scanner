
import io
import os
import time

import requests


API_URL = "https://api.telegram.org"


def _tg(method, data=None, files=None, retries=3):
    token = os.getenv("BOT_TOKEN")

    if not token:
        print("⚠️ BOT_TOKEN is not configured")
        return False

    url = f"{API_URL}/bot{token}/{method}"

    for attempt in range(retries):
        try:
            response = requests.post(
                url,
                data=data or {},
                files=files,
                timeout=30
            )

            if response.status_code == 429:
                try:
                    retry_after = response.json().get(
                        "parameters", {}
                    ).get("retry_after", 5)
                except Exception:
                    retry_after = 5

                time.sleep(max(1, int(retry_after)))
                continue

            response.raise_for_status()

            result = response.json()

            if not result.get("ok"):
                print(f"Telegram error: {result}")
                return False

            return True

        except requests.RequestException as error:
            print(f"Telegram request error: {error}")

            if attempt < retries - 1:
                time.sleep(2 * (attempt + 1))

        except Exception as error:
            print(f"Telegram unexpected error: {error}")
            return False

    return False


def send_telegram(text, chat_id, parse_mode=None):
    if not chat_id:
        print("⚠️ Telegram chat ID is missing")
        return False

    data = {
        "chat_id": str(chat_id),
        "text": str(text),
        "disable_web_page_preview": True
    }

    if parse_mode:
        data["parse_mode"] = parse_mode

    return _tg("sendMessage", data=data)


def send_photo(photo, caption, chat_id):
    if not chat_id:
        print("⚠️ Telegram chat ID is missing")
        return False

    if photo is None:
        return False

    if isinstance(photo, bytes):
        photo = io.BytesIO(photo)
        photo.name = "chart.png"

    files = {
        "photo": (
            getattr(photo, "name", "chart.png"),
            photo,
            "image/png"
        )
    }

    data = {
        "chat_id": str(chat_id),
        "caption": str(caption)[:1024]
    }

    return _tg("sendPhoto", data=data, files=files)


def send_market_message(text, market):
    env_name = (
        "CHAT_ID_SA" if market == "SA"
        else "CHAT_ID_US" if market == "US"
        else None
    )

    if not env_name:
        print(f"⚠️ Unknown market: {market}")
        return False

    chat_id = os.getenv(env_name)

    return send_telegram(text, chat_id)


def send_market_photo(photo, caption, market):
    env_name = (
        "CHAT_ID_SA" if market == "SA"
        else "CHAT_ID_US" if market == "US"
        else None
    )

    if not env_name:
        print(f"⚠️ Unknown market: {market}")
        return False

    chat_id = os.getenv(env_name)

    return send_photo(photo, caption, chat_id)
