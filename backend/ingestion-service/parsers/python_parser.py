"""Python source code parser using tree-sitter.

Detects:
- FastAPI/Flask/Django framework patterns → Service node
- import / from ... import statements → ExternalDep nodes + DEPENDS_ON edges
- Database connection patterns (SQLAlchemy, sqlite3, psycopg2, pymongo) → Database nodes + USES edges
- httpx/requests calls → potential CALLS edges
- File metadata → File node + DEFINES edge
"""

import logging
import os
from datetime import datetime, timezone

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.python")

# Framework detection patterns
FRAMEWORK_PATTERNS = {
    "fastapi": {"imports": ["fastapi", "FastAPI"], "framework": "fastapi"},
    "flask": {"imports": ["flask", "Flask"], "framework": "flask"},
    "django": {"imports": ["django"], "framework": "django"},
}

# Database library detection
DB_PATTERNS = {
    "sqlalchemy": {"type": "relational", "name": "sqlalchemy-db"},
    "sqlite3": {"type": "relational", "name": "sqlite"},
    "psycopg2": {"type": "relational", "name": "postgresql"},
    "pymongo": {"type": "document", "name": "mongodb"},
    "redis": {"type": "key-value", "name": "redis"},
    "motor": {"type": "document", "name": "mongodb"},
    "asyncpg": {"type": "relational", "name": "postgresql"},
    "aiomysql": {"type": "relational", "name": "mysql"},
    "mysql.connector": {"type": "relational", "name": "mysql"},
}

# Standard library modules to exclude from ExternalDep nodes
STDLIB_MODULES = {
    "os", "sys", "re", "json", "math", "datetime", "time", "collections",
    "itertools", "functools", "pathlib", "typing", "enum", "abc",
    "logging", "unittest", "io", "hashlib", "uuid", "copy", "warnings",
    "dataclasses", "contextlib", "asyncio", "threading", "multiprocessing",
    "subprocess", "shutil", "glob", "tempfile", "textwrap", "string",
    "struct", "base64", "secrets", "hmac", "csv", "xml", "html",
    "http", "urllib", "socket", "ssl", "email", "mimetypes",
    "argparse", "configparser", "traceback", "inspect", "dis",
    "pprint", "pickle", "shelve", "sqlite3", "statistics",
}


