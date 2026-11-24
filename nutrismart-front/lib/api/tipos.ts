import type { components, paths } from "@/types/api";

export type RutaApi = keyof paths;

export type Usuario = components["schemas"]["UsuarioRespuesta"];
export type TokenRespuesta = components["schemas"]["TokenRespuesta"];
export type LoginRequest = components["schemas"]["LoginRequest"];
export type RegistroNutriologoRequest =
  components["schemas"]["RegistroNutriologoRequest"];
export type RegistroPacienteRequest =
  components["schemas"]["RegistroPacienteRequest"];
export type MensajeRegistroRespuesta =
  components["schemas"]["MensajeRegistroRespuesta"];
export type MensajeRecuperacionRespuesta =
  components["schemas"]["MensajeRecuperacionRespuesta"];
export type RecuperarContrasenaRequest =
  components["schemas"]["RecuperarContrasenaRequest"];
export type RestablecerContrasenaRequest =
  components["schemas"]["RestablecerContrasenaRequest"];
export type CambioContrasenaRequest =
  components["schemas"]["CambioContrasenaRequest"];
export type NutriologoAdmin = components["schemas"]["NutriologoRespuesta"];
export type NutriologoPerfil = components["schemas"]["NutriologoRespuesta"];
export type SolicitudCambio = components["schemas"]["SolicitudCambioRespuesta"];
export type Paciente = components["schemas"]["PacienteRespuesta"];
export type PaginaNutriologos =
  components["schemas"]["Page_NutriologoRespuesta_"];
export type PaginaSolicitudesCambio =
  components["schemas"]["Page_SolicitudCambioRespuesta_"];
export type PaginaPacientes =
  components["schemas"]["Page_PacienteRespuesta_"];
export type Menu = components["schemas"]["MenuRespuesta"];
export type MenuGenerar = components["schemas"]["MenuGenerar"];
export type MenuGenerado = components["schemas"]["MenuGeneradoRespuesta"];
export type ComidaObjetivoMenu =
  components["schemas"]["ComidaObjetivoMenu"];
export type Alimento = components["schemas"]["AlimentoRespuesta"];
export type Analito = components["schemas"]["AnalitoRespuesta"];
export type Antropometria = components["schemas"]["AntropometriaRespuesta"];
export type Laboratorio = components["schemas"]["LaboratorioResumenRespuesta"];
export type Evolucion = components["schemas"]["EvolucionRespuesta"];
export type LaboratorioDetalle = components["schemas"]["LaboratorioRespuesta"];
export type Invitacion = components["schemas"]["InvitacionRespuesta"];
export type InvitacionValidada = components["schemas"]["InvitacionValidada"];
export type Vinculo = components["schemas"]["VinculoRespuesta"];
export type AvisoPrivacidad = components["schemas"]["AvisoPrivacidadRespuesta"];
export type Consentimiento = components["schemas"]["ConsentimientoRespuesta"];
export type MenuPaciente = components["schemas"]["MenuPacienteRespuesta"];
export type AsignacionMenu = components["schemas"]["AsignacionMenuRespuesta"];
export type ComidaGuardada =
  components["schemas"]["ComidaGuardadaRespuesta"];
export type RestriccionPaciente =
  components["schemas"]["RestriccionRespuesta"];
export type RestriccionCrear = components["schemas"]["RestriccionCrear"];
export type RestriccionActualizar =
  components["schemas"]["RestriccionActualizar"];
export type EvaluacionRestricciones =
  components["schemas"]["EvaluacionRestricciones"];
export type Nutrimento = components["schemas"]["Nutrimento"];
export type Importacion = components["schemas"]["ImportacionRespuesta"];
export type ErrorImportacion =
  components["schemas"]["ErrorImportacionRespuesta"];
export type PaginaImportaciones =
  components["schemas"]["Page_ImportacionRespuesta_"];
export type Conversacion = components["schemas"]["ConversacionRespuesta"];
export type ConversacionResumen =
  components["schemas"]["ConversacionResumen"];
export type PaginaConversaciones =
  components["schemas"]["Page_ConversacionResumen_"];
export type EnvioMensaje = components["schemas"]["EnvioMensajeRespuesta"];
export type Propuesta = components["schemas"]["PropuestaRespuesta"];
export type PropuestaResumen = components["schemas"]["PropuestaResumen"];
export type PaginaPropuestas =
  components["schemas"]["Page_PropuestaResumen_"];
export type MemoriaAsistente = components["schemas"]["MemoriaRespuesta"];
export type PaginaMemoria = components["schemas"]["Page_MemoriaRespuesta_"];
export type EstadoPropuesta =
  | "pendiente"
  | "procesando"
  | "aceptada"
  | "rechazada";
export type MenuCrear = components["schemas"]["MenuCrear"];

export type Pagina<T> = {
  items: T[];
  total: number;
  page: number;
  size: number;
};

export type RespuestaLogin = {
  usuario: Usuario;
  destino: string;
};
