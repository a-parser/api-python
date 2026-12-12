from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Callable, Dict, List, Literal, Optional, Sequence, Tuple, Union
from urllib import error as urllib_error
from urllib import request as urllib_request

AuthMode = Literal["body", "bearer", "x-api-key"]

ALL_API_V2_ACTIONS: Tuple[str, ...] = (
    # server (4)
    "server.ping",
    "server.info",
    "server.update",
    "server.restart",
    # config (3)
    "config.get",
    "config.update",
    "config.updateAdvanced",
    # requests (2)
    "requests.run",
    "requests.batch",
    # parserTest (3)
    "parserTest.start",
    "parserTest.getState",
    "parserTest.stop",
    # templates (3)
    "templates.test",
    "templates.getTools",
    "templates.setTools",
    # tasks (14)
    "tasks.list",
    "tasks.create",
    "tasks.get",
    "tasks.getBatch",
    "tasks.getConfig",
    "tasks.update",
    "tasks.control",
    "tasks.move",
    "tasks.clearCompleted",
    "tasks.getResults",
    "tasks.getResultsLink",
    "tasks.deleteResults",
    "tasks.listLogged",
    "tasks.getLogs",
    # parsers (8)
    "parsers.list",
    "parsers.getInfo",
    "parsers.getAccounts",
    "parsers.listFiles",
    "parsers.readFile",
    "parsers.writeFile",
    "parsers.create",
    "parsers.delete",
    # presets (6)
    "presets.list",
    "presets.get",
    "presets.set",
    "presets.delete",
    "presets.rename",
    "presets.setCategory",
    # proxies (6)
    "proxies.list",
    "proxies.listCheckers",
    "proxies.setCheckerEnabled",
    "proxies.restartChecker",
    "proxies.setCheckerPreset",
    "proxies.deleteCheckerPreset",
    # scheduler (4)
    "scheduler.list",
    "scheduler.upsert",
    "scheduler.setActive",
    "scheduler.delete",
    # files (3)
    "files.list",
    "files.writeQuery",
    "files.readResult",
)

ALL_API_ACTIONS = ALL_API_V2_ACTIONS


def resolve_api_v2_endpoint(raw_url: str) -> str:
    """Normalize a base URL, /API, or /API/v2 URL into POST /API/v2."""
    trimmed = raw_url.strip().rstrip("/")
    if not trimmed:
        return "http://127.0.0.1:9091/API/v2"
    if not trimmed.lower().startswith(("http://", "https://")):
        trimmed = "http://" + trimmed
    if trimmed.endswith("/API/v2"):
        return trimmed
    if trimmed.endswith("/API"):
        return trimmed + "/v2"
    return trimmed + "/API/v2"


