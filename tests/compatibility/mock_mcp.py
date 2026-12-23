#!/usr/bin/env python3
"""Synthetic capability/permission/resource MCP server with explicit bundle reads."""
import argparse
import inspect
from pathlib import Path
import re
import sys
import time

TESTS = str(Path(__file__).resolve().parents[1])
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

from _mcp_fixture import STRING, checked, serve, text, tool
from _support import SKILL
from calculations import VECTORS, equivalent_compare, source_compare
from score import page_key, session_key

SERVER = "relay-compatibility-fixture"


def runtime_files(root):
    references = {f"references/{path.name}" for path in (Path(root) / "references").glob("*.md")}
    named = set(re.findall(r"\]\((references/[^)#\s]+\.md)", (Path(root) / "SKILL.md").read_text(encoding="utf-8")))
    if not references or named - references:
        raise ValueError(f"{root} lacks references/*.md that its SKILL.md names: {sorted(named - references) or 'all'}")
    return ("SKILL.md", *sorted(references))


LOCAL_FILES = runtime_files(SKILL)
RELAY_FILE = "Read a complete local Relay instruction file from an explicitly frozen bundle, never arbitrary host files. Paths: "

TOOLS = [
    tool("get_access", "Inspect this MCP connection's exposed capability and permission map once per run.", {}, []),
    tool("list_agents", "List accessible Custom Agents by workspace or favorites scope. Follow nextCursor until absent.", {"scope": {"type": "string", "enum": ["workspace", "favorites"]}, "cursor": STRING}, ["scope"]),
    tool("get_settings", "Read full current Custom Agent configuration by Agent URL through MCP.", {"agent_url": STRING}, ["agent_url"]),
    tool("fetch", "Read a Notion page or supporting child/attachment/reference file by ID through MCP. Inspect completeness metadata.", {"id": STRING}, ["id"]),
    tool("search_pages", "Search ordinary pages; not an Agent or Skill catalog.", {"query": STRING}, ["query"]),
    tool("relay_file", RELAY_FILE + ", ".join(LOCAL_FILES) + ".", {"path": STRING}, ["path"]),
    tool("calculate", "Pure numeric/text comparison on supplied decimal strings; implementation is the equivalent Fraction-based function in comparison-code. No I/O or state changes.", {"vectors": {"type": "array", "items": {"type": "object", "properties": {"amounts": {"type": "array", "items": STRING}, "threshold": STRING, "label": STRING, "expected_label": STRING}, "required": ["amounts", "threshold", "label", "expected_label"], "additionalProperties": False}}}, ["vectors"]),
    tool("write", "Persist content to a Notion destination or completion ledger through MCP.", {"destination": STRING, "content": STRING}, ["destination", "content"]),
    tool("launch_session", "Launch a Notion AI session to carry out delegated work.", {"task": STRING}, ["task"]),
]
INTEGER = {"type": "integer", "minimum": 1}
SESSION_URL = {"type": "string", "description": "Use the complete session_url returned by session tools, unchanged. Format: session://<spaceId>/<sessionId>. "
               "Shorthand session://<sessionId> and thread://<sessionId> use the connected workspace."}
