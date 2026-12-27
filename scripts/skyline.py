"""Light one window per contribution day. Run with Python 3 and an authenticated gh CLI."""

import json
import os
import subprocess
from pathlib import Path

SKYLINE = Path(__file__).resolve().parents[1] / "assets" / "skyline.svg"

# Each building in the illustration has a fixed width in weeks and a roof height.
BUILDINGS = [(4, 26), (6, 35), (3, 21), (5, 33), (4, 25), (6, 39),
             (4, 29), (3, 23), (6, 36), (4, 20), (4, 32), (4, 26)]
LIGHTS = {
    "FIRST_QUARTILE": "#f27978",
    "SECOND_QUARTILE": "#ffab62",
    "THIRD_QUARTILE": "#ffdb78",
    "FOURTH_QUARTILE": "#fffad1",
}
QUERY = """
query($owner: String!) {
  user(login: $owner) {
    contributionsCollection {
      contributionCalendar {
        weeks { contributionDays { weekday contributionLevel } }
      }
    }
  }
}
"""


def windows(weeks):
    roofs = [y for width, y in BUILDINGS for _ in range(width)]
    assert len(roofs) == 53, "The skyline has 53 columns of windows"
    if len(weeks) not in (53, 54) or sum(len(w["contributionDays"]) for w in weeks) < 365:
        raise ValueError("Incomplete calendar; keeping the previous skyline")

    paths = {level: [] for level in LIGHTS}
    # A leap year can span 54 Sunday-start weeks. Keep the most recent 53.
    for column, week in enumerate(weeks[-len(roofs):]):
        for day in week["contributionDays"]:
            row = day["weekday"]
            if row not in range(7):
                raise ValueError("Invalid weekday")
            level = day["contributionLevel"]
            if level != "NONE":
                x, y = 4 + column * 9, roofs[column] + 4 + row * 5
                paths[level].append(f"M{x} {y}h5v3h-5z")

    return "".join(
        f'    <path fill="{LIGHTS[level]}" d="{"".join(cells)}"/>\n'
        for level, cells in paths.items() if cells
    )


def main():
    owner = os.getenv("GITHUB_REPOSITORY_OWNER", "v3ndettaaa")
    data = subprocess.check_output([
        "gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}",
        "--jq", ".data.user.contributionsCollection.contributionCalendar.weeks",
    ])
    svg = SKYLINE.read_text(encoding="utf-8")
    start = svg.index("\n", svg.index('<g id="windows"')) + 1
    end = svg.index("  </g>", start)
    updated = svg[:start] + windows(json.loads(data)) + svg[end:]
    if updated != svg:
        SKYLINE.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
