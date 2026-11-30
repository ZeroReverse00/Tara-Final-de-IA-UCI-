"""Módulo 3: búsqueda y optimización de la inversión eléctrica.

Se implementa un algoritmo genético desde cero para repartir un presupuesto
limitado entre los 16 territorios cubanos.

  * Cromosoma: vector entero de longitud 16; cada gen indica unidades de
    inversión en múltiplos de ``PASO`` (50 unidades convencionales).
  * Reparación: respeta mínimo por territorio y límite máximo global.
  * Fitness: cobertura ponderada por prioridad difusa y por demanda residencial,
    menos penalización por inversión en territorios de baja prioridad y por
    presupuesto no ejecutado.
  * Selección por torneo, cruce uniforme, mutación entera y elitismo.

Se compara con una asignación voraz (greedy) como línea de base.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .config import GA, MAX_GEN, MIN_GEN, PASO, PRESUPUESTO, SEMILLA


class AlgoritmoGeneticoInversion:
    """AG para asignación presupuestaria territorial."""

    def __init__(self, semilla: int = SEMILLA):
        self.tamano_poblacion = GA["tamano_poblacion"]
        self.generaciones = GA["generaciones"]
        self.prob_cruce = GA["prob_cruce"]
        self.prob_mutacion = GA["prob_mutacion"]
        self.tamano_torneo = GA["tamano_torneo"]
        self.n_elitas = GA["n_elitas"]
        self.rng = np.random.default_rng(semilla)
        self.max_total = PRESUPUESTO // PASO
        self._cache: dict[tuple[int, ...], float] = {}
        self.n_evaluaciones = 0

        self.provincias: list[str] = []
        self.prioridades = np.zeros(0)
        self.pesos = np.zeros(0)
        self.n = 0

    def _preparar(self, tabla: pd.DataFrame, prioridades: list[float]) -> None:
        self.provincias = [str(p) for p in tabla["provincia"]]
        self.n = len(self.provincias)
        self.prioridades = np.clip(np.asarray(prioridades, dtype=float), 0.05, 1.0)
        demanda = np.asarray(tabla["consumo_residencial_gwh"], dtype=float)
        self.pesos = np.sqrt(demanda / demanda.mean())

    # ------------------------------------------------------------------
    # Reparación de restricciones
    # ------------------------------------------------------------------
    def reparar(self, genes: np.ndarray) -> np.ndarray:
        """Ajusta el cromosoma para cumplir mínimos, máximos y presupuesto."""
        genotipo = np.clip(np.rint(genes).astype(int), MIN_GEN, MAX_GEN)
        orden_asc = np.argsort(self.prioridades)
        orden_desc = orden_asc[::-1]

        while genotipo.sum() > self.max_total:
            candidatos = [i for i in orden_asc if genotipo[i] > MIN_GEN]
            if not candidatos:
                break
            genotipo[candidatos[0]] -= 1

        while genotipo.sum() < self.max_total:
            candidatos = [i for i in orden_desc if genotipo[i] < MAX_GEN]
            if not candidatos:
                break
            genotipo[candidatos[0]] += 1

        return genotipo

    # ------------------------------------------------------------------
    # Aptitud
    # ------------------------------------------------------------------
    def fitness(self, genes: np.ndarray) -> float:
        clave = tuple(int(v) for v in genes)
        if clave in self._cache:
            return self._cache[clave]

        asignacion = np.asarray(clave, dtype=float) * PASO
        escala = 40.0 + 160.0 * self.prioridades
        cobertura = 1.0 - np.exp(-asignacion / escala)
        beneficio = float(np.sum(self.prioridades * self.pesos * cobertura))

        usado = asignacion.sum()
        ejecutado = usado / PRESUPUESTO
        desperdicio = 0.05 * (1.0 - ejecutado)
        baja_prioridad = float(
            np.sum((1.0 - self.prioridades) * self.pesos * asignacion / PRESUPUESTO)
        )
        valor = beneficio - desperdicio - 0.10 * baja_prioridad
        self._cache[clave] = round(valor, 6)
        self.n_evaluaciones += 1
        return self._cache[clave]

    # ------------------------------------------------------------------
    # Operadores genéticos
    # ------------------------------------------------------------------
    def _poblacion_inicial(self) -> list[np.ndarray]:
        base = np.full(self.n, MIN_GEN, dtype=int)
        poblacion = []
        for _ in range(self.tamano_poblacion):
            individuo = base.copy()
            for _ in range(self.max_total - self.n):
                individuo[int(self.rng.integers(self.n))] += 1
            individuo = self.reparar(individuo)
            # Ensure at least one gene is mutated from the uniform baseline.
            if np.all(individuo == base):
                individuo[int(self.rng.integers(self.n))] += 1
                individuo = self.reparar(individuo)
            poblacion.append(individuo)
        return poblacion

    def _seleccion(self, poblacion, aptitudes) -> np.ndarray:
        participantes = self.rng.choice(
            len(poblacion), size=self.tamano_torneo, replace=False
        )
        return poblacion[max(participantes, key=lambda i: aptitudes[i])].copy()

    def _cruce(self, padre, madre) -> tuple[np.ndarray, np.ndarray]:
        if self.rng.random() >= self.prob_cruce:
            return padre.copy(), madre.copy()
        mascara = self.rng.random(self.n) < 0.5
        h1 = np.where(mascara, padre, madre).astype(int)
        h2 = np.where(mascara, madre, padre).astype(int)
        return h1, h2

    def _mutacion(self, individuo: np.ndarray) -> np.ndarray:
        mutado = individuo.copy()
        for i in range(self.n):
            if self.rng.random() < self.prob_mutacion:
                mutado[i] += int(self.rng.choice([-2, -1, 1, 2]))
        return self.reparar(mutado)

    # ------------------------------------------------------------------
    # Línea de base voraz
    # ------------------------------------------------------------------
    def asignacion_voraz(self) -> dict[str, int]:
        genes = np.full(self.n, MIN_GEN, dtype=int)
        orden = np.argsort(-self.prioridades)
        restante = self.max_total - int(genes.sum())
        while restante > 0:
            progreso = False
            for i in orden:
                if restante == 0:
                    break
                if genes[i] < MAX_GEN:
                    genes[i] += 1
                    restante -= 1
                    progreso = True
            if not progreso:
                break
        genes = self.reparar(genes)
        return {p: int(g * PASO) for p, g in zip(self.provincias, genes)}

    # ------------------------------------------------------------------
    # Ciclo evolutivo
    # ------------------------------------------------------------------
    def ejecutar(self, tabla: pd.DataFrame, prioridades: list[float]) -> dict:
        self._preparar(tabla, prioridades)
        self._cache.clear()
        self.n_evaluaciones = 0

        poblacion = self._poblacion_inicial()
        mejor = None
        mejor_fitness = -np.inf
        historial = []

        for generacion in range(1, self.generaciones + 1):
            aptitudes = [self.fitness(ind) for ind in poblacion]
            idx = int(np.argmax(aptitudes))
            if aptitudes[idx] > mejor_fitness:
                mejor_fitness = float(aptitudes[idx])
                mejor = poblacion[idx].copy()

            historial.append(
                {
                    "generacion": generacion,
                    "mejor_fitness": round(mejor_fitness, 6),
                    "fitness_medio": round(float(np.mean(aptitudes)), 6),
                }
            )

            orden = np.argsort(aptitudes)[::-1]
            nueva = [poblacion[i].copy() for i in orden[: self.n_elitas]]
            while len(nueva) < self.tamano_poblacion:
                padre = self._seleccion(poblacion, aptitudes)
                madre = self._seleccion(poblacion, aptitudes)
                h1, h2 = self._cruce(padre, madre)
                nueva.append(self._mutacion(h1))
                if len(nueva) < self.tamano_poblacion:
                    nueva.append(self._mutacion(h2))
            poblacion = nueva

        genes = mejor if mejor is not None else poblacion[0]
        genes = self.reparar(genes)
        asignacion = {p: int(g * PASO) for p, g in zip(self.provincias, genes)}
        voraz = self.asignacion_voraz()
        genes_voraz = np.array([v // PASO for v in voraz.values()], dtype=int)

        return {
            "asignacion": asignacion,
            "presupuesto": PRESUPUESTO,
            "presupuesto_usado": int(sum(asignacion.values())),
            "fitness": round(float(self.fitness(genes)), 6),
            "fitness_voraz": round(float(self.fitness(genes_voraz)), 6),
            "asignacion_voraz": voraz,
            "mejora_porcentual": round(
                100 * (self.fitness(genes) - self.fitness(genes_voraz))
                / max(abs(self.fitness(genes_voraz)), 1e-9),
                2,
            ),
            "cobertura": {
                p: round(
                    1 - math.exp(-asignacion[p] / (40 + 160 * self.prioridades[i])), 4
                )
                for i, p in enumerate(self.provincias)
            },
            "historial": historial,
            "n_evaluaciones": self.n_evaluaciones,
            "parametros": {
                **GA,
                "presupuesto": PRESUPUESTO,
                "paso": PASO,
                "min_gen": MIN_GEN,
                "max_gen": MAX_GEN,
            },
        }
