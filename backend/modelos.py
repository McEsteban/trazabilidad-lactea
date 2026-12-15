"""
Trazabilidad Láctea · Modelo base de los datos que llegan a la API.

Por defecto Pydantic acepta los textos "nan", "inf" o "-Infinity" en un campo numérico, y PostgreSQL los guarda
en una columna NUMERIC: un peso o una temperatura podían quedar como letras. Con allow_inf_nan=False esos
valores se rechazan (422) igual que "12abc". Todos los modelos de la API heredan de Modelo.
"""
from pydantic import BaseModel, ConfigDict


class Modelo(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
