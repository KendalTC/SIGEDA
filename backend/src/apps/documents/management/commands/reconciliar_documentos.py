"""
Observación del profesor sobre el Plan de Pruebas (D-05, severidad
alta/crítica, 16/11/2026): `cargar_documento`/`cargar_nueva_version`
(controlador.py) confirman el archivo (moverlo de cuarentena a su
ubicación definitiva) con `transaction.on_commit`, DESPUÉS de que la
fila de `version_documento` ya quedó commiteada en Postgres. Si el
proceso muere justo ahí (el contenedor se reinicia, WSL2 se cae -- algo
que esta laptop ya demostró que pasa de verdad), la fila queda viva
mientras el archivo sigue en `cuarentena/` o, en el peor caso, se
pierde. Este comando reconcilia los dos lados al arrancar (pedido
explícito de la observación 1 de la retroalimentación: "agregar un
caso de reconciliación al arrancar").

Para cada `version_documento`:
- si el archivo ya está en su lugar definitivo, no hace nada;
- si está en cuarentena, lo confirma ahora mismo (autocuración) y dice
  qué recuperó;
- si no está en ninguno de los dos lados, es una pérdida real: no la
  esconde -- la deja en el registro de salida (para journalctl/el
  arranque) y en la bitácora (CUARENTENA, ya existía en el dominio sin
  usarse en ningún lado) para que alguien la revise.

Idempotente y seguro de correr en cada arranque: si no hay nada que
reconciliar, no hace nada.
"""

from django.core.management.base import BaseCommand

from apps.bitacora.models import AccionBitacora
from apps.bitacora.servicio import registrar
from apps.documents.cifrado import AlmacenArchivosCifrados
from apps.documents.models import VersionDocumento


class Command(BaseCommand):
    help = "Reconcilia version_documento contra el almacén cifrado (cuarentena/definitivo)."

    def handle(self, *args, **options):
        almacen = AlmacenArchivosCifrados()
        sanadas = 0
        perdidas = 0

        for version in VersionDocumento.objects.select_related("documento").all():
            ruta_definitiva = almacen.dir_definitivo / version.ruta_archivo

            if ruta_definitiva.exists():
                continue

            ruta_cuarentena = almacen.dir_cuarentena / version.ruta_archivo
            elemento = (
                f"version_documento.id_documento={version.documento_id}"
                f",numero_version={version.numero_version}"
            )

            if ruta_cuarentena.exists():
                almacen.confirmar(version.ruta_archivo)
                sanadas += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"Recuperado de cuarentena: {elemento} (archivo {version.ruta_archivo})"
                    )
                )
                registrar(
                    cuenta=None,
                    accion=AccionBitacora.CUARENTENA,
                    elemento_afectado=(
                        f"{elemento}: recuperado de cuarentena al reconciliar"
                    ),
                    id_abonado=version.documento.abonado_id,
                )
            else:
                perdidas += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"PERDIDO, no está en cuarentena ni en definitivo: {elemento} "
                        f"(archivo {version.ruta_archivo}) -- revisar a mano."
                    )
                )
                registrar(
                    cuenta=None,
                    accion=AccionBitacora.CUARENTENA,
                    elemento_afectado=(
                        f"{elemento}: archivo no encontrado en cuarentena ni en "
                        "definitivo al reconciliar"
                    ),
                    id_abonado=version.documento.abonado_id,
                )

        if sanadas or perdidas:
            self.stdout.write(
                f"Reconciliación terminada: {sanadas} recuperadas, {perdidas} perdidas."
            )
        else:
            self.stdout.write(self.style.SUCCESS("Reconciliación: nada que corregir."))

        if perdidas:
            raise SystemExit(1)
