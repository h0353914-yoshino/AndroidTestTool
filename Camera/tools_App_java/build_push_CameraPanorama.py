#!/usr/bin/env python3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools_Common.apk_workflow import run_apk_workflow  # noqa: E402


def main():
    run_apk_workflow(
        build_kind="java",
        source_dir=Path.home() / "lineageos/vendor/sony/camera/apps/CameraPanorama",
        output_apk_name="CameraPanorama-release",
        package_name="com.sonyericsson.android.camera3d",
        system_subdir="priv-app",
    )


if __name__ == "__main__":
    main()
