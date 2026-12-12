"""Track plugin registry."""

from typing import Dict

from ..models import TrackPlugin
from .docker_podman import DockerToPodmanPlugin
from .redis_valkey import RedisToValkeyPlugin
from .terraform_tofu import TerraformToOpenTofuPlugin

PLUGINS: Dict[str, TrackPlugin] = {
    "docker": DockerToPodmanPlugin(),
    "terraform": TerraformToOpenTofuPlugin(),
    "redis": RedisToValkeyPlugin(),
}
