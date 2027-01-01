# Configurar la identidad visual de un taller

Estado: **guía de uso del candidato de desarrollo**. No acredita una instalación,
un piloto ni el white label completo. Se refiere a las opciones presentes en
`3e48b8073ca40be1ccb33c3dea7951d218d3bd15`; vuelve a contrastarlas con el candidato
que se va a instalar.

## Preparar la configuración antes de cambiar nada

La persona responsable del taller elige un nombre visible, una de las paletas
disponibles y, si lo desea, un logo PNG o JPEG que tenga derecho a usar. Conserva
el original fuera del repositorio; no guardes contraseñas, datos de clientes,
identificadores de instalaciones reales ni imágenes de marca privadas en Git.
Para un ensayo usa una instalación aislada con datos ficticios (por ejemplo,
«Taller Ejemplo»), no una copia de la base del taller.

El servidor debe estar preparado mediante la
[guía de operación local](2026-10-14-local-runtime.md) y el protocolo de admisión
aplicable. No uses el editor para activar el protocolo, conceder permisos ni
recuperar una instalación. Una persona con `branding.read` puede revisar el
perfil; `branding.write` permite escribirlo en el alcance concedido. Son
permisos independientes y explícitos. Si no aparecen las acciones esperadas,
consulta a quien administre la instalación; no amplíes permisos a ciegas.

## Marca compartida por ubicación

1. Desde la vista autenticada, entra en **Personalización** y sigue
   **Consultar o editar la marca del taller**.
2. Verifica el acceso con conexión si se solicita. Selecciona la ubicación
   correcta y pulsa **Cargar marca y revisar versión**. No asumas que la
   organización o una segunda ubicación comparten este perfil.
3. Revisa el nombre y la versión actual. Cambia **Nombre visible del taller**
   y **Paleta compartida**. El nombre visible no modifica la razón social ni
   documentación histórica. La paleta es una opción de catálogo, no CSS libre.
4. Adjunta un PNG o JPEG de hasta 2 MiB con **Archivo para logo compartido**.
   La imagen se prepara como PNG canónico de hasta 512 × 512 px y 256 KiB; no se admiten SVG,
   URL remotas ni animaciones. Revisa la vista previa antes de guardar. Si el
   sistema indica que el archivo anterior no está disponible, elige expresamente
   reemplazarlo o quitarlo; no interpretes esa advertencia como una baja voluntaria.
5. Pulsa **Guardar marca compartida** con conexión. Si el servidor rechaza una
   versión desactualizada, carga el perfil otra vez y decide qué cambios conservar.
   Si la respuesta no puede confirmarse, no supongas éxito ni reenvíes
   automáticamente. Es posible **Descartar cambios de marca** antes de guardar.
6. Comprueba el resultado desde otra sesión autorizada de la misma ubicación,
   después de actualizar o reconectarla. No se promete difusión instantánea.

## Apariencia propia de cada usuario y dispositivo

En **Personalización**, la sección **Mi apariencia** permite elegir la estructura
(Banco de trabajo, Plano técnico, Ritmo modular o Turno nocturno), esquema visible
y densidad. Cada persona conserva su preferencia en su dispositivo, independiente
de la identidad compartida de la ubicación.

- **Usar colores del taller** vuelve a heredar la paleta compartida. Una paleta
  personal ya guardada puede prevalecer sobre ésta.
- **Usar logo del taller** hereda el logo; **Quitar logo de mi vista** lo oculta
  únicamente en la vista personal; **Usar logo en mi vista** aplica una imagen
  local, sin publicarla al taller.
- **Restablecer mi apariencia** restablece los ajustes propios, no el perfil
  compartido ni los datos operativos.
- **Actualizar marca compartida** consulta el perfil de nuevo. Si aparece
  **Volver a consultar la marca**, sigue esa recuperación. No borres IndexedDB
  para corregir una marca ausente.

## Ensayo de entrega con datos ficticios

Selecciona con la persona responsable una única actividad representativa.
Recepción y seguimiento de una orden son candidatos; existencia de una vista
de inventario no significa que todo el flujo de compras/ventas o inventario
offline esté implementado.

| Comprobación              | Evidencia que debe observarse                                                                                                                                   |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Marca compartida          | Nombre, paleta y logo correctos en dos sesiones con herencia; ubicación distinta sin cambio.                                                                    |
| Preferencias individuales | Una sesión conserva tema, paleta y logo propios; al volver a heredar, adopta la identidad compartida.                                                           |
| Autorización              | Una sesión de sólo lectura no puede guardar; una ubicación fuera del alcance no permite leer ni guardar.                                                        |
| Conflicto                 | Un borrador con versión anterior se rechaza sin sobrescribir la edición más reciente.                                                                           |
| Sin conexión              | En una sesión ya admitida, la copia compartida verificada se distingue de la referencia; al reconectar se puede actualizar.                                     |
| Flujo elegido             | El mismo registro ficticio conserva identidad, estado y asociaciones tras recarga y sincronización; no cambia por el tema.                                      |
| Accesibilidad             | Interacciones con teclado y foco visible, contraste, reflujo en pantalla estrecha, texto legible y controles táctiles en el equipo real cuando esté autorizado. |
| Recuperación              | Nueva generación PostgreSQL + recursos de marca restaurada en destino aislado; mismo perfil y bytes del logo además de estado operativo.                        |

No marques una fila como cumplida por observar otra. Registra candidato exacto
(SHA), origen, conjunto ficticio, dispositivos, fecha, resultado esperado y
observado, capturas sin datos personales y cualquier bloqueo. La
[recuperación de PostgreSQL y logos](2026-10-14-branding-recovery.md) exige un
respaldo complementario para los bytes de logo; el dump PostgreSQL por sí solo
no los contiene. Una revisión visual no prueba restauración ni recuperación
de las colas de cada navegador.

## Alcance del white label

La [especificación de branding compartido](../02-technical-architecture/2026-10-14-shared-workshop-branding.md)
y la [matriz de cobertura de producto](../10-spec-development/2026-11-02-product-description-alignment.md)
distinguen lo existente de lo pendiente: dominio/contacto, branding en portal,
documentos y mensajes, feature flags generales e importación/exportación de un
perfil reutilizable no quedan completados mediante esta guía (FR-WL-001–006).
Define las necesidades concretas del taller antes de comprometer esos alcances;
no crees un fork de código o una paleta nueva sólo para aplicar identidad a una
ubicación cuando las opciones existentes resultan suficientes.
