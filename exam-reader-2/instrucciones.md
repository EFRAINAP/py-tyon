# 📝 Exam Reader - Lector de Hojas de Respuestas

Desarrollar una aplicación que lea hojas de respuestas de exámenes (tipo múltiple opción con bolitas marcadas) y genere resultados en formato JSON.

## 🎯 Objetivos del Proyecto

- Automatizar la corrección de exámenes de opción múltiple
- Detectar marcas en círculos/bolitas de respuestas
- Generar reportes detallados en formato JSON
- Manejar diferentes formatos de hojas de respuestas
- Procesar múltiples exámenes de forma batch

### 🧠 ¿Cómo se hace esto?

El flujo principal incluye:

1. **Capturar una imagen o escanear la hoja de respuestas** (JPG, PNG, PDF)
2. **Preprocesar la imagen** (corrección de perspectiva, limpieza)
3. **Detectar las respuestas marcadas** (bolitas negras/rellenas)
4. **Mapear cada marca** con su pregunta y alternativa correspondiente
5. **Comparar con una hoja de respuestas correcta** (clave de respuestas)
6. **Devolver los resultados** en formato JSON estructurado

---

## 🛠️ Herramientas y Dependencias

### 🧰 Stack tecnológico recomendado:

**Librerías principales:**
- **Python 3.8+** (lenguaje base)
- **OpenCV (`cv2`)** - Procesamiento de imágenes y detección de formas
- **NumPy** - Operaciones con arrays y matrices de imágenes
- **Pillow (PIL)** - Manipulación básica de imágenes
- **scikit-image** - Algoritmos avanzados de procesamiento

**Librerías opcionales:**
- **Pytesseract** - OCR para leer números de estudiante o texto
- **pdf2image** - Convertir PDFs escaneados a imágenes
- **matplotlib** - Visualización para debugging
- **imutils** - Utilidades adicionales para OpenCV

### 📦 Instalación de dependencias

```bash
pip install opencv-python numpy pillow scikit-image
pip install pytesseract pdf2image matplotlib imutils  # opcionales
```

---

## 📦 Estructura del proyecto

```bash
exam-reader/
├── 📁 input/                    # Imágenes de entrada
│   ├── scanned_exams/          # Hojas escaneadas (.jpg, .png, .pdf)
│   └── sample_images/          # Imágenes de prueba
├── 📁 templates/               # Plantillas y configuraciones
│   ├── answer_sheet_layout.json # Configuración de posiciones
│   └── template_images/        # Plantillas de referencia
├── 📁 output/                  # Resultados generados
│   ├── results/               # JSONs con resultados
│   ├── processed_images/      # Imágenes procesadas (debugging)
│   └── reports/              # Reportes consolidados
├── 📁 src/                    # Código fuente
│   ├── main.py               # Punto de entrada principal
│   ├── config.py             # Configuraciones globales
│   └── utils/
│       ├── image_processor.py    # Procesamiento de imágenes
│       ├── circle_detector.py    # Detección de círculos marcados
│       ├── answer_mapper.py      # Mapeo de respuestas
│       └── json_generator.py     # Generación de resultados
├── 📁 tests/                  # Tests unitarios
├── answer_keys/               # Claves de respuestas correctas
│   └── exam_key_v1.json
├── requirements.txt           # Dependencias Python
├── config.yaml               # Configuración principal
└── README.md                 # Documentación del proyecto
```

---

## 💡 Flujo detallado del algoritmo

### 1. **Preprocesamiento de imagen**
   ```python
   # Pasos del preprocesamiento:
   - Convertir a escala de grises
   - Aplicar filtro Gaussiano para reducir ruido
   - Threshold adaptativo o binario
   - Detectar contornos de la hoja principal
   - Corrección de perspectiva (transformación homográfica)
   - Redimensionar a tamaño estándar
   ```

### 2. **Calibración y detección de layout**
   ```python
   # Detectar estructura de la hoja:
   - Identificar filas y columnas de respuestas
   - Localizar círculos de opciones (A, B, C, D, E)
   - Mapear coordenadas de cada círculo
   - Extraer región de número de estudiante (si existe)
   ```

### 3. **Detección de marcas**
   ```python
   # Algoritmo de detección:
   - Extraer ROI (Region of Interest) de cada círculo
   - Calcular densidad de píxeles oscuros
   - Aplicar threshold: si densidad > umbral → marcado
   - Detectar círculos múltiplemente marcados
   - Validar consistencia de marcas
   ```

### 4. **Validación y post-procesamiento**
   ```python
   # Controles de calidad:
   - Verificar que cada pregunta tenga solo una respuesta
   - Detectar preguntas sin marcar
   - Identificar marcas ambiguas o múltiples
   - Generar warnings para revisión manual
   ```

### 5. **Generación de resultados**
   ```python
   # Output estructurado:
   - Mapear respuestas a formato JSON
   - Calcular puntuación (si hay clave de respuestas)
   - Generar reporte de errores/warnings
   - Exportar imágenes procesadas para debugging
   ```

---

## 📌 Ejemplos de archivos de configuración

