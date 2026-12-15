"""
Dairy Traceability · Base model for the data that reaches the API.

By default Pydantic accepts the texts "nan", "inf" or "-Infinity" in a numeric field, and PostgreSQL stores them
in a NUMERIC column: a weight or a temperature could end up as letters. With allow_inf_nan=False those
values are rejected (422) just like "12abc". Every API model inherits from Modelo.
"""
from pydantic import BaseModel, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