class AParserError(Exception):
    """Raised when raise_on_error=True and A-Parser returns an error response."""

    def __init__(
        self,
        message: str,
        *,
        code: Optional[str] = None,
        http_status: Optional[int] = None,
        response: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.http_status = http_status
        self.response = response


class _DomainProxy:
    def __init__(self, call_fn: Callable[[str, Optional[Dict[str, Any]]], Any]) -> None:
        self._call = call_fn


class _ServerDomain(_DomainProxy):
    def ping(self) -> Any:
        return self._call("server.ping", None)

    def info(self) -> Any:
        return self._call("server.info", None)

    def update(self) -> Any:
        return self._call("server.update", None)

    def restart(self) -> Any:
        return self._call("server.restart", None)


class _ConfigDomain(_DomainProxy):
    def get(self) -> Any:
        return self._call("config.get", None)

    def update(self, patch: Dict[str, Any]) -> Any:
        return self._call("config.update", patch)

    def update_advanced(self, settings: Dict[str, Any]) -> Any:
        return self._call("config.updateAdvanced", settings)


class _RequestsDomain(_DomainProxy):
    def run(
        self,
        parser: str,
        query: str,
        *,
        preset: str = "default",
        config_preset: str = "default",
        raw_results: bool = False,
        need_data: bool = False,
        do_log: bool = True,
        options: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Any:
        data: Dict[str, Any] = {
            "parser": parser,
            "query": query,
            "preset": preset,
            "configPreset": config_preset,
            "rawResults": raw_results,
            "needData": need_data,
            "doLog": do_log,
        }
        if options is not None:
            data["options"] = list(options)
        return self._call("requests.run", data)

    def batch(
        self,
        parser: str,
        queries: Sequence[str],
        *,
        preset: str = "default",
        config_preset: str = "default",
        threads: int = 5,
        raw_results: bool = False,
        need_data: bool = False,
        do_log: bool = True,
        options: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Any:
        data: Dict[str, Any] = {
            "parser": parser,
            "queries": list(queries),
            "preset": preset,
            "configPreset": config_preset,
            "threads": threads,
            "rawResults": raw_results,
            "needData": need_data,
            "doLog": do_log,
        }
        if options is not None:
            data["options"] = list(options)
        return self._call("requests.batch", data)


class _ParserTestDomain(_DomainProxy):
    def start(
        self,
        parser: str,
        query: str,
        *,
        preset: str = "default",
        debug: bool = False,
        options: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Any:
        data: Dict[str, Any] = {
            "parser": parser,
            "query": query,
            "preset": preset,
            "debug": debug,
        }
        if options is not None:
            data["options"] = list(options)
        return self._call("parserTest.start", data)

    def get_state(self, uid: str) -> Any:
        return self._call("parserTest.getState", {"uid": uid})

    def stop(self, uid: str) -> Any:
        return self._call("parserTest.stop", {"uid": uid})


class _TemplatesDomain(_DomainProxy):
    def test(
        self,
        template: str,
        json_data: str,
        *,
        timing: bool = False,
        prettify: bool = False,
    ) -> Any:
        return self._call(
            "templates.test",
            {
                "template": template,
                "json": json_data,
                "timing": timing,
                "prettify": prettify,
            },
        )

    def get_tools(self) -> Any:
        return self._call("templates.getTools", None)

    def set_tools(self, content: str) -> Any:
        return self._call("templates.setTools", {"content": content})


class _TasksDomain(_DomainProxy):
    def list(
        self,
        *,
        status: Literal["active", "completed"] = "active",
        page: int = 1,
        search: Optional[str] = None,
        state_filter: Optional[str] = None,
    ) -> Any:
        data: Dict[str, Any] = {"status": status, "page": page}
        if search is not None:
            data["search"] = search
        if state_filter is not None:
            data["stateFilter"] = state_filter
        return self._call("tasks.list", data)

    def create(self, **params: Any) -> Any:
        return self._call("tasks.create", params)

    def get(self, task_id: int, *, include_config: bool = False) -> Any:
        return self._call(
            "tasks.get", {"taskId": task_id, "includeConfig": include_config}
        )

    def get_batch(self, task_ids: Sequence[int]) -> Any:
        return self._call("tasks.getBatch", {"taskIds": list(task_ids)})

    def get_config(self, task_id: int) -> Any:
        return self._call("tasks.getConfig", {"taskId": task_id})

    def update(self, task_id: int, config: Dict[str, Any]) -> Any:
        return self._call("tasks.update", {"taskId": task_id, "config": config})

    def control(
        self,
        task_id: int,
        command: Literal["start", "resume", "pause", "stop", "delete"],
    ) -> Any:
        return self._call("tasks.control", {"taskId": task_id, "command": command})

    def move(
        self,
        task_id: int,
        direction: Literal["start", "end", "up", "down"],
    ) -> Any:
        return self._call("tasks.move", {"taskId": task_id, "direction": direction})

    def clear_completed(self, *, delete_results_files: bool = False) -> Any:
        return self._call(
            "tasks.clearCompleted", {"deleteResultsFiles": delete_results_files}
        )

    def get_results(
        self,
        task_id: int,
        *,
        max_lines: Optional[int] = None,
        max_bytes: Optional[int] = None,
    ) -> Any:
        data: Dict[str, Any] = {"taskId": task_id}
        if max_lines is not None:
            data["maxLines"] = max_lines
        if max_bytes is not None:
            data["maxBytes"] = max_bytes
        return self._call("tasks.getResults", data)

    def get_results_link(self, task_id: int) -> Any:
        return self._call("tasks.getResultsLink", {"taskId": task_id})

    def delete_results(self, task_id: int) -> Any:
        return self._call("tasks.deleteResults", {"taskId": task_id})

    def list_logged(self) -> Any:
        return self._call("tasks.listLogged", None)

    def get_logs(
        self,
        task_id: int,
        *,
        thread_id: Optional[int] = None,
        status: Optional[Sequence[str]] = None,
        query: Optional[str] = None,
        logs_index_id: Optional[int] = None,
        search: Optional[str] = None,
        limit: int = 50,
    ) -> Any:
        data: Dict[str, Any] = {"taskId": task_id, "limit": limit}
        if thread_id is not None:
            data["threadId"] = thread_id
        if status is not None:
            data["status"] = list(status)
        if query is not None:
            data["query"] = query
        if logs_index_id is not None:
            data["logsIndexId"] = logs_index_id
        if search is not None:
            data["search"] = search
        return self._call("tasks.getLogs", data)


class _ParsersDomain(_DomainProxy):
    def list(
        self,
        *,
        search: Optional[str] = None,
        category: Optional[str] = None,
        editable_only: bool = False,
    ) -> Any:
        data: Dict[str, Any] = {"editableOnly": editable_only}
        if search is not None:
            data["search"] = search
        if category is not None:
            data["category"] = category
        return self._call("parsers.list", data)

    def get_info(self, parser: str) -> Any:
        return self._call("parsers.getInfo", {"parser": parser})

    def get_accounts(self) -> Any:
        return self._call("parsers.getAccounts", None)

    def list_files(self, parser: str) -> Any:
        return self._call("parsers.listFiles", {"parser": parser})

    def read_file(self, parser: str, file: str) -> Any:
        return self._call("parsers.readFile", {"parser": parser, "file": file})

    def write_file(self, parser: str, file: str, content: str) -> Any:
        return self._call(
            "parsers.writeFile",
            {"parser": parser, "file": file, "content": content},
        )

    def create(
        self,
        parser: str,
        *,
        parser_type: Optional[Literal["ts_v2", "js_v2", "js"]] = None,
    ) -> Any:
        data: Dict[str, Any] = {"parser": parser}
        if parser_type is not None:
            data["type"] = parser_type
        return self._call("parsers.create", data)

    def delete(self, parser: str) -> Any:
        return self._call("parsers.delete", {"parser": parser})


class _PresetsDomain(_DomainProxy):
    def list(
        self,
        kind: Literal["parser", "task", "config"],
        *,
        parser: Optional[str] = None,
    ) -> Any:
        data: Dict[str, Any] = {"kind": kind}
        if parser is not None:
            data["parser"] = parser
        return self._call("presets.list", data)

    def get(
        self,
        kind: Literal["parser", "task", "config"],
        preset: str,
        *,
        parser: Optional[str] = None,
    ) -> Any:
        data: Dict[str, Any] = {"kind": kind, "preset": preset}
        if parser is not None:
            data["parser"] = parser
        return self._call("presets.get", data)

    def set(
        self,
        kind: Literal["parser", "task", "config"],
        preset: str,
        values: Dict[str, Any],
        *,
        parser: Optional[str] = None,
    ) -> Any:
        data: Dict[str, Any] = {"kind": kind, "preset": preset, "values": values}
        if parser is not None:
            data["parser"] = parser
        return self._call("presets.set", data)

    def delete(
        self,
        kind: Literal["parser", "task", "config"],
        preset: str,
        *,
        parser: Optional[str] = None,
    ) -> Any:
        data: Dict[str, Any] = {"kind": kind, "preset": preset}
        if parser is not None:
            data["parser"] = parser
        return self._call("presets.delete", data)

    def rename(self, old_name: str, new_name: str) -> Any:
        return self._call(
            "presets.rename", {"oldName": old_name, "newName": new_name}
        )

    def set_category(self, preset: str, category: Sequence[Dict[str, Any]]) -> Any:
        return self._call(
            "presets.setCategory", {"preset": preset, "category": list(category)}
        )


class _ProxiesDomain(_DomainProxy):
    def list(self, *, checkers: Optional[Sequence[str]] = None) -> Any:
        data = {"checkers": list(checkers)} if checkers is not None else None
        return self._call("proxies.list", data)

    def list_checkers(self) -> Any:
        return self._call("proxies.listCheckers", None)

    def set_checker_enabled(self, checker: str, enabled: bool) -> Any:
        return self._call(
            "proxies.setCheckerEnabled", {"checker": checker, "enabled": enabled}
        )

    def restart_checker(self, checker: str) -> Any:
        return self._call("proxies.restartChecker", {"checker": checker})

    def set_checker_preset(self, checker: str, values: Dict[str, Any]) -> Any:
        return self._call(
            "proxies.setCheckerPreset", {"checker": checker, "values": values}
        )

    def delete_checker_preset(self, checker: str) -> Any:
        return self._call("proxies.deleteCheckerPreset", {"checker": checker})


class _SchedulerDomain(_DomainProxy):
    def list(self) -> Any:
        return self._call("scheduler.list", None)

    def upsert(
        self,
        *,
        schedule_id: int = 0,
        name: str,
        config: str,
        next_run: int,
        interval: Union[int, float, str],
        limit: int,
        active: bool,
        unique: bool,
    ) -> Any:
        return self._call(
            "scheduler.upsert",
            {
                "scheduleId": schedule_id,
                "name": name,
                "config": config,
                "nextRun": next_run,
                "interval": interval,
                "limit": limit,
                "active": active,
                "unique": unique,
            },
        )

    def set_active(self, schedule_id: int, active: bool) -> Any:
        return self._call(
            "scheduler.setActive", {"scheduleId": schedule_id, "active": active}
        )

    def delete(self, schedule_id: int) -> Any:
        return self._call("scheduler.delete", {"scheduleId": schedule_id})


class _FilesDomain(_DomainProxy):
    def list(
        self,
        root: Literal["queries", "results"],
        *,
        path: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Any:
        data: Dict[str, Any] = {"root": root}
        if path is not None:
            data["path"] = path
        if limit is not None:
            data["limit"] = limit
        return self._call("files.list", data)

    def write_query(self, path: str, content: str, *, append: bool = False) -> Any:
        return self._call(
            "files.writeQuery", {"path": path, "content": content, "append": append}
        )

    def read_result(
        self,
        path: str,
        *,
        max_lines: Optional[int] = None,
        max_bytes: Optional[int] = None,
    ) -> Any:
        data: Dict[str, Any] = {"path": path}
        if max_lines is not None:
            data["maxLines"] = max_lines
        if max_bytes is not None:
            data["maxBytes"] = max_bytes
        return self._call("files.readResult", data)


class _DomainMixin:
    def _attach_domains(self, call_fn: Callable[[str, Optional[Dict[str, Any]]], Any]) -> None:
        self.server = _ServerDomain(call_fn)
        self.config = _ConfigDomain(call_fn)
        self.requests = _RequestsDomain(call_fn)
        self.parser_test = _ParserTestDomain(call_fn)
        self.templates = _TemplatesDomain(call_fn)
        self.tasks = _TasksDomain(call_fn)
        self.parsers = _ParsersDomain(call_fn)
        self.presets = _PresetsDomain(call_fn)
        self.proxies = _ProxiesDomain(call_fn)
        self.scheduler = _SchedulerDomain(call_fn)
        self.files = _FilesDomain(call_fn)


class AParser(_DomainMixin):
    """Synchronous HTTP JSON API v2 client for A-Parser (all 56 methods across 11 domains)."""

    def __init__(
        self,
        uri: str,
        password: str = "",
        *,
        auth_mode: AuthMode = "body",
        timeout: float = 120.0,
        raise_on_error: bool = False,
    ) -> None:
        self.uri = resolve_api_v2_endpoint(uri)
        self.password = password
        self.auth_mode: AuthMode = auth_mode
        self.timeout = timeout
        self.raise_on_error = raise_on_error
        self._attach_domains(self.call)

    def call(
        self,
        action: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"action": action}
        if self.auth_mode == "body":
            payload["password"] = self.password
        if data is not None:
            payload["data"] = data

        raw_body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8"}
        if self.auth_mode == "bearer" and self.password:
            headers["Authorization"] = f"Bearer {self.password}"
        elif self.auth_mode == "x-api-key" and self.password:
            headers["X-API-Key"] = self.password

        req = urllib_request.Request(
            self.uri, data=raw_body, headers=headers, method="POST"
        )
        http_status = 200
        try:
            with urllib_request.urlopen(req, timeout=self.timeout) as resp:
                http_status = resp.status
                text = resp.read().decode("utf-8", errors="replace")
        except urllib_error.HTTPError as err:
            http_status = err.code
            text = err.read().decode("utf-8", errors="replace")

        try:
            parsed: Dict[str, Any] = json.loads(text)
        except json.JSONDecodeError:
            parsed = {
                "success": False,
                "error": {
                    "code": "INVALID_JSON",
                    "message": f"Invalid JSON response (HTTP {http_status}): {text[:200]}",
                },
            }

        if self.raise_on_error and (http_status >= 400 or parsed.get("success") is not True):
            err_obj = parsed.get("error") if isinstance(parsed.get("error"), dict) else {}
            raise AParserError(
                str(err_obj.get("message") or f'API v2 error on "{action}" (HTTP {http_status})'),
                code=err_obj.get("code"),
                http_status=http_status,
                response=parsed,
            )
        return parsed

    def wait_for_task(self, task_id: int, interval: float = 5.0) -> Dict[str, Any]:
        while True:
            state = self.tasks.get(task_id)
            status = str((state.get("data") or {}).get("status", ""))
            if not state.get("success") or status in ("completed", "stopped", "error"):
                return state
            time.sleep(interval)


class AsyncAParser(_DomainMixin):
    """Async wrapper over AParser using asyncio.to_thread (zero third-party deps)."""

    def __init__(
        self,
        uri: str,
        password: str = "",
        *,
        auth_mode: AuthMode = "body",
        timeout: float = 120.0,
        raise_on_error: bool = False,
    ) -> None:
        self._sync = AParser(
            uri,
            password,
            auth_mode=auth_mode,
            timeout=timeout,
            raise_on_error=raise_on_error,
        )
        self.uri = self._sync.uri
        self._attach_domains(self.call)

    async def call(
        self,
        action: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return await asyncio.to_thread(self._sync.call, action, data)

    async def wait_for_task(self, task_id: int, interval: float = 5.0) -> Dict[str, Any]:
        while True:
            state = await self.tasks.get(task_id)
            status = str((state.get("data") or {}).get("status", ""))
            if not state.get("success") or status in ("completed", "stopped", "error"):
                return state
            await asyncio.sleep(interval)
