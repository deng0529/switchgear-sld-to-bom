"""Session-local pilot records and measures."""

from dataclasses import dataclass, field
from datetime import date


@dataclass
class ReviewTimer:
    elapsed: float = 0.0
    started: bool = False
    running_since: float | None = None
    finished: bool = False
    baseline_minutes: float | None = None

    @property
    def status(self):
        if self.finished:
            return "Finished"
        if self.running_since is not None:
            return "Running"
        return "Paused" if self.started else "Ready"

    def start(self, now):
        if not self.finished and self.running_since is None:
            self.started = True
            self.running_since = now

    def pause(self, now):
        if self.running_since is not None:
            self.elapsed += max(0.0, now - self.running_since)
            self.running_since = None

    def finish(self, now):
        self.pause(now)
        self.finished = True

    @property
    def savings(self):
        if not self.finished or not self.baseline_minutes:
            return None
        saved = self.baseline_minutes - self.elapsed / 60
        return saved, 100 * saved / self.baseline_minutes


@dataclass(frozen=True)
class TimingScope:
    drawing: str
    page: int
    method: str
    illustrative: bool


@dataclass(frozen=True)
class Issue:
    scope: TimingScope
    reference: str
    equipment: str
    kind: str
    in_ai_draft: bool
    bom_status: str
    evidence: str

    @property
    def key(self):
        return self.scope, self.reference.casefold(), self.equipment.casefold(), self.kind


@dataclass(frozen=True)
class Tender:
    id: str
    date: date
    eligible: bool
    used: bool
    illustrative: bool = False


@dataclass
class PilotRecords:
    timers: dict[TimingScope, ReviewTimer] = field(default_factory=dict)
    issues: dict[tuple, Issue] = field(default_factory=dict)
    tenders: dict[str, Tender] = field(default_factory=dict)

    def register(self, tender):
        key = tender.id.strip().casefold()
        if not key:
            raise ValueError("Enter a tender ID.")
        self.tenders[key] = tender

    def adoption(self, start, end):
        eligible = [tender for tender in self.tenders.values()
                    if not tender.illustrative and tender.eligible and start <= tender.date <= end]
        return sum(tender.used for tender in eligible), len(eligible)
