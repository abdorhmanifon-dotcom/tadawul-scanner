
import json
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from core.cache import cached_load
from core.engine import run_symbol
from core.alerts import build_alerts, format_alert
from core.charts import make_chart
from core.telegram import send_market_message, send_market_photo
from core.timeframes import SECS, NAMES, TF_RANK


def _in_session(config):
    now = datetime.now(ZoneInfo(config.TIMEZONE))

    if now.weekday() not in config.TRADING_DAYS:
        return False

    current_time = now.time().replace(tzinfo=None)
    start = time.fromisoformat(config.SESSION_START)
    end = time.fromisoformat(config.SESSION_END)

    return start <= current_time < end


def _load_state(config):
    path = Path(config.STATE_FILE)

    try:
        if path.exists():
            with path.open("r", encoding="utf-8") as file:
                state = json.load(file)

            if isinstance(state, dict):
                sent = state.get("sent", [])
                if isinstance(sent, list):
                    return {"sent": sent}

    except Exception as error:
        print(f"⚠️ State read error: {error}")

    return {"sent": []}


def _save_state(config, state):
    path = Path(config.STATE_FILE)
    temp_path = path.with_suffix(path.suffix + ".tmp")

    try:
        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(state, file, ensure_ascii=False)

        temp_path.replace(path)
        return True

    except Exception as error:
        print(f"⚠️ State save error: {error}")
        return False


def _alert_key(ticker, alert_time):
    return f"{ticker}|{pd.Timestamp(alert_time).isoformat()}"


def run_market(config, symbols, dry_run=True, force=False):
    market = config.MARKET_NAME

    stats = {
        "market": market,
        "scanned": 0,
        "previewed": 0,
        "sent": 0,
        "failed": 0,
        "skipped": 0
    }

    if not force and not _in_session(config):
        print(f"⏸️ {config.MARKET_LABEL}: خارج وقت التداول")
        return stats

    print(f"\n{'=' * 40}")
    print(f"🚀 بدء تحليل {config.MARKET_LABEL}")
    print(f"{'=' * 40}")

    state = _load_state(config)
    sent_keys = set(state["sent"])

    now_utc = pd.Timestamp.now(tz="UTC")
    max_age = getattr(config, "LIVE_MAX_AGE_MIN", 75)
    min_score = getattr(config, "MIN_SCORE", 7)
    send_watch = getattr(config, "SEND_WATCH", False)

    for ticker, name in symbols.items():
        stats["scanned"] += 1

        try:
            df, events = run_symbol(
                ticker,
                name,
                config,
                loader=cached_load
            )

            if df is None or not events:
                stats["skipped"] += 1
                continue

            alerts = build_alerts(
                df,
                name,
                ticker,
                events,
                config,
                TF_RANK,
                SECS,
                send_watch=send_watch
            )

            if alerts is None or alerts.empty:
                stats["skipped"] += 1
                continue

            for _, alert in alerts.iterrows():
                if int(alert["_score"]) < min_score:
                    continue

                alert_time = pd.Timestamp(alert["_t"])

                if alert_time.tzinfo is None:
                    alert_time = alert_time.tz_localize("Asia/Riyadh")

                age_minutes = (
                    now_utc - alert_time.tz_convert("UTC")
                ).total_seconds() / 60

                if age_minutes < -5 or age_minutes > max_age:
                    continue

                key = _alert_key(ticker, alert_time)

                if key in sent_keys:
                    continue

                message = format_alert(
                    alert,
                    config,
                    NAMES
                )

                if dry_run:
                    print("\n" + "-" * 35)
                    print(f"🧪 معاينة فقط | {config.MARKET_LABEL}")
                    print(message)
                    stats["previewed"] += 1
                    continue

                success = False

                if config.SEND_CHARTS:
                    chart = make_chart(
                        df,
                        int(alert["_i"]),
                        alert["_events"],
                        name,
                        ticker,
                        alert_time,
                        config
                    )

                    if chart is not None:
                        success = send_market_photo(
                            chart,
                            message,
                            market
                        )

                if not success:
                    success = send_market_message(
                        message,
                        market
                    )

                if success:
                    sent_keys.add(key)
                    state["sent"] = list(sent_keys)[-3000:]
                    _save_state(config, state)
                    stats["sent"] += 1

                    print(f"✅ تم إرسال تنبيه {ticker}")

                else:
                    stats["failed"] += 1
                    print(f"❌ تعذر إرسال تنبيه {ticker}")

        except Exception as error:
            print(f"❌ خطأ في تحليل {ticker}: {error}")
            stats["failed"] += 1

    print(f"\n📊 ملخص {config.MARKET_LABEL}")
    print(f"الأسهم التي تمت مراجعتها: {stats['scanned']}")
    print(f"معاينات التنبيهات: {stats['previewed']}")
    print(f"التنبيهات المرسلة: {stats['sent']}")
    print(f"الأخطاء: {stats['failed']}")

    return stats
