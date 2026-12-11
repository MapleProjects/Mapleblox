#!/usr/bin/env python3

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    binary, helper = map(lambda value: str(Path(value).resolve()), sys.argv[1:])
    with tempfile.TemporaryDirectory(prefix="mocktail_updater_launch_") as directory:
        root = Path(directory)
        # Mapleblox policy: the host decides the backend from its Vulkan ICD
        # manifest plus loader, so the configured and command-line values are
        # parsed but never reach the updater. VK_DRIVER_FILES is the loader's
        # own override, so pinning it makes the decision deterministic.
        real_icd = root / "real_icd.json"
        real_icd.write_text('{"ICD":{"api_version":"1.3.0"}}\n')
        missing_icd = root / "missing_icd.json"
        for index, (configured, arguments, pinned, expected) in enumerate([
            ("system", [], real_icd, "direct-vulkan"),
            ("system", ["--graphics", "opengl"], real_icd, "direct-vulkan"),
            ("direct-vulkan", [], real_icd, "direct-vulkan"),
            ("opengl", [], missing_icd, "angle-vulkan"),
            ("direct-vulkan", ["--graphics", "system"], missing_icd,
             "angle-vulkan"),
        ]):
            case = root / str(index)
            config = case / "config"
            config.mkdir(parents=True)
            (config / "config.yaml").write_text(
                f"version: 1\ngraphics:\n  backend: {configured}\n"
                "performance:\n  gamemode: off\n"
            )
            capture = case / "backend"
            environment = {key: value for key, value in os.environ.items()
                           if not key.startswith("MOCKTAIL_") and key not in
                           ("ROBLOX_LIB_PATH", "DISPLAY", "WAYLAND_DISPLAY",
                            "VK_DRIVER_FILES", "VK_ICD_FILENAMES")}
            environment.update({
                "HOME": str(case),
                "MOCKTAIL_CONFIG_ROOT": str(config),
                "MOCKTAIL_DATA_ROOT": str(case / "data"),
                "MOCKTAIL_CACHE_ROOT": str(case / "cache"),
                "MOCKTAIL_STATE_ROOT": str(case / "state"),
                "MOCKTAIL_UPDATE_HELPER": helper,
                "MOCKTAIL_TEST_UPDATE_BACKEND_CAPTURE": str(capture),
                "MOCKTAIL_TEST_UPDATE_EXIT": "7",
                "MOCKTAIL_DISABLE_FAILURE_DIALOG": "1",
                "MOCKTAIL_DISABLE_SUPPORT_BUNDLE": "1",
                # Pinning the driver list also skips the Vulkan device probe,
                # which would switch a GPU-less CI runner to OpenGL.
                "VK_DRIVER_FILES": str(pinned),
            })
            completed = subprocess.run(
                [binary, "--headless", *arguments], env=environment, cwd=case,
                capture_output=True, text=True, timeout=15,
            )
            assert completed.returncode == 1, completed.stderr
            assert capture.is_file(), completed.stdout + completed.stderr
            assert capture.read_text().strip() == expected, (
                f"case {index} ({configured} {arguments} pinned={pinned.name}): "
                + capture.read_text()
            )
    print("The host decides the graphics backend; config and CLI are ignored")


# ctest runs this with arguments; unittest discovery only imports it.
if __name__ == "__main__":
    main()
