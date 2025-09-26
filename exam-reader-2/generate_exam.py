#!/usr/bin/env python3
"""
Generador de Exámenes PDF - Exam Reader
Script principal para generar hojas de respuestas en formato PDF

Uso:
    python generate_exam.py --title "Examen de Matemáticas" --questions 25
    python generate_exam.py --config exam_config.json --versions A B C
    python generate_exam.py --template quick --id MATH101 --output examen.pdf
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# Configurar el path para imports locales
sys.path.append(str(Path(__file__).parent))

from src.config import config
from src.utils.pdf_generator import PDFExamGenerator, ExamMetadata, ExamLayout

def setup_logging():
    """Configurar logging del sistema"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('exam_generator.log', encoding='utf-8')
        ]
    )

def load_exam_config(config_path: str) -> Dict:
    """Cargar configuración de examen desde archivo JSON"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"Error cargando configuración: {str(e)}")
        return {}

def create_quick_template(args) -> str:
    """Crear plantilla rápida de examen"""
    generator = PDFExamGenerator(config)
    
    exam_id = args.id or f"EXAM_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    title = args.title or f"Examen - {exam_id}"
    questions = args.questions or 25
    
    output_path = args.output or f"output/exam_templates/{exam_id}.pdf"
    
    return generator.create_exam_template(
        exam_id=exam_id,
        title=title,
        questions=questions,
        output_path=output_path
    )

def create_custom_exam(args) -> str:
    """Crear examen personalizado desde configuración"""
    if not args.config:
        raise ValueError("Se requiere archivo de configuración para examen personalizado")
    
    exam_config = load_exam_config(args.config)
    
    # Crear metadata desde configuración
    metadata = ExamMetadata(
        exam_id=exam_config.get('exam_id', 'CUSTOM_EXAM'),
        title=exam_config.get('title', 'Examen Personalizado'),
        subject=exam_config.get('subject', ''),
        course=exam_config.get('course', ''),
        date=exam_config.get('date', datetime.now().strftime('%d/%m/%Y')),
        version=exam_config.get('version', 'A'),
        duration_minutes=exam_config.get('duration_minutes', 90),
        total_questions=exam_config.get('total_questions', 25),
        instructions=exam_config.get('instructions', '')
    )
    
    # Configurar layout si está especificado
    layout = None
    if 'layout' in exam_config:
        layout_config = exam_config['layout']
        layout = ExamLayout(
            questions_per_page=layout_config.get('questions_per_page', 25),
            options_per_question=layout_config.get('options_per_question', 5),
            options=layout_config.get('options', ['A', 'B', 'C', 'D', 'E']),
            circle_radius=layout_config.get('circle_radius', 3.5),
            question_spacing=layout_config.get('question_spacing', 8),
            option_spacing=layout_config.get('option_spacing', 15)
        )
    
    generator = PDFExamGenerator(config)
    output_path = args.output or f"output/exam_templates/{metadata.exam_id}.pdf"
    
    success = generator.create_exam_sheet(metadata, output_path, layout)
    if success:
        return str(output_path)
    else:
        raise Exception("Error creando examen personalizado")

def create_multiple_versions(args) -> List[str]:
    """Crear múltiples versiones del examen"""
    if not args.config:
        raise ValueError("Se requiere archivo de configuración para múltiples versiones")
    
    exam_config = load_exam_config(args.config)
    
    # Crear metadata base
    base_metadata = ExamMetadata(
        exam_id=exam_config.get('exam_id', 'MULTI_EXAM'),
        title=exam_config.get('title', 'Examen Multi-Versión'),
        subject=exam_config.get('subject', ''),
        course=exam_config.get('course', ''),
        date=exam_config.get('date', datetime.now().strftime('%d/%m/%Y')),
        duration_minutes=exam_config.get('duration_minutes', 90),
        total_questions=exam_config.get('total_questions', 25),
        instructions=exam_config.get('instructions', '')
    )
    
    versions = args.versions or ['A', 'B']
    output_dir = args.output or "output/exam_templates"
    
    generator = PDFExamGenerator(config)
    return generator.create_batch_exams(base_metadata, versions, output_dir)

def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description='Generador de Exámenes PDF para Exam Reader',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos de uso:

  Plantilla rápida:
    python generate_exam.py --template quick --title "Examen de Física" --questions 30

  Examen personalizado:
    python generate_exam.py --template custom --config exam_config.json

  Múltiples versiones:
    python generate_exam.py --template batch --config exam_config.json --versions A B C D

  Especificar archivo de salida:
    python generate_exam.py --template quick --id MATH101 --output "mi_examen.pdf"
        """)
    
    # Argumentos principales
    parser.add_argument('--template', 
                       choices=['quick', 'custom', 'batch'],
                       default='quick',
                       help='Tipo de plantilla a generar (default: quick)')
    
    parser.add_argument('--config',
                       type=str,
                       help='Archivo de configuración JSON del examen')
    
    parser.add_argument('--output',
                       type=str,
                       help='Archivo de salida (para quick/custom) o directorio (para batch)')
    
    # Argumentos para plantilla rápida
    parser.add_argument('--id',
                       type=str,
                       help='ID único del examen')
    
    parser.add_argument('--title',
                       type=str,
                       help='Título del examen')
    
    parser.add_argument('--questions',
                       type=int,
                       help='Número de preguntas (default: 25)')
    
    # Argumentos para múltiples versiones
    parser.add_argument('--versions',
                       type=str,
                       nargs='+',
                       help='Versiones a generar (ej: A B C)')
    
    parser.add_argument('--verbose', '-v',
                       action='store_true',
                       help='Mostrar información detallada')
    
    args = parser.parse_args()
    
    # Configurar logging
    setup_logging()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("🚀 Iniciando Generador de Exámenes PDF")
        
        if args.template == 'quick':
            result = create_quick_template(args)
            logger.info(f"✅ Plantilla rápida creada: {result}")
            print(f"\n✅ Examen generado exitosamente:")
            print(f"📄 Archivo: {result}")
            
        elif args.template == 'custom':
            result = create_custom_exam(args)
            logger.info(f"✅ Examen personalizado creado: {result}")
            print(f"\n✅ Examen personalizado generado:")
            print(f"📄 Archivo: {result}")
            
        elif args.template == 'batch':
            results = create_multiple_versions(args)
            logger.info(f"✅ {len(results)} versiones creadas")
            print(f"\n✅ Múltiples versiones generadas:")
            for i, file_path in enumerate(results, 1):
                print(f"📄 Versión {i}: {file_path}")
        
        print(f"\n🎯 Para usar con Exam Reader:")
        print(f"   python main.py --image tu_imagen.jpg --answer-key answer_keys/exam_key_v1.json")
        
    except Exception as e:
        logger.error(f"❌ Error: {str(e)}")
        print(f"\n❌ Error generando examen: {str(e)}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())