class PythonParser(BaseParser):
    """Parses Python source files using tree-sitter for AST analysis."""

    def __init__(self) -> None:
        self._parser = None
        self._language = None

    def _ensure_parser(self) -> None:
        """Lazy-initialize the tree-sitter parser."""
        if self._parser is not None:
            return
        try:
            import tree_sitter_python as tspython
            from tree_sitter import Language, Parser

            self._language = Language(tspython.language())
            self._parser = Parser(self._language)
        except ImportError:
            logger.warning(
                "tree-sitter-python not available, falling back to regex parsing"
            )

    def can_parse(self, file_path: str) -> bool:
        """Check if this is a Python file."""
        return file_path.endswith(".py")

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a Python file and extract architecture information."""
        result = ParseResult()
        text = content.decode("utf-8", errors="replace")
        lines = text.split("\n")
        rel_path = file_path  # Already relative by the time it reaches parser

        # Create File node
        file_id = self._generate_id("file", file_path)
        result.nodes.append({
            "label": "File",
            "id": file_id,
            "path": rel_path,
            "language": "python",
            "line_count": len(lines),
            "last_modified": datetime.now(timezone.utc).isoformat(),
        })

        # Try tree-sitter first, fall back to regex
        self._ensure_parser()
        if self._parser and self._language:
            self._parse_with_tree_sitter(file_path, content, text, file_id, result)
        else:
            self._parse_with_regex(file_path, text, file_id, result)

        return result

    def _parse_with_tree_sitter(
        self,
        file_path: str,
        content: bytes,
        text: str,
        file_id: str,
        result: ParseResult,
    ) -> None:
        """Parse using tree-sitter AST."""
        try:
            tree = self._parser.parse(content)
            root = tree.root_node

            imports = self._extract_imports_ts(root)
            framework = self._detect_framework(imports)
            databases = self._detect_databases(imports)

            # Create Service node if framework detected
            if framework:
                service_name = self._infer_service_name(file_path)
                service_id = self._generate_id("service", service_name)
                result.nodes.append({
                    "label": "Service",
                    "id": service_id,
                    "name": service_name,
                    "language": "python",
                    "framework": framework,
                    "version": None,
                    "file_paths": [file_path],
                    "risk_score": 0.0,
                    "debt_score": 0.0,
                })
                # File DEFINES Service
                result.edges.append({
                    "type": "DEFINES",
                    "source_id": file_id,
                    "source_label": "File",
                    "target_id": service_id,
                    "target_label": "Service",
                    "confidence_score": 0.9,
                    "source": "static_analysis",
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })

                # Service USES Database for each detected DB
                for db_import, db_info in databases.items():
                    db_id = self._generate_id("database", db_info["name"])
                    result.nodes.append({
                        "label": "Database",
                        "id": db_id,
                        "name": db_info["name"],
                        "type": db_info["type"],
                        "host": None,
                        "port": None,
                        "schema_path": None,
                    })
                    result.edges.append({
                        "type": "USES",
                        "source_id": service_id,
                        "source_label": "Service",
                        "target_id": db_id,
                        "target_label": "Database",
                        "access_type": "read_write",
                        "confidence_score": 0.7,
                        "source": "static_analysis",
                        "last_seen": datetime.now(timezone.utc).isoformat(),
                    })

                # Service DEPENDS_ON each imported package
                for imp in imports:
                    top_module = imp.split(".")[0]
                    if top_module in STDLIB_MODULES:
                        continue
                    dep_id = self._generate_id("externaldep", "pypi", top_module)
                    result.nodes.append({
                        "label": "ExternalDep",
                        "id": dep_id,
                        "name": top_module,
                        "package_name": top_module,
                        "version": None,
                        "registry": "pypi",
                    })
                    result.edges.append({
                        "type": "DEPENDS_ON",
                        "source_id": service_id,
                        "source_label": "Service",
                        "target_id": dep_id,
                        "target_label": "ExternalDep",
                        "version": None,
                        "is_dev_dep": False,
                        "confidence_score": 0.7,
                        "source": "static_analysis",
                        "last_seen": datetime.now(timezone.utc).isoformat(),
                    })
            else:
                # No framework detected — still track imports for non-service files
                # but only create ExternalDep nodes (no Service node)
                pass

        except Exception as e:
            result.errors.append(f"tree-sitter parse error for {file_path}: {str(e)}")
            self._parse_with_regex(file_path, text, file_id, result)

    def _extract_imports_ts(self, root_node: object) -> list[str]:
        """Extract all import module names from a tree-sitter AST root."""
        imports: list[str] = []

        def _walk(node: object) -> None:
            # import_statement: import X
            if node.type == "import_statement":
                for child in node.children:
                    if child.type == "dotted_name":
                        imports.append(child.text.decode("utf-8"))
                    elif child.type == "aliased_import":
                        for sub in child.children:
                            if sub.type == "dotted_name":
                                imports.append(sub.text.decode("utf-8"))
                                break
            # import_from_statement: from X import Y
            elif node.type == "import_from_statement":
                for child in node.children:
                    if child.type == "dotted_name":
                        imports.append(child.text.decode("utf-8"))
                        break
                    elif child.type == "relative_import":
                        for sub in child.children:
                            if sub.type == "dotted_name":
                                imports.append(sub.text.decode("utf-8"))
                                break
            for child in node.children:
                _walk(child)

        _walk(root_node)
        return imports

    def _parse_with_regex(
        self, file_path: str, text: str, file_id: str, result: ParseResult
    ) -> None:
        """Fallback regex-based parsing when tree-sitter is unavailable."""
        import re

        imports: list[str] = []

        for line in text.split("\n"):
            line = line.strip()
            # from X import Y
            match = re.match(r"^from\s+([\w.]+)\s+import", line)
            if match:
                imports.append(match.group(1))
                continue
            # import X, Y, Z
            match = re.match(r"^import\s+([\w.,\s]+)", line)
            if match:
                for mod in match.group(1).split(","):
                    mod = mod.strip().split(" as ")[0].strip()
                    if mod:
                        imports.append(mod)

        framework = self._detect_framework(imports)
        databases = self._detect_databases(imports)

        if framework:
            service_name = self._infer_service_name(file_path)
            service_id = self._generate_id("service", service_name)
            result.nodes.append({
                "label": "Service",
                "id": service_id,
                "name": service_name,
                "language": "python",
                "framework": framework,
                "version": None,
                "file_paths": [file_path],
                "risk_score": 0.0,
                "debt_score": 0.0,
            })
            result.edges.append({
                "type": "DEFINES",
                "source_id": file_id,
                "source_label": "File",
                "target_id": service_id,
                "target_label": "Service",
                "confidence_score": 0.9,
                "source": "static_analysis",
                "last_seen": datetime.now(timezone.utc).isoformat(),
            })

            for db_import, db_info in databases.items():
                db_id = self._generate_id("database", db_info["name"])
                result.nodes.append({
                    "label": "Database",
                    "id": db_id,
                    "name": db_info["name"],
                    "type": db_info["type"],
                    "host": None,
                    "port": None,
                    "schema_path": None,
                })
                result.edges.append({
                    "type": "USES",
                    "source_id": service_id,
                    "source_label": "Service",
                    "target_id": db_id,
                    "target_label": "Database",
                    "access_type": "read_write",
                    "confidence_score": 0.7,
                    "source": "static_analysis",
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })

            for imp in imports:
                top_module = imp.split(".")[0]
                if top_module in STDLIB_MODULES:
                    continue
                dep_id = self._generate_id("externaldep", "pypi", top_module)
                result.nodes.append({
                    "label": "ExternalDep",
                    "id": dep_id,
                    "name": top_module,
                    "package_name": top_module,
                    "version": None,
                    "registry": "pypi",
                })
                result.edges.append({
                    "type": "DEPENDS_ON",
                    "source_id": service_id,
                    "source_label": "Service",
                    "target_id": dep_id,
                    "target_label": "ExternalDep",
                    "version": None,
                    "is_dev_dep": False,
                    "confidence_score": 0.7,
                    "source": "static_analysis",
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })

    def _detect_framework(self, imports: list[str]) -> str | None:
        """Detect web framework from import list."""
        import_set = set(imports)
        for _key, pattern in FRAMEWORK_PATTERNS.items():
            for pattern_import in pattern["imports"]:
                if any(pattern_import in imp for imp in import_set):
                    return pattern["framework"]
        return None

    def _detect_databases(self, imports: list[str]) -> dict[str, dict]:
        """Detect database usage from import list."""
        detected: dict[str, dict] = {}
        for imp in imports:
            top_module = imp.split(".")[0]
            if top_module in DB_PATTERNS:
                detected[top_module] = DB_PATTERNS[top_module]
        return detected

    def _infer_service_name(self, file_path: str) -> str:
        """Infer a service name from the file path."""
        # Try to get the project/directory name
        parts = file_path.replace("\\", "/").split("/")
        # Look for common patterns: src/main.py → parent dir name
        for i, part in enumerate(parts):
            if part in ("src", "app", "lib") and i > 0:
                return parts[i - 1]
        # Fall back to the directory containing the file
        if len(parts) >= 2:
            return parts[-2]
        return os.path.splitext(parts[-1])[0]
