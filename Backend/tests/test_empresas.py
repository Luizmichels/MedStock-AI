import pytest

from app.models.empresa import Empresa
from app.models.solicitacoes_acesso import SolicitacaoAcesso
from app.models.usuario import Usuario

from tests.conftest import criar_usuario, token_para

SOLICITACAO_VALIDA = {
    "nome_responsavel": "Maria Souza",
    "email": "maria@hospitalnovo.com",
    "nome_hospital": "Hospital Novo",
    "cnpj": "12.345.678/0001-90",
    "endereco": "Av. Central, 500",
    "uf": "SC",
    "cidade": "Joinville",
}


def _criar_solicitacao_pendente(db_session, **overrides) -> SolicitacaoAcesso:
    dados = {**SOLICITACAO_VALIDA, "status": "pendente"}
    dados.update(overrides)
    solicitacao = SolicitacaoAcesso(**dados)
    db_session.add(solicitacao)
    db_session.commit()
    db_session.refresh(solicitacao)
    return solicitacao


def test_enviar_solicitacao_sucesso(client):
    resposta = client.post("/empresas/enviar/solicitacao", json=SOLICITACAO_VALIDA)

    assert resposta.status_code == 201
    assert resposta.json()["status"] == "pendente"
    assert resposta.json()["cnpj"] == "12.345.678/0001-90"


def test_enviar_solicitacao_grava_cnpj_no_banco(client, db_session):
    resposta = client.post("/empresas/enviar/solicitacao", json=SOLICITACAO_VALIDA)

    salva = db_session.get(SolicitacaoAcesso, resposta.json()["id"])
    assert salva.cnpj == "12.345.678/0001-90"


def test_enviar_solicitacao_cnpj_so_digitos_e_formatado(client):
    payload = {**SOLICITACAO_VALIDA, "cnpj": " 12345678000190 "}

    resposta = client.post("/empresas/enviar/solicitacao", json=payload)

    assert resposta.status_code == 201
    assert resposta.json()["cnpj"] == "12.345.678/0001-90"


def test_enviar_solicitacao_sem_cnpj_da_422(client):
    payload = {k: v for k, v in SOLICITACAO_VALIDA.items() if k != "cnpj"}

    resposta = client.post("/empresas/enviar/solicitacao", json=payload)

    assert resposta.status_code == 422


@pytest.mark.parametrize(
    "cnpj",
    ["", "123", "1234567800019", "123456780001900", "12.345.678/0001-9",
     "12345678/0001-90", "12.345.678.0001-90", "ab.cde.fgh/ijkl-mn"],
)
def test_enviar_solicitacao_cnpj_mal_formatado_da_422(client, cnpj):
    payload = {**SOLICITACAO_VALIDA, "cnpj": cnpj}

    resposta = client.post("/empresas/enviar/solicitacao", json=payload)

    assert resposta.status_code == 422


def test_enviar_solicitacao_excede_rate_limit_da_429(client):
    for _ in range(5):
        assert client.post("/empresas/enviar/solicitacao", json=SOLICITACAO_VALIDA).status_code == 201
    resposta = client.post("/empresas/enviar/solicitacao", json=SOLICITACAO_VALIDA)
    assert resposta.status_code == 429


def test_enviar_solicitacao_sem_endereco_da_422(client):
    payload = {k: v for k, v in SOLICITACAO_VALIDA.items() if k != "endereco"}

    resposta = client.post("/empresas/enviar/solicitacao", json=payload)

    assert resposta.status_code == 422


def test_enviar_solicitacao_email_invalido_da_422(client):
    payload = {**SOLICITACAO_VALIDA, "email": "nao-e-um-email"}

    resposta = client.post("/empresas/enviar/solicitacao", json=payload)

    assert resposta.status_code == 422


def test_listar_solicitacoes_sem_token_e_negado(client):
    resposta = client.get("/empresas/solicitacoes/pendentes")

    assert resposta.status_code == 401


def test_listar_solicitacoes_com_usuario_comum_e_negado(client, db_session, empresa):
    usuario = criar_usuario(db_session, empresa, perfil="usuario")
    token = token_para(usuario)

    resposta = client.get(
        "/empresas/solicitacoes/pendentes", headers={"Authorization": f"Bearer {token}"}
    )

    assert resposta.status_code == 403


