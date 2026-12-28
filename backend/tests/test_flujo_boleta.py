"""Flujo posterior al pago: boleta → Softland → email, con estado por paso y reintentos idempotentes."""

import smtplib
from email.message import EmailMessage

import pytest

from app.config import settings
from app.integraciones import correo
from app.services import documentos
from tests.conftest import venta_pagada
from tests.test_integraciones import Servidor, srv  # noqa: F401  (fixture del servidor simulado)


class SmtpFalso:
    """Servidor SMTP en memoria: registra los mensajes y puede fallar N veces."""

    def __init__(self):
        self.enviados: list[EmailMessage] = []
        self.fallar = 0

    def __call__(self):
        return self

    def __enter__(self):
        if self.fallar:
            self.fallar -= 1
            raise smtplib.SMTPConnectError(421, "Servidor ocupado (prueba)")
        return self

    def __exit__(self, *exc):
        return False

    def login(self, usuario, clave):  # noqa: F811
        self.login_hecho = (usuario, clave)

    def send_message(self, msg):
        self.enviados.append(msg)
        return {}


@pytest.fixture
def smtp(monkeypatch):
    s = SmtpFalso()
    monkeypatch.setattr(settings, "smtp_host", "smtp.test")
    monkeypatch.setattr(settings, "smtp_usuario", "boletas@empresa.test")
    monkeypatch.setattr(settings, "smtp_password", "clave")
    monkeypatch.setattr(correo, "conectar", s)
    return s


def _boleta(client, caja_h, email=None):
    v = venta_pagada(client, caja_h)
    body = {"email_cliente": email} if email else {}
    client.post(f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json=body, headers=caja_h)
    return v["id_venta"]


def _integ(client, admin_h, id_venta):
    return client.get(f"/api/v1/admin/ventas/{id_venta}", headers=admin_h).json()["integraciones"]


def test_flujo_completo_ok_con_email_y_pdf_adjunto(client, caja_h, admin_h, srv, smtp):  # noqa: F811
    iv = _boleta(client, caja_h, "cliente@example.com")
    i = _integ(client, admin_h, iv)
    assert [i[p]["estado"] for p in ("boleta", "softland", "email")] == ["ok", "ok", "ok"]
    assert i["boleta"]["folio"] == 61949 and i["email"]["destinatario"] == "cliente@example.com"
    [msg] = smtp.enviados
    assert msg["To"] == "cliente@example.com" and "61949" in msg["Subject"]
    [adj] = list(msg.iter_attachments())
    assert adj.get_filename() == "boleta-61949.pdf" and adj.get_content().startswith(b"%PDF")
    assert smtp.login_hecho == ("boletas@empresa.test", "clave")


def test_sin_email_el_paso_no_aplica(client, caja_h, admin_h, srv):  # noqa: F811
    i = _integ(client, admin_h, _boleta(client, caja_h))
    assert i["email"]["estado"] == "no_aplica" and i["softland"]["estado"] == "ok"
    r = client.post(f"/api/v1/admin/ventas/{1}/integraciones/reintentar?paso=email", headers=admin_h)
    assert r.status_code == 409


def test_falla_softland_y_se_reintenta_solo_ese_paso(client, caja_h, admin_h, srv, smtp):  # noqa: F811
    srv.fallar_softland = 1
    iv = _boleta(client, caja_h, "cliente@example.com")
    i = _integ(client, admin_h, iv)
    assert i["boleta"]["estado"] == "ok" and i["email"]["estado"] == "ok"  # el email no depende de Softland
    assert i["softland"]["estado"] == "error" and "SOFTLAND_OCUPADO" in i["softland"]["ultimo_error"]
    pend = client.get("/api/v1/admin/integraciones/pendientes", headers=admin_h).json()
    assert [p["id_venta"] for p in pend["erp"]] == [iv]
    r = client.post(f"/api/v1/admin/ventas/{iv}/integraciones/reintentar?paso=softland", headers=admin_h).json()
    assert r["integraciones"]["softland"]["estado"] == "ok"
    assert len(srv.de("/ted")) == 1 and len(smtp.enviados) == 1  # no se repitieron los otros pasos
    assert len(srv.de("/softland")) == 2


