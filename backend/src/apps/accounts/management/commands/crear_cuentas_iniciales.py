"""
RF-01/RF-20: crea las dos cuentas reales de SIGEDA (secretaria y
administracion) en una instalacion de produccion limpia, con las
contrasenas que reciba por argumento (provision-golden-image.sh las
genera al azar, igual que para el superusuario de Django). A
diferencia de `seed_sigeda_demo` (datos ficticios para pruebas, nunca
para produccion real), este comando no crea ningun abonado ni persona:
solo las dos cuentas.

Las deja con `es_contrasena_temporal=True`: la primera vez que
cualquiera de las dos inicie sesion, la propia aplicacion la obliga a
pasar por "Cree su contrasena" (RF-20, ya construido) antes de
continuar -- mas seguro que solo pedirlo por texto, como hace el
superusuario generico de Django.

Idempotente: si una cuenta ya existe, no se toca (ni se pisa su
contrasena ya entregada).
"""

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import Cuenta, PerfilCuenta


class Command(BaseCommand):
    help = "Crea las cuentas reales 'secretaria' y 'administracion' (sin datos de prueba)."

    def add_arguments(self, parser):
        parser.add_argument("--secretaria-password", required=True)
        parser.add_argument("--administracion-password", required=True)

    def handle(self, *args, **options):
        cuentas = [
            ("secretaria", PerfilCuenta.SECRETARIA, options["secretaria_password"]),
            ("administracion", PerfilCuenta.ADMINISTRADORA, options["administracion_password"]),
        ]

        for usuario, perfil, contrasena in cuentas:
            if not contrasena:
                raise CommandError(f"Falta la contraseña para '{usuario}'.")

            _, creada = Cuenta.objects.get_or_create(
                usuario=usuario,
                defaults={
                    "hash_contrasena": make_password(contrasena),
                    "perfil": perfil,
                    "es_contrasena_temporal": True,
                },
            )

            if creada:
                self.stdout.write(self.style.SUCCESS(f"Cuenta '{usuario}' creada."))
            else:
                self.stdout.write(f"Cuenta '{usuario}' ya existía; no se tocó.")
