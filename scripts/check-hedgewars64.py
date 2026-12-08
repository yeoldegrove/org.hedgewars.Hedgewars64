#!/usr/bin/env python3
"""Static consistency checks for the Hedgewars64 source branch."""

from __future__ import annotations

import re
import sys
from pathlib import Path

EXPECTED_TEAMS = 64
EXPECTED_HOGS_PER_TEAM = 4
EXPECTED_COLORS = 64
EXPECTED_PROTOCOL = 60
EXPECTED_HUMAN_NAMES = 64
EXPECTED_CPU_NAMES = 8
EXPECTED_HOG_NAMES = 288

EXPECTED_PALETTE_PREFIX = [
    0xFFFF0204,
    0xFF4980C1,
    0xFF1DE6BA,
    0xFFB541EF,
    0xFFE55BB0,
    0xFF20BF00,
    0xFFFE8B0E,
    0xFF8F5902,
    0xFFFFFF01,
]


def text(root: Path, name: str) -> str:
    path = root / name
    if not path.is_file():
        raise AssertionError(f"missing file: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def match(text_value: str, pattern: str, label: str) -> int:
    found = re.search(pattern, text_value)
    if not found:
        raise AssertionError(f"could not find {label}")
    return int(found.group(1))


def palette_pas(root: Path) -> list[int]:
    values = re.findall(
        r"ClanColorArray\[\d+\]\s*:=\s*\$([0-9a-fA-F]+)",
        text(root, "hedgewars/uVariables.pas"),
    )
    return [int(value, 16) for value in values]


def palette_qt(root: Path) -> list[int]:
    header = text(root, "QTfrontend/hwconsts.h")
    block = header.rsplit("#define HW_TEAMCOLOR_ARRAY", 1)[1]
    values = re.findall(r"0x([0-9a-fA-F]{8})", block)
    return [int(value, 16) for value in values]


def palette_frontlib(root: Path) -> list[int]:
    header = text(root, "project_files/frontlib/hwconsts.h")
    values = re.findall(r"UINT32_C\(0x([0-9a-fA-F]{8})\)", header)
    return [int(value, 16) for value in values]


def check_names(root: Path, filename: str, expected: int) -> None:
    lines = [
        line.strip()
        for line in text(root, f"share/hedgewars/Data/Names/{filename}").splitlines()
        if line.strip()
    ]
    if len(lines) != expected:
        raise AssertionError(f"{filename}: expected {expected} names, found {len(lines)}")
    if len(set(lines)) != len(lines):
        raise AssertionError(f"{filename}: duplicate names")
    if any(len(name) > 64 for name in lines):
        raise AssertionError(f"{filename}: a name is longer than 64 characters")


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    print(f"Checking source tree: {root}")

    consts = text(root, "hedgewars/uConsts.pas")
    assert match(consts, r"cMaxTeams\s*=\s*(\d+)", "cMaxTeams") == EXPECTED_TEAMS
    assert match(consts, r"cMaxHHIndex\s*=\s*(\d+)", "cMaxHHIndex") == EXPECTED_HOGS_PER_TEAM - 1
    assert match(consts, r"cClanColors\s*=\s*(\d+)", "cClanColors") == EXPECTED_COLORS
    assert match(consts, r"cMaxHogHealth\s*=\s*(\d+)", "cMaxHogHealth") == 536870911

    qt_consts = text(root, "QTfrontend/hwconsts.h")
    assert match(qt_consts, r"#define HEDGEHOGS_PER_TEAM\s+(\d+)", "Qt HEDGEHOGS_PER_TEAM") == EXPECTED_HOGS_PER_TEAM

    qt_cpp = text(root, "QTfrontend/hwconsts.cpp.in")
    assert match(qt_cpp, r"int cMaxTeams\s*=\s*(\d+)", "Qt cMaxTeams") == EXPECTED_TEAMS

    frontlib = text(root, "project_files/frontlib/hwconsts.h")
    assert match(frontlib, r"#define HEDGEHOGS_PER_TEAM\s+(\d+)", "frontlib HEDGEHOGS_PER_TEAM") == EXPECTED_HOGS_PER_TEAM
    assert match(frontlib, r"#define PROTOCOL_VERSION\s+(\d+)", "frontlib PROTOCOL_VERSION") == EXPECTED_PROTOCOL

    cmake = text(root, "CMakeLists.txt")
    assert match(cmake, r"set\(HEDGEWARS_PROTO_VER\s+(\d+)\)", "HEDGEWARS_PROTO_VER") == EXPECTED_PROTOCOL

    server_consts = text(root, "gameServer/Consts.hs")
    assert match(server_consts, r"cHogsPerTeam\s*=\s*(\d+)", "cHogsPerTeam") == EXPECTED_HOGS_PER_TEAM
    assert match(server_consts, r"cMaxTeams\s*=\s*(\d+)", "Haskell cMaxTeams") == EXPECTED_TEAMS

    server_room = text(root, "gameServer/HWProtoInRoomState.hs")
    assert match(server_room, r"length hhsInfo\s*/=\s*(\d+)", "Haskell hhsInfo count") == EXPECTED_HOGS_PER_TEAM * 2
    if "map (B.pack . show) [0..]" not in server_room:
        raise AssertionError("Haskell safe color generation is missing")
    if "2 to 8" in server_room or "1 to 8" in server_room:
        raise AssertionError("Haskell still contains old team/hog limit text")

    team_cpp = text(root, "QTfrontend/team.cpp")
    assert match(team_cpp, r"strLst\.size\(\)\s*!=\s*(\d+)", "Qt net team field count") == 7 + 2 * EXPECTED_HOGS_PER_TEAM
    if "t < m_numHedgehogs && t < m_hedgehogs.size()" not in team_cpp:
        raise AssertionError("teamGameConfig bounds guard is missing")

    net_client = text(root, "QTfrontend/net/newnetclient.cpp")
    net_client_add_team = net_client.split('lst[0] == "ADD_TEAM"', 1)[1]
    assert match(net_client_add_team, r"lst\.size\(\)\s*!=\s*(\d+)", "Qt ADD_TEAM field count") == 1 + 7 + 2 * EXPECTED_HOGS_PER_TEAM

    net_frontlib = text(root, "project_files/frontlib/net/netconn.c")
    assert match(net_frontlib, r"partCount\s*!=\s*(\d+)", "frontlib ADD_TEAM field count") == 1 + 7 + 2 * EXPECTED_HOGS_PER_TEAM

    pas_palette = palette_pas(root)
    qt_palette = palette_qt(root)
    frontlib_palette = palette_frontlib(root)
    for label, palette in (
        ("engine", pas_palette),
        ("Qt", qt_palette),
        ("frontlib", frontlib_palette),
    ):
        if len(palette) != EXPECTED_COLORS:
            raise AssertionError(f"{label} palette has {len(palette)} colors, expected {EXPECTED_COLORS}")
        if palette[: len(EXPECTED_PALETTE_PREFIX)] != EXPECTED_PALETTE_PREFIX:
            raise AssertionError(f"{label} palette does not preserve the original nine colors")
    if not pas_palette == qt_palette == frontlib_palette:
        raise AssertionError("engine, Qt and frontlib palettes differ")
    if len(set(pas_palette)) != len(pas_palette):
        raise AssertionError("palette contains duplicate colors")

    check_names(root, "nerdy_teams.txt", EXPECTED_HUMAN_NAMES)
    check_names(root, "nerdy_cpu_teams.txt", EXPECTED_CPU_NAMES)
    check_names(root, "nerdy_hogs.txt", EXPECTED_HOG_NAMES)

    appdata = text(root, "share/hedgewars.appdata.xml")
    if "<id>org.hedgewars.Hedgewars64.desktop</id>" not in appdata:
        raise AssertionError("appdata component id is not Hedgewars64")
    if '<launchable type="desktop-id">org.hedgewars.Hedgewars64.desktop</launchable>' not in appdata:
        raise AssertionError("appdata launchable id is not Hedgewars64")

    if "DrawHealthX: LongInt;" not in text(root, "hedgewars/uTypes.pas"):
        raise AssertionError("TTeam.DrawHealthX is missing")

    print("PASS: all Hedgewars64 consistency checks succeeded")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
