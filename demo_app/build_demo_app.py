from __future__ import annotations

from datetime import datetime
from pathlib import Path


def main() -> None:
    dist = Path("dist")
    dist.mkdir(exist_ok=True)
    artifact = dist / "demo-debug.apk"
    artifact.write_text(
        "\n".join(
            [
                "Demo Android package placeholder",
                f"build_time={datetime.now().isoformat(timespec='seconds')}",
                "package=com.demo.app",
            ]
        ),
        encoding="utf-8",
    )
    print(f"built {artifact}")


if __name__ == "__main__":
    main()

