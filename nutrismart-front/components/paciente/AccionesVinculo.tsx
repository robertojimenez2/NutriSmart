"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { Aviso, Boton } from "@/components/ui";
import { apiCliente } from "@/lib/api/cliente";
import { mensajeDeError } from "@/lib/api/errores";

export function AceptarVinculo({
  avisoVersion,
  nutriologo,
}: {
  avisoVersion: string;
  nutriologo: string;
}) {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [privacidad, setPrivacidad] = useState(false);
  const [sensibles, setSensibles] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function aceptar() {
    if (enviando) return;
    setEnviando(true);
    setError(null);
    try {
      await apiCliente("/api/v1/pacientes/me/vinculo/aceptar", {
        method: "POST",
        body: JSON.stringify({
          aviso_version: avisoVersion,
          acepto_aviso_privacidad: true,
          consiento_datos_sensibles: true,
        }),
      });
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="formulario">
      <p className="t-pequeno">
        Al aceptar, autorizas que <strong>{nutriologo}</strong> consulte y
        registre tus datos clínicos para tu atención nutrimental.
      </p>
      <label className="campo campo--casilla">
        <input type="checkbox" checked={privacidad} onChange={(e) => setPrivacidad(e.target.checked)} />
        <span>He leído y acepto el aviso de privacidad vigente.</span>
      </label>
      <label className="campo campo--casilla">
        <input type="checkbox" checked={sensibles} onChange={(e) => setSensibles(e.target.checked)} />
        <span>Consiento el tratamiento de mis datos personales sensibles de salud.</span>
      </label>
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos aceptar el vínculo">{error}</Aviso>
        </div>
      ) : null}
      <div className="formulario__acciones">
        <Boton cargando={enviando} disabled={!privacidad || !sensibles} onClick={aceptar}>
          Aceptar vínculo y aviso
        </Boton>
      </div>
    </div>
  );
}

export function RevocarVinculo() {
  const router = useRouter();
  const aviso = useRef<HTMLDivElement>(null);
  const [confirmar, setConfirmar] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function revocar() {
    setEnviando(true);
    setError(null);
    try {
      await apiCliente("/api/v1/pacientes/me/vinculo/revocar", { method: "POST" });
      router.refresh();
    } catch (fallo) {
      setError(mensajeDeError(fallo));
      aviso.current?.focus();
      setEnviando(false);
    }
  }

  if (!confirmar) {
    return (
      <Boton variante="peligro" onClick={() => setConfirmar(true)}>
        Revocar vínculo
      </Boton>
    );
  }

  return (
    <div className="formulario">
      <Aviso tono="advertencia" titulo="Confirma la revocación">
        Tu nutriólogo dejará de tener acceso a tus datos clínicos. Esta acción
        no borra tu cuenta.
      </Aviso>
      {error ? (
        <div ref={aviso} tabIndex={-1}>
          <Aviso tono="peligro" titulo="No pudimos revocar">{error}</Aviso>
        </div>
      ) : null}
      <div className="formulario__acciones">
        <Boton variante="peligro" cargando={enviando} onClick={revocar}>
          Sí, revocar
        </Boton>
        <Boton variante="terciario" onClick={() => setConfirmar(false)}>Cancelar</Boton>
      </div>
    </div>
  );
}
