"""
CU-04 Cargar documento. "Prueba de terminado" de CLAUDE.md sección 8,
automatizada: conservar la fecha original, cifrado real, rechazos,
nueva versión y bitácora. También las restricciones CHECK propias de
esta app y la regla "vínculo vigente" que programa la aplicación.
"""

import datetime
import shutil
import tempfile
from pathlib import Path

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.abonados.models import Abonado, Persona, TipoAbonado, VinculoAbonado
from apps.accounts.models import Cuenta, TokenCuenta
from apps.bitacora.models import AccionBitacora, RegistroBitacora, RegistroModificacion
from apps.configuration.models import TipoDocumento

from .cifrado import AlmacenArchivosCifrados
from .controlador import (
    ControladorDocumentos,
    ValidacionArchivoError,
    VinculoNoVigenteError,
)
from .models import Documento, VersionDocumento

PDF_MINIMO = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\n%%EOF"
PNG_MINIMO = b"\x89PNG\r\n\x1a\n" + b"0" * 20
JPG_MINIMO = b"\xff\xd8\xff\xe0\x00\x10JFIF" + b"0" * 20


def _raiz_prueba():
    return str(settings.BASE_DIR / "almacen_cifrado_test")


@override_settings(DOCUMENT_STORAGE_ROOT=_raiz_prueba())
class CargaDeDocumentoCU04Tests(TestCase):
    """Las 5 filas de la tabla "Prueba de terminado" de CLAUDE.md sección 8."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        shutil.rmtree(_raiz_prueba(), ignore_errors=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(_raiz_prueba(), ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.abonado = Abonado.objects.create(
            numero_paja="0412", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        self.titular = Persona.objects.create(
            nombre="Ana Lucía Mora Vega",
            tipo_identificacion="CEDULA_FISICA",
            identificacion="1-0000-0123",
        )
        VinculoAbonado.objects.create(
            abonado=self.abonado,
            persona=self.titular,
            fecha_inicio=datetime.date(2026, 2, 10),
            rol="TITULAR",
        )
        self.cuenta = Cuenta.objects.create(
            usuario="secretaria",
            hash_contrasena=make_password("Secretaria2026!"),
            perfil="SECRETARIA",
        )
        self.tipo_documento = TipoDocumento.objects.get(
            nombre="Certificación de registro de propiedad",
        )
        self.controlador = ControladorDocumentos()

    # 1. Conservar la fecha original -----------------------------------

    def test_conserva_fecha_original_en_5_cargas(self):
        fecha_original = datetime.date(2005, 3, 15)
        resultados = []

        for indice in range(5):
            resultado = self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador=f"doc-{indice}",
                fecha_documento=fecha_original,
                nombre_original=f"documento_{indice}.pdf",
                contenido=PDF_MINIMO + f" {indice}".encode(),
                cuenta=self.cuenta,
            )
            resultados.append(resultado)

        self.assertEqual(len(resultados), 5)

        for resultado in resultados:
            version = VersionDocumento.objects.get(
                documento=resultado.documento, numero_version=1,
            )
            self.assertEqual(version.fecha_documento, fecha_original)

            contenido_original = PDF_MINIMO + (
                f" {resultados.index(resultado)}".encode()
            )
            import hashlib

            self.assertEqual(
                version.hash_sha256,
                hashlib.sha256(contenido_original).hexdigest(),
            )

    # 2. Cifrado ---------------------------------------------------------

    def test_archivos_en_el_almacen_quedan_cifrados(self):
        with self.captureOnCommitCallbacks(execute=True):
            resultado = self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador=None,
                fecha_documento=datetime.date(2005, 3, 15),
                nombre_original="certificacion.pdf",
                contenido=PDF_MINIMO,
                cuenta=self.cuenta,
            )

        from pathlib import Path

        ruta_en_disco = (
            Path(settings.DOCUMENT_STORAGE_ROOT)
            / "documentos"
            / resultado.version.ruta_archivo
        )
        contenido_en_disco = ruta_en_disco.read_bytes()

        self.assertFalse(contenido_en_disco.startswith(b"%PDF-"))
        self.assertNotEqual(contenido_en_disco, PDF_MINIMO)

        # Pero SIGEDA sí lo puede leer y verificar:
        almacen = AlmacenArchivosCifrados()
        self.assertTrue(
            almacen.verificar_integridad(
                resultado.version.ruta_archivo, resultado.version.hash_sha256,
            ),
        )
        self.assertEqual(
            almacen.leer_archivo(resultado.version.ruta_archivo), PDF_MINIMO,
        )

    # 3. Rechazos ----------------------------------------------------------

    def test_rechaza_jpg_y_no_guarda_nada(self):
        documentos_antes = Documento.objects.count()
        versiones_antes = VersionDocumento.objects.count()

        with self.assertRaises(ValidacionArchivoError) as contexto:
            self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador=None,
                fecha_documento=datetime.date(2026, 1, 1),
                nombre_original="foto.jpg",
                contenido=JPG_MINIMO,
                cuenta=self.cuenta,
            )

        self.assertIn("JPG", str(contexto.exception))
        self.assertIn("PDF o PNG", str(contexto.exception))
        self.assertEqual(Documento.objects.count(), documentos_antes)
        self.assertEqual(VersionDocumento.objects.count(), versiones_antes)

    def test_rechaza_archivo_de_mas_de_10mb_y_no_guarda_nada(self):
        contenido_grande = PDF_MINIMO + b"0" * (11 * 1024 * 1024)
        documentos_antes = Documento.objects.count()

        with self.assertRaises(ValidacionArchivoError) as contexto:
            self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador=None,
                fecha_documento=datetime.date(2026, 1, 1),
                nombre_original="plano.pdf",
                contenido=contenido_grande,
                cuenta=self.cuenta,
            )

        mensaje = str(contexto.exception)
        self.assertIn("10 MB", mensaje)
        self.assertIn(",", mensaje)  # separador decimal costarricense
        self.assertEqual(Documento.objects.count(), documentos_antes)

    def test_archivo_1_byte_sobre_el_limite_no_dice_pesa_10_0_mb(self):
        """
        Observación 4 de la retroalimentación del Plan de Pruebas
        (16/11/2026): con el redondeo anterior, 10 485 761 bytes (1
        byte sobre el máximo) mostraba "Pesa 10,0 MB", que parece decir
        que mide justo el límite, no que lo pasa.
        """
        contenido = b"0" * (10 * 1024 * 1024 + 1)

        with self.assertRaises(ValidacionArchivoError) as contexto:
            self.controlador.validar_archivo(
                nombre_original="plano.pdf", contenido=contenido,
            )

        self.assertNotIn("10,0 MB", str(contexto.exception))

    def test_rechaza_archivo_vacio_con_mensaje_propio(self):
        documentos_antes = Documento.objects.count()

        with self.assertRaises(ValidacionArchivoError) as contexto:
            self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador=None,
                fecha_documento=datetime.date(2026, 1, 1),
                nombre_original="vacio.pdf",
                contenido=b"",
                cuenta=self.cuenta,
            )

        mensaje = str(contexto.exception)
        self.assertIn("vacío", mensaje)
        self.assertNotIn("Solo se aceptan PDF o PNG", mensaje)
        self.assertEqual(Documento.objects.count(), documentos_antes)

    def test_lote_con_un_archivo_invalido_no_guarda_ninguno(self):
        """Mientras haya errores no se guarda nada (ficha PAN-05)."""

        cliente = APIClient()
        token = TokenCuenta.objects.create(cuenta=self.cuenta)
        cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}")

        from django.core.files.uploadedfile import SimpleUploadedFile

        respuesta = cliente.post(
            reverse("sigeda_documents:cargar"),
            {
                "numero_paja": "0412",
                "archivos": [
                    SimpleUploadedFile("ok.pdf", PDF_MINIMO, content_type="application/pdf"),
                    SimpleUploadedFile("malo.jpg", JPG_MINIMO, content_type="image/jpeg"),
                ],
                "metadatos": (
                    f'[{{"es_nueva_version": false, '
                    f'"id_tipo_documento": {self.tipo_documento.id_tipo_documento}, '
                    f'"id_persona": {self.titular.id_persona}, '
                    f'"fecha_documento": "2026-01-01"}}, '
                    f'{{"es_nueva_version": false, '
                    f'"id_tipo_documento": {self.tipo_documento.id_tipo_documento}, '
                    f'"fecha_documento": "2026-01-01"}}]'
                ),
            },
            format="multipart",
        )

        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(Documento.objects.count(), 0)

    # 4. Nueva versión -----------------------------------------------------

    def test_nueva_version_no_sobrescribe_la_anterior(self):
        primera = self.controlador.cargar_documento(
            abonado=self.abonado,
            tipo_documento=self.tipo_documento,
            persona=self.titular,
            nombre_identificador="formulario",
            fecha_documento=datetime.date(2005, 3, 15),
            nombre_original="formulario_2005.pdf",
            contenido=PDF_MINIMO,
            cuenta=self.cuenta,
        )

        segunda = self.controlador.cargar_nueva_version(
            documento=primera.documento,
            fecha_documento=datetime.date(2026, 2, 10),
            nombre_original="formulario_2026.pdf",
            contenido=PDF_MINIMO + b" v2",
            cuenta=self.cuenta,
        )

        self.assertEqual(segunda.version.numero_version, 2)

        version_1 = VersionDocumento.objects.get(
            documento=primera.documento, numero_version=1,
        )
        self.assertEqual(version_1.fecha_documento, datetime.date(2005, 3, 15))
        self.assertEqual(
            VersionDocumento.objects.filter(documento=primera.documento).count(), 2,
        )

    # 5. Bitácora ------------------------------------------------------------

    def test_una_fila_creacion_por_carga_a_nombre_de_la_cuenta(self):
        self.controlador.cargar_documento(
            abonado=self.abonado,
            tipo_documento=self.tipo_documento,
            persona=self.titular,
            nombre_identificador=None,
            fecha_documento=datetime.date(2026, 1, 1),
            nombre_original="doc.pdf",
            contenido=PDF_MINIMO,
            cuenta=self.cuenta,
        )

        registros = RegistroBitacora.objects.filter(
            accion=AccionBitacora.CREACION, cuenta=self.cuenta,
        )
        self.assertEqual(registros.count(), 1)
        self.assertEqual(registros.first().id_abonado, self.abonado.id_abonado)

    # Reglas adicionales que programa la aplicación --------------------

    def test_persona_sin_vinculo_vigente_se_rechaza(self):
        persona_ajena = Persona.objects.create(nombre="Persona sin vínculo")

        with self.assertRaises(VinculoNoVigenteError):
            self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=persona_ajena,
                nombre_identificador=None,
                fecha_documento=datetime.date(2026, 1, 1),
                nombre_original="doc.pdf",
                contenido=PDF_MINIMO,
                cuenta=self.cuenta,
            )

    def test_detecta_png_por_contenido_no_por_extension(self):
        formato = self.controlador.validar_archivo(
            nombre_original="foto_sin_extension", contenido=PNG_MINIMO,
        )
        self.assertEqual(formato, "PNG")

    def test_rechaza_pdf_falso_con_extension_correcta(self):
        """Revisa el contenido real, no solo la extensión (RF-05)."""

        with self.assertRaises(ValidacionArchivoError):
            self.controlador.validar_archivo(
                nombre_original="falso.pdf", contenido=b"esto no es un PDF",
            )


class DocumentoConstraintsTests(TestCase):
    def setUp(self):
        self.abonado = Abonado.objects.create(
            numero_paja="9200", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        self.tipo_documento = TipoDocumento.objects.get(nombre="Plano legible")

    def test_anulado_requiere_motivo_y_fecha(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Documento.objects.create(
                    abonado=self.abonado,
                    tipo_documento=self.tipo_documento,
                    estado="ANULADO",
                )

    def test_vigente_no_puede_tener_motivo_de_anulacion(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Documento.objects.create(
                    abonado=self.abonado,
                    tipo_documento=self.tipo_documento,
                    estado="VIGENTE",
                    motivo_anulacion="algo",
                    fecha_anulacion=datetime.datetime.now(datetime.timezone.utc),
                )

    def test_version_documento_tamano_bytes_positivo(self):
        documento = Documento.objects.create(
            abonado=self.abonado, tipo_documento=self.tipo_documento,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                VersionDocumento.objects.create(
                    documento=documento,
                    numero_version=1,
                    nombre_original="x.pdf",
                    ruta_archivo="x.bin",
                    formato="PDF",
                    tamano_bytes=0,
                    fecha_documento=datetime.date(2026, 1, 1),
                    hash_sha256="0" * 64,
                )

    def test_version_documento_formato_solo_pdf_o_png(self):
        """RN-11: solo PDF o PNG (documento.estado ya probado arriba)."""

        documento = Documento.objects.create(
            abonado=self.abonado, tipo_documento=self.tipo_documento,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                VersionDocumento.objects.create(
                    documento=documento,
                    numero_version=1,
                    nombre_original="x.jpg",
                    ruta_archivo="x2.bin",
                    formato="JPG",
                    tamano_bytes=100,
                    fecha_documento=datetime.date(2026, 1, 1),
                    hash_sha256="0" * 64,
                )


class _ConCuentaAutenticadaTestCase(TestCase):
    """Base con una cuenta y cliente autenticado, para D-01/D-02/PAN-13."""

    def setUp(self):
        self.cliente = APIClient()
        self.cuenta = Cuenta.objects.create(
            usuario="secretaria_doc",
            hash_contrasena=make_password("Prueba2026!"),
            perfil="SECRETARIA",
        )
        token = TokenCuenta.objects.create(cuenta=self.cuenta)
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}")

        self.abonado = Abonado.objects.create(
            numero_paja="0920", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        self.tipo_documento = TipoDocumento.objects.get(nombre="Plano legible")
        self.otro_tipo_documento = TipoDocumento.objects.get(
            nombre="Formulario de solicitud",
        )
        self.documento = Documento.objects.create(
            abonado=self.abonado,
            tipo_documento=self.tipo_documento,
            nombre_identificador="original",
        )


class AnularDocumentoViewTests(_ConCuentaAutenticadaTestCase):
    """D-01 Anular documento (RF-19): no se borra, queda ANULADO con motivo."""

    def test_exige_motivo(self):
        respuesta = self.cliente.post(
            reverse("sigeda_documents:anular", args=[self.documento.id_documento]),
            {"motivo": ""},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 400)

        self.documento.refresh_from_db()
        self.assertEqual(self.documento.estado, "VIGENTE")

    def test_anula_y_deja_bitacora_con_registro_modificacion(self):
        respuesta = self.cliente.post(
            reverse("sigeda_documents:anular", args=[self.documento.id_documento]),
            {"motivo": "Documento duplicado"},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 200)

        self.documento.refresh_from_db()
        self.assertEqual(self.documento.estado, "ANULADO")
        self.assertEqual(self.documento.motivo_anulacion, "Documento duplicado")
        self.assertIsNotNone(self.documento.fecha_anulacion)

        registro = RegistroBitacora.objects.get(
            accion=AccionBitacora.ANULACION,
            elemento_afectado=f"documento.id_documento={self.documento.id_documento}",
        )
        self.assertEqual(registro.cuenta, self.cuenta)

        modificacion = RegistroModificacion.objects.get(
            registro_bitacora=registro, campo_modificado="documento.estado",
        )
        self.assertEqual(modificacion.valor_anterior, "VIGENTE")
        self.assertEqual(modificacion.valor_nuevo, "ANULADO")

    def test_no_se_puede_anular_dos_veces(self):
        self.cliente.post(
            reverse("sigeda_documents:anular", args=[self.documento.id_documento]),
            {"motivo": "Primera anulación"},
            format="json",
        )
        respuesta = self.cliente.post(
            reverse("sigeda_documents:anular", args=[self.documento.id_documento]),
            {"motivo": "Segunda anulación"},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_documento_inexistente_responde_404(self):
        respuesta = self.cliente.post(
            reverse("sigeda_documents:anular", args=[999999]),
            {"motivo": "Lo que sea"},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 404)


class EditarDatosDocumentoViewTests(_ConCuentaAutenticadaTestCase):
    """D-02 Editar datos del documento (RF-22): tipo y nombre identificador."""

    def test_exige_tipo_de_documento(self):
        respuesta = self.cliente.post(
            reverse(
                "sigeda_documents:editar_datos", args=[self.documento.id_documento],
            ),
            {"id_tipo_documento": ""},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_tipo_de_documento_inexistente_responde_400(self):
        respuesta = self.cliente.post(
            reverse(
                "sigeda_documents:editar_datos", args=[self.documento.id_documento],
            ),
            {"id_tipo_documento": 999999},
            format="json",
        )
        self.assertEqual(respuesta.status_code, 400)

    def test_edita_y_deja_bitacora_con_valor_anterior_y_nuevo(self):
        respuesta = self.cliente.post(
            reverse(
                "sigeda_documents:editar_datos", args=[self.documento.id_documento],
            ),
            {
                "id_tipo_documento": self.otro_tipo_documento.id_tipo_documento,
                "nombre_identificador": "renombrado",
            },
            format="json",
        )
        self.assertEqual(respuesta.status_code, 200)

        self.documento.refresh_from_db()
        self.assertEqual(self.documento.tipo_documento, self.otro_tipo_documento)
        self.assertEqual(self.documento.nombre_identificador, "renombrado")

        registro = RegistroBitacora.objects.get(
            accion=AccionBitacora.MODIFICACION,
            elemento_afectado=f"documento.id_documento={self.documento.id_documento}",
        )
        self.assertEqual(registro.cuenta, self.cuenta)

        campos = set(
            RegistroModificacion.objects.filter(
                registro_bitacora=registro,
            ).values_list("campo_modificado", flat=True),
        )
        self.assertEqual(
            campos,
            {"documento.id_tipo_documento", "documento.nombre_identificador"},
        )

        nombre_modificado = RegistroModificacion.objects.get(
            registro_bitacora=registro,
            campo_modificado="documento.nombre_identificador",
        )
        self.assertEqual(nombre_modificado.valor_anterior, "original")
        self.assertEqual(nombre_modificado.valor_nuevo, "renombrado")

    def test_sin_cambios_reales_no_agrega_fila_a_la_bitacora(self):
        registros_antes = RegistroBitacora.objects.count()

        respuesta = self.cliente.post(
            reverse(
                "sigeda_documents:editar_datos", args=[self.documento.id_documento],
            ),
            {
                "id_tipo_documento": self.tipo_documento.id_tipo_documento,
                "nombre_identificador": "original",
            },
            format="json",
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(RegistroBitacora.objects.count(), registros_antes)


def _raiz_prueba_v13():
    return str(settings.BASE_DIR / "almacen_cifrado_test_v13")


@override_settings(DOCUMENT_STORAGE_ROOT=_raiz_prueba_v13())
class VersionesDocumentoCargadaPorTests(TestCase):
    """PAN-13: `cargada_por` se deriva de la bitácora por posición."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        shutil.rmtree(_raiz_prueba_v13(), ignore_errors=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(_raiz_prueba_v13(), ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.abonado = Abonado.objects.create(
            numero_paja="0930", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        self.titular = Persona.objects.create(nombre="Ana Lucía Mora Vega")
        VinculoAbonado.objects.create(
            abonado=self.abonado,
            persona=self.titular,
            fecha_inicio=datetime.date(2020, 1, 1),
            rol="TITULAR",
        )
        self.secretaria = Cuenta.objects.create(
            usuario="secretaria_v13",
            hash_contrasena=make_password("Prueba2026!"),
            perfil="SECRETARIA",
        )
        self.administracion = Cuenta.objects.create(
            usuario="administracion_v13",
            hash_contrasena=make_password("Prueba2026!"),
            perfil="ADMINISTRADORA",
        )
        self.tipo_documento = TipoDocumento.objects.get(nombre="Plano legible")
        self.controlador = ControladorDocumentos()

        self.cliente = APIClient()
        token = TokenCuenta.objects.create(cuenta=self.secretaria)
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}")

    def test_cargada_por_con_dos_versiones_de_cuentas_distintas(self):
        primera = self.controlador.cargar_documento(
            abonado=self.abonado,
            tipo_documento=self.tipo_documento,
            persona=self.titular,
            nombre_identificador="plano",
            fecha_documento=datetime.date(2026, 1, 1),
            nombre_original="plano_v1.pdf",
            contenido=PDF_MINIMO,
            cuenta=self.secretaria,
        )
        self.controlador.cargar_nueva_version(
            documento=primera.documento,
            fecha_documento=datetime.date(2026, 2, 1),
            nombre_original="plano_v2.pdf",
            contenido=PDF_MINIMO + b" v2",
            cuenta=self.administracion,
        )

        respuesta = self.cliente.get(
            reverse(
                "sigeda_documents:versiones", args=[primera.documento.id_documento],
            ),
        )
        self.assertEqual(respuesta.status_code, 200)

        versiones_por_numero = {
            v["numero_version"]: v for v in respuesta.data["versiones"]
        }
        self.assertEqual(
            versiones_por_numero[1]["cargada_por"], "secretaria_v13",
        )
        self.assertEqual(
            versiones_por_numero[2]["cargada_por"], "administracion_v13",
        )


