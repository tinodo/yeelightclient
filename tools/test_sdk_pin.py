"""Tests of the pin of the .NET SDK: global.json names one exact SDK, and every job of every workflow uses exactly that one.

A pin that picks the highest SDK that is installed pins nothing. The images of the runners of GitHub have the next .NET release on them (SDK 11.0.100
next to the 10.0.x SDKs on 2026-12-10), so a `rollForward` of `latestMajor` would build and test everything with the SDK of the next release, without a
word. And `major` (which a development machine needs, to build with a newer SDK than the pinned one) uses the newest patch of the feature band that is
installed, so an image that gets 10.0.406 before the pull request that raises the pin would build with it. So the pin is exact on the runners: a step
after every setup of the SDK sets `rollForward` to `disable` in the workspace copy of global.json. These tests keep global.json and the workflows
from drifting away from that, and keep the pin from going stale.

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

# A list item that starts a step of a workflow: `- name: ...`, `- uses: ...`, `- run: ...`.
STEP_START = re.compile(r"^(\s*)-\s+[A-Za-z][\w-]*:")
SETUP_OF_DOTNET = re.compile(r"^\s*(?:-\s+)?uses:\s*actions/setup-dotnet@")
EXACT = re.compile(r'"rollForward":\s*"disable"')


def read(*parts):
    with open(os.path.join(_ROOT, *parts), encoding="utf-8") as file:
        return file.read()


def pinned_sdk():
    return json.loads(read("global.json"))["sdk"]


def steps_of(text):
    """The steps of a workflow, in order: (the number of the line that starts the step, the text of the step).

    A step is a list item that starts with a key (`- name:`, `- uses:`), up to the next line that is not indented deeper than the item itself: the
    next step, or the end of the steps of the job. Comments and blank lines do not end a step.
    """
    lines = text.splitlines()
    steps = []
    for index, line in enumerate(lines):
        match = STEP_START.match(line)
        if not match:
            continue
        indent = len(match.group(1))
        end = len(lines)
        for follow in range(index + 1, len(lines)):
            candidate = lines[follow]
            if candidate.strip() and not candidate.lstrip().startswith("#") and len(candidate) - len(candidate.lstrip()) <= indent:
                end = follow
                break
        steps.append((index + 1, "\n".join(lines[index:end])))
    return steps


def problems_of(name, text):
    """What is wrong with the setups of the SDK in the text of a workflow; nothing when every one installs the pinned SDK and makes it the only one."""
    problems = []
    steps = steps_of(text)
    for position, (line, step) in enumerate(steps):
        if not any(SETUP_OF_DOTNET.match(each) for each in step.splitlines()):
            continue
        if "global-json-file: global.json" not in step:
            problems.append(f"{name}:{line} does not install the SDK of global.json (global-json-file: global.json)")
        if "dotnet-version" in step:
            problems.append(f"{name}:{line} names a version of its own (dotnet-version), next to the pin")
        following = steps[position + 1][1] if position + 1 < len(steps) else ""
        if not EXACT.search(following):
            problems.append(f"{name}:{line} is not followed by the step that makes the pinned SDK the only one that is used (rollForward disable)")
    return problems


def count_setups(text):
    return sum(1 for _, step in steps_of(text) if any(SETUP_OF_DOTNET.match(each) for each in step.splitlines()))


def workflows():
    return {os.path.basename(path): read(".github", "workflows", os.path.basename(path)) for path in sorted(glob.glob(os.path.join(_ROOT, ".github", "workflows", "*.yml")))}


GOOD = """\
jobs:
  build:
    steps:
      - name: Setup .NET
        uses: actions/setup-dotnet@0f4a354dd5547a28c70b7853dbd95d5b67886e73 # v6.1.0
        with:
          global-json-file: global.json

      # A comment between the steps.
      - name: Use exactly the pinned SDK
        shell: bash
        run: |
          sed -i.bak 's/"rollForward": *"[A-Za-z]*"/"rollForward": "disable"/' global.json
          grep -q '"rollForward": "disable"' global.json

      - name: Build
        run: dotnet build
