import re
from pydantic import BaseModel, EmailStr, field_validator
from typing import Literal, Optional
from datetime import datetime


_CNPJ_FORMATADO = re.compile(r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$")
_CNPJ_DIGITOS = re.compile(r"^\d{14}$")


def formatar_cnpj(digitos: str) -> str:
    """14 dígitos -> 00.000.000/0000-00."""
    return f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/{digitos[8:12]}-{digitos[12:]}"


def normalizar_cnpj(valor: str) -> str:
    """Aceita 00.000.000/0000-00 ou 14 dígitos e devolve sempre a forma formatada.

    Guardar um formato só garante que a checagem de CNPJ duplicado compare
    valores equivalentes.
    """
    valor = valor.strip()
    if _CNPJ_FORMATADO.match(valor):
        return valor
    if _CNPJ_DIGITOS.match(valor):
        return formatar_cnpj(valor)
    raise ValueError("CNPJ inválido. Use 00.000.000/0000-00 ou 14 dígitos")


class SolicitacaoCreate(BaseModel):
    nome_responsavel: str
    email: EmailStr
    nome_hospital: str
    cnpj: str
    endereco: str
    uf: str
    cidade: str

    @field_validator("cnpj")
    @classmethod
    def _validar_cnpj(cls, valor: str) -> str:
        return normalizar_cnpj(valor)


class SolicitacaoAtualizarStatus(BaseModel):
    status: Literal["aprovado", "rejeitado"]


class SolicitacaoResponse(BaseModel):
    id: int
    nome_responsavel: str
    email: str
    nome_hospital: str
    cnpj: Optional[str] = None
    endereco: str
    uf: str
    cidade: str
    status: str
    criado_em: datetime

    model_config = {"from_attributes": True}