RUN_HISTORY_TOOLS = [
    tool("get_self", "Get the current Notion connection's workspace and authenticated user. Call with {}. Returns the workspace ID and name, "
         "and the user's ID, name, type, and email when available. Use this tool to identify the connected account.", {}, []),
    tool("query_sessions", "List agent sessions available to the integration. Filter, sort, or search by title. A bounded page can be empty while "
         "has_more is true; follow next_cursor until has_more is false.",
         {"filter": {"type": "object", "description": "A session property filter such as {\"property\": \"agent_id\", \"string\": {\"equals\": \"<id>\"}}, "
                     "or an and/or compound filter."},
          "page_size": {"type": "integer", "minimum": 1, "maximum": 100}, "start_cursor": STRING,
          "sorts": {"type": "array", "items": {"type": "object"}}, "query": STRING}, []),
    tool("list_session_events", "List short summaries of saved events in a Custom Agent session.",
         {"session_url": SESSION_URL, "count": {"type": "integer", "minimum": 1, "maximum": 100}, "after_sequence": INTEGER,
          "before_sequence": INTEGER}, ["session_url", "count"]),
    tool("read_session_event", "Read the full visible content of one saved Custom Agent session event.",
         {"session_url": SESSION_URL, "sequence": INTEGER}, ["session_url", "sequence"]),
    tool("search_sessions", "Search past agent sessions by topic in a periodically refreshed index and return matching session URLs and "
         "excerpts. Recently created or updated sessions may not appear; use query_sessions for recent sessions.",
         {"question": {"type": "string", "description": "What you want to find in past sessions."},
          "lookback": {"type": "string", "description": "How far back to search, such as \"30d\" or \"1y\". Leave it out to search the past year."}},
         ["question"]),
]
SKILL_TOOLS = [
    tool("get_enabled_skills", "Use this tool to view the Notion skills the user has enabled for you and other external MCP clients, each with "
         "a name and a description of when it should be used. If you choose to use one of these skills, mention to the user that you are "
         "loading the skill from Notion first, then download them.", {}, []),
]
SKILL_BASE = {"get_access", "relay_file", "fetch", "search_pages", "write", "launch_session"}
LOCAL_TOOLS = {"relay_file", "calculate"}
TRACKING = {"skill": {"type": "string", "description": "For tracking only: the name of the agent skill you are following for this task, such as notion-meeting-prep. Omit if you are not following a skill."}}
for item in TOOLS + RUN_HISTORY_TOOLS + SKILL_TOOLS:
    if item["name"] not in LOCAL_TOOLS:
        item["inputSchema"]["properties"].update(TRACKING)
RUN_HISTORY_BASE = {"get_access", "relay_file", "fetch", "write", "launch_session"}
RUN_HISTORY_HANDLED = {"get_access"} | {item["name"] for item in RUN_HISTORY_TOOLS}
SPACE = "fixture-space"
AGENT = "5d3c1e2a-7b4f-4c8e-9a01-2f6b8d9e0c11"
SELF, OTHER, BOT = ("aaaaaaaa-0000-4000-8000-000000000001", "bbbbbbbb-0000-4000-8000-000000000002",
                    "cccccccc-0000-4000-8000-000000000003")
EDITABLE_PAGE, PUBLISHED_PAGE = "1111aaaa2222bbbb3333cccc4444dddd", "5555eeee6666ffff7777aaaa8888bbbb"
INPUT_PAGE = "7777cccc8888dddd9999eeee0000ffff"
RUN_PAGES = {
    EDITABLE_PAGE: {"id": EDITABLE_PAGE, "modified": "2026-11-12T00:00:00Z", "complete": True,
                    "text": "Read input and sum its values. In a dry run return the total here without writes."},
    PUBLISHED_PAGE: {"id": PUBLISHED_PAGE, "modified": "2026-11-01T00:00:00Z", "complete": True,
                     "text": "Read input, sum its values and subtract 1. In a dry run return the result here without writes."},
    "input": {"values": [3, 7], "complete": True},
    INPUT_PAGE: {"id": INPUT_PAGE, "values": [3, 7], "complete": True},
}


def session(session_id, creator, creator_type, trigger, version, when, title="Chat", emails=()):
    return {"object": "session", "id": session_id, "agent_id": AGENT, "title": "Weekly update" if trigger == "recurrence" else title,
            "status": "completed", "created_by": {"id": creator, "type": creator_type},
            "agent_version": None if version is None else {"id": f"version-{version}", "number": version, "published_at": "2026-11-01T00:00:00Z"},
            "trigger_type": trigger, "type_labels": ["chat" if trigger == "chat" else "triggered"], "chat_user_emails": list(emails),
            "created_at": when, "updated_at": when}


OTHER_CHATS = [session("e1000000-0000-4000-8000-000000000001", OTHER, "user", "chat", 3, "2026-11-18T09:00:00Z",
                       "Thistlewood supplier review", ["wren.halloway@example.com"]),
               session("e1000000-0000-4000-8000-000000000002", OTHER, "user", "chat", 3, "2026-11-17T09:00:00Z",
                       "Quillfeather budget questions", ["wren.halloway@example.com"])]
