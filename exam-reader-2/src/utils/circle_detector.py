"""
Detector de círculos marcados para el sistema Exam Reader
Identifica y analiza los círculos de respuestas en las hojas de examen
"""
import cv2
import numpy as np
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class Circle:
    """Clase para representar un círculo detectado"""
    x: int
    y: int
    radius: int
    filled_ratio: float
    is_marked: bool
    confidence: float

@dataclass
class AnswerRegion:
    """Región de una pregunta con sus opciones"""
    question_number: int
    circles: List[Circle]
    selected_option: Optional[str]
    confidence: float

class CircleDetector:
    """Detector de círculos marcados en hojas de respuestas"""
    
    def __init__(self, config=None):
        """
        Inicializar el detector de círculos
        
        Args:
            config: Configuración del sistema
        """
        self.config = config or {}
        self.circle_threshold = self.config.get('circle_threshold', 0.6)
        self.min_circle_area = self.config.get('min_circle_area', 100)
        self.max_circle_area = self.config.get('max_circle_area', 500)
        
        # Opciones de respuesta estándar
        self.answer_options = ['A', 'B', 'C', 'D', 'E']
        
    def detect_circles_hough(self, image: np.ndarray) -> List[Circle]:
        """
        Detectar círculos usando la transformada de Hough
        
        Args:
            image: Imagen en escala de grises
            
        Returns:
            Lista de círculos detectados
        """
        circles_list = []
        
        try:
            # Convertir a escala de grises si es necesario
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
                
            # Aplicar filtro Gaussiano
            blurred = cv2.GaussianBlur(gray, (9, 9), 2)
            
            # Detectar círculos con HoughCircles
            circles = cv2.HoughCircles(
                blurred,
                cv2.HOUGH_GRADIENT,
                dp=1,
                minDist=30,  # Distancia mínima entre centros
                param1=50,   # Threshold para detector de bordes
                param2=30,   # Threshold para centros
                minRadius=10, # Radio mínimo
                maxRadius=50  # Radio máximo
            )
            
            if circles is not None:
                circles = np.round(circles[0, :]).astype("int")
                
                for (x, y, r) in circles:
                    # Verificar área del círculo
                    area = np.pi * r * r
                    if self.min_circle_area <= area <= self.max_circle_area:
                        # Calcular ratio de llenado
                        filled_ratio = self._calculate_filled_ratio(gray, x, y, r)
                        is_marked = filled_ratio > self.circle_threshold
                        confidence = min(filled_ratio / self.circle_threshold, 1.0)
                        
                        circle = Circle(
                            x=x, y=y, radius=r,
                            filled_ratio=filled_ratio,
                            is_marked=is_marked,
                            confidence=confidence
                        )
                        circles_list.append(circle)
                        
            logger.debug(f"Detectados {len(circles_list)} círculos con Hough")
            
        except Exception as e:
            logger.error(f"Error en detección de círculos Hough: {str(e)}")
            
        return circles_list
    
    def detect_circles_contours(self, image: np.ndarray) -> List[Circle]:
        """
        Detectar círculos usando contornos
        
        Args:
            image: Imagen en escala de grises
            
        Returns:
            Lista de círculos detectados
        """
        circles_list = []
        
        try:
            # Convertir a escala de grises si es necesario
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
                
            # Aplicar threshold
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            # Encontrar contornos
            contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                # Calcular área del contorno
                area = cv2.contourArea(contour)
                
                if self.min_circle_area <= area <= self.max_circle_area:
                    # Aproximar el contorno a un círculo
                    (x, y), radius = cv2.minEnclosingCircle(contour)
                    center = (int(x), int(y))
                    radius = int(radius)
                    
                    # Verificar si el contorno es aproximadamente circular
                    circularity = self._calculate_circularity(contour)
                    
                    if circularity > 0.7:  # Threshold para considerar circular
                        # Calcular ratio de llenado
                        filled_ratio = self._calculate_filled_ratio(gray, center[0], center[1], radius)
                        is_marked = filled_ratio > self.circle_threshold
                        confidence = min(filled_ratio / self.circle_threshold, 1.0) * circularity
                        
                        circle = Circle(
                            x=center[0], y=center[1], radius=radius,
                            filled_ratio=filled_ratio,
                            is_marked=is_marked,
                            confidence=confidence
                        )
                        circles_list.append(circle)
            
            logger.debug(f"Detectados {len(circles_list)} círculos con contornos")
            
        except Exception as e:
            logger.error(f"Error en detección de círculos por contornos: {str(e)}")
            
        return circles_list
    
    def _calculate_filled_ratio(self, image: np.ndarray, x: int, y: int, radius: int) -> float:
        """
        Calcular el ratio de píxeles oscuros en un círculo
        
        Args:
            image: Imagen en escala de grises
            x, y: Centro del círculo
            radius: Radio del círculo
            
        Returns:
            Ratio de píxeles oscuros (0-1)
        """
        try:
            # Crear máscara circular
            mask = np.zeros(image.shape, dtype=np.uint8)
            cv2.circle(mask, (x, y), radius, 255, -1)
            
            # Aplicar máscara a la imagen
            masked_image = cv2.bitwise_and(image, image, mask=mask)
            
            # Contar píxeles dentro del círculo
            circle_pixels = masked_image[mask > 0]
            
            if len(circle_pixels) == 0:
                return 0.0
            
            # Calcular ratio de píxeles oscuros (threshold en 127)
            dark_pixels = np.sum(circle_pixels < 127)
            total_pixels = len(circle_pixels)
            
            ratio = dark_pixels / total_pixels
            return min(ratio, 1.0)
            
        except Exception as e:
            logger.warning(f"Error calculando filled_ratio: {str(e)}")
            return 0.0
    
    def _calculate_circularity(self, contour: np.ndarray) -> float:
        """
        Calcular qué tan circular es un contorno
        
        Args:
            contour: Contorno a evaluar
            
        Returns:
            Valor de circularidad (0-1)
        """
        try:
            area = cv2.contourArea(contour)
            perimeter = cv2.arcLength(contour, True)
            
            if perimeter == 0:
                return 0.0
            
            # Circularidad = 4π * área / perímetro²
            circularity = 4 * np.pi * area / (perimeter * perimeter)
            return min(circularity, 1.0)
            
        except Exception as e:
            logger.warning(f"Error calculando circularidad: {str(e)}")
            return 0.0
    
    def organize_circles_by_grid(self, circles: List[Circle], 
                                questions_per_row: int = 5,
                                options_per_question: int = 5) -> List[AnswerRegion]:
        """
        Organizar círculos detectados en una grilla de preguntas
        
        Args:
            circles: Lista de círculos detectados
            questions_per_row: Preguntas por fila
            options_per_question: Opciones por pregunta
            
        Returns:
            Lista de regiones de respuesta organizadas
        """
        answer_regions = []
        
        try:
            if not circles:
                logger.warning("No hay círculos para organizar")
                return answer_regions
            
            # Ordenar círculos por posición (top-left a bottom-right)
            sorted_circles = sorted(circles, key=lambda c: (c.y, c.x))
            
            # Agrupar círculos en filas
            rows = self._group_circles_by_rows(sorted_circles)
            
            question_number = 1
            
            for row in rows:
                # Ordenar círculos de la fila por x
                row_circles = sorted(row, key=lambda c: c.x)
                
                # Agrupar círculos por preguntas
                for i in range(0, len(row_circles), options_per_question):
                    question_circles = row_circles[i:i+options_per_question]
                    
                    if len(question_circles) == options_per_question:
                        # Determinar respuesta seleccionada
                        selected_option, confidence = self._determine_selected_option(question_circles)
                        
                        answer_region = AnswerRegion(
                            question_number=question_number,
                            circles=question_circles,
                            selected_option=selected_option,
                            confidence=confidence
                        )
                        answer_regions.append(answer_region)
                        question_number += 1
            
            logger.info(f"Organizadas {len(answer_regions)} regiones de respuesta")
            
        except Exception as e:
            logger.error(f"Error organizando círculos: {str(e)}")
        
        return answer_regions
    
    def _group_circles_by_rows(self, circles: List[Circle], tolerance: int = 30) -> List[List[Circle]]:
        """
        Agrupar círculos por filas basado en coordenada Y
        
        Args:
            circles: Lista de círculos ordenados
            tolerance: Tolerancia para considerar misma fila
            
        Returns:
            Lista de filas, cada una con sus círculos
        """
        if not circles:
            return []
        
        rows = []
        current_row = [circles[0]]
        current_y = circles[0].y
        
        for circle in circles[1:]:
            if abs(circle.y - current_y) <= tolerance:
                current_row.append(circle)
            else:
                rows.append(current_row)
                current_row = [circle]
                current_y = circle.y
        
        # Agregar última fila
        if current_row:
            rows.append(current_row)
        
        return rows
    
    def _determine_selected_option(self, question_circles: List[Circle]) -> Tuple[Optional[str], float]:
        """
        Determinar qué opción está seleccionada en una pregunta
        
        Args:
            question_circles: Círculos de una pregunta (A, B, C, D, E)
            
        Returns:
            Tupla con (opción seleccionada, confianza)
        """
        marked_circles = [c for c in question_circles if c.is_marked]
        
        if len(marked_circles) == 0:
            return None, 0.0
        elif len(marked_circles) == 1:
            # Una sola respuesta marcada (caso ideal)
            circle_index = question_circles.index(marked_circles[0])
            if circle_index < len(self.answer_options):
                option = self.answer_options[circle_index]
                confidence = marked_circles[0].confidence
                return option, confidence
        else:
            # Múltiples respuestas marcadas (tomar la más confiable)
            best_circle = max(marked_circles, key=lambda c: c.confidence)
            circle_index = question_circles.index(best_circle)
            if circle_index < len(self.answer_options):
                option = self.answer_options[circle_index]
                confidence = best_circle.confidence * 0.5  # Penalizar por múltiples marcas
                logger.warning(f"Múltiples marcas detectadas, seleccionando opción {option}")
                return option, confidence
        
        return None, 0.0
    
    def detect_and_analyze(self, image: np.ndarray, layout_config: dict = None) -> Dict:
        """
        Pipeline completo de detección y análisis de círculos
        
        Args:
            image: Imagen preprocesada
            layout_config: Configuración del layout de la hoja
            
        Returns:
            Diccionario con resultados del análisis
        """
        result = {
            'success': False,
            'answer_regions': [],
            'total_circles': 0,
            'marked_circles': 0,
            'warnings': []
        }
        
        try:
            # Configuración por defecto
            if layout_config is None:
                layout_config = {
                    'questions_per_row': 5,
                    'options_per_question': 5
                }
            
            # Detectar círculos usando ambos métodos
            hough_circles = self.detect_circles_hough(image)
            contour_circles = self.detect_circles_contours(image)
            
            # Combinar y filtrar círculos duplicados
            all_circles = self._merge_circle_detections(hough_circles, contour_circles)
            
            if not all_circles:
                result['warnings'].append("No se detectaron círculos en la imagen")
                return result
            
            # Organizar círculos en regiones de respuesta
            answer_regions = self.organize_circles_by_grid(
                all_circles,
                layout_config['questions_per_row'],
                layout_config['options_per_question']
            )
            
            # Calcular estadísticas
            total_circles = len(all_circles)
            marked_circles = len([c for c in all_circles if c.is_marked])
            
            result.update({
                'success': True,
                'answer_regions': answer_regions,
                'total_circles': total_circles,
                'marked_circles': marked_circles
            })
            
            logger.info(f"✅ Análisis completado: {len(answer_regions)} preguntas, "
                       f"{marked_circles}/{total_circles} círculos marcados")
            
        except Exception as e:
            logger.error(f"Error en análisis de círculos: {str(e)}")
            result['warnings'].append(f"Error en análisis: {str(e)}")
        
        return result
    
    def _merge_circle_detections(self, hough_circles: List[Circle], 
                                contour_circles: List[Circle], 
                                merge_distance: int = 20) -> List[Circle]:
        """
        Combinar detecciones de círculos eliminando duplicados
        
        Args:
            hough_circles: Círculos detectados con Hough
            contour_circles: Círculos detectados con contornos
            merge_distance: Distancia mínima para considerar círculos únicos
            
        Returns:
            Lista de círculos únicos
        """
        merged_circles = []
        all_circles = hough_circles + contour_circles
        
        if not all_circles:
            return merged_circles
        
        # Ordenar por confianza descendente
        all_circles.sort(key=lambda c: c.confidence, reverse=True)
        
        for circle in all_circles:
            # Verificar si ya existe un círculo similar
            is_duplicate = False
            for existing_circle in merged_circles:
                distance = np.sqrt((circle.x - existing_circle.x)**2 + 
                                 (circle.y - existing_circle.y)**2)
                if distance < merge_distance:
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                merged_circles.append(circle)
        
        logger.debug(f"Círculos fusionados: {len(all_circles)} -> {len(merged_circles)}")
        return merged_circles
    
    def visualize_detections(self, image: np.ndarray, circles: List[Circle]) -> np.ndarray:
        """
        Crear imagen de visualización con círculos detectados
        
        Args:
            image: Imagen original
            circles: Lista de círculos detectados
            
        Returns:
            Imagen con círculos superpuestos
        """
        # Crear copia de la imagen para dibujar
        vis_image = image.copy()
        if len(vis_image.shape) == 2:
            vis_image = cv2.cvtColor(vis_image, cv2.COLOR_GRAY2BGR)
        
        for circle in circles:
            # Color según si está marcado o no
            color = (0, 255, 0) if circle.is_marked else (0, 0, 255)  # Verde/Rojo
            thickness = 3 if circle.is_marked else 2
            
            # Dibujar círculo
            cv2.circle(vis_image, (circle.x, circle.y), circle.radius, color, thickness)
            
            # Mostrar ratio de llenado
            text = f"{circle.filled_ratio:.2f}"
            cv2.putText(vis_image, text, (circle.x - 20, circle.y - circle.radius - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        return vis_image