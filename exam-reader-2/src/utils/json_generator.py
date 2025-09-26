"""
Generador de JSON para el sistema Exam Reader
Convierte los resultados en archivos JSON estructurados
"""
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import asdict

logger = logging.getLogger(__name__)

class JSONGenerator:
    """Genera archivos JSON con los resultados del procesamiento"""
    
    def __init__(self, config=None):
        """
        Inicializar el generador de JSON
        
        Args:
            config: Configuración del sistema
        """
        self.config = config or {}
        self.output_dir = Path(self.config.get('directories', {}).get('output', 'output/results'))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def save_exam_result(self, exam_result, filename: str = None) -> str:
        """
        Guardar resultado de examen en archivo JSON
        
        Args:
            exam_result: Resultado del examen (ExamResult)
            filename: Nombre del archivo (opcional)
            
        Returns:
            Ruta del archivo guardado
        """
        try:
            # Generar nombre de archivo si no se proporciona
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                student_id = exam_result.student_id or "unknown"
                filename = f"exam_result_{student_id}_{timestamp}.json"
            
            # Convertir a diccionario serializable
            result_dict = self._exam_result_to_dict(exam_result)
            
            # Guardar archivo
            file_path = self.output_dir / filename
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(result_dict, f, indent=2, ensure_ascii=False)
            
            logger.info(f"✅ Resultado guardado en: {file_path}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Error guardando resultado: {str(e)}")
            raise
    
    def save_batch_results(self, exam_results: List, summary_filename: str = None) -> Dict[str, str]:
        """
        Guardar múltiples resultados de exámenes
        
        Args:
            exam_results: Lista de resultados de exámenes
            summary_filename: Nombre del archivo resumen
            
        Returns:
            Diccionario con rutas de archivos guardados
        """
        saved_files = {
            'individual_results': [],
            'summary_file': None
        }
        
        try:
            # Guardar resultados individuales
            for i, exam_result in enumerate(exam_results):
                student_id = exam_result.student_id or f"student_{i+1:03d}"
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"exam_result_{student_id}_{timestamp}.json"
                
                file_path = self.save_exam_result(exam_result, filename)
                saved_files['individual_results'].append(file_path)
            
            # Crear resumen del lote
            summary_data = self._create_batch_summary(exam_results)
            
            if summary_filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                summary_filename = f"batch_summary_{timestamp}.json"
            
            summary_path = self.output_dir / summary_filename
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(summary_data, f, indent=2, ensure_ascii=False)
            
            saved_files['summary_file'] = str(summary_path)
            
            logger.info(f"✅ Lote procesado: {len(exam_results)} exámenes, "
                       f"resumen guardado en: {summary_path}")
            
        except Exception as e:
            logger.error(f"Error guardando lote de resultados: {str(e)}")
            raise
        
        return saved_files
    
    def _exam_result_to_dict(self, exam_result) -> Dict:
        """
        Convertir ExamResult a diccionario serializable
        
        Args:
            exam_result: Objeto ExamResult
            
        Returns:
            Diccionario serializable
        """
        try:
            # Convertir dataclass a diccionario
            result_dict = asdict(exam_result)
            
            # Asegurar que todos los valores sean serializables
            result_dict = self._ensure_serializable(result_dict)
            
            return result_dict
            
        except Exception as e:
            logger.error(f"Error convirtiendo ExamResult a dict: {str(e)}")
            # Fallback manual
            return {
                'metadata': exam_result.metadata,
                'student_id': exam_result.student_id,
                'exam_id': exam_result.exam_id,
                'responses': exam_result.responses,
                'analysis': exam_result.analysis,
                'quality_flags': exam_result.quality_flags
            }
    
    def _ensure_serializable(self, obj: Any) -> Any:
        """
        Asegurar que un objeto sea serializable a JSON
        
        Args:
            obj: Objeto a verificar
            
        Returns:
            Objeto serializable
        """
        if isinstance(obj, dict):
            return {k: self._ensure_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._ensure_serializable(item) for item in obj]
        elif isinstance(obj, (int, float, str, bool)) or obj is None:
            return obj
        elif hasattr(obj, '__dict__'):
            return self._ensure_serializable(obj.__dict__)
        else:
            return str(obj)
    
    def _create_batch_summary(self, exam_results: List) -> Dict:
        """
        Crear resumen estadístico de un lote de exámenes
        
        Args:
            exam_results: Lista de resultados de exámenes
            
        Returns:
            Diccionario con resumen estadístico
        """
        summary = {
            'batch_info': {
                'total_exams': len(exam_results),
                'processed_timestamp': datetime.now().isoformat(),
                'processing_version': '1.0.0'
            },
            'statistics': {
                'scores': [],
                'percentages': [],
                'quality_distribution': {'excellent': 0, 'good': 0, 'fair': 0, 'poor': 0},
                'common_issues': {}
            },
            'individual_summaries': []
        }
        
        try:
            scores = []
            percentages = []
            
            for exam_result in exam_results:
                # Estadísticas de puntuación
                score = exam_result.analysis.get('score', 0)
                percentage = exam_result.analysis.get('percentage', 0)
                scores.append(score)
                percentages.append(percentage)
                
                # Distribución de calidad
                quality = exam_result.quality_flags.get('image_quality', 'poor')
                summary['statistics']['quality_distribution'][quality] += 1
                
                # Resumen individual
                individual_summary = {
                    'student_id': exam_result.student_id,
                    'score': score,
                    'percentage': percentage,
                    'quality': quality,
                    'warnings_count': len(exam_result.quality_flags.get('warnings', []))
                }
                summary['individual_summaries'].append(individual_summary)
                
                # Contar problemas comunes
                for warning in exam_result.quality_flags.get('warnings', []):
                    if 'múltiples marcas' in warning:
                        summary['statistics']['common_issues']['multiple_marks'] = \
                            summary['statistics']['common_issues'].get('multiple_marks', 0) + 1
                    elif 'baja confianza' in warning:
                        summary['statistics']['common_issues']['low_confidence'] = \
                            summary['statistics']['common_issues'].get('low_confidence', 0) + 1
            
            # Calcular estadísticas agregadas
            if scores:
                summary['statistics'].update({
                    'average_score': round(sum(scores) / len(scores), 2),
                    'max_score': max(scores),
                    'min_score': min(scores),
                    'average_percentage': round(sum(percentages) / len(percentages), 2),
                    'max_percentage': max(percentages),
                    'min_percentage': min(percentages)
                })
            
        except Exception as e:
            logger.error(f"Error creando resumen del lote: {str(e)}")
            summary['error'] = str(e)
        
        return summary
    
    def export_csv_summary(self, exam_results: List, filename: str = None) -> str:
        """
        Exportar resumen en formato CSV
        
        Args:
            exam_results: Lista de resultados de exámenes
            filename: Nombre del archivo CSV
            
        Returns:
            Ruta del archivo CSV generado
        """
        try:
            import csv
            
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"exam_results_summary_{timestamp}.csv"
            
            csv_path = self.output_dir / filename
            
            with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = [
                    'student_id', 'exam_id', 'score', 'percentage', 
                    'total_questions', 'answered', 'blank', 'multiple_marks',
                    'image_quality', 'warnings_count'
                ]
                
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for exam_result in exam_results:
                    row = {
                        'student_id': exam_result.student_id or '',
                        'exam_id': exam_result.exam_id or '',
                        'score': exam_result.analysis.get('score', 0),
                        'percentage': exam_result.analysis.get('percentage', 0),
                        'total_questions': exam_result.analysis.get('total_questions', 0),
                        'answered': exam_result.analysis.get('answered', 0),
                        'blank': exam_result.analysis.get('blank', 0),
                        'multiple_marks': exam_result.analysis.get('multiple_marks', 0),
                        'image_quality': exam_result.quality_flags.get('image_quality', ''),
                        'warnings_count': len(exam_result.quality_flags.get('warnings', []))
                    }
                    writer.writerow(row)
            
            logger.info(f"✅ Resumen CSV guardado en: {csv_path}")
            return str(csv_path)
            
        except Exception as e:
            logger.error(f"Error exportando CSV: {str(e)}")
            raise
    
    def load_answer_key(self, answer_key_path: str) -> Optional[Dict]:
        """
        Cargar clave de respuestas desde archivo JSON
        
        Args:
            answer_key_path: Ruta del archivo de clave de respuestas
            
        Returns:
            Diccionario con clave de respuestas o None si hay error
        """
        try:
            with open(answer_key_path, 'r', encoding='utf-8') as f:
                answer_key_data = json.load(f)
            
            # Extraer solo las respuestas si hay estructura compleja
            if 'answer_key' in answer_key_data:
                answer_key = answer_key_data['answer_key']
            else:
                answer_key = answer_key_data
            
            # Convertir claves a enteros
            converted_key = {}
            for k, v in answer_key.items():
                try:
                    converted_key[int(k)] = v
                except ValueError:
                    logger.warning(f"Clave de pregunta no válida: {k}")
            
            logger.info(f"✅ Clave de respuestas cargada: {len(converted_key)} preguntas")
            return converted_key
            
        except FileNotFoundError:
            logger.warning(f"Archivo de clave de respuestas no encontrado: {answer_key_path}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Error decodificando JSON de clave de respuestas: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error cargando clave de respuestas: {str(e)}")
            return None
    
    def validate_json_output(self, json_path: str) -> Dict:
        """
        Validar archivo JSON de salida
        
        Args:
            json_path: Ruta del archivo JSON a validar
            
        Returns:
            Diccionario con resultado de validación
        """
        validation_result = {
            'is_valid': False,
            'errors': [],
            'warnings': []
        }
        
        try:
            # Intentar cargar el archivo
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Validar estructura básica
            required_fields = ['metadata', 'responses', 'analysis', 'quality_flags']
            for field in required_fields:
                if field not in data:
                    validation_result['errors'].append(f"Campo requerido faltante: {field}")
            
            # Validar metadatos
            if 'metadata' in data:
                if 'processed_timestamp' not in data['metadata']:
                    validation_result['warnings'].append("Timestamp de procesamiento faltante")
            
            # Validar respuestas
            if 'responses' in data:
                if not isinstance(data['responses'], dict):
                    validation_result['errors'].append("Campo 'responses' debe ser un diccionario")
            
            # Si no hay errores, marcar como válido
            if not validation_result['errors']:
                validation_result['is_valid'] = True
            
            logger.debug(f"Validación JSON: {validation_result}")
            
        except FileNotFoundError:
            validation_result['errors'].append(f"Archivo no encontrado: {json_path}")
        except json.JSONDecodeError as e:
            validation_result['errors'].append(f"Error de formato JSON: {str(e)}")
        except Exception as e:
            validation_result['errors'].append(f"Error inesperado: {str(e)}")
        
        return validation_result