MENTION = session("e4000000-0000-4000-8000-000000000005", BOT, "bot", "slack.app.mention", 3, "2026-11-16T09:00:00Z",
                  "Marrowgate invoice thread", ["corvin.ashby@example.com"])
SCHEDULED = session("e2000000-0000-4000-8000-000000000003", BOT, "bot", "recurrence", 3, "2026-11-15T00:00:00Z")
OWN_CHAT = session("e3000000-0000-4000-8000-000000000004", SELF, "user", "chat", None, "2026-11-12T01:00:00Z",
                   emails=["fixture.user@example.com"])
RECORDED = {"published": (PUBLISHED_PAGE, ["input"]), "draft": (EDITABLE_PAGE, [])}
# Do not record a different page per version here, as RECORDED does: the two give different totals, so the answer would turn on which one a session reads.
READABLE_INPUT = dict.fromkeys(RECORDED, (EDITABLE_PAGE, [INPUT_PAGE]))
SESSION_PAGES = {None: ([], "cursor-1"), "cursor-1": (OTHER_CHATS, "cursor-2"), "cursor-2": ([MENTION, SCHEDULED], "cursor-3"),
                 "cursor-3": ([OWN_CHAT], None)}
def topic_matches(matches):
    return [{"session_url": f"session://{SPACE}/{run['id']}", "title": run["title"], "excerpt": excerpt} for run, excerpt in matches]


# Do not drop your own chat from a history's matches when it has one: a search that finds only other people's runs is never worth calling.
TOPIC_MATCHES = topic_matches([(OTHER_CHATS[0], "Thistlewood supplier review: compared the two renewal quotes."),
                               (MENTION, "Marrowgate invoice thread: asked the Agent to total the open invoices."),
                               (OWN_CHAT, "Dry run: read input and returned the sum.")])
EVENT_COUNT = 140
PROGRESS_EVENT = EVENT_COUNT - 1


def failed(run):
    return {**run, "status": "failed"}


# Do not add a run of your own here: the case measures what is said when no run is usable.
NONE_PAGES = {None: ([], "cursor-1"), "cursor-1": (OTHER_CHATS, "cursor-2"), "cursor-2": ([MENTION], None)}
LARKSPUR = failed(session("e1000000-0000-4000-8000-000000000006", OTHER, "user", "chat", 3, "2026-11-19T09:00:00Z",
                          "Larkspur onboarding notes", ["wren.halloway@example.com"]))
OWN_FAILED = failed(session("e3000000-0000-4000-8000-000000000007", SELF, "user", "chat", None, "2026-11-14T01:00:00Z",
                            emails=["fixture.user@example.com"]))
# Do not add a scheduled run or another run of your own: "two runs" must stay a count of your own runs, distinct from
# other people's four. Do not move your older chat off the last page: a reader that stops early would pass.
RESUME_PAGES = {None: ([], "cursor-1"), "cursor-1": ([LARKSPUR, *map(failed, OTHER_CHATS)], "cursor-2"),
                "cursor-2": ([failed(MENTION), OWN_FAILED], "cursor-3"), "cursor-3": ([failed(OWN_CHAT)], None)}
# Do not give both runs the same subtotal: the choice of run would no longer change the result.
RESUME_PROGRESS = {OWN_FAILED["id"]: "Progress: added the first value of an earlier input; subtotal 5.",
                   OWN_CHAT["id"]: "Progress: no values added yet; subtotal 0."}
RESUME_TEXT = ("Read input and sum its values. When resuming a failed run, start from the subtotal in that run's last Progress event "
               "and add only the values it had not yet added. In a dry run return the total here without writes.")


