"""Tests of the pin of the .NET SDK: global.json names one exact SDK, and every workflow installs that one.

A pin that picks the highest SDK that is installed pins nothing. The images of the runners of GitHub have the next .NET release on them (SDK 11.0.100
next to the 10.0.x SDKs on 2026-12-10), so a `rollForward` of `latestMajor` would build and test everything with the SDK of the next release, without a
word. These tests keep global.json and the workflows from drifting into that, and keep the pin from going stale.

Run with: python -m unittest discover -s tools -p "test_*.py"
"""
import glob
import json
import os
import re
import unittest

_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# The values of `rollForward` that use the highest SDK that is installed in a wider range than the feature band of the pin: with them the pin is only
# a lower limit (https://learn.microsoft.com/dotnet/core/tools/global-json#rollforward). `latestPatch` stays inside the feature band, so it is fine.
HIGHEST_INSTALLED = {"latestFeature", "latestMinor", "latestMajor"}


def read(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as file:
        return file.read()


def pinned_sdk():
    return json.loads(read("global.json"))["sdk"]


def setups_of_dotnet():
    """Every step that uses actions/setup-dotnet in the workflows: (file, line number, the lines of the step from its `uses` on)."""
    found = []
    for path in sorted(glob.glob(os.path.join(_ROOT, ".github", "workflows", "*.yml"))):
        lines = read(".github", "workflows", os.path.basename(path)).splitlines()
        for index, line in enumerate(lines):
            if re.match(r"\s*(-\s+)?uses:\s*actions/setup-dotnet@", line):
                indent = len(line) - len(line.lstrip())
                step = [line]
                for following in lines[index + 1:]:
                    if following.strip() and len(following) - len(following.lstrip()) < indent:
                        break
                    step.append(following)
                found.append((os.path.basename(path), index + 1, step))
    return found


class GlobalJsonTests(unittest.TestCase):
    def test_the_pin_is_one_exact_sdk(self):
        version = pinned_sdk()["version"]

        self.assertRegex(version, r"^\d+\.\d+\.\d{3}$", "the version of the pin is an exact SDK of the form x.y.znn, for example 10.0.405")

    def test_the_roll_forward_does_not_use_the_highest_sdk_that_is_installed(self):
        roll_forward = pinned_sdk().get("rollForward")

        self.assertNotIn(
            roll_forward,
            HIGHEST_INSTALLED,
            f"rollForward '{roll_forward}' uses the highest SDK that is installed, so a runner with a newer SDK ignores the pin: use 'major' "
            "(the pinned SDK when it is installed, the next higher one when it is not)",
        )

    def test_a_prerelease_of_the_sdk_is_never_used(self):
        self.assertIs(False, pinned_sdk().get("allowPrerelease"))


class WorkflowTests(unittest.TestCase):
    def test_there_are_workflows_that_install_the_sdk(self):
        self.assertGreaterEqual(len(setups_of_dotnet()), 5, "the search for the steps that install the SDK found too few: has the format of the workflows changed?")

    def test_every_workflow_installs_the_pinned_sdk_and_no_other_version(self):
        problems = []
        for name, line, step in setups_of_dotnet():
            text = "\n".join(step)
            if "global-json-file: global.json" not in text:
                problems.append(f"{name}:{line} does not install the SDK of global.json (global-json-file: global.json)")
            if "dotnet-version" in text:
                problems.append(f"{name}:{line} names a version of its own (dotnet-version), next to the pin")

        self.assertEqual([], problems)

    def test_dependabot_keeps_the_pin_current(self):
        self.assertRegex(read(".github", "dependabot.yml"), r"(?m)^\s*-\s*package-ecosystem:\s*dotnet-sdk\s*$")


if __name__ == "__main__":
    unittest.main()
