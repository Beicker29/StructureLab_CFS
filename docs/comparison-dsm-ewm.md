# DSM frente a EWM en el catálogo

Resistencia de cada perfil de `Sections.xlsx` por los dos métodos de S100-24. No es una validación: el repo calcula
los dos. Lo genera `tests/contrast/dsm_ewm.py`; no se edita a mano.

Material: ASTM A653 SS Grade 50 Class 1. Cb = 1, giro impedido, Lm = Lcrd (DC-12), Lx = Ly = Lz = L.

- **Local:** Pnℓ o Mnℓ por EWM entre el mismo valor por DSM.
- **Diseño:** φPn o φMn por EWM entre DSM. El distorsional (E4, F4) y φ son iguales en los dos métodos, así que la diferencia se
  reduce donde gobierna el distorsional.
- **Gobierna:** número de perfiles por disposición que da el menor valor.

Lectura:

- **Compresión, EWM ≥ DSM (salvo diferencias de décimas de %), más cuanto más esbelta es el alma.** El DSM usa el menor Pcrℓ de
  las placas (2.3.2) y con él penaliza toda la sección; el EWM reduce solo el ancho del elemento esbelto. El Pcrℓ analítico no
  cuenta la restricción entre alma y ala, así que el DSM con franjas finitas (M8) dará valores mayores.
- **Flexión, EWM < DSM en los perfiles robustos.** El DSM de 2024 incluye la reserva inelástica (Mp); el EWM se queda en My,
  porque F2.1.1 y F3.1.1 no se aplican (M7-2).

Razones EWM/DSM: mínima / media / máxima. *Perfil* es el de la mayor razón de diseño.

| Comprobación | L (mm) | Hoja | n | Local | Diseño | Perfil | Gobierna DSM | Gobierna EWM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Compresión | 300 | PHR-C | 35 | 1,00 / 1,19 / 1,51 | 1,00 / 1,12 / 1,29 | PHR C203x67x19-1.5 | E3 29, E4 6 | E3 2, E4 33 |
| Flexión x | 300 | PHR-C | 35 | 0,87 / 0,99 / 1,27 | 0,96 / 1,00 / 1,13 | PHR C305x80x25-1.5 | F3 3, F4 32 | F2 1, F3 2, F4 32 |
| Compresión | 300 | PHR-Z | 23 | 1,06 / 1,23 / 1,50 | 1,00 / 1,05 / 1,20 | PHR Z160x60x20-1.5 | E3 12, E4 11 | E4 23 |
| Flexión x | 300 | PHR-Z | 23 | 0,91 / 1,02 / 1,26 | 1,00 / 1,00 / 1,05 | PHR Z305x80x25-1.5 | F3 1, F4 22 | F4 23 |
| Compresión | 300 | PAG-C | 41 | 1,00 / 1,20 / 1,51 | 1,00 / 1,14 / 1,40 | PAG C160x60x20-1.2 | E3 35, E4 6 | E3 4, E4 37 |
| Flexión x | 300 | PAG-C | 41 | 0,87 / 1,00 / 1,27 | 0,96 / 1,00 / 1,13 | PAG C305x80x25-1.5 | F3 3, F4 38 | F2 1, F3 2, F4 38 |
| Compresión | 300 | PAG-Z | 26 | 1,06 / 1,25 / 1,50 | 1,00 / 1,07 / 1,28 | PAG Z160x60x20-1.2 | E3 15, E4 11 | E4 26 |
| Flexión x | 300 | PAG-Z | 26 | 0,91 / 1,03 / 1,26 | 1,00 / 1,00 / 1,05 | PAG Z305x80x25-1.5 | F3 1, F4 25 | F4 26 |
| Compresión | 2000 | PHR-C | 35 | 1,00 / 1,15 / 1,54 | 1,00 / 1,15 / 1,54 | PHR C305x80x25-1.5 | E2 7, E3 28 | E2 6, E3 29 |
| Flexión x | 2000 | PHR-C | 35 | 0,84 / 0,96 / 1,23 | 0,91 / 0,99 / 1,13 | PHR C305x80x25-1.5 | F2 15, F3 8, F4 12 | F2 5, F3 16, F4 14 |
| Compresión | 2000 | PHR-Z | 23 | 1,00 / 1,20 / 1,52 | 1,00 / 1,18 / 1,52 | PHR Z305x80x25-1.5 | E3 23 | E3 20, E4 3 |
| Flexión x | 2000 | PHR-Z | 23 | 0,87 / 0,99 / 1,22 | 0,96 / 1,00 / 1,08 | PHR Z305x80x25-1.5 | F2 5, F3 4, F4 14 | F2 3, F3 5, F4 15 |
| Compresión | 2000 | PAG-C | 41 | 1,00 / 1,16 / 1,54 | 1,00 / 1,16 / 1,54 | PAG C305x80x25-1.5 | E2 7, E3 34 | E2 6, E3 35 |
| Flexión x | 2000 | PAG-C | 41 | 0,84 / 0,97 / 1,23 | 0,91 / 0,99 / 1,13 | PAG C305x80x25-1.5 | F2 16, F3 11, F4 14 | F2 5, F3 19, F4 17 |
| Compresión | 2000 | PAG-Z | 26 | 1,00 / 1,22 / 1,52 | 1,00 / 1,21 / 1,52 | PAG Z305x80x25-1.5 | E3 26 | E3 23, E4 3 |
| Flexión x | 2000 | PAG-Z | 26 | 0,87 / 1,00 / 1,22 | 0,96 / 1,00 / 1,08 | PAG Z305x80x25-1.5 | F2 5, F3 5, F4 16 | F2 3, F3 5, F4 18 |
