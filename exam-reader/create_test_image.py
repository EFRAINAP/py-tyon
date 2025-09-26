"""
Generador de imagen de prueba para exam-reader
Crea una hoja de respuestas sintética para probar el sistema
"""
import cv2
import numpy as np
from pathlib import Path

def create_test_answer_sheet():
    """Crear una hoja de respuestas sintética para pruebas"""
    
    # Dimensiones de la imagen (más pequeña para pruebas)
    width, height = 800, 1000
    
    # Crear imagen blanca
    img = np.ones((height, width, 3), dtype=np.uint8) * 255
    
    # Configuración
    circle_radius = 25
    questions = 5  # Menos preguntas para prueba inicial
    options = ['A', 'B', 'C', 'D', 'E']
    
    # Respuestas marcadas (para coincidir con la clave)
    marked_answers = {1: 'A', 2: 'B', 3: 'C', 4: 'D', 5: 'A'}
    
    # Título
    cv2.putText(img, "HOJA DE RESPUESTAS", (200, 80), 
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)
    
    # ID del estudiante
    cv2.putText(img, "ID: 2025001234", (50, 150), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    
    # Generar preguntas y círculos
    start_y = 250
    for q in range(1, questions + 1):
        y_pos = start_y + (q - 1) * 120
        
        # Número de pregunta
        cv2.putText(img, f"{q}.", (50, y_pos), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        
        # Círculos de opciones
        for i, option in enumerate(options):
            x_pos = 150 + i * 80
            
            # Etiqueta de la opción
            cv2.putText(img, option, (x_pos - 8, y_pos - 40), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
            
            # Círculo más grueso y visible
            cv2.circle(img, (x_pos, y_pos), circle_radius, (0, 0, 0), 3)
            
            # Marcar círculo si es la respuesta correcta
            if q in marked_answers and marked_answers[q] == option:
                # Círculo relleno más pequeño para evitar que se confunda con el borde
                cv2.circle(img, (x_pos, y_pos), circle_radius - 8, (0, 0, 0), -1)
    
    # Agregar bordes de la hoja
    cv2.rectangle(img, (20, 20), (width-20, height-20), (0, 0, 0), 2)
    
    return img

def main():
    """Crear y guardar imagen de prueba"""
    # Crear directorio si no existe
    input_dir = Path("input/sample_images")
    input_dir.mkdir(parents=True, exist_ok=True)
    
    # Generar imagen
    test_image = create_test_answer_sheet()
    
    # Guardar imagen
    output_path = input_dir / "test_exam_sheet.jpg"
    cv2.imwrite(str(output_path), test_image)
    
    print(f"✅ Imagen de prueba creada: {output_path}")
    print(f"📐 Dimensiones: {test_image.shape}")
    
    # También crear una versión con algo de ruido/rotación para simular escaneo real
    # Agregar ligera rotación
    center = (test_image.shape[1]//2, test_image.shape[0]//2)
    rotation_matrix = cv2.getRotationMatrix2D(center, 2, 1.0)  # 2 grados
    rotated_image = cv2.warpAffine(test_image, rotation_matrix, 
                                  (test_image.shape[1], test_image.shape[0]))
    
    # Agregar algo de ruido
    noise = np.random.normal(0, 10, rotated_image.shape).astype(np.uint8)
    noisy_image = cv2.add(rotated_image, noise)
    
    # Guardar versión "realista"
    realistic_path = input_dir / "test_exam_simple.jpg"
    cv2.imwrite(str(realistic_path), noisy_image)
    
    print(f"✅ Imagen simple creada: {realistic_path}")

if __name__ == "__main__":
    main()