
import os

from config_sa import *
import config_sa

import config_us

from symbols import SYMBOLS_SA, SYMBOLS_US
from core.runner import run_market


def is_dry_run():
    value = os.getenv("RASED_DRY_RUN", "true").strip().lower()
    return value not in ("0", "false", "no", "off")


def main():
    dry_run = is_dry_run()

    print("=" * 45)
    print("🚀 RASED | منصة التنبيهات")
    print(f"وضع التشغيل: {'معاينة واختبار' if dry_run else 'إرسال فعلي'}")
    print("=" * 45)

    markets = [
        (config_sa, SYMBOLS_SA),
        (config_us, SYMBOLS_US)
    ]

    for config, symbols in markets:
        try:
            run_market(
                config=config,
                symbols=symbols,
                dry_run=dry_run
            )

        except Exception as error:
            print(
                f"❌ خطأ في تشغيل "
                f"{config.MARKET_LABEL}: {error}"
            )

    print("\n✅ انتهت دورة تشغيل راصد")


if __name__ == "__main__":
    main()
