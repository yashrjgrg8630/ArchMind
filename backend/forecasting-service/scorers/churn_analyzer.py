from pydantic import BaseModel
from datetime import datetime, timedelta
import os
import logging

try:
    import git
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False

logger = logging.getLogger(__name__)

class ChurnMetrics(BaseModel):
    churn_rate: float          # normalized 0.0–1.0
    commit_count: int
    unique_authors: int
    last_commit_date: datetime | None
    days_analyzed: int
    git_available: bool        # False if workspace not a git repo

class ChurnAnalyzer:
    def analyze(self, file_paths: list[str], workspace_path: str, days: int = 90) -> ChurnMetrics:
        if not GIT_AVAILABLE:
            logger.warning("gitpython not available")
            return ChurnMetrics(churn_rate=0.0, commit_count=0, unique_authors=0, last_commit_date=None, days_analyzed=days, git_available=False)
            
        try:
            repo = git.Repo(workspace_path, search_parent_directories=True)
        except Exception as e:
            logger.warning(f"Git repo not found at {workspace_path}: {e}")
            return ChurnMetrics(churn_rate=0.0, commit_count=0, unique_authors=0, last_commit_date=None, days_analyzed=days, git_available=False)
            
        since = datetime.now() - timedelta(days=days)
        commit_count = 0
        authors = set()
        last_commit_date = None
        
        try:
            # We filter commits touching the service files in the last 'days' days.
            # To optimize, we'll get all commits in the window and check their stats.
            # Max commits in repo for normalization.
            all_commits = list(repo.iter_commits(since=since.strftime('%Y-%m-%d')))
            max_commits_in_repo = max(len(all_commits), 1)
            
            for commit in all_commits:
                # Check if commit touches any of the file_paths
                touches_service = False
                for path in file_paths:
                    # We might need relative paths from repo root
                    # Or we can just check if path is in the diff/stats
                    if any(path in f for f in commit.stats.files.keys()):
                        touches_service = True
                        break
                        
                if touches_service:
                    commit_count += 1
                    authors.add(commit.author.email)
                    commit_date = datetime.fromtimestamp(commit.committed_date)
                    if not last_commit_date or commit_date > last_commit_date:
                        last_commit_date = commit_date
                        
            churn_rate = min(commit_count / max_commits_in_repo, 1.0)
            
            return ChurnMetrics(
                churn_rate=churn_rate,
                commit_count=commit_count,
                unique_authors=len(authors),
                last_commit_date=last_commit_date,
                days_analyzed=days,
                git_available=True
            )
            
        except Exception as e:
            logger.warning(f"Error analyzing churn: {e}")
            return ChurnMetrics(churn_rate=0.0, commit_count=0, unique_authors=0, last_commit_date=None, days_analyzed=days, git_available=False)
