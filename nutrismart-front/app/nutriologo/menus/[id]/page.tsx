import { ConstructorMenu } from "@/components/nutriologo/ConstructorMenu";
import { apiServidor } from "@/lib/api/servidor";
import type { Menu, Paciente, Pagina } from "@/lib/api/tipos";

export default async function MenuDetallePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const [menu, pacientes] = await Promise.all([
    apiServidor<Menu>(`/api/v1/menus/${id}` as never),
    apiServidor<Pagina<Paciente>>("/api/v1/pacientes?size=100" as never),
  ]);

  return (
    <ConstructorMenu
      menuInicial={menu}
      pacientes={pacientes.items.filter(
        (paciente) => paciente.estado_vinculo === "activo",
      )}
    />
  );
}