def test_listar_solicitacoes_pendentes_omite_processadas(client, db_session, token_super_admin):
    _criar_solicitacao_pendente(db_session)
    _criar_solicitacao_pendente(db_session, email="outro@x.com", status="aprovado")

    resposta = client.get(
        "/empresas/solicitacoes/pendentes",
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert len(corpo) == 1
    assert corpo[0]["status"] == "pendente"


def test_aprovar_solicitacao_cria_empresa_e_usuario_admin(client, db_session, token_super_admin, enviar_email_mock):
    solicitacao = _criar_solicitacao_pendente(db_session)

    resposta = client.patch(
        f"/empresas/solicitacoes/{solicitacao.id}",
        json={"status": "aprovado"},
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "aprovado"

    empresa_criada = db_session.query(Empresa).filter(Empresa.nome == "Hospital Novo").first()
    assert empresa_criada is not None
    assert empresa_criada.endereco == "Av. Central, 500"
    assert empresa_criada.cnpj == "12.345.678/0001-90"

    usuario_criado = db_session.query(Usuario).filter(Usuario.email == "maria@hospitalnovo.com").first()
    assert usuario_criado is not None
    assert usuario_criado.perfil == "admin"
    assert usuario_criado.ativo is False

    enviar_email_mock.assert_called_once()
    assert enviar_email_mock.call_args.kwargs["destinatario"] == "maria@hospitalnovo.com"


def test_aprovar_solicitacao_com_email_ja_cadastrado_da_400(client, db_session, token_super_admin, empresa):
    criar_usuario(db_session, empresa, perfil="admin")
    usuario_existente = db_session.query(Usuario).filter(Usuario.empresa_id == empresa.id).first()
    solicitacao = _criar_solicitacao_pendente(db_session, email=usuario_existente.email)

    resposta = client.patch(
        f"/empresas/solicitacoes/{solicitacao.id}",
        json={"status": "aprovado"},
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 400


@pytest.mark.parametrize("cnpj_cadastrado", ["12.345.678/0001-90", "12345678000190"])
def test_aprovar_solicitacao_com_cnpj_ja_cadastrado_da_400(
    client, db_session, token_super_admin, enviar_email_mock, cnpj_cadastrado
):
    db_session.add(Empresa(
        nome="Hospital Antigo", cnpj=cnpj_cadastrado, email_responsavel="antigo@x.com",
        nome_responsavel="Fulano", endereco="Rua B, 2", cidade="Joinville", uf="SC",
    ))
    db_session.commit()
    solicitacao = _criar_solicitacao_pendente(db_session)

    resposta = client.patch(
        f"/empresas/solicitacoes/{solicitacao.id}",
        json={"status": "aprovado"},
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 400
    assert resposta.json()["detail"] == "CNPJ já cadastrado"
    assert db_session.query(Empresa).filter(Empresa.nome == "Hospital Novo").first() is None
    db_session.refresh(solicitacao)
    assert solicitacao.status == "pendente"
    enviar_email_mock.assert_not_called()


def test_aprovar_solicitacao_antiga_sem_cnpj_cria_empresa_sem_cnpj(
    client, db_session, token_super_admin, enviar_email_mock
):
    solicitacao = _criar_solicitacao_pendente(db_session, cnpj=None)

    resposta = client.patch(
        f"/empresas/solicitacoes/{solicitacao.id}",
        json={"status": "aprovado"},
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 200
    assert resposta.json()["cnpj"] is None
    empresa_criada = db_session.query(Empresa).filter(Empresa.nome == "Hospital Novo").first()
    assert empresa_criada.cnpj is None


def test_aprovar_solicitacao_ja_processada_da_400(client, db_session, token_super_admin):
    solicitacao = _criar_solicitacao_pendente(db_session, status="aprovado")

    resposta = client.patch(
        f"/empresas/solicitacoes/{solicitacao.id}",
        json={"status": "rejeitado"},
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 400


def test_rejeitar_solicitacao_nao_cria_empresa(client, db_session, token_super_admin):
    solicitacao = _criar_solicitacao_pendente(db_session)

    resposta = client.patch(
        f"/empresas/solicitacoes/{solicitacao.id}",
        json={"status": "rejeitado"},
        headers={"Authorization": f"Bearer {token_super_admin}"},
    )

    assert resposta.status_code == 200
    assert db_session.query(Empresa).filter(Empresa.nome == "Hospital Novo").first() is None


def test_empresa_do_super_admin_nao_aparece_na_lista(client, db_session, empresa, token_super_admin):
    plataforma = Empresa(
        nome="Sistema MedStock", email_responsavel="plataforma@medstock.com",
        nome_responsavel="Super Admin", cnpj="00.000.000/0000-00",
        endereco="Rua A, 1", cidade="Joinville", uf="SC",
    )
    db_session.add(plataforma)
    db_session.flush()
    criar_usuario(db_session, plataforma, perfil="super_admin")
    resposta = client.get(
        "/empresas/listar/empresas", headers={"Authorization": f"Bearer {token_super_admin}"}
    )
    nomes = {e["nome"] for e in resposta.json()}
    assert empresa.nome in nomes
    assert "Sistema MedStock" not in nomes
