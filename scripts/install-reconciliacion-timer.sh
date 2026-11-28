#!/usr/bin/env bash

# Instala el timer de reconciliación de documentos de SIGEDA (D-05).
#
# Este script:
# - valida que se ejecute en Linux con systemd;
# - valida que el proyecto esté instalado en /opt/sigeda;
# - instala sigeda-reconciliacion.service y sigeda-reconciliacion.timer;
# - recarga systemd;
# - habilita el timer.
#
# Por qué existe: `cargar_documento`/`cargar_nueva_version` confirman el
# archivo (moverlo de cuarentena a su ubicación definitiva) con
# `transaction.on_commit`, después de que la fila de `version_documento`
# ya quedó commiteada. Si el proceso muere justo ahí (el daemon de Docker
# se reinicia solo dentro de WSL2, algo que esta laptop ya demostró que
# pasa), la fila queda viva mientras el archivo sigue en cuarentena.
# Este timer corre `reconciliar-documentos.sh` cada 2 minutos (mismo
# intervalo que sigeda-watchdog.timer) para autocurar eso sin
# intervención manual.

set -Eeuo pipefail

SERVICE_NAME="sigeda-reconciliacion.service"
TIMER_NAME="sigeda-reconciliacion.timer"
PROJECT_DIR="/opt/sigeda"

SOURCE_SERVICE_FILE="${PROJECT_DIR}/infra/systemd/${SERVICE_NAME}"
SOURCE_TIMER_FILE="${PROJECT_DIR}/infra/systemd/${TIMER_NAME}"

TARGET_SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}"
TARGET_TIMER_FILE="/etc/systemd/system/${TIMER_NAME}"

log_info() {
    printf '[INFO] %s\n' "$*"
}

log_ok() {
    printf '[OK] %s\n' "$*"
}

log_error() {
    printf '[ERROR] %s\n' "$*" >&2
}

die() {
    log_error "$*"
    exit 1
}

require_root() {
    if [[ "${EUID}" -ne 0 ]]; then
        die "Este script debe ejecutarse con sudo."
    fi
}

require_linux_systemd() {
    if [[ "$(uname -s)" != "Linux" ]]; then
        die "systemd solo se instala en Linux."
    fi

    if ! command -v systemctl >/dev/null 2>&1; then
        die "No se encontró systemctl. Este sistema no parece usar systemd."
    fi

    if [[ ! -d /run/systemd/system ]]; then
        die "systemd no parece estar activo en este sistema."
    fi
}

require_project_layout() {
    if [[ ! -d "${PROJECT_DIR}" ]]; then
        die "No existe ${PROJECT_DIR}. Instale primero el release productivo."
    fi

    if [[ ! -f "${SOURCE_SERVICE_FILE}" ]]; then
        die "No existe la unidad systemd: ${SOURCE_SERVICE_FILE}"
    fi

    if [[ ! -f "${SOURCE_TIMER_FILE}" ]]; then
        die "No existe la unidad systemd: ${SOURCE_TIMER_FILE}"
    fi

    if [[ ! -x "${PROJECT_DIR}/scripts/reconciliar-documentos.sh" ]]; then
        die "No existe o no es ejecutable: ${PROJECT_DIR}/scripts/reconciliar-documentos.sh"
    fi
}

install_units() {
    log_info "Instalando ${SERVICE_NAME} y ${TIMER_NAME}..."

    install -m 0644 "${SOURCE_SERVICE_FILE}" "${TARGET_SERVICE_FILE}"
    install -m 0644 "${SOURCE_TIMER_FILE}" "${TARGET_TIMER_FILE}"

    systemctl daemon-reload
    systemctl enable --now "${TIMER_NAME}"

    log_ok "Timer instalado y habilitado: ${TIMER_NAME}"
}

main() {
    require_root
    require_linux_systemd
    require_project_layout
    install_units

    log_info "El timer quedó habilitado e iniciado."
    log_info "Para ver próximas ejecuciones:"
    log_info "  systemctl list-timers ${TIMER_NAME} --no-pager"
}

main "$@"
