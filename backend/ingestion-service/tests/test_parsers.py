"""Unit tests for all ArchMind ingestion parsers.

Tests each parser using fixture files in tests/fixtures/.
Validates:
- Correct node types and labels
- Correct edge types
- Correct confidence scores
- No duplicate node IDs
- Standard library modules excluded from ExternalDep
"""

import os

import pytest

from parsers.python_parser import PythonParser
from parsers.typescript_parser import TypeScriptParser
from parsers.java_parser import JavaParser
from parsers.docker_parser import DockerParser
from parsers.manifest_parser import ManifestParser
from parsers.terraform_parser import TerraformParser
from parsers.openapi_parser import OpenAPIParser

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "fixtures")


def _read_fixture(name: str) -> bytes:
    """Read a fixture file as bytes."""
    path = os.path.join(FIXTURES_DIR, name)
    with open(path, "rb") as f:
        return f.read()


# ──────────────────────────────────────────────
# Python Parser Tests
# ──────────────────────────────────────────────


class TestPythonParser:
    """Tests for PythonParser."""

    def setup_method(self) -> None:
        self.parser = PythonParser()

    def test_can_parse_python_files(self) -> None:
        assert self.parser.can_parse("app/main.py") is True
        assert self.parser.can_parse("test_utils.py") is True
        assert self.parser.can_parse("app/main.ts") is False
        assert self.parser.can_parse("Dockerfile") is False

    def test_detects_fastapi_service(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        # Should find a Service node with framework=fastapi
        service_nodes = [n for n in result.nodes if n["label"] == "Service"]
        assert len(service_nodes) >= 1
        svc = service_nodes[0]
        assert svc["framework"] == "fastapi"
        assert svc["language"] == "python"

    def test_detects_database_usage(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        # Should find Database nodes for SQLAlchemy and Redis
        db_nodes = [n for n in result.nodes if n["label"] == "Database"]
        db_names = {n["name"] for n in db_nodes}
        assert "sqlalchemy-db" in db_names or "redis" in db_names

    def test_creates_external_dep_nodes(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        dep_nodes = [n for n in result.nodes if n["label"] == "ExternalDep"]
        dep_names = {n["package_name"] for n in dep_nodes}

        # Should include fastapi, sqlalchemy, httpx, redis, pydantic
        assert "fastapi" in dep_names
        assert "sqlalchemy" in dep_names
        assert "httpx" in dep_names

    def test_excludes_stdlib_modules(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        dep_nodes = [n for n in result.nodes if n["label"] == "ExternalDep"]
        dep_names = {n["package_name"] for n in dep_nodes}

        # Standard library modules should NOT be in ExternalDep
        assert "os" not in dep_names
        assert "json" not in dep_names
        assert "logging" not in dep_names
        assert "datetime" not in dep_names

    def test_creates_file_node(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        file_nodes = [n for n in result.nodes if n["label"] == "File"]
        assert len(file_nodes) == 1
        assert file_nodes[0]["language"] == "python"
        assert file_nodes[0]["line_count"] > 0

    def test_creates_defines_edge(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        defines_edges = [e for e in result.edges if e["type"] == "DEFINES"]
        assert len(defines_edges) >= 1
        assert defines_edges[0]["confidence_score"] == 0.9

    def test_confidence_scores_valid(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        for edge in result.edges:
            assert edge["confidence_score"] is not None
            assert 0.0 <= edge["confidence_score"] <= 1.0

    def test_no_duplicate_node_ids(self) -> None:
        content = _read_fixture("sample_fastapi_app.py")
        result = self.parser.parse("project/app/main.py", content)

        ids = [n["id"] for n in result.nodes]
        assert len(ids) == len(set(ids)), "Duplicate node IDs found"


# ──────────────────────────────────────────────
# Docker Parser Tests
# ──────────────────────────────────────────────


class TestDockerParser:
    """Tests for DockerParser."""

    def setup_method(self) -> None:
        self.parser = DockerParser()

    def test_can_parse_docker_files(self) -> None:
        assert self.parser.can_parse("docker-compose.yml") is True
        assert self.parser.can_parse("docker-compose.yaml") is True
        assert self.parser.can_parse("Dockerfile") is True
        assert self.parser.can_parse("compose.yml") is True
        assert self.parser.can_parse("main.py") is False

    def test_parses_compose_services(self) -> None:
        content = _read_fixture("sample_docker_compose.yml")
        result = self.parser.parse("docker-compose.yml", content)

        service_nodes = [n for n in result.nodes if n["label"] == "Service"]
        service_names = {n["name"] for n in service_nodes}

        # Should find web-app and api-server (not postgres/redis — they're Database)
        assert "web-app" in service_names
        assert "api-server" in service_names

    def test_detects_database_images(self) -> None:
        content = _read_fixture("sample_docker_compose.yml")
        result = self.parser.parse("docker-compose.yml", content)

        db_nodes = [n for n in result.nodes if n["label"] == "Database"]
        db_names = {n["name"] for n in db_nodes}

        assert "postgresql" in db_names
        assert "redis" in db_names

    def test_creates_calls_edges_from_depends_on(self) -> None:
        content = _read_fixture("sample_docker_compose.yml")
        result = self.parser.parse("docker-compose.yml", content)

        calls_edges = [e for e in result.edges if e["type"] == "CALLS"]
        # web-app depends_on api-server → CALLS edge
        assert len(calls_edges) >= 1
        assert all(e["confidence_score"] == 0.95 for e in calls_edges)

    def test_creates_uses_edges_for_databases(self) -> None:
        content = _read_fixture("sample_docker_compose.yml")
        result = self.parser.parse("docker-compose.yml", content)

        uses_edges = [e for e in result.edges if e["type"] == "USES"]
        # api-server depends_on postgres → USES edge
        assert len(uses_edges) >= 1
        assert all(e["confidence_score"] == 0.95 for e in uses_edges)


# ──────────────────────────────────────────────
# Manifest Parser Tests
# ──────────────────────────────────────────────


class TestManifestParser:
    """Tests for ManifestParser."""

    def setup_method(self) -> None:
        self.parser = ManifestParser()

    def test_can_parse_manifest_files(self) -> None:
        assert self.parser.can_parse("package.json") is True
        assert self.parser.can_parse("requirements.txt") is True
        assert self.parser.can_parse("pom.xml") is True
        assert self.parser.can_parse("go.mod") is True
        assert self.parser.can_parse("main.py") is False

    def test_parses_package_json_dependencies(self) -> None:
        content = _read_fixture("sample_package.json")
        result = self.parser.parse("package.json", content)

        dep_nodes = [n for n in result.nodes if n["label"] == "ExternalDep"]
        dep_names = {n["package_name"] for n in dep_nodes}

        # 5 prod deps + 3 dev deps = 8 ExternalDep nodes
        assert "express" in dep_names
        assert "axios" in dep_names
        assert "mongoose" in dep_names
        assert "stripe" in dep_names
        assert "winston" in dep_names
        assert "typescript" in dep_names
        assert "@types/express" in dep_names
        assert "jest" in dep_names

    def test_distinguishes_dev_dependencies(self) -> None:
        content = _read_fixture("sample_package.json")
        result = self.parser.parse("package.json", content)

        depends_on_edges = [e for e in result.edges if e["type"] == "DEPENDS_ON"]

        dev_edges = [e for e in depends_on_edges if e.get("is_dev_dep")]
        prod_edges = [e for e in depends_on_edges if not e.get("is_dev_dep")]

        assert len(dev_edges) == 3  # typescript, @types/express, jest
        assert len(prod_edges) == 5  # express, axios, mongoose, stripe, winston

    def test_manifest_confidence_is_1(self) -> None:
        content = _read_fixture("sample_package.json")
        result = self.parser.parse("package.json", content)

        depends_on_edges = [e for e in result.edges if e["type"] == "DEPENDS_ON"]
        assert all(e["confidence_score"] == 1.0 for e in depends_on_edges)

    def test_creates_service_from_package_name(self) -> None:
        content = _read_fixture("sample_package.json")
        result = self.parser.parse("package.json", content)

        service_nodes = [n for n in result.nodes if n["label"] == "Service"]
        assert len(service_nodes) == 1
        assert service_nodes[0]["name"] == "checkout-service"


# ──────────────────────────────────────────────
# Terraform Parser Tests
# ──────────────────────────────────────────────


class TestTerraformParser:
    """Tests for TerraformParser."""

    def setup_method(self) -> None:
        self.parser = TerraformParser()

    def test_can_parse_terraform_files(self) -> None:
        assert self.parser.can_parse("main.tf") is True
        assert self.parser.can_parse("infra/network.tf") is True
        assert self.parser.can_parse("main.py") is False

    def test_parses_resource_blocks(self) -> None:
        tf_content = b'''
resource "aws_instance" "web_server" {
    ami           = "ami-12345678"
    instance_type = "t3.micro"
    region        = "us-east-1"
}

resource "aws_s3_bucket" "data_lake" {
    bucket = "my-data-lake"
    region = "eu-west-1"
}
'''
        result = self.parser.parse("infra/main.tf", tf_content)

        infra_nodes = [n for n in result.nodes if n["label"] == "InfraResource"]
        assert len(infra_nodes) == 2

        names = {n["name"] for n in infra_nodes}
        assert "web_server" in names
        assert "data_lake" in names

        # Check provider extraction
        for node in infra_nodes:
            assert node["provider"] == "aws"

    def test_extracts_region(self) -> None:
        tf_content = b'''
resource "aws_instance" "web" {
    region = "us-west-2"
}
'''
        result = self.parser.parse("main.tf", tf_content)
        assert result.nodes[0]["region"] == "us-west-2"


# ──────────────────────────────────────────────
# OpenAPI Parser Tests
# ──────────────────────────────────────────────


class TestOpenAPIParser:
    """Tests for OpenAPIParser."""

    def setup_method(self) -> None:
        self.parser = OpenAPIParser()

    def test_can_parse_openapi_files(self) -> None:
        assert self.parser.can_parse("openapi.yaml") is True
        assert self.parser.can_parse("openapi.json") is True
        assert self.parser.can_parse("swagger.yaml") is True
        assert self.parser.can_parse("main.py") is False

    def test_parses_openapi_spec(self) -> None:
        spec = b"""
openapi: "3.0.0"
info:
  title: "User Service API"
  version: "1.0.0"
paths:
  /users:
    get:
      summary: "List users"
    post:
      summary: "Create user"
  /users/{id}:
    get:
      summary: "Get user by ID"
    delete:
      summary: "Delete user"
"""
        result = self.parser.parse("openapi.yaml", spec)

        # Should create 1 Service node
        service_nodes = [n for n in result.nodes if n["label"] == "Service"]
        assert len(service_nodes) == 1
        assert service_nodes[0]["name"] == "user-service-api"

        # Should create 4 Endpoint nodes
        endpoint_nodes = [n for n in result.nodes if n["label"] == "Endpoint"]
        assert len(endpoint_nodes) == 4

        methods = {(n["path"], n["method"]) for n in endpoint_nodes}
        assert ("/users", "GET") in methods
        assert ("/users", "POST") in methods
        assert ("/users/{id}", "GET") in methods
        assert ("/users/{id}", "DELETE") in methods

        # All EXPOSES edges should have confidence 1.0
        exposes_edges = [e for e in result.edges if e["type"] == "EXPOSES"]
        assert len(exposes_edges) == 4
        assert all(e["confidence_score"] == 1.0 for e in exposes_edges)
