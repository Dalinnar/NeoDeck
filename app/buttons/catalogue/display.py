"""Monitors: buttons that show figures about this PC."""
from app.buttons import actions
from app.buttons.registry import Select
from app.utils.gpu_stats import get_gpus_info

from .core import core

core.monitor("cpu", actions.get_cpu_usage, category="Display").value(
    "usage_percent", name="CPU", blank_img=True, image="", image_size="")

memory = core.monitor("memory", actions.get_memory_usage, category="Display",
                      group="Memory")
for figure in ("usage_percent", "used_gb", "available_gb", "total_gb"):
    memory.value(figure)

disks = core.monitor("disks", actions.get_disks_usage, category="Display", group="Disks",
                     inputs=[Select("disk-letter", url="/api/disks")], path="{disk-letter}")
for figure in ("usage_percent", "free_gb", "used_gb", "total_gb"):
    disks.value(figure)

gpus = core.monitor("gpus", get_gpus_info, category="Display", group="GPU",
                    inputs=[Select("available-gpus", url="/api/gpus")],
                    path="{available-gpus}")
for figure in ("usage_percent", "used_mb", "total_mb"):
    gpus.value(figure)

network = core.monitor("network", actions.get_network_usage, category="Display",
                       group="Network")
for figure in ("bytes_sent", "bytes_recv"):
    network.value(figure)
