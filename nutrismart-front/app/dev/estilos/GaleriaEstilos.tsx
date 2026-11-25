"use client";

import { useState } from "react";
import {
  Aviso,
  BarraNutrimento,
  Boton,
  Campo,
  CampoArea,
  CampoSelector,
  Casilla,
  Dialogo,
  Esqueleto,
  EstadoVacio,
  Icono,
  InsigniaEstado,
  Pestanas,
  TablaPaginada,
  ValorNutrimental,
  useToasts,
  type Columna,
  type EstadoInsignia,
} from "@/components/ui";

type PacienteDemo = {
  id: string;
  nombre: string;
  edad: number;
  ultimo: string;
  estado: EstadoInsignia;
};

const pacientes: PacienteDemo[] = [
  {
    id: "p1",
    nombre: "Ana Gómez",
    edad: 34,
    ultimo: "12 oct 2026",
    estado: "activo",
  },
  {
    id: "p2",
    nombre: "Luis Ramírez",
    edad: 58,
    ultimo: "09 oct 2026",
    estado: "activo",
  },
  {
    id: "p3",
    nombre: "María Fernanda Torres",
    edad: 41,
    ultimo: "07 oct 2026",
    estado: "pendiente",
  },
  {
    id: "p4",
    nombre: "José Antonio Hernández",
    edad: 66,
    ultimo: "02 oct 2026",
    estado: "activo",
  },
  {
    id: "p5",
    nombre: "Sofía Castillo",
    edad: 29,
    ultimo: "28 sep 2026",
    estado: "activo",
  },
  {
    id: "p6",
    nombre: "Diego Morales",
    edad: 47,
    ultimo: "24 sep 2026",
    estado: "activo",
  },
  {
    id: "p7",
    nombre: "Valentina Ruiz",
    edad: 38,
    ultimo: "19 sep 2026",
    estado: "pendiente",
  },
  {
    id: "p8",
    nombre: "Roberto Sánchez",
    edad: 52,
    ultimo: "15 sep 2026",
    estado: "activo",
  },
];

const tamanoPagina = 3;

const columnas: Columna<PacienteDemo>[] = [
  {
    clave: "nombre",
    titulo: "Paciente",
    render: (fila) => <strong>{fila.nombre}</strong>,
  },
  {
    clave: "edad",
    titulo: "Edad",
    alinear: "derecha",
    render: (fila) => `${fila.edad} años`,
  },
  {
    clave: "ultimo",
    titulo: "Último registro",
    render: (fila) => fila.ultimo,
  },
  {
    clave: "estado",
    titulo: "Vínculo",
    render: (fila) => <InsigniaEstado estado={fila.estado} />,
  },
];

const colores = [
  ["Papel de etiqueta", "--papel", "#e7ebf1"],
  ["Tinta", "--tinta", "#262b35"],
  ["Grafito", "--grafito", "#5b6474"],
  ["Sello", "--sello", "#b3261e"],
  ["Yema", "--yema", "#8a5a00"],
  ["Verde dato", "--verde", "#2c6a4c"],
  ["Acento", "--acento", "#2f6f5c"],
  ["Éxito", "--exito", "#2c6a4c"],
  ["Advertencia", "--advertencia", "#8a5a00"],
  ["Peligro", "--peligro", "#8c1d17"],
  ["Información", "--info", "#2b5d87"],
] as const;

