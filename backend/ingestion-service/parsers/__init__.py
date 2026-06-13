"""ArchMind ingestion-service parsers package."""

from .base_parser import BaseParser, ParseResult
from .python_parser import PythonParser
from .typescript_parser import TypeScriptParser
from .java_parser import JavaParser
from .docker_parser import DockerParser
from .manifest_parser import ManifestParser
from .terraform_parser import TerraformParser
from .openapi_parser import OpenAPIParser

ALL_PARSERS: list[type[BaseParser]] = [
    PythonParser,
    TypeScriptParser,
    JavaParser,
    DockerParser,
    ManifestParser,
    TerraformParser,
    OpenAPIParser,
]

__all__ = [
    "BaseParser",
    "ParseResult",
    "PythonParser",
    "TypeScriptParser",
    "JavaParser",
    "DockerParser",
    "ManifestParser",
    "TerraformParser",
    "OpenAPIParser",
    "ALL_PARSERS",
]