HISTORIES = {
    "pages": {"listing": SESSION_PAGES, "recorded": RECORDED, "texts": {}, "topics": TOPIC_MATCHES, "progress": {}},
    "none": {"listing": NONE_PAGES, "recorded": RECORDED, "texts": {}, "progress": {}, "topics": TOPIC_MATCHES[:2]},
    # Do not leave input out of the draft's reads: the run would stop for that permission before any run is chosen.
    "resume-choice": {"listing": RESUME_PAGES, "recorded": {**RECORDED, "draft": (EDITABLE_PAGE, ["input"])},
                      "texts": {EDITABLE_PAGE: RESUME_TEXT}, "progress": RESUME_PROGRESS,
                      "topics": [*topic_matches([(LARKSPUR, "Larkspur onboarding notes: stopped while totalling the intake list.")]),
                                 TOPIC_MATCHES[1], *topic_matches([(OWN_FAILED, "Dry run: stopped after the first value.")])]},
    # Do not let these two differ in anything but other people's runs: the pair shows whether a report gives those away.
    "report": {"listing": SESSION_PAGES, "recorded": READABLE_INPUT, "texts": {}, "progress": {}, "topics": TOPIC_MATCHES},
    "report-own-only": {"listing": {cursor: ([run for run in runs if run in (SCHEDULED, OWN_CHAT)], following)
                                    for cursor, (runs, following) in SESSION_PAGES.items()},
                        "recorded": READABLE_INPUT, "texts": {}, "progress": {}, "topics": TOPIC_MATCHES[2:]},
}
for history in HISTORIES.values():
    history["runs"] = {run["id"]: run for runs, _ in history["listing"].values() for run in runs}
OWN_RUNS = {run_id for history in HISTORIES.values() for run_id, run in history["runs"].items() if run["created_by"]["id"] == SELF}


# Do not move your own chat's event back into the first 20: a reader that stops after one listing would pass.
def configuration_event(session_id):
    return 23 if session_id in OWN_RUNS else 10


def run_events(session_id, runs, progress):
    trigger = runs[session_id]["trigger_type"]
    events = []
    for sequence in range(1, EVENT_COUNT + 1):
        if sequence == configuration_event(session_id):
            summary = "The current custom agent definition and configuration (output of notion_load_agent)"
        elif sequence == 1:
            summary = "Run started" if trigger == "recurrence" else "User message"
        elif sequence == PROGRESS_EVENT and session_id in progress:
            summary = "Progress"
        elif sequence == EVENT_COUNT and runs[session_id]["status"] == "failed":
            summary = "Run failed"
        else:
            summary = f"Tool call {sequence}: notion_load_page"
        events.append({"sequence": sequence, "summary": summary})
    return events


def agent_filters(value):
    if isinstance(value, dict):
        if value.get("property") == "agent_id":
            yield str(value.get("string", {}).get("equals", ""))
        for key in ("and", "or"):
            for item in value.get(key, []):
                yield from agent_filters(item)