export function GaleriaEstilos() {
  const [pagina, setPagina] = useState(1);
  const [dialogoAbierto, setDialogoAbierto] = useState(false);
  const { mostrarToast } = useToasts();

  const inicio = (pagina - 1) * tamanoPagina;
  const filas = pacientes.slice(inicio, inicio + tamanoPagina);

  return (
    <main className="dev">
      <header className="dev__cabecera">
        <p className="dev__marca">NutriSmart</p>
        <h1 className="t-display dev__titulo">Sistema de estilos</h1>
        <p className="dev__nota">
          Dirección “Etiqueta y báscula”. Página de desarrollo para revisar
          tokens, tipografía y componentes con sus estados. No se publica en
          producción.
        </p>
      </header>

      <section className="dev__seccion" aria-labelledby="tipografia">
        <h2 id="tipografia">Tipografía</h2>
        <p>
          Archivo para la interfaz del nutriólogo y del administrador. Atkinson
          Hyperlegible para la zona del paciente. Cifras tabulares en todo dato
          numérico.
        </p>
        <div className="dev__tipos">
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">display 48/52</span>
            <p className="t-display">
              El menú se calcula mientras lo construyes.
            </p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">h1 30/36</span>
            <p className="t-h1">Pacientes vinculados</p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">h2 22/28</span>
            <p className="t-h2">Antropometría</p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">h3 17/24</span>
            <p className="t-h3">Desayuno, día 1</p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">cuerpo 16/26</span>
            <p>
              Los valores sin dato se muestran como “Sin dato”, nunca como cero.
              Cada cifra conserva su unidad y su fuente.
            </p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">pequeño 14/20</span>
            <p className="t-pequeno">
              Fuente: USDA FoodData Central, SR Legacy, 2018.
            </p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">micro 12/16</span>
            <p className="t-micro">Unidad: mg. Base: 100 g.</p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">cifras tabulares</span>
            <p className="num">
              1,842 kcal&nbsp;&nbsp;&nbsp;62.4 g&nbsp;&nbsp;&nbsp;820 mg
            </p>
          </div>
          <div className="dev__tipo">
            <span className="dev__tipo-etiqueta">paciente 18/30</span>
            <p className="fuente-paciente">
              Hola, Ana. Tu siguiente comida es el desayuno.
            </p>
          </div>
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="color">
        <h2 id="color">Color y tokens</h2>
        <p>
          El color nunca es el único portador de significado. Los estados llevan
          icono y texto. El rojo se reserva para foco, cálculo vivo, datos
          críticos y acciones irreversibles.
        </p>
        <div className="dev__swatches">
          {colores.map(([nombre, token, hex]) => (
            <div className="dev__swatch" key={token}>
              <div
                className="dev__swatch-color"
                style={{ background: `var(${token})` }}
              />
              <p className="dev__swatch-nombre">{nombre}</p>
              <p className="dev__swatch-hex">
                {token}, {hex}
              </p>
            </div>
          ))}
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="botones">
        <h2 id="botones">Botones</h2>
        <p>
          Una acción primaria por vista. El nombre de la acción se conserva en el
          resultado.
        </p>
        <div className="dev__muestra">
          <div className="dev__fila">
            <Boton>Calcular menú</Boton>
            <Boton variante="secundario">Guardar cambios</Boton>
            <Boton variante="terciario">Cancelar</Boton>
            <Boton variante="peligro">Revocar acceso</Boton>
            <Boton disabled>Asignar menú</Boton>
            <Boton cargando>Calculando</Boton>
          </div>
          <p className="dev__caption">
            “Asignar menú” se desactiva mientras el cálculo esté desactualizado.
          </p>
        </div>
        <div className="dev__muestra" style={{ marginTop: "16px" }}>
          <div className="dev__fila">
            <Boton tamano="pequeno">Pequeño</Boton>
            <Boton>Mediano</Boton>
            <Boton tamano="grande">Grande</Boton>
            <Boton variante="secundario" anchoCompleto>
              Ancho completo
            </Boton>
          </div>
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="campos">
        <h2 id="campos">Campos y formularios</h2>
        <p>
          Etiqueta visible siempre. La ayuda y el error se asocian al campo. Las
          unidades van junto al valor y las casillas de consentimiento empiezan
          sin marcar.
        </p>
        <div className="dev__grid">
          <div className="dev__pila">
            <Campo
              id="demo-nombre"
              etiqueta="Nombre del paciente"
              defaultValue="Ana Gómez"
              ayuda="Como aparece en su identificación oficial."
            />
            <Campo
              id="demo-correo"
              etiqueta="Correo electrónico"
              type="email"
              autoComplete="email"
              defaultValue="ana.gomez@ejemplo.mx"
              ayuda="Lo usamos para enviarle la invitación."
            />
            <Campo
              id="demo-peso"
              etiqueta="Peso"
              type="number"
              inputMode="decimal"
              step="0.1"
              defaultValue="68.4"
              unidad="kg"
            />
            <Campo
              id="demo-fecha"
              etiqueta="Fecha de nacimiento"
              type="date"
              ayuda="Necesaria para verificar que la persona es mayor de edad."
            />
          </div>
          <div className="dev__pila">
            <Campo
              id="demo-error"
              etiqueta="Potasio"
              type="number"
              inputMode="decimal"
              step="0.1"
              defaultValue="12.5"
              unidad="mg/dL"
              error="Este valor está fuera del rango posible. Revisa la unidad (mg/dL)."
            />
            <CampoSelector
              id="demo-grupo"
              etiqueta="Grupo de alimento"
              marcador="Elige un grupo"
              opciones={[
                { valor: "verduras", etiqueta: "Verduras" },
                { valor: "frutas", etiqueta: "Frutas" },
                { valor: "cereales", etiqueta: "Cereales sin grasa" },
                { valor: "lacteos", etiqueta: "Lácteos" },
              ]}
              ayuda="Filtra el catálogo por grupo SMAE."
            />
            <CampoArea
              id="demo-notas"
              etiqueta="Notas del registro"
              rows={3}
              placeholder="Observaciones de la consulta"
            />
          </div>
        </div>
        <div className="dev__muestra" style={{ marginTop: "16px" }}>
          <Casilla
            id="demo-consentimiento"
            etiqueta="He leído el aviso de privacidad y acepto vincular mi expediente con mi profesional de nutrición."
            descripcion="Puedes revocar este consentimiento cuando quieras. Los menús ya entregados se conservan."
          />
          <Casilla
            id="demo-casilla-marcada"
            etiqueta="Ejemplo de casilla marcada"
            descripcion="Se usa la misma pieza, sin estilos distintos por contexto."
            defaultChecked
          />
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="avisos">
        <h2 id="avisos">Avisos e insignias</h2>
        <p>
          Los estados combinan color, texto e icono. El aviso de apoyo a la
          decisión aparece completo donde se calcula y en el pie, no repetido en
          cada pantalla.
        </p>
        <div className="dev__grid">
          <div className="dev__pila">
            <Aviso tono="clinico" titulo="Apoyo a la decisión clínica">
              Los cálculos son una herramienta de apoyo. La responsabilidad
              clínica es del nutriólogo.
            </Aviso>
            <Aviso tono="advertencia" titulo="Cálculo desactualizado">
              El menú cambió después de calcularse. Recalcula antes de asignarlo.
            </Aviso>
            <Aviso tono="peligro" titulo="La sesión venció">
              Inicia sesión de nuevo. Tu borrador se conserva.
            </Aviso>
            <Aviso tono="exito" titulo="Menú asignado">
              Ana verá una copia fija desde el 27 de octubre.
            </Aviso>
            <Aviso tono="info" titulo="Total incompleto">
              Dos alimentos no tienen dato de potasio. El total se marca como
              incompleto.
            </Aviso>
          </div>
          <div className="dev__muestra">
            <h3>Insignias de estado</h3>
            <div className="dev__fila">
              <InsigniaEstado estado="activo" />
              <InsigniaEstado estado="pendiente" />
              <InsigniaEstado estado="rechazado" />
              <InsigniaEstado estado="suspendido" />
              <InsigniaEstado estado="revocado" />
              <InsigniaEstado estado="borrador" />
              <InsigniaEstado estado="calculado" />
              <InsigniaEstado estado="archivado" />
              <InsigniaEstado estado="incompleto" />
            </div>
            <p className="dev__caption">
              “Total incompleto” usa borde discontinuo además del color.
            </p>
          </div>
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="valores">
        <h2 id="valores">Valores y barras</h2>
        <p>
          Cero se muestra como cero. La ausencia de dato se muestra “Sin dato”
          con trama. Las barras reciben la proporción de quien las usa; no
          representan metas ni límites clínicos.
        </p>
        <div className="dev__grid">
          <div className="dev__muestra">
            <h3>Valores</h3>
            <div className="dev__pila">
              <ValorNutrimental valor={1842} unidad="kcal" grande />
              <ValorNutrimental valor={62.4} unidad="g" decimales={1} />
              <ValorNutrimental valor={0} unidad="mg" />
              <ValorNutrimental valor={null} unidad="mg" />
              <ValorNutrimental
                valor={820}
                unidad="mg"
                fuente="USDA SR Legacy"
              />
            </div>
          </div>
          <div className="dev__muestra">
            <h3>Barras de participación</h3>
            <div className="dev__pila">
              <BarraNutrimento
                etiqueta="Proteína"
                valor={62.4}
                unidad="g"
                fraccion={0.14}
                decimales={1}
              />
              <BarraNutrimento
                etiqueta="Lípidos"
                valor={54.1}
                unidad="g"
                fraccion={0.26}
                decimales={1}
              />
              <BarraNutrimento
                etiqueta="Hidratos de carbono"
                valor={248.7}
                unidad="g"
                fraccion={0.6}
                decimales={1}
              />
              <BarraNutrimento
                etiqueta="Potasio"
                valor={null}
                unidad="mg"
                fraccion={null}
              />
            </div>
          </div>
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="panel">
        <h2 id="panel">Panel nutrimental</h2>
        <p>
          El elemento memorable: una etiqueta viva, no una tarjeta con gráficas.
          Los críticos van después de los macronutrientes y el total incompleto
          tiene forma propia.
        </p>
        <div className="dev__split">
          <div className="etiqueta etiqueta--incompleta">
            <header className="etiqueta__cabecera">
              <div>
                <p className="etiqueta__titulo">Etiqueta nutrimental</p>
                <p className="etiqueta__sub">Cálculo en vivo</p>
              </div>
              <InsigniaEstado estado="incompleto" />
            </header>

            <section className="etiqueta__grupo">
              <h3 className="grupo-etiqueta">Macronutrientes</h3>
              <div className="nutriente">
                <span className="nutriente__nombre">Energía</span>
                <ValorNutrimental valor={1842} unidad="kcal" grande />
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Proteína</span>
                <ValorNutrimental valor={62.4} unidad="g" decimales={1} />
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Lípidos</span>
                <ValorNutrimental valor={54.1} unidad="g" decimales={1} />
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Hidratos de carbono</span>
                <ValorNutrimental valor={248.7} unidad="g" decimales={1} />
              </div>
            </section>

            <section className="etiqueta__grupo">
              <h3 className="grupo-etiqueta">Críticos</h3>
              <div className="nutriente">
                <span className="nutriente__nombre">Potasio</span>
                <ValorNutrimental valor={null} unidad="mg" />
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Fósforo</span>
                <ValorNutrimental valor={820} unidad="mg" />
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Sodio</span>
                <ValorNutrimental valor={1410} unidad="mg" />
              </div>
            </section>

            <section className="etiqueta__grupo">
              <h3 className="grupo-etiqueta">Lípidos</h3>
              <div className="nutriente">
                <span className="nutriente__nombre">Saturados</span>
                <ValorNutrimental valor={18.2} unidad="g" decimales={1} />
              </div>
              <div className="nutriente">
                <span className="nutriente__nombre">Colesterol</span>
                <ValorNutrimental valor={210} unidad="mg" />
              </div>
            </section>

            <footer className="etiqueta__pie">
              <p className="etiqueta__incompleto">
                <Icono nombre="advertencia" tamano={16} />
                <span>Total incompleto, faltan 2 alimentos</span>
              </p>
              <p className="etiqueta__fuente">
                Fuente: USDA FoodData Central, SR Legacy, 2018.
              </p>
              <p className="etiqueta__apoyo">
                Apoyo a la decisión clínica. La responsabilidad es del
                nutriólogo.
              </p>
            </footer>
          </div>

          <div className="dev__panel-explicacion">
            <p>
              <strong>Una regla pesada.</strong> La etiqueta se separa por peso
              de línea, no por sombras ni tarjetas anidadas.
            </p>
            <p>
              <strong>Críticos primero, después del macro.</strong> Potasio,
              fósforo y sodio se leen sin desplazarse. El resto queda agrupado y
              colapsable en la pantalla real.
            </p>
            <p>
              <strong>Sin dato no es cero.</strong> La trama y el texto lo
              distinguen. Si un total crítico depende de un dato ausente, la
              regla superior se vuelve discontinua y se indica cuántos alimentos
              faltan.
            </p>
            <p>
              <strong>Unidades y fuente siempre visibles.</strong> El pie nombra
              el dataset y la versión que entrega la API.
            </p>
          </div>
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="pestanas">
        <h2 id="pestanas">Pestañas</h2>
        <p>
          Navegación con flechas, Inicio y Fin. El panel activo conserva el foco
          y la pestaña seleccionada se marca con una regla de acento. En
          pantallas angostas la barra pasa a dos columnas y la activa se rellena
          con tinta.
        </p>
        <div className="dev__muestra">
          <Pestanas
            etiqueta="Secciones del paciente"
            pestanas={[
              {
                id: "datos",
                etiqueta: "Datos",
                contenido: (
                  <p>
                    Ana Gómez, 34 años. Vínculo activo desde el 12 de marzo de
                    2026.
                  </p>
                ),
              },
              {
                id: "antropometria",
                etiqueta: "Antropometría",
                contenido: (
                  <p>
                    Último registro: 68.4 kg, 168 cm, IMC 24.1. El IMC lo
                    calcula el backend.
                  </p>
                ),
              },
              {
                id: "laboratorios",
                etiqueta: "Laboratorios",
                contenido: (
                  <p>
                    Sin estudios registrados. Al capturar uno, aparecerá en la
                    tabla cronológica.
                  </p>
                ),
              },
              {
                id: "menus",
                etiqueta: "Menús",
                contenido: (
                  <p>
                    Un menú asignado, vigente del 27 de octubre al 2 de
                    noviembre.
                  </p>
                ),
              },
            ]}
          />
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="tabla">
        <h2 id="tabla">Tabla paginada</h2>
        <p>
          Encabezado fijo, búsqueda y orden en la vista real. Los controles
          conservan su tamaño táctil y el estado de carga tiene la forma de la
          tabla.
        </p>
        <div className="dev__tabla-demo">
          <TablaPaginada
            etiqueta="Pacientes vinculados"
            columnas={columnas}
            filas={filas}
            total={pacientes.length}
            pagina={pagina}
            tamano={tamanoPagina}
            obtenerClave={(fila) => fila.id}
            onCambiarPagina={setPagina}
          />
        </div>
        <div className="dev__muestra" style={{ marginTop: "24px" }}>
          <h3>Estado de carga</h3>
          <TablaPaginada
            etiqueta="Pacientes cargando"
            columnas={columnas}
            filas={[]}
            total={0}
            pagina={1}
            tamano={tamanoPagina}
            obtenerClave={(fila) => fila.id}
            onCambiarPagina={() => undefined}
            cargando
          />
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="estados">
        <h2 id="estados">Esqueletos y estados vacíos</h2>
        <div className="dev__grid">
          <div className="dev__muestra">
            <h3>Esqueleto con la forma del contenido</h3>
            <div className="dev__esqueletos">
              <Esqueleto forma="titulo" ancho="45%" />
              <Esqueleto forma="texto" ancho="100%" />
              <Esqueleto forma="texto" ancho="92%" />
              <Esqueleto forma="texto" ancho="78%" />
              <Esqueleto forma="fila" ancho="100%" />
              <Esqueleto forma="fila" ancho="100%" />
              <Esqueleto forma="fila" ancho="100%" />
            </div>
          </div>
          <div className="dev__muestra">
            <h3>Estado vacío que invita a actuar</h3>
            <EstadoVacio
              titulo="Aún no tienes pacientes"
              descripcion="Invita al primero con su correo. Recibirá un enlace para crear su cuenta y aceptar el vínculo."
              accion={<Boton>Invitar paciente</Boton>}
            />
          </div>
        </div>
      </section>

      <section className="dev__seccion" aria-labelledby="interacciones">
        <h2 id="interacciones">Diálogo y toasts</h2>
        <p>
          Las acciones irreversibles describen la consecuencia concreta. Los
          avisos temporales confirman el resultado de una acción, sin tapar el
          contexto.
        </p>
        <div className="dev__muestra">
          <div className="dev__fila">
            <Boton variante="peligro" onClick={() => setDialogoAbierto(true)}>
              Revocar acceso
            </Boton>
            <Boton
              variante="secundario"
              onClick={() =>
                mostrarToast({
                  tono: "exito",
                  titulo: "Menú asignado",
                  descripcion:
                    "Ana verá una copia fija del menú desde el 27 de octubre.",
                })
              }
            >
              Mostrar confirmación
            </Boton>
            <Boton
              variante="secundario"
              onClick={() =>
                mostrarToast({
                  tono: "advertencia",
                  titulo: "Cálculo desactualizado",
                  descripcion: "Recalcula el menú antes de asignarlo.",
                })
              }
            >
              Mostrar advertencia
            </Boton>
          </div>
        </div>
      </section>

      <Dialogo
        abierto={dialogoAbierto}
        onCerrar={() => setDialogoAbierto(false)}
        titulo="Revocar acceso de tu profesional de nutrición"
        descripcion="Tu profesional de nutrición dejará de ver tus datos clínicos y no podrá asignarte menús nuevos."
        acciones={
          <>
            <Boton
              variante="secundario"
              onClick={() => setDialogoAbierto(false)}
            >
              Cancelar
            </Boton>
            <Boton
              variante="peligro"
              onClick={() => {
                setDialogoAbierto(false);
                mostrarToast({
                  tono: "exito",
                  titulo: "Acceso revocado",
                  descripcion:
                    "Los menús que ya te entregó siguen disponibles.",
                });
              }}
            >
              Revocar acceso
            </Boton>
          </>
        }
      >
        <p>
          Los menús que ya te entregó seguirán disponibles. Si quieres volver a
          vincularte, necesitarás una invitación nueva.
        </p>
      </Dialogo>

      <footer className="dev__seccion">
        <p className="t-pequeno" style={{ color: "var(--texto-suave)" }}>
          NutriSmart, sistema de estilos. Página de desarrollo, no indexar.
        </p>
      </footer>
    </main>
  );
}
