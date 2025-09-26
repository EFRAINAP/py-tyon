# 📄 Generador de Exámenes PDF - Exam Reader

## 🚀 Guía de Uso Completa

### **PASO 1: Generar Exámenes PDF**

El sistema incluye un generador de PDFs que crea hojas de respuestas optimizadas para detección automática.

#### **Plantilla Rápida (Recomendado para empezar)**
```bash
python generate_exam.py --template quick --title "Mi Examen" --questions 25 --id EXAM001
```

#### **Examen Personalizado**
```bash
python generate_exam.py --template custom --config templates/math_exam_config.json
```

#### **Múltiples Versiones**
```bash
python generate_exam.py --template batch --config templates/physics_exam_config.json --versions A B C D
```

### **PASO 2: Imprimir el PDF**

⚠️ **IMPORTANTE:** Para que el detector funcione correctamente:
- Imprime en **papel blanco** tamaño **A4**
- Usa impresora **láser** o **inyección de tinta** de buena calidad
- **NO uses fotocopiadora** (reduce la calidad de los círculos)
- Asegúrate que los círculos se vean **perfectamente redondos**

### **PASO 3: Llenar las Respuestas**

**Instrucciones para estudiantes:**
- Usa **lápiz HB o 2B** (oscuro)
- Marca **COMPLETAMENTE** el círculo: ●
- Una sola respuesta por pregunta
- Para cambiar: borra completamente y marca otra

**❌ MAL:** ○ ◑ ◐  
**✅ BIEN:** ●

### **PASO 4: Escanear o Fotografiar**

**Escáner (Recomendado):**
- Resolución: **300 DPI mínimo**
- Formato: JPG o PNG
- Color o escala de grises

**Cámara del teléfono:**
- Buena iluminación uniforme
- Hoja completamente visible
- Sin sombras ni reflejos
- Mantener perpendicular

### **PASO 5: Procesar con Exam Reader**

```bash
# Imagen individual
python main.py --image mi_examen_escaneado.jpg --answer-key answer_keys/exam_key_v1.json --debug

# Múltiples imágenes
python main.py --batch input/scanned_exams/ --answer-key answer_keys/exam_key_v1.json
```

## 🎯 **Ejemplos Prácticos**

### **Ejemplo 1: Examen Rápido de 20 Preguntas**
```bash
# 1. Generar
python generate_exam.py --template quick --title "Quiz Matemáticas" --questions 20 --id MATH001

# 2. Imprimir el PDF: output/exam_templates/MATH001.pdf
# 3. Llenar y escanear
# 4. Procesar
python main.py --image quiz_escaneado.jpg --debug
```

### **Ejemplo 2: Examen Formal con Configuración**

**1. Crear configuración personalizada:** `mi_examen.json`
```json
{
  "exam_id": "FINAL_2025",
  "title": "Examen Final - Química",
  "subject": "Química",
  "course": "QUI-101",
  "total_questions": 40,
  "layout": {
    "options_per_question": 4,
    "options": ["A", "B", "C", "D"]
  }
}
```

**2. Generar múltiples versiones:**
```bash
python generate_exam.py --template batch --config mi_examen.json --versions A B C
```

**3. Procesar después:**
```bash
python main.py --image version_A_escaneada.jpg --answer-key answer_keys/final_key.json
```

## ⚙️ **Configuraciones Disponibles**

### **Plantillas Incluidas:**
- `templates/math_exam_config.json` - Matemáticas (30 preguntas, 5 opciones)
- `templates/physics_exam_config.json` - Física (50 preguntas, 4 opciones)

### **Opciones de Layout:**
- **Preguntas por página:** 25, 30, 50
- **Opciones por pregunta:** 3, 4, 5
- **Espaciado personalizable**
- **Múltiples columnas automáticas**

## 🔧 **Solución de Problemas**

### **Error: "No se detectaron círculos"**
1. Verifica que los círculos estén **completamente marcados** ●
2. Mejora la **calidad de la imagen** (300+ DPI)
3. Asegúrate que no haya **sombras** en la imagen
4. Ajusta `config.yaml` → `circle_threshold: 0.4` (más permisivo)

### **Error: "Detección múltiple"**
1. Borra completamente las marcas anteriores
2. Marca solo **un círculo** por pregunta
3. Usa **lápiz más oscuro**

### **Error: "Imagen mal alineada"**
1. Asegúrate que las **marcas de esquina** estén visibles
2. Escanea con la hoja **completamente recta**
3. No recortes la imagen manualmente

## 📊 **Flujo Completo del Sistema**

```
1. GENERAR PDF       2. IMPRIMIR          3. LLENAR           4. ESCANEAR         5. PROCESAR
   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐      ┌─────────────┐      ┌─────────────┐
   │ generate_   │ ──► │ Impresora   │ ──► │ Estudiante  │ ──► │ Escáner     │ ──► │ main.py     │
   │ exam.py     │     │ Láser/Tinta │     │ Lápiz HB    │     │ 300+ DPI    │     │ Exam Reader │
   └─────────────┘      └─────────────┘      └─────────────┘      └─────────────┘      └─────────────┘
        │                      │                      │                      │                      │
        ▼                      ▼                      ▼                      ▼                      ▼
   PDF optimizado       Círculos nítidos    Marcas oscuras     Imagen clara       Resultados JSON
```

## 🎯 **Consejos para Mejores Resultados**

1. **Genera primero, prueba después:** Crea un PDF, imprime una copia, márcala y procésala antes del examen real
2. **Calibra la detección:** Ajusta `config.yaml` según tu impresora y papel
3. **Usa siempre el mismo setup:** Misma impresora, mismo papel, mismo escáner
4. **Proceso en lotes:** Escanea todos los exámenes y procesa con `--batch`
5. **Backup de configuración:** Guarda las configuraciones que funcionen bien

---

## 🆘 **Comandos de Ayuda Rápida**

```bash
# Ver ayuda del generador
python generate_exam.py --help

# Ver ayuda del procesador
python main.py --help

# Generar examen de prueba
python generate_exam.py --template quick --id TEST --questions 5

# Procesar con debug (ver qué detecta)
python main.py --image test.jpg --debug
```

¡Tu sistema está listo para generar y procesar exámenes automáticamente! 🎉