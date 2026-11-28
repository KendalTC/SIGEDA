#!/usr/bin/env bash

# D-05 (observación 1 de la retroalimentación del Plan de Pruebas,
# 16/11/2026, severidad alta): una versión de documento puede quedar
# con fila en la base pero sin archivo confirmado si el proceso muere
# entre el commit de la transacción y que se mueva el archivo de
# cuarentena a su ubicación definitiva (ver
# apps/documents/management/commands/reconciliar_documentos.py). Este
# script lo corre dentro del contenedor ya arriba, para autocurar eso
# justo después de cada arranque (y cada vez que el vigilante
# reconcilia servicios, por si el corte pasó mientras SIGEDA ya estaba
# arriba).
#
# A propósito, separado de start.sh (que documenta explícitamente que
# no modifica la base de datos): esto sí puede escribir en la bitácora
# y mover archivos.

set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# shellcheck source=lib/common.sh
source "${SCRIPT_DIR}/lib/common.sh"

readonly SCRIPT_DIR

log_info "Reconciliando documentos (cuarentena vs. definitivo)..."

compose exec -T backend python src/manage.py reconciliar_documentos