"""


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
            "(the pinned SDK when it is installed, the next higher one when it is not) and let the workflows make it exact",
        )

    def test_a_prerelease_of_the_sdk_is_never_used(self):
        self.assertIs(False, pinned_sdk().get("allowPrerelease"))

    def test_dependabot_keeps_the_pin_current(self):
        self.assertRegex(read(".github", "dependabot.yml"), r"(?m)^\s*-\s*package-ecosystem:\s*dotnet-sdk\s*$")


class WorkflowTests(unittest.TestCase):
    def test_there_are_workflows_that_install_the_sdk(self):
        self.assertGreaterEqual(sum(count_setups(text) for text in workflows().values()), 9, "the search for the steps that install the SDK found too few: has the format of the workflows changed?")

    def test_every_setup_of_the_sdk_installs_the_pin_and_makes_it_the_only_one_that_is_used(self):
        problems = [problem for name, text in workflows().items() for problem in problems_of(name, text)]

        self.assertEqual([], problems)

    def test_the_workflows_that_use_the_sdk_run_when_the_pin_changes(self):
        # Dependabot raises the SDK in a pull request that only changes global.json: the build of the documentation has to run for it as well.
        docs = workflows()["docs.yml"]

        self.assertEqual(2, docs.count("      - 'global.json'\n"), "docs.yml has to name global.json in the paths of the push and of the pull request")


class StepsTests(unittest.TestCase):
    """The reading of the steps, and the checks that are made on them, tried on workflows that are wrong in the ways that matter."""

    def test_a_right_workflow_has_no_problems(self):
        self.assertEqual([], problems_of("good.yml", GOOD))

    def test_the_steps_are_split_where_the_list_items_start(self):
        steps = steps_of(GOOD)

        self.assertEqual([4, 10, 16], [line for line, _ in steps])
        self.assertIn("uses: actions/setup-dotnet@", steps[0][1])
        self.assertNotIn("Use exactly", steps[0][1])
        self.assertIn("Use exactly", steps[1][1])

    def test_the_setup_that_starts_with_uses_is_measured_by_its_own_keys_and_not_by_the_list_item(self):
        # "- uses:" puts the key two columns to the right of the dash: the next step has the same indentation as the dash, and has to end this one.
        text = (
            "    steps:\n"
            "      - uses: actions/setup-dotnet@abc # v1\n"
            "      - uses: actions/setup-dotnet@abc # v1\n"
            "        with:\n"
            "          global-json-file: global.json\n"
            "      - name: Use exactly the pinned SDK\n"
            "        run: sed 's/\"rollForward\": *\"x\"/\"rollForward\": \"disable\"/' global.json\n"
        )

        problems = problems_of("two.yml", text)

        self.assertEqual(2, count_setups(text))
        self.assertIn("two.yml:2 does not install the SDK of global.json (global-json-file: global.json)", problems)
        self.assertIn("two.yml:2 is not followed by the step that makes the pinned SDK the only one that is used (rollForward disable)", problems)
        self.assertNotIn("two.yml:3 does not install the SDK of global.json (global-json-file: global.json)", problems)

    def test_a_setup_without_the_step_that_makes_the_pin_exact_is_a_problem(self):
        text = GOOD.replace("Use exactly the pinned SDK", "Something else").replace('"rollForward": "disable"', '"rollForward": "major"')

        self.assertEqual(
            ["bad.yml:4 is not followed by the step that makes the pinned SDK the only one that is used (rollForward disable)"],
            problems_of("bad.yml", text),
        )

    def test_the_step_that_makes_the_pin_exact_has_to_follow_the_setup_directly(self):
        text = GOOD.replace("      - name: Build\n        run: dotnet build\n", "").replace("      # A comment between the steps.\n", "      - name: Restore\n        run: dotnet restore\n\n")

        self.assertEqual(1, len(problems_of("late.yml", text)))

    def test_a_version_of_its_own_next_to_the_pin_is_a_problem(self):
        text = GOOD.replace("          global-json-file: global.json\n", "          global-json-file: global.json\n          dotnet-version: 10.0.x\n")

        self.assertEqual(["own.yml:4 names a version of its own (dotnet-version), next to the pin"], problems_of("own.yml", text))

    def test_a_setup_that_names_only_a_version_is_a_problem(self):
        text = GOOD.replace("global-json-file: global.json", "dotnet-version: 10.0.x")

        self.assertEqual(
            [
                "floating.yml:4 does not install the SDK of global.json (global-json-file: global.json)",
                "floating.yml:4 names a version of its own (dotnet-version), next to the pin",
            ],
            problems_of("floating.yml", text),
        )

    def test_a_setup_that_is_the_last_step_has_no_step_after_it(self):
        text = GOOD.split("      # A comment between the steps.")[0]

        self.assertEqual(1, len(problems_of("last.yml", text)))


if __name__ == "__main__":
    unittest.main()
