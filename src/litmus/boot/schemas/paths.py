from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field


class PathSettings(BaseModel):
    """
    Where tasks, environment data, jobs, prices and published results live.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    jobs: Path = Field(default=Path("jobs"), description="One folder per job")
    tasks: Path = Field(default=Path("tasks"), description="Tasks in Harbor's layout")
    prices: Path = Field(default=Path("prices.toml"), description="Listed model prices")
    results: Path = Field(default=Path("results"), description="Published jobs, one folder each")
    environments: Path = Field(default=Path("environments"), description="Environment data, by provider")
