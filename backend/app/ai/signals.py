"""The unit of evidence the risk engine works with."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Signal:
    id: str
    label: str
    weight: float  # 0..1, contribution to the risk estimate (not a probability)
    detail: str = ""
    source: str = "heuristic"  # heuristic | threat_intel

    def to_dict(self) -> dict:
        return asdict(self)

    def scaled(self, factor: float, prefix: str = "") -> "Signal":
        return Signal(
            id=self.id,
            label=f"{prefix}{self.label}",
            weight=round(self.weight * factor, 3),
            detail=self.detail,
            source=self.source,
        )
