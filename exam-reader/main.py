#!/usr/bin/env python3
"""
Exam Reader - Sistema de lectura automática de hojas de respuestas
Punto de entrada principal del sistema

Uso:
    python main.py --image ruta/imagen.jpg
    python main.py --batch ruta/carpeta/
    python main.py --config config.yaml --answer-key clave.json
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List, Optional

# Configurar el path para imports locales
sys.path.append(str(Path(__file__).parent))

from src.config import config
from src.utils.image_processor import ImageProcessor
from src.utils.circle_detector import CircleDetector
from src.utils.answer_mapper import AnswerMapper
from src.utils.json_generator import JSONGenerator

def setup_logging(level: str = "INFO"):
    """Configurar logging del sistema"""
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('exam_reader.log', encoding='utf-8')
        ]
    )

class ExamReader:
    """Clase principal del sistema de lectura de exámenes"""
    
    def __init__(self, config_path: str = None, answer_key_path: str = None):
        """
        Inicializar el sistema de lectura de exámenes
        
        Args:
            config_path: Ruta del archivo de configuración
            answer_key_path: Ruta del archivo de clave de respuestas
        """
        self.logger = logging.getLogger(__name__)
        
        # Cargar configuración
        if config_path:
            self.config = config.__class__(config_path)
        else:
            self.config = config
        
        # Inicializar componentes
        self.image_processor = ImageProcessor(self.config.image_config)
        self.circle_detector = CircleDetector(self.config.detection_config)
        self.answer_mapper = AnswerMapper(self.config.config)
        self.json_generator = JSONGenerator(self.config.config)
        
        # Cargar clave de respuestas si está disponible
        self.answer_key = None
        if answer_key_path:
            self.answer_key = self.json_generator.load_answer_key(answer_key_path)
        
        self.logger.info("✅ Exam Reader inicializado correctamente")
    
    def process_single_exam(self, image_path: str, 
                           student_id: str = None,
                           exam_id: str = None,
                           save_debug: bool = False) -> dict:
        """
        Procesar un solo examen
        
        Args:
            image_path: Ruta de la imagen del examen
            student_id: ID del estudiante (opcional)
            exam_id: ID del examen (opcional)
            save_debug: Guardar imágenes de debug
            
        Returns:
            Diccionario con el resultado del procesamiento
        """
        result = {
            'success': False,
            'exam_result': None,
            'output_file': None,
            'errors': []
        }
        
        try:
            self.logger.info(f"🔄 Procesando examen: {Path(image_path).name}")
            
            # 1. Procesar imagen
            image_result = self.image_processor.process_image_pipeline(
                image_path, save_debug=save_debug
            )
            
            if not image_result['success']:
                result['errors'].extend(image_result['warnings'])
                return result
            
            processed_image = image_result['processed_image']
            quality_metrics = image_result['quality_metrics']
            
            # 2. Detectar y analizar círculos
            detection_result = self.circle_detector.detect_and_analyze(processed_image)
            
            if not detection_result['success']:
                result['errors'].extend(detection_result['warnings'])
                return result
            
            answer_regions = detection_result['answer_regions']
            
            # 3. Mapear respuestas
            responses = self.answer_mapper.map_circles_to_responses(answer_regions)
            
            # 4. Extraer ID del estudiante si no se proporciona
            if student_id is None:
                extracted_id = self.answer_mapper.extract_student_id(processed_image)
                student_id = extracted_id
            
            # 5. Crear resultado del examen
            exam_result = self.answer_mapper.create_exam_result(
                responses=responses,
                quality_metrics=quality_metrics,
                image_file=Path(image_path).name,
                student_id=student_id,
                exam_id=exam_id,
                answer_key=self.answer_key
            )
            
            # 6. Guardar resultado en JSON
            output_file = self.json_generator.save_exam_result(exam_result)
            
            # 7. Guardar imagen de visualización si está en modo debug
            if save_debug:
                self._save_debug_visualization(processed_image, answer_regions, image_path)
            
            result.update({
                'success': True,
                'exam_result': exam_result,
                'output_file': output_file
            })
            
            self.logger.info(f"✅ Examen procesado exitosamente: {Path(image_path).name}")
            
        except Exception as e:
            error_msg = f"Error procesando examen {image_path}: {str(e)}"
            self.logger.error(error_msg)
            result['errors'].append(error_msg)
        
        return result
    
    def process_batch(self, input_directory: str, 
                     file_pattern: str = "*.jpg",
                     save_debug: bool = False) -> dict:
        """
        Procesar múltiples exámenes en lote
        
        Args:
            input_directory: Directorio con imágenes de exámenes
            file_pattern: Patrón de archivos a procesar
            save_debug: Guardar imágenes de debug
            
        Returns:
            Diccionario con resultados del procesamiento en lote
        """
        batch_result = {
            'success': False,
            'processed_count': 0,
            'failed_count': 0,
            'exam_results': [],
            'output_files': [],
            'errors': []
        }
        
        try:
            input_path = Path(input_directory)
            if not input_path.exists():
                batch_result['errors'].append(f"Directorio no encontrado: {input_directory}")
                return batch_result
            
            # Buscar archivos de imagen
            image_files = list(input_path.glob(file_pattern))
            image_files.extend(input_path.glob("*.png"))
            image_files.extend(input_path.glob("*.jpeg"))
            image_files.extend(input_path.glob("*.tiff"))
            
            if not image_files:
                batch_result['errors'].append(f"No se encontraron imágenes en: {input_directory}")
                return batch_result
            
            self.logger.info(f"🔄 Procesando lote de {len(image_files)} imágenes")
            
            # Procesar cada imagen
            for image_file in image_files:
                try:
                    result = self.process_single_exam(
                        str(image_file), 
                        save_debug=save_debug
                    )
                    
                    if result['success']:
                        batch_result['processed_count'] += 1
                        batch_result['exam_results'].append(result['exam_result'])
                        batch_result['output_files'].append(result['output_file'])
                    else:
                        batch_result['failed_count'] += 1
                        batch_result['errors'].extend(result['errors'])
                        
                except Exception as e:
                    batch_result['failed_count'] += 1
                    error_msg = f"Error en archivo {image_file}: {str(e)}"
                    batch_result['errors'].append(error_msg)
                    self.logger.error(error_msg)
            
            # Generar resumen del lote
            if batch_result['exam_results']:
                summary_files = self.json_generator.save_batch_results(
                    batch_result['exam_results']
                )
                batch_result['summary_files'] = summary_files
                
                # Exportar CSV
                csv_file = self.json_generator.export_csv_summary(
                    batch_result['exam_results']
                )
                batch_result['csv_file'] = csv_file
            
            batch_result['success'] = batch_result['processed_count'] > 0
            
            self.logger.info(f"✅ Lote procesado: {batch_result['processed_count']} exitosos, "
                           f"{batch_result['failed_count']} fallidos")
            
        except Exception as e:
            error_msg = f"Error en procesamiento de lote: {str(e)}"
            self.logger.error(error_msg)
            batch_result['errors'].append(error_msg)
        
        return batch_result
    
    def _save_debug_visualization(self, image, answer_regions, original_path):
        """Guardar imagen de visualización con círculos detectados"""
        try:
            # Crear lista de círculos de todas las regiones
            all_circles = []
            for region in answer_regions:
                all_circles.extend(region.circles)
            
            # Generar visualización
            vis_image = self.circle_detector.visualize_detections(image, all_circles)
            
            # Guardar imagen
            debug_dir = Path("output/processed_images")
            debug_dir.mkdir(exist_ok=True)
            
            base_name = Path(original_path).stem
            vis_path = debug_dir / f"{base_name}_detections.jpg"
            
            import cv2
            cv2.imwrite(str(vis_path), vis_image)
            
            self.logger.debug(f"Visualización guardada: {vis_path}")
            
        except Exception as e:
            self.logger.warning(f"Error guardando visualización: {str(e)}")

def main():
    """Función principal del programa"""
    parser = argparse.ArgumentParser(
        description="Exam Reader - Sistema de lectura automática de hojas de respuestas",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:
  python main.py --image examen.jpg
  python main.py --batch input/scanned_exams/
  python main.py --image examen.jpg --answer-key clave.json --student-id 123456
  python main.py --batch input/ --debug --config mi_config.yaml
        """
    )
    
    # Argumentos principales
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--image', '-i', 
                      help='Procesar una sola imagen de examen')
    group.add_argument('--batch', '-b', 
                      help='Procesar múltiples imágenes en un directorio')
    
    # Argumentos opcionales
    parser.add_argument('--config', '-c', 
                       help='Archivo de configuración personalizado')
    parser.add_argument('--answer-key', '-k', 
                       help='Archivo JSON con clave de respuestas')
    parser.add_argument('--student-id', '-s', 
                       help='ID del estudiante (solo para imagen única)')
    parser.add_argument('--exam-id', '-e', 
                       help='ID del examen (solo para imagen única)')
    parser.add_argument('--pattern', '-p', default='*.jpg',
                       help='Patrón de archivos para modo batch (default: *.jpg)')
    parser.add_argument('--debug', '-d', action='store_true',
                       help='Activar modo debug (guardar imágenes de procesamiento)')
    parser.add_argument('--log-level', '-l', default='INFO',
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Nivel de logging (default: INFO)')
    
    args = parser.parse_args()
    
    # Configurar logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    try:
        # Inicializar el sistema
        exam_reader = ExamReader(
            config_path=args.config,
            answer_key_path=args.answer_key
        )
        
        # Procesar según el modo
        if args.image:
            # Modo imagen única
            logger.info(f"🎯 Modo imagen única: {args.image}")
            
            result = exam_reader.process_single_exam(
                image_path=args.image,
                student_id=args.student_id,
                exam_id=args.exam_id,
                save_debug=args.debug
            )
            
            if result['success']:
                print(f"✅ Examen procesado exitosamente")
                print(f"📄 Resultado guardado en: {result['output_file']}")
                
                # Mostrar resumen
                exam_result = result['exam_result']
                print(f"👤 Estudiante: {exam_result.student_id or 'No identificado'}")
                print(f"📊 Puntuación: {exam_result.analysis['score']} "
                      f"({exam_result.analysis['percentage']}%)")
                print(f"📝 Respondidas: {exam_result.analysis['answered']}/{exam_result.analysis['total_questions']}")
                
            else:
                print("❌ Error procesando examen:")
                for error in result['errors']:
                    print(f"   - {error}")
                sys.exit(1)
        
        else:
            # Modo batch
            logger.info(f"📚 Modo batch: {args.batch}")
            
            result = exam_reader.process_batch(
                input_directory=args.batch,
                file_pattern=args.pattern,
                save_debug=args.debug
            )
            
            if result['success']:
                print(f"✅ Lote procesado exitosamente")
                print(f"📊 Resultados: {result['processed_count']} exitosos, "
                      f"{result['failed_count']} fallidos")
                
                if 'summary_files' in result:
                    print(f"📄 Resumen guardado en: {result['summary_files']['summary_file']}")
                
                if 'csv_file' in result:
                    print(f"📊 CSV exportado en: {result['csv_file']}")
                
            else:
                print("❌ Error en procesamiento de lote:")
                for error in result['errors']:
                    print(f"   - {error}")
                sys.exit(1)
        
    except KeyboardInterrupt:
        logger.info("❌ Procesamiento interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        logger.error(f"❌ Error fatal: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()