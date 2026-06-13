"""Java source code parser using tree-sitter.

Detects:
- @SpringBootApplication, @RestController, @Service → Service node
- import statements → ExternalDep nodes + DEPENDS_ON edges
- @GetMapping, @PostMapping, etc. → Endpoint nodes + EXPOSES edges
- File metadata → File node + DEFINES edge
"""

import logging
import os
import re
from datetime import datetime, timezone

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.java")

# Java standard library packages to exclude
JAVA_STDLIB = {
    "java", "javax", "jdk", "sun", "com.sun",
}

SPRING_ANNOTATIONS = {
    "SpringBootApplication", "RestController", "Controller",
    "Service", "Component", "Repository", "Configuration",
}

ENDPOINT_ANNOTATIONS = {
    "GetMapping": "GET",
    "PostMapping": "POST",
    "PutMapping": "PUT",
    "DeleteMapping": "DELETE",
    "PatchMapping": "PATCH",
    "RequestMapping": "GET",  # Default to GET
}


class JavaParser(BaseParser):
    """Parses Java source files."""

    def __init__(self) -> None:
        self._parser = None
        self._language = None

    def _ensure_parser(self) -> None:
        """Lazy-initialize the tree-sitter parser."""
        if self._parser is not None:
            return
        try:
            import tree_sitter_java as tsjava
            from tree_sitter import Language, Parser

            self._language = Language(tsjava.language())
            self._parser = Parser(self._language)
        except ImportError:
            logger.warning(
                "tree-sitter-java not available, falling back to regex"
            )

    def can_parse(self, file_path: str) -> bool:
        """Check if this is a Java file."""
        return file_path.endswith(".java")

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a Java file and extract architecture information."""
        result = ParseResult()
        text = content.decode("utf-8", errors="replace")
        lines = text.split("\n")
        rel_path = file_path

        # Create File node
        file_id = self._generate_id("file", file_path)
        result.nodes.append({
            "label": "File",
            "id": file_id,
            "path": rel_path,
            "language": "java",
            "line_count": len(lines),
            "last_modified": datetime.now(timezone.utc).isoformat(),
        })

        imports = self._extract_imports(text)
        annotations = self._extract_annotations(text)
        is_spring_service = bool(annotations & SPRING_ANNOTATIONS)
        endpoints = self._extract_endpoints(text)

        if is_spring_service:
            service_name = self._infer_service_name(file_path)
            service_id = self._generate_id("service", service_name)
            result.nodes.append({
                "label": "Service",
                "id": service_id,
                "name": service_name,
                "language": "java",
                "framework": "spring-boot",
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

            # Create Endpoint nodes
            for ep in endpoints:
                ep_id = self._generate_id(
                    "endpoint", service_name, ep["method"], ep["path"]
                )
                result.nodes.append({
                    "label": "Endpoint",
                    "id": ep_id,
                    "path": ep["path"],
                    "method": ep["method"],
                    "service_id": service_id,
                    "openapi_spec_path": None,
                })
                result.edges.append({
                    "type": "EXPOSES",
                    "source_id": service_id,
                    "source_label": "Service",
                    "target_id": ep_id,
                    "target_label": "Endpoint",
                    "confidence_score": 0.7,
                    "source": "static_analysis",
                    "last_seen": datetime.now(timezone.utc).isoformat(),
                })

            # Create ExternalDep nodes for non-stdlib imports
            seen_deps: set[str] = set()
            for imp in imports:
                group_id = self._get_maven_group(imp)
                if group_id in seen_deps:
                    continue
                if any(imp.startswith(stdlib) for stdlib in JAVA_STDLIB):
                    continue
                seen_deps.add(group_id)
                dep_id = self._generate_id("externaldep", "maven", group_id)
                result.nodes.append({
                    "label": "ExternalDep",
                    "id": dep_id,
                    "name": group_id,
                    "package_name": group_id,
                    "version": None,
                    "registry": "maven",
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

        return result

    def _extract_imports(self, text: str) -> list[str]:
        """Extract Java import statements."""
        imports: list[str] = []
        for match in re.finditer(r"^import\s+(?:static\s+)?([\w.]+)\s*;", text, re.MULTILINE):
            imports.append(match.group(1))
        return imports

    def _extract_annotations(self, text: str) -> set[str]:
        """Extract annotation names from source text."""
        annotations: set[str] = set()
        for match in re.finditer(r"@(\w+)", text):
            annotations.add(match.group(1))
        return annotations

    def _extract_endpoints(self, text: str) -> list[dict]:
        """Extract Spring MVC endpoint definitions."""
        endpoints: list[dict] = []
        for annotation, method in ENDPOINT_ANNOTATIONS.items():
            # @GetMapping("/path") or @GetMapping(value = "/path")
            pattern = rf'@{annotation}\s*\(\s*(?:value\s*=\s*)?["\']([^"\']+)["\']'
            for match in re.finditer(pattern, text):
                endpoints.append({"method": method, "path": match.group(1)})
            # @GetMapping without path (maps to class-level path)
            if re.search(rf"@{annotation}\s*(?:\(\s*\))?\s*$", text, re.MULTILINE):
                endpoints.append({"method": method, "path": "/"})
        return endpoints

    def _get_maven_group(self, import_path: str) -> str:
        """Extract Maven group-like identifier from Java import."""
        parts = import_path.split(".")
        # Take first 2-3 parts as the group (e.g., org.springframework)
        if len(parts) >= 3:
            return ".".join(parts[:3])
        return ".".join(parts[:2]) if len(parts) >= 2 else import_path

    def _infer_service_name(self, file_path: str) -> str:
        """Infer a service name from the file path."""
        parts = file_path.replace("\\", "/").split("/")
        for i, part in enumerate(parts):
            if part in ("src", "main", "java") and i > 0:
                # Look for the project root before src/main/java
                for j in range(i - 1, -1, -1):
                    if parts[j] not in ("src", "main", "java", "kotlin"):
                        return parts[j]
        if len(parts) >= 2:
            return parts[-2]
        return os.path.splitext(parts[-1])[0]
