/**
 * "Últimos expedientes abiertos" de PAN-02 Inicio: no existe ningún
 * registro de "consulta" en la bitácora (RF-15 solo registra cambios:
 * CREACION, MODIFICACION, ANULACION...; abrir un expediente no es un
 * cambio), así que esto se guarda en `localStorage`, por cuenta, igual
 * que `sesion-storage.ts` guarda la sesión. Es una comodidad de este
 * navegador, no un dato del servidor: no se comparte entre Secretaría y
 * Administración ni entre equipos.
 */

const CLAVE_BASE = "sigeda_expedientes_recientes";
const MAXIMO = 5;

export type ExpedienteReciente = {
  numeroPaja: string;
  titular: string;
  sector: string | null;
  abiertoEn: string;
};

function clave(usuario: string): string {
  return `${CLAVE_BASE}:${usuario}`;
}

export function registrarExpedienteReciente(
  usuario: string,
  entrada: Omit<ExpedienteReciente, "abiertoEn">,
): void {
  try {
    const actuales = leerExpedientesRecientes(usuario);
    const sinDuplicado = actuales.filter((e) => e.numeroPaja !== entrada.numeroPaja);
    const nuevos: ExpedienteReciente[] = [
      { ...entrada, abiertoEn: new Date().toISOString() },
      ...sinDuplicado,
    ].slice(0, MAXIMO);

    window.localStorage.setItem(clave(usuario), JSON.stringify(nuevos));
  } catch {
    // Sin almacenamiento disponible (ej. navegación privada): no es
    // crítico, "Últimos expedientes" simplemente queda vacío.
  }
}

export function leerExpedientesRecientes(usuario: string): ExpedienteReciente[] {
  try {
    const bruto = window.localStorage.getItem(clave(usuario));
    return bruto ? (JSON.parse(bruto) as ExpedienteReciente[]) : [];
  } catch {
    return [];
  }
}
