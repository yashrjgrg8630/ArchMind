"""Dependency manifest parser.

Parses:
- package.json → ExternalDep nodes (npm registry)
- requirements.txt → ExternalDep nodes (pypi registry)
- pyproject.toml → ExternalDep nodes (pypi registry)
- pom.xml → ExternalDep nodes (maven registry)
- go.mod → ExternalDep nodes (go-modules registry)

Confidence score: 1.0 (manifest is ground truth)
"""

import json
import logging
import re
from datetime import datetime, timezone

from .base_parser import BaseParser, ParseResult

logger = logging.getLogger("archmind.parser.manifest")


class ManifestParser(BaseParser):
    """Parses dependency manifest files."""

    def can_parse(self, file_path: str) -> bool:
        """Check if this is a dependency manifest file."""
        basename = file_path.replace("\\", "/").split("/")[-1].lower()
        return basename in (
            "package.json",
            "requirements.txt",
            "pyproject.toml",
            "pom.xml",
            "go.mod",
        )

    def parse(self, file_path: str, content: bytes) -> ParseResult:
        """Parse a manifest file and extract dependencies."""
        basename = file_path.replace("\\", "/").split("/")[-1].lower()
        text = content.decode("utf-8", errors="replace")

        if basename == "package.json":
            return self._parse_package_json(file_path, text)
        elif basename == "requirements.txt":
            return self._parse_requirements_txt(file_path, text)
        elif basename == "pyproject.toml":
            return self._parse_pyproject_toml(file_path, text)
        elif basename == "pom.xml":
            return self._parse_pom_xml(file_path, text)
        elif basename == "go.mod":
            return self._parse_go_mod(file_path, text)
        else:
            return ParseResult()

    def _parse_package_json(self, file_path: str, text: str) -> ParseResult:
        """Parse package.json for npm dependencies."""
        result = ParseResult()
        now = datetime.now(timezone.utc).isoformat()

        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            result.errors.append(f"JSON parse error in {file_path}: {str(e)}")
            return result

        if not isinstance(data, dict):
            return result

        # Infer service name from package.json "name" field
        pkg_name = data.get("name", "")
        if pkg_name:
            service_id = self._generate_id("service", pkg_name)
            result.nodes.append({
                "label": "Service",
                "id": service_id,
                "name": pkg_name,
                "language": "typescript",
                "framework": None,
                "version": data.get("version"),
                "file_paths": [],
                "risk_score": 0.0,
                "debt_score": 0.0,
            })

        # Production dependencies
        deps = data.get("dependencies", {})
        if isinstance(deps, dict):
            for dep_name, dep_version in deps.items():
                dep_id = self._generate_id("externaldep", "npm", dep_name)
                result.nodes.append({
                    "label": "ExternalDep",
                    "id": dep_id,
                    "name": dep_name,
                    "package_name": dep_name,
                    "version": str(dep_version) if dep_version else None,
                    "registry": "npm",
                })
                if pkg_name:
                    result.edges.append({
                        "type": "DEPENDS_ON",
                        "source_id": service_id,
                        "source_label": "Service",
                        "target_id": dep_id,
                        "target_label": "ExternalDep",
                        "version": str(dep_version) if dep_version else None,
                        "is_dev_dep": False,
                        "confidence_score": 1.0,
                        "source": "config",
                        "last_seen": now,
                    })

        # Dev dependencies
        dev_deps = data.get("devDependencies", {})
        if isinstance(dev_deps, dict):
            for dep_name, dep_version in dev_deps.items():
                dep_id = self._generate_id("externaldep", "npm", dep_name)
                result.nodes.append({
                    "label": "ExternalDep",
                    "id": dep_id,
                    "name": dep_name,
                    "package_name": dep_name,
                    "version": str(dep_version) if dep_version else None,
                    "registry": "npm",
                })
                if pkg_name:
                    result.edges.append({
                        "type": "DEPENDS_ON",
                        "source_id": service_id,
                        "source_label": "Service",
                        "target_id": dep_id,
                        "target_label": "ExternalDep",
                        "version": str(dep_version) if dep_version else None,
                        "is_dev_dep": True,
                        "confidence_score": 1.0,
                        "source": "config",
                        "last_seen": now,
                    })

        return result

    def _parse_requirements_txt(self, file_path: str, text: str) -> ParseResult:
        """Parse requirements.txt for Python dependencies."""
        result = ParseResult()
        now = datetime.now(timezone.utc).isoformat()

        for line in text.strip().split("\n"):
            line = line.strip()
            # Skip empty lines and comments
            if not line or line.startswith("#") or line.startswith("-"):
                continue

            # Parse package name and version
            match = re.match(r"^([a-zA-Z0-9_-]+(?:\[[^\]]+\])?)\s*([<>=!~]+.+)?$", line)
            if match:
                pkg_name = match.group(1).split("[")[0]  # Remove extras
                version = match.group(2)

                dep_id = self._generate_id("externaldep", "pypi", pkg_name.lower())
                result.nodes.append({
                    "label": "ExternalDep",
                    "id": dep_id,
                    "name": pkg_name,
                    "package_name": pkg_name.lower(),
                    "version": version.strip() if version else None,
                    "registry": "pypi",
                })

        return result

    def _parse_pyproject_toml(self, file_path: str, text: str) -> ParseResult:
        """Parse pyproject.toml for Python dependencies."""
        result = ParseResult()
        now = datetime.now(timezone.utc).isoformat()

        # Simple TOML parsing for dependencies section
        in_deps = False
        for line in text.split("\n"):
            stripped = line.strip()

            if stripped == "[project.dependencies]" or stripped == "[tool.poetry.dependencies]":
                in_deps = True
                continue
            elif stripped.startswith("[") and in_deps:
                in_deps = False
                continue

            if in_deps and "=" in stripped:
                # Handle both: package = "version" and package = {version = "..."}
                parts = stripped.split("=", 1)
                pkg_name = parts[0].strip().strip('"').strip("'")
                version_part = parts[1].strip().strip('"').strip("'")

                if pkg_name and pkg_name != "python":
                    dep_id = self._generate_id("externaldep", "pypi", pkg_name.lower())
                    result.nodes.append({
                        "label": "ExternalDep",
                        "id": dep_id,
                        "name": pkg_name,
                        "package_name": pkg_name.lower(),
                        "version": version_part if version_part else None,
                        "registry": "pypi",
                    })

        # Also try to parse dependencies from [project] section as a list
        deps_match = re.search(
            r"dependencies\s*=\s*\[(.*?)\]", text, re.DOTALL
        )
        if deps_match:
            deps_block = deps_match.group(1)
            for dep_line in deps_block.split("\n"):
                dep_line = dep_line.strip().strip(",").strip('"').strip("'")
                if not dep_line:
                    continue
                match = re.match(r"^([a-zA-Z0-9_-]+)", dep_line)
                if match:
                    pkg_name = match.group(1)
                    version = dep_line[len(pkg_name):].strip()
                    dep_id = self._generate_id("externaldep", "pypi", pkg_name.lower())
                    result.nodes.append({
                        "label": "ExternalDep",
                        "id": dep_id,
                        "name": pkg_name,
                        "package_name": pkg_name.lower(),
                        "version": version if version else None,
                        "registry": "pypi",
                    })

        return result

    def _parse_pom_xml(self, file_path: str, text: str) -> ParseResult:
        """Parse Maven pom.xml for Java dependencies."""
        result = ParseResult()

        # Simple regex-based XML parsing for <dependency> blocks
        dep_pattern = re.compile(
            r"<dependency>\s*"
            r"<groupId>\s*([^<]+)\s*</groupId>\s*"
            r"<artifactId>\s*([^<]+)\s*</artifactId>\s*"
            r"(?:<version>\s*([^<]+)\s*</version>)?",
            re.DOTALL,
        )

        for match in dep_pattern.finditer(text):
            group_id = match.group(1).strip()
            artifact_id = match.group(2).strip()
            version = match.group(3).strip() if match.group(3) else None

            pkg_name = f"{group_id}:{artifact_id}"
            dep_id = self._generate_id("externaldep", "maven", pkg_name)
            result.nodes.append({
                "label": "ExternalDep",
                "id": dep_id,
                "name": artifact_id,
                "package_name": pkg_name,
                "version": version,
                "registry": "maven",
            })

        return result

    def _parse_go_mod(self, file_path: str, text: str) -> ParseResult:
        """Parse go.mod for Go dependencies."""
        result = ParseResult()

        # Parse require block
        in_require = False
        for line in text.split("\n"):
            stripped = line.strip()

            if stripped.startswith("require ("):
                in_require = True
                continue
            elif stripped == ")" and in_require:
                in_require = False
                continue

            if in_require or stripped.startswith("require "):
                # Parse: module/path v1.2.3
                if stripped.startswith("require "):
                    stripped = stripped[len("require "):].strip()

                parts = stripped.split()
                if len(parts) >= 2:
                    mod_path = parts[0]
                    version = parts[1]

                    dep_id = self._generate_id("externaldep", "go-modules", mod_path)
                    result.nodes.append({
                        "label": "ExternalDep",
                        "id": dep_id,
                        "name": mod_path.split("/")[-1],
                        "package_name": mod_path,
                        "version": version,
                        "registry": "go-modules",
                    })

        return result
