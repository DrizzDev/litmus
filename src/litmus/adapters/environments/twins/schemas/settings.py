from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class TwinsSettings(BaseModel):
    """
    The twins server. One server serves every twin product.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    key: SecretStr = Field(default=SecretStr(""), description="Operator API key")
    url: str = Field(default="", description="The twins server's operator API address")
    timeout: timedelta = Field(default=timedelta(minutes=2), description="Time limit of one call to a twin")
    lease: timedelta = Field(default=timedelta(hours=1), description="How long a trial's world lives at most")
