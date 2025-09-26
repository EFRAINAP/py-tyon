"""
Mapeador de respuestas para el sistema Exam Reader
Convierte las detecciones de círculos en respuestas estructuradas
"""
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class StudentResponse:
    """Respuesta individual de un estudiante"""
    question_number: int
    selected_option: Optional[str]
    confidence: float
    is_blank: bool
    has_multiple_marks: bool
    
@dataclass
class ExamResult:
    """Resultado completo de un examen"""
    student_id: Optional[str]
    exam_id: Optional[str]
    responses: Dict[int, str]
    analysis: Dict
    quality_flags: Dict
    metadata: Dict
    
class AnswerMapper:
    """Mapea las detecciones de círculos a respuestas estructuradas"""
    
    def __init__(self, config=None):
        """
        Inicializar el mapeador de respuestas
        
        Args:
            config: Configuración del sistema
        """
        self.config = config or {}
        self.answer_options = ['A', 'B', 'C', 'D', 'E']
        
    def map_circles_to_responses(self, answer_regions: List, 
                                layout_config: Dict = None) -> List[StudentResponse]:
        """
        Convertir regiones de respuesta en respuestas estructuradas
        
        Args:
            answer_regions: Lista de regiones detectadas
            layout_config: Configuración del layout
            
        Returns:
            Lista de respuestas del estudiante
        """
        responses = []
        
        try:
            for region in answer_regions:
                # Determinar si hay múltiples marcas
                marked_circles = [c for c in region.circles if c.is_marked]
                has_multiple_marks = len(marked_circles) > 1
                
                # Crear respuesta estructurada
                response = StudentResponse(
                    question_number=region.question_number,
                    selected_option=region.selected_option,
                    confidence=region.confidence,
                    is_blank=region.selected_option is None,
                    has_multiple_marks=has_multiple_marks
                )
                responses.append(response)
                
            logger.info(f"Mapeadas {len(responses)} respuestas")
            
        except Exception as e:
            logger.error(f"Error mapeando respuestas: {str(e)}")
            
        return responses
    
    def validate_responses(self, responses: List[StudentResponse]) -> Dict:
        """
        Validar la calidad y consistencia de las respuestas
        
        Args:
            responses: Lista de respuestas del estudiante
            
        Returns:
            Diccionario con métricas de validación
        """
        validation_result = {
            'total_questions': len(responses),
            'answered_questions': 0,
            'blank_questions': 0,
            'multiple_mark_questions': 0,
            'low_confidence_questions': 0,
            'warnings': [],
            'is_valid': True
        }
        
        try:
            for response in responses:
                # Contar tipos de respuestas
                if response.is_blank:
                    validation_result['blank_questions'] += 1
                else:
                    validation_result['answered_questions'] += 1
                
                if response.has_multiple_marks:
                    validation_result['multiple_mark_questions'] += 1
                    validation_result['warnings'].append(
                        f"Pregunta {response.question_number}: múltiples marcas detectadas"
                    )
                
                if response.confidence < 0.5:
                    validation_result['low_confidence_questions'] += 1
                    validation_result['warnings'].append(
                        f"Pregunta {response.question_number}: baja confianza ({response.confidence:.2f})"
                    )
            
            # Determinar si el examen es válido
            error_rate = (validation_result['multiple_mark_questions'] + 
                         validation_result['low_confidence_questions']) / len(responses)
            
            if error_rate > 0.3:  # Más del 30% de errores
                validation_result['is_valid'] = False
                validation_result['warnings'].append("Alto porcentaje de errores detectados")
            
            logger.info(f"Validación completada - Válido: {validation_result['is_valid']}")
            
        except Exception as e:
            logger.error(f"Error en validación: {str(e)}")
            validation_result['is_valid'] = False
            validation_result['warnings'].append(f"Error en validación: {str(e)}")
        
        return validation_result
    
    def calculate_score(self, responses: List[StudentResponse], 
                       answer_key: Dict[int, str] = None) -> Dict:
        """
        Calcular puntuación del examen si hay clave de respuestas
        
        Args:
            responses: Respuestas del estudiante
            answer_key: Clave de respuestas correctas
            
        Returns:
            Diccionario con resultados de puntuación
        """
        score_result = {
            'has_answer_key': answer_key is not None,
            'correct_answers': 0,
            'incorrect_answers': 0,
            'blank_answers': 0,
            'total_score': 0.0,
            'percentage': 0.0,
            'detailed_results': []
        }
        
        if answer_key is None:
            logger.info("No hay clave de respuestas disponible")
            return score_result
        
        try:
            # Configuración de puntuación
            scoring_config = self.config.get('scoring', {})
            correct_points = scoring_config.get('correct_points', 1)
            incorrect_points = scoring_config.get('incorrect_points', -0.25)
            blank_points = scoring_config.get('blank_points', 0)
            
            total_score = 0.0
            
            for response in responses:
                question_num = response.question_number
                student_answer = response.selected_option
                correct_answer = answer_key.get(question_num)
                
                result_detail = {
                    'question': question_num,
                    'student_answer': student_answer,
                    'correct_answer': correct_answer,
                    'is_correct': False,
                    'points': 0.0
                }
                
                if student_answer is None:
                    # Respuesta en blanco
                    score_result['blank_answers'] += 1
                    result_detail['points'] = blank_points
                    total_score += blank_points
                elif student_answer == correct_answer:
                    # Respuesta correcta
                    score_result['correct_answers'] += 1
                    result_detail['is_correct'] = True
                    result_detail['points'] = correct_points
                    total_score += correct_points
                else:
                    # Respuesta incorrecta
                    score_result['incorrect_answers'] += 1
                    result_detail['points'] = incorrect_points
                    total_score += incorrect_points
                
                score_result['detailed_results'].append(result_detail)
            
            # Calcular puntuación total y porcentaje
            score_result['total_score'] = round(total_score, 2)
            max_possible_score = len(responses) * correct_points
            score_result['percentage'] = round((total_score / max_possible_score) * 100, 2)
            
            logger.info(f"Puntuación calculada: {score_result['total_score']}/{max_possible_score} "
                       f"({score_result['percentage']}%)")
            
        except Exception as e:
            logger.error(f"Error calculando puntuación: {str(e)}")
        
        return score_result
    
    def extract_student_id(self, image, ocr_config: Dict = None) -> Optional[str]:
        """
        Extraer ID del estudiante de la imagen usando OCR
        
        Args:
            image: Imagen de la hoja de respuestas
            ocr_config: Configuración para OCR
            
        Returns:
            ID del estudiante o None si no se puede extraer
        """
        student_id = None
        
        try:
            # Importar pytesseract solo si se necesita
            import pytesseract
            
            # Configuración por defecto para OCR
            if ocr_config is None:
                ocr_config = {
                    'region': (100, 50, 300, 40),  # x, y, width, height
                    'config': '--psm 7 -c tessedit_char_whitelist=0123456789'
                }
            
            # Extraer región del ID del estudiante
            x, y, w, h = ocr_config['region']
            roi = image[y:y+h, x:x+w]
            
            # Aplicar OCR
            ocr_result = pytesseract.image_to_string(roi, config=ocr_config['config'])
            student_id = ocr_result.strip()
            
            # Validar que sea un ID válido (solo números)
            if student_id and student_id.isdigit():
                logger.info(f"ID de estudiante detectado: {student_id}")
            else:
                logger.warning(f"ID de estudiante no válido detectado: '{student_id}'")
                student_id = None
                
        except ImportError:
            logger.warning("pytesseract no disponible - no se puede extraer ID del estudiante")
        except Exception as e:
            logger.warning(f"Error extrayendo ID del estudiante: {str(e)}")
        
        return student_id
    
    def create_exam_result(self, responses: List[StudentResponse],
                          quality_metrics: Dict,
                          image_file: str,
                          student_id: str = None,
                          exam_id: str = None,
                          answer_key: Dict = None) -> ExamResult:
        """
        Crear resultado completo del examen
        
        Args:
            responses: Respuestas del estudiante
            quality_metrics: Métricas de calidad de la imagen
            image_file: Nombre del archivo de imagen
            student_id: ID del estudiante
            exam_id: ID del examen
            answer_key: Clave de respuestas
            
        Returns:
            Resultado completo del examen
        """
        try:
            # Validar respuestas
            validation = self.validate_responses(responses)
            
            # Calcular puntuación si hay clave
            scoring = self.calculate_score(responses, answer_key)
            
            # Convertir respuestas a diccionario
            responses_dict = {}
            for response in responses:
                responses_dict[response.question_number] = response.selected_option
            
            # Crear análisis
            analysis = {
                'total_questions': validation['total_questions'],
                'answered': validation['answered_questions'],
                'blank': validation['blank_questions'],
                'multiple_marks': validation['multiple_mark_questions'],
                'score': scoring['total_score'],
                'percentage': scoring['percentage']
            }
            
            # Flags de calidad
            quality_flags = {
                'image_quality': self._assess_image_quality(quality_metrics),
                'alignment_score': quality_metrics.get('overall_quality_score', 0),
                'warnings': validation['warnings']
            }
            
            # Metadatos
            metadata = {
                'student_id': student_id,
                'exam_id': exam_id,
                'processed_timestamp': datetime.now().isoformat(),
                'image_file': image_file,
                'processing_version': '1.0.0'
            }
            
            # Crear resultado final
            exam_result = ExamResult(
                student_id=student_id,
                exam_id=exam_id,
                responses=responses_dict,
                analysis=analysis,
                quality_flags=quality_flags,
                metadata=metadata
            )
            
            logger.info(f"✅ Resultado del examen creado para estudiante: {student_id or 'Unknown'}")
            return exam_result
            
        except Exception as e:
            logger.error(f"Error creando resultado del examen: {str(e)}")
            raise
    
    def _assess_image_quality(self, quality_metrics: Dict) -> str:
        """
        Evaluar la calidad general de la imagen
        
        Args:
            quality_metrics: Métricas de calidad de la imagen
            
        Returns:
            Evaluación de calidad: 'excellent', 'good', 'fair', 'poor'
        """
        overall_score = quality_metrics.get('overall_quality_score', 0)
        
        if overall_score >= 0.8:
            return 'excellent'
        elif overall_score >= 0.6:
            return 'good'
        elif overall_score >= 0.4:
            return 'fair'
        else:
            return 'poor'
    
    def responses_to_dict(self, responses: List[StudentResponse]) -> Dict:
        """
        Convertir lista de respuestas a diccionario serializable
        
        Args:
            responses: Lista de respuestas
            
        Returns:
            Diccionario con respuestas serializables
        """
        responses_dict = {}
        
        for response in responses:
            responses_dict[response.question_number] = {
                'selected_option': response.selected_option,
                'confidence': round(response.confidence, 3),
                'is_blank': response.is_blank,
                'has_multiple_marks': response.has_multiple_marks
            }
        
        return responses_dict