def test_falla_email_y_el_flujo_completo_no_repite_lo_ya_hecho(client, caja_h, admin_h, srv, smtp):  # noqa: F811
    smtp.fallar = 1
    iv = _boleta(client, caja_h, "cliente@example.com")
    i = _integ(client, admin_h, iv)
    assert i["email"]["estado"] == "error" and "SMTPConnectError" in i["email"]["ultimo_error"]
    r = client.post(f"/api/v1/admin/ventas/{iv}/integraciones/reintentar", headers=admin_h).json()
    assert {p: r["integraciones"][p]["estado"] for p in ("boleta", "softland", "email")} == {
        "boleta": "ok",
        "softland": "ok",
        "email": "ok",
    }
    assert len(srv.de("/folio")) == 1 and len(srv.de("/ted")) == 1 and len(srv.de("/softland")) == 1
    assert len(smtp.enviados) == 1
    # Repetir el flujo completo con todo en orden no hace nada (idempotente)
    client.post(f"/api/v1/admin/ventas/{iv}/integraciones/reintentar", headers=admin_h)
    assert len(srv.de("/ted")) == 1 and len(srv.de("/softland")) == 1 and len(smtp.enviados) == 1


def test_falla_la_boleta_y_softland_email_esperan(client, caja_h, admin_h, srv, smtp):  # noqa: F811
    srv.sin_red = True
    iv = _boleta(client, caja_h, "cliente@example.com")
    i = _integ(client, admin_h, iv)
    assert i["boleta"]["estado"] == "error"
    assert i["softland"]["estado"] == "pendiente" and i["email"]["estado"] == "pendiente"
    assert (
        client.post(f"/api/v1/admin/ventas/{iv}/integraciones/reintentar?paso=softland", headers=admin_h).status_code
        == 409
    )
    srv.sin_red = False
    r = client.post(f"/api/v1/caja/ventas/{iv}/integraciones/reintentar", headers=caja_h).json()
    assert [r["integraciones"][p]["estado"] for p in ("boleta", "softland", "email")] == ["ok", "ok", "ok"]


def test_email_agregado_despues_y_reenvio_a_otra_direccion(client, caja_h, admin_h, srv, smtp):  # noqa: F811
    iv = _boleta(client, caja_h)
    r = client.post(f"/api/v1/caja/ventas/{iv}/email", json={"email_cliente": "a@example.com"}, headers=caja_h)
    assert r.json()["integraciones"]["email"]["estado"] == "ok"
    r = client.post(f"/api/v1/admin/ventas/{iv}/email", json={"email_cliente": "b@example.com"}, headers=admin_h)
    assert r.json()["integraciones"]["email"]["destinatario"] == "b@example.com"
    assert [m["To"] for m in smtp.enviados] == ["a@example.com", "b@example.com"]
    assert (
        client.post(
            f"/api/v1/caja/ventas/{iv}/email", json={"email_cliente": "no-es-email"}, headers=caja_h
        ).status_code
        == 422
    )


def test_cola_procesa_emails_pendientes(client, caja_h, admin_h, srv, smtp):  # noqa: F811
    smtp.fallar = 1
    iv = _boleta(client, caja_h, "cliente@example.com")
    r = client.post("/api/v1/admin/integraciones/procesar", headers=admin_h).json()
    assert r["emails_procesados"] == 1
    assert _integ(client, admin_h, iv)["email"]["estado"] == "ok"


def test_email_simulado_sin_smtp(client, caja_h, admin_h):
    i = _integ(client, admin_h, _boleta(client, caja_h, "cliente@example.com"))
    assert i["email"]["estado"] == "ok" and i["email"]["simulado"] is True


def test_pdf_de_la_boleta(client, caja_h, admin_h):
    v = venta_pagada(client, caja_h)
    assert client.get(f"/api/v1/caja/ventas/{v['id_venta']}/boleta.pdf", headers=caja_h).status_code == 409
    client.post(f"/api/v1/caja/ventas/{v['id_venta']}/boleta", json={}, headers=caja_h)
    for url, h in (
        (f"/api/v1/caja/ventas/{v['id_venta']}/boleta.pdf", caja_h),
        (f"/api/v1/admin/ventas/{v['id_venta']}/boleta.pdf", admin_h),
    ):
        r = client.get(url, headers=h)
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")


def test_liberar_envios_que_quedaron_tomados(client, caja_h, admin_h, db_session):
    iv = _boleta(client, caja_h, "cliente@example.com")
    with db_session() as db:
        from app.models import SincronizacionERP

        sync = db.query(SincronizacionERP).filter_by(id_venta=iv).one()
        sync.en_proceso, sync.estado = True, "error"
        db.commit()
        assert documentos.liberar_en_proceso(db) == 1
