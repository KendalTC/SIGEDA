"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { obtenerRespaldos } from "@/features/sigeda/api";
import { useSigedaAuth } from "@/features/sigeda/auth-context";
import {
  leerExpedientesRecientes,
  type ExpedienteReciente,
} from "@/features/sigeda/expedientes-recientes";
import { calcularResumen, formatearFechaHora } from "@/features/sigeda/respaldos-estado";
import { perfilDisplay } from "@/features/sigeda/types";

const CLASE_BOTON_PRIMARIO =
  "motion-scale inline-flex min-h-11 w-fit items-center justify-center gap-2 rounded-[var(--radius-md)] px-4 text-sm font-semibold bg-primary text-white shadow-sm hover:bg-primary-hover active:bg-[var(--color-primary-active)]";
const CLASE_BOTON_SECUNDARIO =
  "motion-scale inline-flex min-h-11 w-fit items-center justify-center gap-2 rounded-[var(--radius-md)] px-4 text-sm font-semibold border border-border bg-surface text-foreground shadow-sm hover:bg-surface-muted";

function saludo(): string {
  const hora = new Date().getHours();
  if (hora < 12) return "Buenos días";
  if (hora < 19) return "Buenas tardes";
  return "Buenas noches";
}

function fechaDeHoy(): string {
  // Intl pone el día de la semana en minúscula ("miércoles"); se
  // capitaliza para que se vea igual que en el prototipo ("Miércoles
  // 04/11/2026"), y la fecha queda en dd/mm/aaaa (CLAUDE.md sección 2).
  const formateada = new Intl.DateTimeFormat("es-CR", {
    weekday: "long",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date());

  return formateada.charAt(0).toUpperCase() + formateada.slice(1);
}

type AvisoRespaldo = { texto: string; tono: "warning" | "danger" };

/**
 * PAN-02 Inicio: único enlace global del mapa de navegación del
 * prototipo (`pantallas.json`, sección NAV) que nunca se había
 * construido. Contenido fiel a `SCREENS["PAN-02"]` del prototipo
 * navegable, salvo el panel "Avance de la digitalización" (pedido
 * explícito de Kendal del 28/11/2026: no es tan importante).
 */
export default function InicioPage() {
  const router = useRouter();
  const { sesion, cargando: cargandoSesion } = useSigedaAuth();
  const [aviso, setAviso] = useState<AvisoRespaldo | null>(null);
  const [recientes, setRecientes] = useState<ExpedienteReciente[]>([]);

  useEffect(() => {
    if (cargandoSesion) return;

    if (!sesion) {
      router.push("/sigeda/login");
      return;
    }

    setRecientes(leerExpedientesRecientes(sesion.cuenta.usuario));
  }, [cargandoSesion, sesion, router]);

  useEffect(() => {
    if (!sesion) return;

    let cancelado = false;

    obtenerRespaldos(sesion.token)
      .then((respuesta) => {
        if (cancelado) return;

        const { estadoGlobal, ultimoIntento } = calcularResumen(
          respuesta.respaldos,
          respuesta.resumen,
        );

        if (!ultimoIntento) return;

        if (estadoGlobal === "fallido") {
          setAviso({
            texto:
              `El respaldo de hoy a las ${formatearFechaHora(ultimoIntento.fecha_hora).slice(-5)} ` +
              "falló: la copia en el disco externo no coincide con el original.",
            tono: "danger",
          });
        } else if (estadoGlobal === "pendiente") {
          setAviso({
            texto:
              "El disco externo no está conectado. El respaldo automático de " +
              `${formatearFechaHora(ultimoIntento.fecha_hora)} quedó pendiente.`,
            tono: "warning",
          });
        }
      })
      .catch(() => {
        // Si el respaldo todavía no responde, Inicio no se rompe por
        // eso; la insignia de la barra lateral ya informa el estado.
      });

    return () => {
      cancelado = true;
    };
  }, [sesion]);

  if (!sesion) return null;

  return (
    <main className="mx-auto flex max-w-7xl flex-col gap-6 p-8">
      <div>
        <h1>{saludo()}</h1>
        <p className="text-[var(--color-text-muted)]">
          {fechaDeHoy()} · Sesión de {perfilDisplay(sesion.cuenta.perfil)} · ¿Qué
          necesita hacer?
        </p>
      </div>

      {aviso ? (
        <div
          role={aviso.tono === "danger" ? "alert" : "status"}
          className={[
            "rounded-[var(--radius-md)] border px-4 py-3",
            aviso.tono === "danger"
              ? "border-[var(--color-danger)] bg-[var(--color-danger-soft)] text-[var(--color-danger)]"
              : "border-[var(--color-warning)] bg-[var(--color-warning-soft)] text-[var(--color-warning)]",
          ].join(" ")}
        >
          <p className="font-semibold">{aviso.texto}</p>
          <p>
            <Link href="/sigeda/respaldos" className="underline">
              Ir a respaldos
            </Link>
          </p>
        </div>
      ) : null}

      <div className="grid gap-4 md:grid-cols-3">
        <div className="flex flex-col gap-3 rounded-[var(--radius-lg)] border border-[var(--color-border)] p-6 shadow-[var(--shadow-sm)]">
          <h2 className="mt-0">Buscar un expediente</h2>
          <p className="text-sm text-[var(--color-text-muted)]">
            Por número de paja, nombre del titular, identificación o sector.
          </p>
          {/* `globals.css` define `a { color: inherit; }` sin capa, que le
          gana a `text-white` de Tailwind (que sí vive en una capa) pase
          lo que pase con la especificidad — color inline, no se puede
          arreglar solo con clases. */}
          <Link
            href="/sigeda/buscar"
            className={CLASE_BOTON_PRIMARIO}
            style={{ color: "white" }}
          >
            Buscar expediente
          </Link>
        </div>

        <div className="flex flex-col gap-3 rounded-[var(--radius-lg)] border border-[var(--color-border)] p-6 shadow-[var(--shadow-sm)]">
          <h2 className="mt-0">Cargar un documento</h2>
          <p className="text-sm text-[var(--color-text-muted)]">
            Primero se abre el expediente del abonado; ahí está el botón
            «Cargar documento».
          </p>
          <Link href="/sigeda/buscar" className={CLASE_BOTON_SECUNDARIO}>
            Elegir expediente
          </Link>
        </div>

        <div className="flex flex-col gap-3 rounded-[var(--radius-lg)] border border-[var(--color-border)] p-6 shadow-[var(--shadow-sm)]">
          <h2 className="mt-0">Registrar un abonado</h2>
          <p className="text-sm text-[var(--color-text-muted)]">
            Número de paja, tipo, titular y sector.
          </p>
          <Link href="/sigeda/abonados/nuevo" className={CLASE_BOTON_SECUNDARIO}>
            Nuevo abonado
          </Link>
        </div>
      </div>

      <div className="rounded-[var(--radius-lg)] border border-[var(--color-border)] p-6 shadow-[var(--shadow-sm)]">
        <h2 className="mt-0">Últimos expedientes abiertos</h2>
        {recientes.length === 0 ? (
          <p className="text-sm text-[var(--color-text-muted)]">
            Todavía no abrió ningún expediente en este navegador.
          </p>
        ) : (
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Últimos expedientes abiertos</caption>
            <thead>
              <tr className="border-b border-[var(--color-border)] text-[var(--color-text-muted)]">
                <th scope="col" className="py-2 font-semibold">
                  Paja
                </th>
                <th scope="col" className="py-2 font-semibold">
                  Titular vigente
                </th>
                <th scope="col" className="py-2 font-semibold">
                  Sector
                </th>
                <th scope="col" className="py-2">
                  <span className="sr-only">Acciones</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {recientes.map((expediente) => (
                <tr
                  key={expediente.numeroPaja}
                  className="border-b border-[var(--color-border)] last:border-0"
                >
                  <td className="py-2">{expediente.numeroPaja}</td>
                  <td className="py-2">{expediente.titular}</td>
                  <td className="py-2">{expediente.sector ?? "—"}</td>
                  <td className="py-2">
                    <Link
                      href={`/sigeda/expedientes/${expediente.numeroPaja}`}
                      className="text-[var(--color-primary)] underline"
                    >
                      Abrir{" "}
                      <span className="sr-only">
                        expediente {expediente.numeroPaja}
                      </span>
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </main>
  );
}