### 🔧 Clave de respuestas (`answer_keys/exam_key_v1.json`)
```json
{
  "exam_info": {
    "exam_id": "MATH_101_2025",
    "version": "A",
    "total_questions": 25,
    "date": "2025-09-15"
  },
  "answer_key": {
    "1": "B",
    "2": "A", 
    "3": "D",
    "4": "C",
    "5": "B",
    "6": "A",
    "7": "E",
    "8": "C",
    "9": "D",
    "10": "B"
  },
  "scoring": {
    "correct_points": 1,
    "incorrect_points": -0.25,
    "blank_points": 0
  }
}
```

### ⚙️ Configuración de layout (`templates/answer_sheet_layout.json`)
```json
{
  "sheet_config": {
    "format": "standard_25_questions",
    "dimensions": {
      "width": 2480,
      "height": 3508
    },
    "questions_per_row": 5,
    "options_per_question": ["A", "B", "C", "D", "E"],
    "circle_radius": 15,
    "detection_threshold": 0.6
  },
  "regions": {
    "student_id": {
      "x": 100, "y": 50, "width": 300, "height": 40
    },
    "questions_area": {
      "x": 150, "y": 200, "width": 2000, "height": 2800
    }
  }
}
```

### 📊 Resultado de ejemplo (`output/results/student_001_result.json`)
```json
{
  "metadata": {
    "student_id": "2023001234",
    "exam_id": "MATH_101_2025",
    "processed_timestamp": "2025-09-15T14:30:00Z",
    "image_file": "student_001_scan.jpg"
  },
  "responses": {
    "1": "A",
    "2": "C", 
    "3": "D",
    "4": null,
    "5": "B"
  },
  "analysis": {
    "total_questions": 25,
    "answered": 24,
    "blank": 1,
    "multiple_marks": 0,
    "score": 18.75,
    "percentage": 75.0
  },
  "quality_flags": {
    "image_quality": "good",
    "alignment_score": 0.95,
    "warnings": ["Question 4 appears blank"]
  }
}
```

---

## 🚨 Casos especiales y manejo de errores

### ⚠️ Problemas comunes y soluciones

| Problema | Causa probable | Solución |
|----------|----------------|----------|
| **Círculos no detectados** | Imagen borrosa, baja resolución | Aumentar resolución de escaneo (min 300 DPI) |
| **Marcas múltiples detectadas** | Borrado incompleto, sombras | Ajustar threshold de detección |
| **Perspectiva incorrecta** | Hoja mal alineada al escanear | Mejorar algoritmo de corrección geométrica |
| **Falsos positivos** | Manchas, arrugas en el papel | Filtro de ruido más agresivo |
| **ID de estudiante ilegible** | OCR falla | Usar ROI manual o código de barras |

### 🔧 Parámetros ajustables

```python
# Configuración de detección (config.py)
DETECTION_CONFIG = {
    'circle_threshold': 0.6,      # Umbral para círculo marcado
    'min_circle_area': 100,       # Área mínima de círculo válido
    'max_circle_area': 500,       # Área máxima de círculo válido
    'gaussian_blur': (5, 5),      # Kernel para filtro Gaussiano
    'adaptive_threshold_C': 2,     # Constante para threshold adaptativo
    'morphology_kernel': (3, 3),  # Kernel para operaciones morfológicas
    'perspective_tolerance': 0.02  # Tolerancia para corrección perspectiva
}
```

### 📝 Logging y debugging

```python
# Niveles de logging recomendados:
- INFO: Progreso general de procesamiento
- WARNING: Círculos ambiguos, calidad de imagen baja
- ERROR: Fallos de procesamiento, archivos corruptos
- DEBUG: Coordenadas de círculos, valores de threshold

# Outputs de debugging:
- Imágenes con círculos detectados superpuestos
- Histogramas de intensidad por círculo
- Métricas de calidad por región
```

### 🎯 Métricas de calidad

El sistema debe generar métricas para evaluar la confiabilidad:

```python
quality_metrics = {
    'image_sharpness': 0.85,        # Nitidez de la imagen (0-1)
    'alignment_accuracy': 0.92,      # Precisión de alineación (0-1)
    'circle_detection_confidence': 0.78,  # Confianza en detección
    'overall_quality_score': 0.85    # Puntuación general
}
```

---

## 🚀 Siguientes pasos para implementación

1. **Fase 1**: Implementar procesamiento básico de imagen
2. **Fase 2**: Desarrollar algoritmo de detección de círculos
3. **Fase 3**: Crear sistema de mapeo y validación
4. **Fase 4**: Agregar interfaz de usuario y batch processing
5. **Fase 5**: Optimizar rendimiento y agregar ML para mejores detecciones

### 💡 Mejoras futuras

- **Machine Learning**: Entrenar modelo para detección más precisa
- **Interfaz gráfica**: GUI para configuración y revisión manual
- **API REST**: Servicio web para procesamiento remoto
- **Mobile app**: Captura directa con cámara de celular
- **Integración LMS**: Conectar con sistemas de gestión académica
