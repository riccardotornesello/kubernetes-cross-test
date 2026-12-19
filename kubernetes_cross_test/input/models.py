import os
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from kubernetes_cross_test.utils.validation import (
    AnsiColor,
    Dns1123Label,
    ensure_unique,
)


class NamespaceConfig(BaseModel):
    """
    Namespace whose pods and services are tested. `namespaces: [nlr]` is a
    shorthand for `namespaces: [{name: nlr}]`.
    """

    model_config = ConfigDict(extra="forbid")

    name: Dns1123Label

    @model_validator(mode="before")
    @classmethod
    def _shorthand(cls, data: Any) -> Any:
        return {"name": data} if isinstance(data, str) else data


class ClusterConfig(BaseModel):
    """A cluster: how to reach it and the namespaces to test."""

    model_config = ConfigDict(extra="forbid")

    name: Dns1123Label
    # ANSI SGR code used to highlight the cluster pods in the results table
    color: AnsiColor | None = None
    # A relative path is relative to the directory of the configuration file
    kubeconfig_location: str
    namespaces: list[NamespaceConfig] = Field(min_length=1)

    @field_validator("kubeconfig_location")
    @classmethod
    def _resolve_kubeconfig(cls, value: str, info: ValidationInfo) -> str:
        """Resolves the path and checks the file exists."""
        base_dir = (info.context or {}).get("base_dir") or os.getcwd()
        path = os.path.normpath(os.path.join(base_dir, os.path.expanduser(value)))
        if not os.path.isfile(path):
            raise ValueError(f"kubeconfig file not found: {path}")
        return path

    @model_validator(mode="after")
    def _validate_namespaces(self):
        ensure_unique([ns.name for ns in self.namespaces], "namespace")
        return self

    @property
    def namespace_names(self) -> list[str]:
        return [ns.name for ns in self.namespaces]


class RootConfig(BaseModel):
    """The whole configuration file."""

    model_config = ConfigDict(extra="forbid")

    clusters: list[ClusterConfig] = Field(min_length=1)

    @model_validator(mode="after")
    def _validate_uniqueness(self):
        ensure_unique(self.cluster_names, "cluster name")
        return self

    @property
    def cluster_names(self) -> list[str]:
        return [c.name for c in self.clusters]

    def cluster(self, name: str) -> ClusterConfig:
        """
        Configuration of the cluster `name`.

        Raises:
            KeyError: If no cluster is named `name`.
        """
        for c in self.clusters:
            if c.name == name:
                return c
        raise KeyError(name)
