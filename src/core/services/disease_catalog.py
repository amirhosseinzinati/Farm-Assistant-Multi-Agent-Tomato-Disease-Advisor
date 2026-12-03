import json
from pathlib import Path
from typing import Dict, List


class DiseaseCatalog:
    """Static disease list loaded from knowledge_base.json (needs no external service)."""

    def __init__(self, kb_path: Path):
        self.entries: List[Dict] = json.loads(Path(kb_path).read_text(encoding="utf-8"))

    def classes(self) -> List[Dict[str, str]]:
        return [{"label": e["disease"], "name_fa": e["name_fa"]} for e in self.entries]

    def name_fa(self, label: str) -> str:
        for e in self.entries:
            if e["disease"] == label:
                return e["name_fa"]
        return label
