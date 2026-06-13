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

class DefectMetrics(BaseModel):
    defect_density: float      # normalized 0.0–1.0
    defect_commit_count: int
    total_commit_count: int
    defect_keywords_found: list[str]

class DefectDensityAnalyzer:
    def analyze(self, file_paths: list[str], workspace_path: str, days: int = 90) -> DefectMetrics:
        if not GIT_AVAILABLE:
            return DefectMetrics(defect_density=0.0, defect_commit_count=0, total_commit_count=0, defect_keywords_found=[])
            
        try:
            repo = git.Repo(workspace_path, search_parent_directories=True)
            since = datetime.now() - timedelta(days=days)
            all_commits = list(repo.iter_commits(since=since.strftime('%Y-%m-%d')))
            
            defect_keywords = ["fix", "bug", "error", "crash", "issue", "revert", "hotfix"]
            defect_commit_count = 0
            total_commit_count = 0
            keywords_found = set()
            
            for commit in all_commits:
                touches_service = False
                for path in file_paths:
                    if any(path in f for f in commit.stats.files.keys()):
                        touches_service = True
                        break
                        
                if touches_service:
                    total_commit_count += 1
                    msg = commit.message.lower()
                    found_kw = [kw for kw in defect_keywords if kw in msg]
                    if found_kw:
                        defect_commit_count += 1
                        keywords_found.update(found_kw)
                        
            if total_commit_count == 0:
                defect_density = 0.0
            else:
                defect_density = min(defect_commit_count / total_commit_count, 1.0)
                
            return DefectMetrics(
                defect_density=defect_density,
                defect_commit_count=defect_commit_count,
                total_commit_count=total_commit_count,
                defect_keywords_found=list(keywords_found)
            )
            
        except Exception as e:
            logger.warning(f"Error analyzing defect density: {e}")
            return DefectMetrics(defect_density=0.0, defect_commit_count=0, total_commit_count=0, defect_keywords_found=[])
