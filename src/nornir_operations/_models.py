from pydantic import BaseModel, ConfigDict


class OperationModel(BaseModel):
    """Base of every input and output model of the catalog.

    Unknown fields are rejected, so a misspelled field fails instead of being ignored, and
    instances cannot be changed after they are built.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)
