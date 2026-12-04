"""A small dependency-aware scheduler with pluggable task execution."""
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Protocol

@dataclass(frozen=True)
class Task:
    name: str
    role: str
    depends_on: tuple[str, ...] = ()
    attempts: int = 2

class Worker(Protocol):
    def execute(self, task: Task, workspace: Path, attempt: int) -> dict:
        """Return evidence of successful work, or raise an exception."""
        ...

class Scheduler:
    def __init__(self, tasks, worker: Worker, workspace: Path, workers=2):
        self.tasks = {task.name: task for task in tasks}
        if len(self.tasks) != len(tasks) or workers < 1:
            raise ValueError("Unique tasks and at least one worker required")
        if any(t.attempts < 1 for t in tasks):
            raise ValueError("Attempt limit must be positive")
        # Validate the entire DAG before allowing any work.
        visited, active = set(), set()
        def visit(name):
            if name in active:
                raise ValueError("Dependency cycle")
            if name in visited:
                return
            if name not in self.tasks:
                raise ValueError("Unknown dependency: " + name)
            active.add(name)
            for dependency in self.tasks[name].depends_on:
                visit(dependency)
            active.remove(name)
            visited.add(name)
        for name in self.tasks:
            visit(name)
        self.worker, self.workspace, self.workers = worker, workspace, workers
        self.state = {name: "pending" for name in self.tasks}
        self.attempts = {name: 0 for name in self.tasks}
        self.events, self.evidence = [], {}
        self.lock = Lock()
        self.started = monotonic()

    def record(self, name, state, **details):
        self.state[name] = state
        self.events.append(dict(task=name, state=state,
                                seconds=round(monotonic()-self.started, 4), **details))

    def run(self):
        self.workspace.mkdir(parents=True, exist_ok=True)
        futures = {}
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while True:
                for name, task in self.tasks.items():
                    if self.state[name] != "pending":
                        continue
                    deps = [self.state[d] for d in task.depends_on]
                    if any(s in ("failed", "blocked") for s in deps):
                        self.record(name, "blocked", reason="dependency failed")
                    elif all(s == "done" for s in deps) and len(futures) < self.workers:
                        self.attempts[name] += 1
                        self.record(name, "running", attempt=self.attempts[name], role=task.role)
                        futures[pool.submit(self.worker.execute, task, self.workspace,
                                            self.attempts[name])] = name
                if not futures:
                    if "pending" not in self.state.values():
                        break
                    continue
                completed, _ = wait(futures, return_when=FIRST_COMPLETED)
                for future in completed:
                    name = futures.pop(future)
                    try:
                        evidence = future.result()
                        if not isinstance(evidence, dict) or evidence.get("verified") is not True:
                            raise ValueError("Worker did not provide verified evidence")
                        self.evidence[name] = evidence
                        self.record(name, "done", evidence=evidence)
                    except Exception as exc:
                        retry = self.attempts[name] < self.tasks[name].attempts
                        self.record(name, "pending" if retry else "failed",
                                    reason=str(exc), retry=retry)
        return dict(states=self.state, attempts=self.attempts, evidence=self.evidence,
                    events=self.events, success=all(s=="done" for s in self.state.values()))
