# Árbol de diagnóstico (el primer problema del embudo manda)

1. **Pocas impresiones** (< 0,5× la mediana)
   → YouTube no lo está mostrando. Causas habituales: tema con poca demanda, o un CTR o retención iniciales bajos que frenaron la distribución.
   → Acción: revisar la elección del tema (youtube-research) y el CTR y la retención de las primeras 48 h.
2. **CTR bajo** (< 0,7× la mediana) con impresiones normales
   → El empaquetado no convence.
   → Acción: probar otra miniatura o título con "Probar y comparar"; revisar la legibilidad a 168×94 px.
3. **Retención baja** (avg_pct_viewed < 0,8× la mediana)
   - Caída fuerte en los primeros 30 s → el gancho no cumple la promesa o tarda en arrancar.
   - Valles a mitad → segmentos sin bucle abierto; cruzar con el storyboard.
   - Abandono antes del final → el cierre se anuncia demasiado pronto ("para terminar…").
4. **CTR alto y retención baja** → promesa rota. **Prioridad máxima:** ajustar el empaquetado a lo que el vídeo cumple.
5. **Todo bien y pocos suscriptores** (subs_per_1k < 0,7× la mediana)
   → El vídeo gusta, pero no comunica la identidad del canal. Acción: reforzar la serie, mencionar el siguiente caso y cuidar la coherencia visual.
6. **Destacado** (≥1,5× la mediana en retención o en suscriptores por cada mil vistas)
   → Analizar qué tuvo de distinto (tema, tipo de fallo, gancho, duración) y formularlo como hipótesis para replicar.
