from dataclasses import dataclass, field
from typing import List, Dict, Any


@dataclass
class AnalysisResult:
    """Data class for code analysis results."""
    file_name: str
    file_path: str
    functions: int
    classes: int
    imports: int
    issues: List[Dict[str, Any]]
    score: int
    total_lines: int
    has_main: bool
    improvements: List[str] = field(default_factory=list)
    generated_tests: str = ""

    def summary(self) -> str:
        """Generate a summary of the analysis result."""
        return (f"{self.file_name}: "
                f"Functions={self.functions}, Classes={self.classes}, "
                f"Imports={self.imports}, Issues={len(self.issues)}, Score={self.score}/100")