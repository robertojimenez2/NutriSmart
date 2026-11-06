# Casos aritméticos de referencia del motor — pendientes de validación clínica

**Estado:** borrador para revisión y firma del nutriólogo asesor. Estos casos
son datos sintéticos destinados únicamente a comprobar la regla de tres y la
propagación de `null`. No representan alimentos reales, recomendaciones,
límites terapéuticos ni objetivos para una persona con ERC. No usar en atención
clínica antes de su validación.

Todos los valores de entrada se expresan por 100 g y los resultados en gramos
para proteína y miligramos para minerales. Operación: `valor × peso_g / 100`;
los aportes conocidos se suman sin redondeo. Si una entrada es `null`, el
resultado numérico conserva los aportes conocidos, pero se marca incompleto;
si todos son `null`, el total queda `null`.

| Caso | Ingredientes sintéticos (nutrimento: valor/100 g; peso) | Operación manual y esperado | Incompletos |
|---|---|---|---|
| ERC-01 | A: proteína 7 g, K 100 mg, P 80 mg, Na 5 mg; 100 g. B: proteína 4 g, K 120 mg, P 40 mg, Na 20 mg; 50 g. | A = (7, 100, 80, 5). B = (2, 60, 20, 10). Total proteína **9 g**, K **160 mg**, P **100 mg**, Na **15 mg**. | Ninguno. |
| NULL-01 | A: proteína 10 g, K `null`, P 8 mg, Na 0 mg; 100 g. B: proteína 4 g, K 20 mg, P 2 mg, Na 0 mg; 50 g. | A = (10, `null`, 8, 0). B = (2, 10, 1, 0). Total proteína **12 g**, K parcial **10 mg**, P **9 mg**, Na **0 mg**. | K. |
| NULL-02 | A: proteína 0 g, K 0 mg, P `null`, Na 12 mg; 25 g. | A = (0, 0, `null`, 3). Total proteína **0 g**, K **0 mg**, P `null`, Na **3 mg**. | P. |
| NULL-03 | A: proteína 2 g, K 40 mg, P 10 mg, Na `null`; 50 g. B: proteína 0 g, K 0 mg, P 0 mg, Na 3 mg; 100 g. | A = (1, 20, 5, `null`). B = (0, 0, 0, 3). Total proteína **1 g**, K **20 mg**, P **5 mg**, Na parcial **3 mg**. | Na. |
| NULL-04 | A: proteína `null`, K 15 mg, P 5 mg, Na 2 mg; 100 g. | A = (`null`, 15, 5, 2). Total proteína `null`, K **15 mg**, P **5 mg**, Na **2 mg**. | Proteína. |
| NULL-05 | A: proteína `null`, K `null`, P `null`, Na `null`; 100 g. | Cada aporte es `null`; los cuatro totales son `null`. | Proteína, K, P y Na. |
| ZERO-01 | A: proteína 0 g, K 0 mg, P 0 mg, Na 0 mg; 100 g. B: proteína 3 g, K 0 mg, P 2 mg, Na 0 mg; 0 g. | A = (0, 0, 0, 0). B = (0, 0, 0, 0). Total **0** en los cuatro nutrimentos. | Ninguno. |
| SCALE-01 | A: proteína 8 g, K 50 mg, P 30 mg, Na 4 mg; 25 g. | (8, 50, 30, 4) × 25/100 = proteína **2 g**, K **12.5 mg**, P **7.5 mg**, Na **1 mg**. | Ninguno. |
| SUM-01 | A: proteína 2.5 g, K 1 mg, P 2 mg, Na 3 mg; 100 g. B: proteína 1.5 g, K 2 mg, P 4 mg, Na 5 mg; 100 g. | Total proteína **4 g**, K **3 mg**, P **6 mg**, Na **8 mg**. | Ninguno. |
| NULL-06 | A: proteína 2 g, K `null`, P 1 mg, Na 1 mg; 50 g. B: proteína `null`, K 0 mg, P `null`, Na 0 mg; 50 g. | A = (1, `null`, 0.5, 0.5). B = (`null`, 0, `null`, 0). Total proteína parcial **1 g**, K parcial **0 mg**, P parcial **0.5 mg**, Na **0.5 mg**. | Proteína, K y P. |

| Revisión | Nombre y cédula del asesor | Fecha | Firma |
|---|---|---|---|
| Pendiente |  |  |  |
