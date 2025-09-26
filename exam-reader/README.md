# Exam Reader

Sistema automático de lectura de hojas de respuestas de exámenes de opción múltiple.

## 🚀 Instalación rápida

```bash
# Clonar o descargar el proyecto
cd exam-reader

# Instalar dependencias
pip install -r requirements.txt

# Verificar instalación
python main.py --help
```

## 💡 Uso básico

### Procesar una imagen
```bash
python main.py --image input/scanned_exams/examen1.jpg
```

### Procesar múltiples imágenes
```bash
python main.py --batch input/scanned_exams/
```

### Con clave de respuestas
```bash
python main.py --image examen.jpg --answer-key answer_keys/exam_key_v1.json
```

### Modo debug (guardar imágenes de procesamiento)
```bash
python main.py --image examen.jpg --debug
```

## 📁 Estructura del proyecto

```
exam-reader/
├── 📁 input/                    # Imágenes de entrada
├── 📁 output/                   # Resultados generados
├── 📁 src/                      # Código fuente
├── 📁 templates/                # Plantillas y configuraciones
├── 📁 answer_keys/              # Claves de respuestas
├── main.py                      # Punto de entrada principal
├── config.yaml                  # Configuración principal
└── requirements.txt             # Dependencias
```

## 🔧 Configuración

Edita `config.yaml` para ajustar:
- Umbrales de detección de círculos
- Configuración de imagen
- Directorios de entrada y salida
- Parámetros de calidad

## 📊 Resultados

El sistema genera:
- **JSON individual**: Resultado detallado por examen
- **Resumen batch**: Estadísticas de procesamiento en lote
- **CSV export**: Datos tabulares para análisis
- **Imágenes debug**: Visualización de detecciones (modo debug)

## 🆘 Solución de problemas

### Círculos no detectados
- Aumentar resolución de escaneo (min 300 DPI)
- Verificar que los círculos estén claramente marcados
- Ajustar `circle_threshold` en config.yaml

### Múltiples marcas detectadas
- Mejorar calidad de escaneo
- Ajustar `adaptive_threshold_C` en configuración

### Errores de perspectiva
- Escanear hojas bien alineadas
- Verificar que los bordes de la hoja sean visibles

## 📞 Soporte

Para problemas o mejoras, revisa los logs en `exam_reader.log`