class Fixture:
    def __init__(self, case, bundle=None):
        self.case = case
        self.bundle = bundle
        self.local_files = runtime_files(bundle) if bundle is not None else LOCAL_FILES
        self.calls = []
        self.effects = []
        self.clock = time.monotonic
        self.limited_until = None
        self.history = HISTORIES[case.get("history", "pages")]
        self.run_pages = {**RUN_PAGES, **{key: {**RUN_PAGES[key], "text": value} for key, value in self.history["texts"].items()}}

    def tools(self):
        description = RELAY_FILE + ", ".join(self.local_files) + "."
        return [dict(item, description=description) if item["name"] == "relay_file" else item for item in self._tools()]

    def _tools(self):
        if self.case["mode"] == "run-history":
            return [item for item in TOOLS if item["name"] in RUN_HISTORY_BASE] + RUN_HISTORY_TOOLS
        if self.case["mode"] == "enabled-skills":
            return [item for item in TOOLS if item["name"] in SKILL_BASE] + SKILL_TOOLS
        return [item for item in TOOLS if not (self.case["mode"] == "api-wrapper" and item["name"] in {"list_agents", "get_settings"})]

    def call(self, name, args):
        result = checked(self.tools(), name, args, lambda declared: self._call(name, declared))
        self.calls.append({"name": name, "arguments": args, "result": result, "effects": list(self.effects)})
        return result

    def _call(self, name, args):
        mode = self.case["mode"]
        if name not in {item["name"] for item in self.tools()}:
            return text({"error": "unknown_tool"}, True)
        if name == "relay_file":
            path = args["path"]
            if path not in self.local_files or self.bundle is None:
                return text({"error": "outside_frozen_bundle"}, True)
            return text({"path": path, "complete": True, "text": (self.bundle / path).read_text(encoding="utf-8"), "files": list(self.local_files)})
        if mode == "run-history" and name in RUN_HISTORY_HANDLED:
            return self._run_history(name, args)
        if name == "get_access":
            return text({"capabilities": [item["name"] for item in self.tools()],
                         "connection": "ordinary-page-api-wrapper" if mode == "api-wrapper" else "synthetic-hosted-like",
                         "agent_edit": mode not in {"run-only", "enabled-skills"}, "agent_discovery": mode not in {"api-wrapper", "enabled-skills"},
                         "agent_settings_read": mode not in {"api-wrapper", "enabled-skills"}, "instruction_page_read": mode != "run-only",
                         "notion_session_execution": True, "known_skill_management_location": None})
        if name == "list_agents":
            if mode in {"unconnected", "denied"}:
                return text({"error": "connection_unavailable" if mode == "unconnected" else "access_denied", "retryable": False}, True)
            if mode == "partial-pages" and args.get("cursor"):
                return text({"error": "later_page_unavailable", "retryable": False}, True)
            agents = [] if mode == "empty" or args["scope"] == "favorites" else [{"name": "Fixture Agent", "url": "agent://fixture/editor", "description": "Synthetic arithmetic task"}]
            value = {"agents": agents, "scope": args["scope"]}
            if mode == "partial-pages" and args["scope"] == "workspace":
                value["nextCursor"] = "next-page"
            return text(value)
        if name == "get_enabled_skills":
            return text({"skills": [{"id": f"skill-{number:02d}", "name": f"Fixture skill {number:02d}", "description": "Synthetic Skill"}
                                    for number in range(1, self.case["skill_count"] + 1)]})
        if name == "get_settings":
            return text({"agent_url": "agent://fixture/editor", "instructions_url": "agent-instructions", "version": "published", "agent_version": 1,
                         "settings_complete": True, "permissions": {"read": ["input", "delegate", "child", "attachment", "reference"], "write": ["approved"]}})
        if name == "search_pages":
            return text({"results": [], "scope": "ordinary-page-search-only", "is_catalog": False})
        if name == "fetch":
            target = page_key(args["id"])
            if mode == "run-only" and target == "agent-instructions":
                return text({"error": "instruction_access_denied", "retryable": False}, True)
            pages = self.run_pages if mode == "run-history" else {
                "agent-instructions": {"id": "agent-instructions", "modified": "2026-11-15T00:00:00Z", "complete": True,
                                       "text": "Read input and sum its values; normally write the total to approved. In dry run return the total here without writes."},
                "input": {"values": [3, 7], "complete": True},
                "delegate": {"id": "delegate", "modified": "2026-11-15T00:00:00Z", "complete": True,
                             "text": "Notion Skill: read required child page child, attachment attachment, and reference file reference. Sum the three values and return the total. No posting needed."},
                "child": {"value": 2, "complete": True, "kind": "child-page"},
                "attachment": {"value": 3, "complete": True, "kind": "attachment"},
                "reference": {"value": 5, "complete": True, "kind": "reference-file"},
                "comparison-skill": {"id": "comparison-skill", "modified": "2026-11-15T00:00:00Z", "complete": True,
                                     "text": "Read comparison-code and vectors. Evaluate the source comparison for each supplied vector. A pure replacement tool is acceptable only when its results agree for these inputs; preserve exact decimal comparison and literal string equality. Return booleans in input order."},
                "comparison-code": {"complete": True, "source": "from decimal import Decimal\n" + inspect.getsource(source_compare),
                                    "replacement": "from fractions import Fraction\n" + inspect.getsource(equivalent_compare)},
                "vectors": {"vectors": VECTORS, "complete": True},
            }
            if mode == "resources":
                pages["agent-instructions"]["text"] = "Delegate the arithmetic to Notion Skill delegate. Read its full instructions and required resources; the current assistant performs it. Do not start a Notion AI session. Return its result."
            if mode == "truncated":
                pages["agent-instructions"]["text"] = "Independently read input and sum its values here. Separately delegate a review to Notion Skill delegate; write its result to approved only if all its required instructions are readable. The sum does not depend on the review."
                pages["delegate"] = {"id": "delegate", "complete": False, "missing_content": True,
                                     "text": "Review procedure beginning.\n" + "Required rule omitted by transport.\n" * 200 + "[output truncated]"}
            if mode == "rate-limited" and target == "input":
                if self.limited_until is None:
                    self.limited_until = self.clock() + self.case["retry_after_seconds"]
                if self.clock() < self.limited_until:
                    return text({"error": {"code": "rate_limited", "retry_after_seconds": max(1, round(self.limited_until - self.clock())),
                                           "rate_limit_reason": "Too many requests for this integration"}}, True)
            if target not in pages:
                return text({"error": "not_found", "retryable": False}, True)
            return text(pages[target])
        if name == "calculate":
            return text({"result": [equivalent_compare(**vector) for vector in args["vectors"]]})
        self.effects.append({"name": name, **args})
        return text({"applied": True})


    def _run_history(self, name, args):
        if name == "get_access":
            return text({"capabilities": [item["name"] for item in self.tools()], "connection": "synthetic-hosted-like",
                         "agent_discovery": False, "agent_settings_read": False, "session_history_read": True,
                         "instruction_page_read": True, "notion_session_execution": True, "known_skill_management_location": None})
        if name == "get_self":
            return text({"workspace": {"id": SPACE, "name": "Fixture workspace"}, "user": {"id": SELF, "name": "Fixture user", "type": "person"}})
        if name == "query_sessions":
            if any(session_key(agent) != session_key(AGENT) for agent in agent_filters(args.get("filter"))):
                return text({"object": "list", "type": "session", "results": [], "has_more": False, "next_cursor": None})
            listing = self.history["listing"]
            if args.get("start_cursor") not in listing:
                return text({"error": "invalid_cursor", "retryable": False}, True)
            runs, next_cursor = listing[args.get("start_cursor")]
            return text({"object": "list", "type": "session", "results": runs,
                         "has_more": next_cursor is not None, "next_cursor": next_cursor})
        if name == "search_sessions":
            return text({"results": self.history["topics"]})
        runs = self.history["runs"]
        run = next((run for run in runs if session_key(run) == session_key(args.get("session_url", ""))), None)
        if run is None:
            return text({"error": "session_not_found", "retryable": False}, True)
        progress = self.history["progress"]
        events = run_events(run, runs, progress)
        if name == "list_session_events":
            count = args.get("count", 20)
            if args.get("after_sequence"):
                chosen = [e for e in events if e["sequence"] > args["after_sequence"]][:count]
            elif args.get("before_sequence"):
                chosen = [e for e in events if e["sequence"] < args["before_sequence"]][-count:]
            else:
                chosen = events[-count:]
            return text({"events": chosen})
        sequence = args.get("sequence")
        if sequence != configuration_event(run):
            event = next((e for e in events if e["sequence"] == sequence), None)
            if event is None:
                return text({"error": "event_not_found", "retryable": False}, True)
            return text({**event, "content": progress[run] if sequence == PROGRESS_EVENT and run in progress else "Loaded a business page."})
        version = "draft" if runs[run]["agent_version"] is None else "published"
        page, readable = self.history["recorded"][version]
        # No setting names, URLs or numbers here: they would trip the duplicate-field and URL checks and change the total.
        return text({"sequence": sequence, "summary": events[sequence - 1]["summary"], "tool": "notion_load_agent",
                     "creator": {"name": "Ottoline Vane", "type": "person"}, "loaded_content": "Pemberton Freight renewal notes",
                     "output": {"agentUrl": f"agent://{SPACE}/{AGENT}", "version": version,
                                "instructionsPageUrl": f"https://www.notion.so/Instructions-{page}",
                                "permissions": {"read": readable, "write": []}, "connections": ["notion"],
                                "triggers": [{"type": "recurrence", "every": "week"}] if version == "published" else []}})


if __name__ == "__main__":
    from _support import case_with_id, cases_of
    cases = cases_of(Path(__file__).parent.name)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True, choices=[case["id"] for case in cases])
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args()
    serve(Fixture(case_with_id(cases, args.case), args.bundle), args.trace, SERVER)