def _raiz_prueba_exportar():
    return str(settings.BASE_DIR / "almacen_cifrado_test_exportar")


@override_settings(DOCUMENT_STORAGE_ROOT=_raiz_prueba_exportar())
class ExportarDocumentosViewTests(TestCase):
    """
    PAN-12 Exportar (RF-18, RN-10): copia descifrada de las versiones
    vigentes a una carpeta del entorno. Los documentos se cargan con
    el flujo real de `ControladorDocumentos` (cifrado real), no se
    fabrican a mano.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        shutil.rmtree(_raiz_prueba_exportar(), ignore_errors=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(_raiz_prueba_exportar(), ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.directorio_exportacion = tempfile.mkdtemp()

        self.abonado = Abonado.objects.create(
            numero_paja="0940", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        self.titular = Persona.objects.create(nombre="Ana Lucía Mora Vega")
        VinculoAbonado.objects.create(
            abonado=self.abonado,
            persona=self.titular,
            fecha_inicio=datetime.date(2020, 1, 1),
            rol="TITULAR",
        )
        self.cuenta = Cuenta.objects.create(
            usuario="secretaria_exportar",
            hash_contrasena=make_password("Prueba2026!"),
            perfil="SECRETARIA",
        )
        self.cliente = APIClient()
        token = TokenCuenta.objects.create(cuenta=self.cuenta)
        self.cliente.credentials(HTTP_AUTHORIZATION=f"Bearer {token.key}")

        self.tipo_documento = TipoDocumento.objects.get(nombre="Plano legible")
        self.controlador = ControladorDocumentos()
        self.contenido_original = PDF_MINIMO + b" plano original"

        with self.captureOnCommitCallbacks(execute=True):
            self.resultado = self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador="plano",
                fecha_documento=datetime.date(2026, 1, 1),
                nombre_original="plano_original.pdf",
                contenido=self.contenido_original,
                cuenta=self.cuenta,
            )

    def tearDown(self):
        shutil.rmtree(self.directorio_exportacion, ignore_errors=True)

    def test_exporta_archivo_descifrado_identico_al_original(self):
        with override_settings(SIGEDA_EXPORT_DIR=self.directorio_exportacion):
            respuesta = self.cliente.post(
                reverse("sigeda_documents:exportar"),
                {
                    "numero_paja": "0940",
                    "ids_documento": [self.resultado.documento.id_documento],
                },
                format="json",
            )

        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        self.assertEqual(respuesta.data["cantidad"], 1)

        ruta_exportada = Path(respuesta.data["ruta"]) / "plano_original.pdf"
        self.assertTrue(ruta_exportada.exists())
        # Exactamente el contenido original, NO el cifrado (RNF-10).
        self.assertEqual(ruta_exportada.read_bytes(), self.contenido_original)

        registro = RegistroBitacora.objects.get(
            accion=AccionBitacora.EXPORTACION,
            elemento_afectado="exportacion.numero_paja=0940",
        )
        self.assertEqual(registro.cuenta, self.cuenta)
        self.assertEqual(
            RegistroBitacora.objects.filter(
                accion=AccionBitacora.EXPORTACION,
            ).count(),
            1,
        )

        modificacion = RegistroModificacion.objects.get(
            registro_bitacora=registro, campo_modificado="exportacion.resumen",
        )
        self.assertIn("1 documento", modificacion.valor_nuevo)

    def test_sin_carpeta_configurada_responde_400_y_no_crea_nada(self):
        with override_settings(SIGEDA_EXPORT_DIR=None):
            respuesta = self.cliente.post(
                reverse("sigeda_documents:exportar"),
                {
                    "numero_paja": "0940",
                    "ids_documento": [self.resultado.documento.id_documento],
                },
                format="json",
            )

        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("carpeta de exportación", respuesta.data["detail"])
        self.assertFalse(
            RegistroBitacora.objects.filter(
                accion=AccionBitacora.EXPORTACION,
            ).exists(),
        )
        self.assertEqual(list(Path(self.directorio_exportacion).iterdir()), [])

    def test_numero_paja_inexistente_responde_404(self):
        with override_settings(SIGEDA_EXPORT_DIR=self.directorio_exportacion):
            respuesta = self.cliente.post(
                reverse("sigeda_documents:exportar"),
                {"numero_paja": "0000", "ids_documento": [1]},
                format="json",
            )

        self.assertEqual(respuesta.status_code, 404)

    def test_documento_que_no_pertenece_al_abonado_se_rechaza(self):
        otro_abonado = Abonado.objects.create(
            numero_paja="0941", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        otro_titular = Persona.objects.create(nombre="Esteban Mora Vega")
        VinculoAbonado.objects.create(
            abonado=otro_abonado,
            persona=otro_titular,
            fecha_inicio=datetime.date(2020, 1, 1),
            rol="TITULAR",
        )
        otro_resultado = self.controlador.cargar_documento(
            abonado=otro_abonado,
            tipo_documento=self.tipo_documento,
            persona=otro_titular,
            nombre_identificador=None,
            fecha_documento=datetime.date(2026, 1, 1),
            nombre_original="otro.pdf",
            contenido=PDF_MINIMO + b" otro",
            cuenta=self.cuenta,
        )

        with override_settings(SIGEDA_EXPORT_DIR=self.directorio_exportacion):
            respuesta = self.cliente.post(
                reverse("sigeda_documents:exportar"),
                {
                    "numero_paja": "0940",
                    "ids_documento": [otro_resultado.documento.id_documento],
                },
                format="json",
            )

        self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(
            RegistroBitacora.objects.filter(
                accion=AccionBitacora.EXPORTACION,
            ).exists(),
        )


@override_settings(DOCUMENT_STORAGE_ROOT=_raiz_prueba())
class ReconciliarDocumentosTests(TestCase):
    """
    D-05 (observación 1 de la retroalimentación del Plan de Pruebas,
    16/11/2026, severidad alta): una versión puede quedar con fila en
    `version_documento` pero sin archivo confirmado, si el proceso
    muere entre el commit de la transacción y que `on_commit` mueva el
    archivo de cuarentena a su ubicación definitiva. Este comando debe
    sanar eso solo al arrancar.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        shutil.rmtree(_raiz_prueba(), ignore_errors=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(_raiz_prueba(), ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.abonado = Abonado.objects.create(
            numero_paja="0412", tipo_abonado=TipoAbonado.PERSONA_FISICA,
        )
        self.titular = Persona.objects.create(
            nombre="Ana Lucía Mora Vega",
            tipo_identificacion="CEDULA_FISICA",
            identificacion="1-0000-0123",
        )
        VinculoAbonado.objects.create(
            abonado=self.abonado,
            persona=self.titular,
            fecha_inicio=datetime.date(2026, 2, 10),
            rol="TITULAR",
        )
        self.cuenta = Cuenta.objects.create(
            usuario="secretaria",
            hash_contrasena=make_password("Secretaria2026!"),
            perfil="SECRETARIA",
        )
        self.tipo_documento = TipoDocumento.objects.get(
            nombre="Certificación de registro de propiedad",
        )
        self.controlador = ControladorDocumentos()

    def _cargar_version_confirmada(self):
        with self.captureOnCommitCallbacks(execute=True):
            resultado = self.controlador.cargar_documento(
                abonado=self.abonado,
                tipo_documento=self.tipo_documento,
                persona=self.titular,
                nombre_identificador=None,
                fecha_documento=datetime.date(2026, 1, 1),
                nombre_original="certificacion.pdf",
                contenido=PDF_MINIMO,
                cuenta=self.cuenta,
            )

        return resultado.version

    def test_version_sana_no_hace_nada(self):
        from io import StringIO

        from django.core.management import call_command

        self._cargar_version_confirmada()

        salida = StringIO()
        call_command("reconciliar_documentos", stdout=salida)

        self.assertIn("nada que corregir", salida.getvalue())
        self.assertFalse(
            RegistroBitacora.objects.filter(accion=AccionBitacora.CUARENTENA).exists(),
        )

    def test_version_en_cuarentena_se_recupera_sola(self):
        """
        Simula exactamente D-05: el archivo quedó en cuarentena (el
        proceso "murió" antes de que `on_commit` lo confirmara), pero
        la fila de `version_documento` ya existe.
        """
        from io import StringIO

        from django.core.management import call_command

        version = self._cargar_version_confirmada()
        almacen = AlmacenArchivosCifrados()

        ruta_definitiva = almacen.dir_definitivo / version.ruta_archivo
        ruta_cuarentena = almacen.dir_cuarentena / version.ruta_archivo
        ruta_definitiva.rename(ruta_cuarentena)

        self.assertFalse(ruta_definitiva.exists())

        salida = StringIO()
        call_command("reconciliar_documentos", stdout=salida)

        self.assertIn("1 recuperadas, 0 perdidas", salida.getvalue())
        self.assertTrue(ruta_definitiva.exists())
        self.assertFalse(ruta_cuarentena.exists())

        registro = RegistroBitacora.objects.get(accion=AccionBitacora.CUARENTENA)
        self.assertIsNone(registro.cuenta)
        self.assertEqual(registro.origen, "SISTEMA")
        self.assertIn("recuperado", registro.elemento_afectado)

    def test_version_perdida_no_se_esconde(self):
        """El archivo no está en ningún lado: no se inventa, se deja ver."""

        from io import StringIO

        from django.core.management import call_command

        version = self._cargar_version_confirmada()
        almacen = AlmacenArchivosCifrados()
        (almacen.dir_definitivo / version.ruta_archivo).unlink()

        salida = StringIO()
        error = StringIO()

        with self.assertRaises(SystemExit) as contexto:
            call_command("reconciliar_documentos", stdout=salida, stderr=error)

        self.assertEqual(contexto.exception.code, 1)
        self.assertIn("PERDIDO", error.getvalue())

        registro = RegistroBitacora.objects.get(accion=AccionBitacora.CUARENTENA)
        self.assertIn("no encontrado", registro.elemento_afectado)
