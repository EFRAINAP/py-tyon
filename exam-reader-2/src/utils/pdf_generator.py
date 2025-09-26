"""
Generador de exámenes en PDF para el sistema Exam Reader
Crea hojas de respuestas optimizadas para detección automática
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import qrcode
from io import BytesIO

# Imports para PDF
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, inch
from reportlab.pdfgen import canvas
from reportlab.lib.colors import black, white, lightgrey
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

logger = logging.getLogger(__name__)

@dataclass
class ExamLayout:
    """Configuración de layout del examen"""
    questions_per_page: int = 25
    options_per_question: int = 5
    options: List[str] = None
    circle_radius: float = 3.5  # mm
    question_spacing: float = 8  # mm
    option_spacing: float = 15  # mm
    margin_left: float = 20  # mm
    margin_top: float = 25  # mm
    
    def __post_init__(self):
        if self.options is None:
            self.options = ['A', 'B', 'C', 'D', 'E'][:self.options_per_question]

@dataclass
class ExamMetadata:
    """Metadatos del examen"""
    exam_id: str
    title: str
    subject: str
    course: str
    date: str
    version: str = "A"
    duration_minutes: int = 90
    total_questions: int = 25
    instructions: str = ""

class PDFExamGenerator:
    """Generador de exámenes en formato PDF"""
    
    def __init__(self, config: Dict = None):
        """
        Inicializar el generador de PDFs
        
        Args:
            config: Configuración del sistema
        """
        self.config = config or {}
        self.layout = ExamLayout()
        
        # Configuración de página A4
        self.page_width, self.page_height = A4
        
        logger.info("✅ PDF Generator inicializado")
    
    def create_exam_sheet(self, 
                         metadata: ExamMetadata, 
                         output_path: str,
                         layout: ExamLayout = None) -> bool:
        """
        Crear una hoja de respuestas en PDF
        
        Args:
            metadata: Información del examen
            output_path: Ruta de salida del PDF
            layout: Configuración de layout (opcional)
            
        Returns:
            True si se creó exitosamente
        """
        try:
            if layout:
                self.layout = layout
            
            # Crear documento PDF
            c = canvas.Canvas(str(output_path), pagesize=A4)
            
            # Dibujar encabezado
            self._draw_header(c, metadata)
            
            # Dibujar área de información del estudiante
            self._draw_student_info_area(c)
            
            # Dibujar grid de respuestas
            self._draw_answer_grid(c, metadata.total_questions)
            
            # Dibujar código QR con metadata
            self._draw_qr_code(c, metadata)
            
            # Dibujar marcas de referencia para alineación
            self._draw_alignment_marks(c)
            
            # Dibujar instrucciones
            self._draw_instructions(c, metadata)
            
            # Finalizar PDF
            c.save()
            
            logger.info(f"✅ Hoja de respuestas creada: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error creando hoja de respuestas: {str(e)}")
            return False
    
    def _draw_header(self, c: canvas.Canvas, metadata: ExamMetadata):
        """Dibujar encabezado del examen"""
        # Título principal
        c.setFont("Helvetica-Bold", 16)
        c.drawString(20*mm, (297-15)*mm, metadata.title)
        
        # Información del curso
        c.setFont("Helvetica", 12)
        c.drawString(20*mm, (297-22)*mm, f"Curso: {metadata.course} - {metadata.subject}")
        c.drawString(20*mm, (297-28)*mm, f"Fecha: {metadata.date}")
        c.drawString(120*mm, (297-28)*mm, f"Versión: {metadata.version}")
        c.drawString(160*mm, (297-28)*mm, f"Duración: {metadata.duration_minutes} min")
        
        # Línea separadora
        c.line(20*mm, (297-35)*mm, 190*mm, (297-35)*mm)
    
    def _draw_student_info_area(self, c: canvas.Canvas):
        """Dibujar área de información del estudiante"""
        y_start = (297-45)*mm
        
        c.setFont("Helvetica-Bold", 10)
        c.drawString(20*mm, y_start, "INFORMACIÓN DEL ESTUDIANTE")
        
        c.setFont("Helvetica", 9)
        # Nombre
        c.drawString(20*mm, y_start - 8*mm, "Nombre:")
        c.line(35*mm, y_start - 8*mm, 120*mm, y_start - 8*mm)
        
        # ID/Código
        c.drawString(125*mm, y_start - 8*mm, "ID/Código:")
        c.line(145*mm, y_start - 8*mm, 190*mm, y_start - 8*mm)
        
        # Firma
        c.drawString(20*mm, y_start - 15*mm, "Firma:")
        c.line(35*mm, y_start - 15*mm, 90*mm, y_start - 15*mm)
        
        # Fecha
        c.drawString(95*mm, y_start - 15*mm, "Fecha:")
        c.line(110*mm, y_start - 15*mm, 190*mm, y_start - 15*mm)
        
        # Marco alrededor
        c.rect(18*mm, y_start - 20*mm, 174*mm, 22*mm)
    
    def _draw_answer_grid(self, c: canvas.Canvas, total_questions: int):
        """Dibujar grid de círculos de respuestas"""
        start_x = self.layout.margin_left * mm
        start_y = (297 - 80) * mm  # Comenzar después del área de estudiante
        
        # Determinar columnas según número de preguntas
        if total_questions <= 25:
            columns = 1
            questions_per_column = total_questions
        elif total_questions <= 50:
            columns = 2
            questions_per_column = 25
        else:
            columns = 3
            questions_per_column = 34
        
        column_width = 80*mm
        
        c.setFont("Helvetica-Bold", 8)
        
        for col in range(columns):
            col_x = start_x + (col * column_width)
            
            # Encabezado de opciones
            for i, option in enumerate(self.layout.options):
                option_x = col_x + 25*mm + (i * self.layout.option_spacing*mm)
                c.drawString(option_x, start_y + 5*mm, option)
            
            # Preguntas para esta columna
            start_question = col * questions_per_column + 1
            end_question = min(start_question + questions_per_column, total_questions + 1)
            
            for q_num in range(start_question, end_question):
                y_pos = start_y - ((q_num - start_question) * self.layout.question_spacing*mm)
                
                # Número de pregunta
                c.setFont("Helvetica", 8)
                c.drawRightString(col_x + 20*mm, y_pos, f"{q_num}.")
                
                # Círculos de opciones
                for i, option in enumerate(self.layout.options):
                    circle_x = col_x + 25*mm + (i * self.layout.option_spacing*mm)
                    
                    # Dibujar círculo vacío
                    c.circle(circle_x, y_pos + 2*mm, self.layout.circle_radius*mm, 
                            stroke=1, fill=0)
    
    def _draw_qr_code(self, c: canvas.Canvas, metadata: ExamMetadata):
        """Dibujar código QR con metadata del examen"""
        try:
            # Crear datos para QR
            qr_data = {
                "exam_id": metadata.exam_id,
                "version": metadata.version,
                "total_questions": metadata.total_questions,
                "options": self.layout.options,
                "generated": datetime.now().isoformat()
            }
            
            # Generar QR code
            qr = qrcode.QRCode(version=1, box_size=2, border=1)
            qr.add_data(json.dumps(qr_data, separators=(',', ':')))
            qr.make(fit=True)
            
            # Convertir a imagen PIL
            qr_img = qr.make_image(fill_color="black", back_color="white")
            
            # Guardar temporalmente y dibujar
            temp_qr = BytesIO()
            qr_img.save(temp_qr, 'PNG')
            temp_qr.seek(0)
            
            # Posicionar QR en esquina superior derecha
            c.drawInlineImage(temp_qr, 170*mm, 270*mm, width=20*mm, height=20*mm)
            
            # Etiqueta del QR
            c.setFont("Helvetica", 6)
            c.drawString(170*mm, 268*mm, "Código de verificación")
            
        except Exception as e:
            # Si hay error con QR, dibujar un cuadro simple
            logger.warning(f"Error generando QR code: {str(e)}")
            c.rect(170*mm, 270*mm, 20*mm, 20*mm, stroke=1, fill=0)
            c.setFont("Helvetica", 6)
            c.drawString(170*mm, 268*mm, f"ID: {metadata.exam_id}")
    
    def _draw_alignment_marks(self, c: canvas.Canvas):
        """Dibujar marcas de alineación para procesamiento automático"""
        # Marcas en las esquinas
        mark_size = 3*mm
        
        # Esquina superior izquierda
        c.rect(10*mm, 287*mm, mark_size, mark_size, stroke=1, fill=1)
        
        # Esquina superior derecha
        c.rect(197*mm, 287*mm, mark_size, mark_size, stroke=1, fill=1)
        
        # Esquina inferior izquierda
        c.rect(10*mm, 7*mm, mark_size, mark_size, stroke=1, fill=1)
        
        # Esquina inferior derecha
        c.rect(197*mm, 7*mm, mark_size, mark_size, stroke=1, fill=1)
        
        # Marcas laterales para detección de orientación
        for y in [50*mm, 150*mm, 250*mm]:
            c.circle(7*mm, y, 1*mm, stroke=1, fill=1)
            c.circle(203*mm, y, 1*mm, stroke=1, fill=1)
    
    def _draw_instructions(self, c: canvas.Canvas, metadata: ExamMetadata):
        """Dibujar instrucciones para el estudiante"""
        y_start = 25*mm
        
        c.setFont("Helvetica-Bold", 8)
        c.drawString(20*mm, y_start, "INSTRUCCIONES:")
        
        instructions = [
            "• Marque CLARAMENTE el círculo de su respuesta con lápiz oscuro",
            "• Marque solo UNA respuesta por pregunta",
            "• Para cambiar una respuesta, borre completamente la marca anterior",
            "• No haga marcas fuera de los círculos",
            "• Mantenga la hoja limpia y sin dobleces"
        ]
        
        if metadata.instructions:
            instructions.insert(0, f"• {metadata.instructions}")
        
        c.setFont("Helvetica", 7)
        for i, instruction in enumerate(instructions):
            c.drawString(20*mm, y_start - (5 + i*3)*mm, instruction)
    
    def create_exam_template(self, 
                           exam_id: str,
                           title: str,
                           questions: int = 25,
                           output_path: str = None) -> str:
        """
        Crear plantilla de examen rápida
        
        Args:
            exam_id: ID único del examen
            title: Título del examen
            questions: Número de preguntas
            output_path: Ruta de salida (opcional)
            
        Returns:
            Ruta del archivo generado
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"output/exam_templates/exam_{exam_id}_{timestamp}.pdf"
        
        # Crear directorio si no existe
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Crear metadata
        metadata = ExamMetadata(
            exam_id=exam_id,
            title=title,
            subject="Examen",
            course="",
            date=datetime.now().strftime("%d/%m/%Y"),
            total_questions=questions
        )
        
        # Crear hoja de respuestas
        success = self.create_exam_sheet(metadata, output_path)
        
        if success:
            logger.info(f"✅ Plantilla creada: {output_path}")
            return str(output_path)
        else:
            raise Exception("Error creando plantilla de examen")
    
    def create_batch_exams(self, 
                          base_metadata: ExamMetadata,
                          versions: List[str],
                          output_dir: str = "output/exam_templates") -> List[str]:
        """
        Crear múltiples versiones de un examen
        
        Args:
            base_metadata: Metadata base del examen
            versions: Lista de versiones (A, B, C, etc.)
            output_dir: Directorio de salida
            
        Returns:
            Lista de rutas de archivos generados
        """
        created_files = []
        
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        for version in versions:
            # Copiar metadata y actualizar versión
            version_metadata = ExamMetadata(
                exam_id=f"{base_metadata.exam_id}_v{version}",
                title=base_metadata.title,
                subject=base_metadata.subject,
                course=base_metadata.course,
                date=base_metadata.date,
                version=version,
                duration_minutes=base_metadata.duration_minutes,
                total_questions=base_metadata.total_questions,
                instructions=base_metadata.instructions
            )
            
            output_path = f"{output_dir}/exam_{base_metadata.exam_id}_version_{version}.pdf"
            
            if self.create_exam_sheet(version_metadata, output_path):
                created_files.append(output_path)
                logger.info(f"✅ Versión {version} creada: {output_path}")
            
        return created_files