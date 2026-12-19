from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from kubernetes_cross_test.input.models import RootConfig

from .models import Cluster


def load_clusters(config: RootConfig, fetch: bool = True) -> dict[str, Cluster]:
    """
    Clusters of a validated configuration, keyed by name.

    Args:
        config (RootConfig): The validated configuration.
        fetch (bool, optional): Whether to fetch their state. Defaults to True.
    """
    clusters = {c.name: Cluster.from_config(c) for c in config.clusters}
    if fetch:
        for cluster in clusters.values():
            cluster.fetch()
    return clusters
