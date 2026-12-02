"""MCP_TOOLSETS: coarse tool groups (workbench-backlog#160).

``MCP_TOOLSETS`` (or ``--toolsets``) selects one or more named groups of the raw domain
tags the tools already carry, switching ``tools/list`` to an allowlist of just those tools
so a client with a tool budget sees fewer. Resources and prompts stay listed regardless,
and ``MCP_READ_ONLY`` still applies after the selection and only ever removes tools. Unset
or ``all`` lists every tool. An unknown group name exits 2 with the valid list.

Each case boots a real ``Client(mcp)`` so the env → lifespan → ``_apply_toolsets`` wiring is
exercised, and restores the module-level server's visibility transforms afterwards.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
from click.testing import CliRunner
from fastmcp import Client

from mcp_argocd import main
from mcp_argocd.servers import prompts, resources  # noqa: F401 — registers decorators
from mcp_argocd.servers.argocd import (
    TOOLSET_GROUPS,
    ToolSelectionError,
    UnknownToolsetError,
    mcp,
    parse_toolsets,
    validate_tool_selection,
)

# Non-domain tags every tool carries; the remainder is its one domain tag.
_FRAME_TAGS = {"argocd", "read", "write"}

# Per group: (tools listed, tools listed under read-only). Verified against the server.
_EXPECTED = {
    "apps": (22, 14),
    "appsets": (3, 3),
    "admin": (12, 11),
}
_ALL_TOOLS = 37
_RESOURCES = 7
_PROMPTS = 7


async def _boot(
    monkeypatch,
    toolsets: str | None,
    *,
    read_only: bool = False,
    tools: str | None = None,
    exclude: str | None = None,
) -> tuple[set[str], int, int]:
    """Boot ``mcp`` through a real client with the given MCP_TOOLSETS / MCP_TOOLS /
    MCP_EXCLUDE_TOOLS / MCP_READ_ONLY env and return (tool names, resource count, prompt
    count), restoring visibility afterwards."""
    monkeypatch.setenv("ARGOCD_URL", "https://x")
    monkeypatch.setenv("ARGOCD_TOKEN", "t")
    monkeypatch.delenv("ARGOCD_READ_ONLY", raising=False)
    monkeypatch.delenv("MCP_READ_ONLY", raising=False)
    monkeypatch.delenv("MCP_TOOLSETS", raising=False)
    if toolsets is not None:
        monkeypatch.setenv("MCP_TOOLSETS", toolsets)
    if tools is not None:
        monkeypatch.setenv("MCP_TOOLS", tools)
    if exclude is not None:
        monkeypatch.setenv("MCP_EXCLUDE_TOOLS", exclude)
    if read_only:
        monkeypatch.setenv("MCP_READ_ONLY", "true")
    tx = len(mcp._transforms)
    instructions = mcp.instructions
    try:
        async with Client(mcp) as client:
            tools = {t.name for t in await client.list_tools()}
            res = len(await client.list_resources())
            prm = len(await client.list_prompts())
        return tools, res, prm
    finally:
        del mcp._transforms[tx:]
        mcp.instructions = instructions


# ── the group map ──────────────────────────────────────────────────────


async def test_every_domain_tag_belongs_to_exactly_one_group():
    """Each tool's one domain tag is covered by exactly one group, and no group names a tag
    no tool carries — so the map and the decorators cannot drift apart."""
    all_tools = await mcp._list_tools()
    domain_tags = {t for tool in all_tools for t in (set(tool.tags) - _FRAME_TAGS)}
    for tool in all_tools:
        assert len(set(tool.tags) - _FRAME_TAGS) == 1, tool.name
    group_tags = [tag for tags in TOOLSET_GROUPS.values() for tag in tags]
    assert len(group_tags) == len(set(group_tags)), "a tag appears in two groups"
    assert set(group_tags) == domain_tags


# ── selection ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("group", sorted(_EXPECTED))
async def test_group_lists_expected_tools(monkeypatch, group):
    tools, res, prm = await _boot(monkeypatch, group)
    assert len(tools) == _EXPECTED[group][0]
    assert (res, prm) == (_RESOURCES, _PROMPTS)


@pytest.mark.parametrize("raw", [None, "", "  ", "all", "apps,all"])
async def test_unset_or_all_lists_everything(monkeypatch, raw):
    tools, res, prm = await _boot(monkeypatch, raw)
    assert len(tools) == _ALL_TOOLS
    assert (res, prm) == (_RESOURCES, _PROMPTS)


async def test_multiple_groups_union(monkeypatch):
    tools, _, _ = await _boot(monkeypatch, "apps,appsets")
    assert len(tools) == _EXPECTED["apps"][0] + _EXPECTED["appsets"][0]


# ── read-only still wins after the allowlist ──────────────────────────────


@pytest.mark.parametrize("group", sorted(_EXPECTED))
async def test_group_plus_read_only_drops_writes(monkeypatch, group):
    all_tools = await mcp._list_tools()
    write_names = {t.name for t in all_tools if "write" in t.tags}
    tools, _, _ = await _boot(monkeypatch, group, read_only=True)
    assert len(tools) == _EXPECTED[group][1]
    assert not (tools & write_names)


# ── parsing / validation ──────────────────────────────────────────────────


@pytest.mark.parametrize("raw", [None, "", "   ", "all", "ALL", " apps , all "])
def test_parse_none_means_no_filter(raw):
    assert parse_toolsets(raw) is None


def test_parse_trims_and_lowercases():
    assert parse_toolsets(" Apps , APPSETS ") == set(TOOLSET_GROUPS["apps"]) | set(
        TOOLSET_GROUPS["appsets"]
    )


def test_parse_unknown_raises_with_valid_list():
    with pytest.raises(UnknownToolsetError) as exc:
        parse_toolsets("apps,bogus")
    message = str(exc.value)
    assert "bogus" in message
    for name in [*TOOLSET_GROUPS, "all"]:
        assert name in message


def test_cli_unknown_toolset_exits_2():
    # main() writes MCP_TOOLSETS into os.environ; patch.dict restores it so the bad value
    # does not leak into later tests (CliRunner's env= would not).
    with patch.dict("os.environ", {"ARGOCD_URL": "https://x", "ARGOCD_TOKEN": "t"}, clear=False):
        result = CliRunner().invoke(main, ["--toolsets", "bogus"])
    assert result.exit_code == 2
    assert "bogus" in result.output
    assert "apps" in result.output


# ── MCP_TOOLS / MCP_EXCLUDE_TOOLS: filtering by tool name ──────────────────
#
# Order: the MCP_TOOLSETS selection, narrowed to MCP_TOOLS when set, minus MCP_EXCLUDE_TOOLS;
# MCP_READ_ONLY still hides write tools last. A valid name the earlier steps already removed
# has no effect. An unknown name, or a selection that lists no tool, exits 2.

_GET_APP, _LIST_APPS, _DELETE_APP = (
    "argocd_get_application",
    "argocd_list_applications",
    "argocd_delete_application",
)
_GET_PROJECT, _SYNC_APP = "argocd_get_project", "argocd_sync_application"


async def test_tools_include_only(monkeypatch):
    tools, res, prm = await _boot(monkeypatch, None, tools=f" {_GET_APP} , {_LIST_APPS} ,")
    assert tools == {_GET_APP, _LIST_APPS}
    assert (res, prm) == (_RESOURCES, _PROMPTS)


async def test_exclude_only(monkeypatch):
    tools, res, prm = await _boot(monkeypatch, None, exclude=f"{_GET_APP}, {_DELETE_APP}")
    assert len(tools) == _ALL_TOOLS - 2
    assert not tools & {_GET_APP, _DELETE_APP}
    assert (res, prm) == (_RESOURCES, _PROMPTS)


async def test_include_and_exclude_exclude_wins(monkeypatch):
    tools, _, _ = await _boot(
        monkeypatch,
        None,
        tools=f"{_GET_APP},{_LIST_APPS},{_DELETE_APP}",
        exclude=f"{_LIST_APPS},{_DELETE_APP}",
    )
    assert tools == {_GET_APP}


async def test_tools_narrow_toolsets_to_the_intersection(monkeypatch):
    """_GET_APP is valid but outside `admin`, so it has no effect (not an error)."""
    tools, res, prm = await _boot(monkeypatch, "admin", tools=f"{_GET_PROJECT},{_GET_APP}")
    assert tools == {_GET_PROJECT}
    assert (res, prm) == (_RESOURCES, _PROMPTS)


async def test_exclude_trims_toolsets(monkeypatch):
    tools, _, _ = await _boot(monkeypatch, "apps", exclude=f"{_DELETE_APP},{_GET_PROJECT}")
    assert len(tools) == _EXPECTED["apps"][0] - 1
    assert _DELETE_APP not in tools


async def test_tools_with_read_only_still_hides_writes(monkeypatch):
    tools, _, _ = await _boot(monkeypatch, None, tools=f"{_GET_APP},{_DELETE_APP}", read_only=True)
    assert tools == {_GET_APP}


async def test_blank_name_lists_change_nothing(monkeypatch):
    """Unset, empty and separator-only values: every tool listed, in the same order."""
    names = []
    for tools_env, exclude_env in [(None, None), ("", ""), ("  ", " , ")]:
        monkeypatch.setenv("ARGOCD_URL", "https://x")
        monkeypatch.setenv("ARGOCD_TOKEN", "t")
        for var, value in (("MCP_TOOLS", tools_env), ("MCP_EXCLUDE_TOOLS", exclude_env)):
            if value is None:
                monkeypatch.delenv(var, raising=False)
            else:
                monkeypatch.setenv(var, value)
        tx = len(mcp._transforms)
        try:
            async with Client(mcp) as client:
                names.append([t.name for t in await client.list_tools()])
        finally:
            del mcp._transforms[tx:]
    assert len(names[0]) == _ALL_TOOLS
    assert names[0] == names[1] == names[2]


async def test_lifespan_reentry_keeps_read_only_lock_after_allowlist(monkeypatch):
    """Entering the lifespan twice on one server object must not put the MCP_TOOLS allowlist
    after the read-only lock: the second listing still has the read tool and no write tool."""
    monkeypatch.setenv("ARGOCD_URL", "https://x")
    monkeypatch.setenv("ARGOCD_TOKEN", "t")
    monkeypatch.setenv("MCP_READ_ONLY", "true")
    monkeypatch.setenv("MCP_TOOLS", f"{_GET_APP},{_DELETE_APP}")
    tx = len(mcp._transforms)
    instructions = mcp.instructions
    try:
        for _ in range(2):
            async with Client(mcp) as client:
                assert {t.name for t in await client.list_tools()} == {_GET_APP}
        assert (mcp.instructions or "").count("locked read-only") == 1
    finally:
        del mcp._transforms[tx:]
        mcp.instructions = instructions


async def _registered_tools():
    return await mcp.local_provider.list_tools()


@pytest.mark.parametrize(
    ("include", "exclude", "bad"),
    [("argocd_nope", None, "argocd_nope"), (None, f"{_GET_APP}, argocd_gone", "argocd_gone")],
)
async def test_validate_unknown_name_raises_naming_it(include, exclude, bad):
    with pytest.raises(ToolSelectionError) as exc:
        validate_tool_selection(await _registered_tools(), None, include, exclude, read_only=False)
    assert bad in str(exc.value)
    assert _GET_APP not in str(exc.value)


async def test_validate_empty_selection_raises():
    tools = await _registered_tools()
    every = ",".join(t.name for t in tools)
    for kwargs in (
        {"toolsets": "admin", "include": _GET_APP, "exclude": None, "read_only": False},
        {"toolsets": None, "include": None, "exclude": every, "read_only": False},
        {"toolsets": None, "include": _DELETE_APP, "exclude": None, "read_only": True},
    ):
        with pytest.raises(ToolSelectionError, match="no tools"):
            validate_tool_selection(tools, **kwargs)


async def test_validate_valid_selection_passes():
    validate_tool_selection(
        await _registered_tools(), "admin", f"{_GET_PROJECT},{_GET_APP}", None, read_only=True
    )


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["--tools", f"{_GET_APP},bogus_tool"], "bogus_tool"),
        (["--exclude-tools", "other_bogus"], "other_bogus"),
        (["--toolsets", "admin", "--tools", _GET_APP], "no tools"),
        (["--read-only", "--tools", _DELETE_APP], "no tools"),
    ],
)
def test_cli_bad_tool_selection_exits_2(argv, expected):
    with patch.dict("os.environ", {"ARGOCD_URL": "https://x", "ARGOCD_TOKEN": "t"}, clear=False):
        result = CliRunner().invoke(main, argv)
    assert result.exit_code == 2
    assert expected in result.output
