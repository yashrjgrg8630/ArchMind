from pydantic import BaseModel
import os
import logging
from datetime import datetime, timedelta

try:
    import git
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False

logger = logging.getLogger(__name__)

class SizeDriftMetrics(BaseModel):
    size_drift: float          # normalized 0.0–1.0
    current_line_count: int
    past_line_count: int | None
    growth_percent: float

class SizeDriftAnalyzer:
    def analyze(self, file_paths: list[str], workspace_path: str, days: int = 90) -> SizeDriftMetrics:
        current_lines = 0
        
        # Calculate current line count
        for path in file_paths:
            full_path = os.path.join(workspace_path, path) if not os.path.isabs(path) else path
            if os.path.exists(full_path):
                try:
                    with open(full_path, 'r', encoding='utf-8') as f:
                        current_lines += sum(1 for _ in f)
                except Exception:
                    pass

        if not GIT_AVAILABLE:
            return SizeDriftMetrics(size_drift=0.0, current_line_count=current_lines, past_line_count=None, growth_percent=0.0)

        try:
            repo = git.Repo(workspace_path, search_parent_directories=True)
            past_date = datetime.now() - timedelta(days=days)
            
            # Find closest commit before past_date
            commits = list(repo.iter_commits(until=past_date.strftime('%Y-%m-%d'), max_count=1))
            if not commits:
                return SizeDriftMetrics(size_drift=0.0, current_line_count=current_lines, past_line_count=None, growth_percent=0.0)
                
            past_commit = commits[0]
            past_lines = 0
            
            for path in file_paths:
                try:
                    blob = past_commit.tree / path
                    content = blob.data_stream.read().decode('utf-8')
                    past_lines += len(content.splitlines())
                except Exception:
                    pass
                    
            if past_lines == 0:
                size_drift = 0.0
                growth_percent = 0.0
            else:
                growth = current_lines - past_lines
                size_drift = min(max(growth / past_lines, 0.0), 1.0)
                growth_percent = (growth / past_lines) * 100.0
                
            return SizeDriftMetrics(
                size_drift=size_drift,
                current_line_count=current_lines,
                past_line_count=past_lines,
                growth_percent=growth_percent
            )
            
        except Exception as e:
            logger.warning(f"Error analyzing size drift: {e}")
            return SizeDriftMetrics(size_drift=0.0, current_line_count=current_lines, past_line_count=None, growth_percent=0.0)
