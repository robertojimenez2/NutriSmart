export class ErrorApi extends Error {
  readonly estado: number;
  readonly detalle: string;
  readonly reintentarEn: number | null;

  constructor(estado: number, detalle: string, reintentarEn: number | null = null) {
    super(detalle);
    this.name = "ErrorApi";
    this.estado = estado;
    this.detalle = detalle;
    this.reintentarEn = reintentarEn;
  }

  static async desdeRespuesta(respuesta: Response): Promise<ErrorApi> {
    let detalle = "";
    const tipo = respuesta.headers.get("content-type") ?? "";
    if (tipo.includes("application/json")) {
      const cuerpo = (await respuesta.json().catch(() => null)) as
        | { detail?: unknown }
        | null;
      if (typeof cuerpo?.detail === "string") {
        detalle = cuerpo.detail;
      } else if (Array.isArray(cuerpo?.detail)) {
        const primero = cuerpo.detail[0] as { msg?: unknown } | undefined;
        if (typeof primero?.msg === "string") detalle = primero.msg;
      }
    }

    const encabezado = respuesta.headers.get("retry-after");
    const segundos = encabezado ? Number.parseInt(encabezado, 10) : NaN;
    return new ErrorApi(
      respuesta.status,
      detalle,
      Number.isFinite(segundos) && segundos > 0 ? segundos : null,
    );
  }
}

export function esErrorApi(error: unknown): error is ErrorApi {
  return error instanceof ErrorApi;
}

export function mensajeDeError(error: unknown): string {
  if (!esErrorApi(error)) {
    return "No pudimos completar la operación. Inténtalo de nuevo.";
  }

  if (error.estado === 0) {
    return "El servidor puede estar despertando. Espera hasta un minuto y vuelve a intentar.";
  }
  if (error.estado === 401) {
    return error.detalle || "Tu sesión expiró. Vuelve a iniciar sesión.";
  }
  if (error.estado === 403) {
    return error.detalle || "No tienes permiso para realizar esta acción.";
  }
  if (error.estado === 404) {
    return error.detalle || "No encontramos lo que buscas.";
  }
  if (error.estado === 429) {
    const espera = error.reintentarEn;
    return espera
      ? `Demasiados intentos. Espera ${espera} segundos antes de volver a intentar.`
      : "Demasiados intentos. Espera un momento antes de volver a intentar.";
  }
  if (error.estado === 503) {
    return error.detalle || "El servicio no está disponible en este momento.";
  }
  if (error.estado === 422) {
    return error.detalle || "Revisa los datos e inténtalo de nuevo.";
  }
  return error.detalle || "No pudimos completar la operación. Inténtalo de nuevo.";
}
