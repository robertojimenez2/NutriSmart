"use client";

import type { ComponentPropsWithoutRef, ReactNode } from "react";
import { useState } from "react";
import { Icono } from "./Icono";

type Comun = {
  id: string;
  etiqueta: string;
  ayuda?: string;
  error?: string;
  requerido?: boolean;
};

type Props = Comun &
  Omit<
    ComponentPropsWithoutRef<"input">,
    "id" | "className" | "required"
  > & {
    unidad?: string;
  };

export function Campo({
  id,
  etiqueta,
  ayuda,
  error,
  requerido,
  unidad,
  type,
  onChange,
  onBlur,
  onInvalid,
  ...props
}: Props) {
  const [errorNumero, setErrorNumero] = useState<string | undefined>();
  const errorVisible = error ?? errorNumero;
  const ayudaId = ayuda ? `${id}-ayuda` : undefined;
  const errorId = errorVisible ? `${id}-error` : undefined;
  const unidadId = unidad ? `${id}-unidad` : undefined;
  const descrito = [ayudaId, errorId, unidadId].filter(Boolean).join(" ");

  function validarNumero(input: HTMLInputElement): void {
    if (type !== "number") return;

    const { validity } = input;
    if (validity.badInput) {
      setErrorNumero("Ingresa un número válido.");
    } else if (validity.valueMissing) {
      setErrorNumero("Ingresa un número.");
    } else if (validity.rangeUnderflow) {
      setErrorNumero(`El valor debe ser al menos ${input.min}.`);
    } else if (validity.rangeOverflow) {
      setErrorNumero(`El valor no puede superar ${input.max}.`);
    } else if (validity.stepMismatch) {
      setErrorNumero("Ingresa un valor compatible con el incremento indicado.");
    } else if (validity.valid) {
      setErrorNumero(undefined);
    } else {
      setErrorNumero("Ingresa un número válido.");
    }
  }

  return (
    <div className="campo">
      <label className="campo__etiqueta" htmlFor={id}>
        {etiqueta}
        {requerido ? (
          <span className="campo__requerido" aria-hidden="true">
            {" "}
            *
          </span>
        ) : null}
      </label>
      <div className="campo__control">
        <input
          {...props}
          id={id}
          type={type}
          className={`entrada${unidad ? " entrada--con-unidad" : ""}`}
          required={requerido}
          aria-invalid={errorVisible ? true : undefined}
          aria-describedby={descrito || undefined}
          onChange={(evento) => {
            validarNumero(evento.currentTarget);
            onChange?.(evento);
          }}
          onBlur={(evento) => {
            validarNumero(evento.currentTarget);
            onBlur?.(evento);
          }}
          onInvalid={(evento) => {
            validarNumero(evento.currentTarget);
            onInvalid?.(evento);
          }}
        />
        {unidad ? (
          <span className="campo__unidad" id={unidadId}>
            {unidad}
          </span>
        ) : null}
      </div>
      {ayuda ? (
        <p className="campo__ayuda" id={ayudaId}>
          {ayuda}
        </p>
      ) : null}
      {errorVisible ? (
        <p className="campo__error" id={errorId}>
          <Icono nombre="peligro" tamano={16} />
          <span>{errorVisible}</span>
        </p>
      ) : null}
    </div>
  );
}

type PropsArea = Comun &
  Omit<
    ComponentPropsWithoutRef<"textarea">,
    "id" | "className" | "required"
  >;

export function CampoArea({
  id,
  etiqueta,
  ayuda,
  error,
  requerido,
  ...props
}: PropsArea) {
  const ayudaId = ayuda ? `${id}-ayuda` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const descrito = [ayudaId, errorId].filter(Boolean).join(" ");

  return (
    <div className="campo">
      <label className="campo__etiqueta" htmlFor={id}>
        {etiqueta}
        {requerido ? (
          <span className="campo__requerido" aria-hidden="true">
            {" "}
            *
          </span>
        ) : null}
      </label>
      <textarea
        {...props}
        id={id}
        className="area"
        required={requerido}
        aria-invalid={error ? true : undefined}
        aria-describedby={descrito || undefined}
      />
      {ayuda ? (
        <p className="campo__ayuda" id={ayudaId}>
          {ayuda}
        </p>
      ) : null}
      {error ? (
        <p className="campo__error" id={errorId}>
          <Icono nombre="peligro" tamano={16} />
          <span>{error}</span>
        </p>
      ) : null}
    </div>
  );
}

type Opcion = {
  valor: string;
  etiqueta: string;
  deshabilitada?: boolean;
};

type PropsSelector = Comun &
  Omit<
    ComponentPropsWithoutRef<"select">,
    "id" | "className" | "required" | "children"
  > & {
    opciones: Opcion[];
    marcador?: string;
  };

export function CampoSelector({
  id,
  etiqueta,
  ayuda,
  error,
  requerido,
  opciones,
  marcador,
  value,
  defaultValue,
  ...props
}: PropsSelector) {
  const ayudaId = ayuda ? `${id}-ayuda` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const descrito = [ayudaId, errorId].filter(Boolean).join(" ");
  const controlado = value !== undefined;

  return (
    <div className="campo">
      <label className="campo__etiqueta" htmlFor={id}>
        {etiqueta}
        {requerido ? (
          <span className="campo__requerido" aria-hidden="true">
            {" "}
            *
          </span>
        ) : null}
      </label>
      <div className="campo__control">
        <select
          {...props}
          id={id}
          className="selector"
          required={requerido}
          value={value}
          defaultValue={controlado ? undefined : (defaultValue ?? "")}
          aria-invalid={error ? true : undefined}
          aria-describedby={descrito || undefined}
        >
          {marcador ? <option value="">{marcador}</option> : null}
          {opciones.map((opcion) => (
            <option
              key={opcion.valor}
              value={opcion.valor}
              disabled={opcion.deshabilitada}
            >
              {opcion.etiqueta}
            </option>
          ))}
        </select>
        <span className="campo__chevron" aria-hidden="true" />
      </div>
      {ayuda ? (
        <p className="campo__ayuda" id={ayudaId}>
          {ayuda}
        </p>
      ) : null}
      {error ? (
        <p className="campo__error" id={errorId}>
          <Icono nombre="peligro" tamano={16} />
          <span>{error}</span>
        </p>
      ) : null}
    </div>
  );
}

type PropsCasilla = Omit<
  ComponentPropsWithoutRef<"input">,
  "id" | "className" | "type" | "required"
> & {
  id: string;
  etiqueta: ReactNode;
  descripcion?: ReactNode;
};

export function Casilla({
  id,
  etiqueta,
  descripcion,
  ...props
}: PropsCasilla) {
  const descripcionId = descripcion ? `${id}-descripcion` : undefined;

  return (
    <label className="casilla" htmlFor={id}>
      <input
        {...props}
        id={id}
        type="checkbox"
        aria-describedby={descripcionId}
      />
      <span className="casilla__texto">
        {etiqueta}
        {descripcion ? (
          <span className="casilla__descripcion" id={descripcionId}>
            {descripcion}
          </span>
        ) : null}
      </span>
    </label>
  );
}
