"""
Procesador de imágenes para el sistema Exam Reader
Maneja la carga, preprocesamiento y transformaciones de imágenes
"""
import cv2
import numpy as np
from PIL import Image
import logging
from pathlib import Path
from typing import Tuple, Optional, List
import imutils

logger = logging.getLogger(__name__)

class ImageProcessor:
    """Clase principal para procesamiento de imágenes de hojas de respuestas"""
    
    def __init__(self, config=None):
        """
        Inicializar el procesador de imágenes
        
        Args:
            config: Configuración del sistema (opcional)
        """
        self.config = config or {}
        self.target_width = self.config.get('target_width', 2480)
        self.target_height = self.config.get('target_height', 3508)
        
    def load_image(self, image_path: str) -> Optional[np.ndarray]:
        """
        Cargar imagen desde archivo
        
        Args:
            image_path: Ruta del archivo de imagen
            
        Returns:
            Imagen como array de NumPy o None si hay error
        """
        try:
            # Intentar cargar con OpenCV primero
            image = cv2.imread(str(image_path))
            
            if image is None:
                # Intentar con PIL si OpenCV falla
                pil_image = Image.open(image_path)
                image = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            
            if image is None:
                logger.error(f"No se pudo cargar la imagen: {image_path}")
                return None
                
            logger.info(f"✅ Imagen cargada: {image_path} - Dimensiones: {image.shape}")
            return image
            
        except Exception as e:
            logger.error(f"Error al cargar imagen {image_path}: {str(e)}")
            return None
    
    def preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocesar imagen: convertir a escala de grises y aplicar filtros
        
        Args:
            image: Imagen original en color
            
        Returns:
            Imagen preprocesada en escala de grises
        """
        # Convertir a escala de grises
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image.copy()
        
        # Aplicar filtro Gaussiano para reducir ruido
        blur_kernel = self.config.get('gaussian_blur', [5, 5])
        blurred = cv2.GaussianBlur(gray, tuple(blur_kernel), 0)
        
        logger.debug(f"Imagen preprocesada - Dimensiones: {blurred.shape}")
        return blurred
    
    def apply_threshold(self, image: np.ndarray, method='adaptive') -> np.ndarray:
        """
        Aplicar threshold a la imagen
        
        Args:
            image: Imagen en escala de grises
            method: Método de threshold ('adaptive', 'binary', 'otsu')
            
        Returns:
            Imagen binarizada
        """
        if method == 'adaptive':
            threshold_C = self.config.get('adaptive_threshold_C', 2)
            thresh = cv2.adaptiveThreshold(
                image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, threshold_C
            )
        elif method == 'otsu':
            _, thresh = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        else:  # binary
            _, thresh = cv2.threshold(image, 127, 255, cv2.THRESH_BINARY)
        
        logger.debug(f"Threshold aplicado - Método: {method}")
        return thresh
    
    def detect_document_contour(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Detectar el contorno principal del documento
        
        Args:
            image: Imagen preprocesada
            
        Returns:
            Coordenadas del contorno principal o None si no se encuentra
        """
        # Aplicar threshold
        thresh = self.apply_threshold(image, method='adaptive')
        
        # Encontrar contornos
        contours = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = imutils.grab_contours(contours)
        
        if not contours:
            logger.warning("No se encontraron contornos en la imagen")
            return None
        
        # Encontrar el contorno más grande (debería ser la hoja)
        largest_contour = max(contours, key=cv2.contourArea)
        
        # Aproximar el contorno a un polígono
        epsilon = 0.02 * cv2.arcLength(largest_contour, True)
        approx = cv2.approxPolyDP(largest_contour, epsilon, True)
        
        # Verificar que el contorno tenga 4 puntos (hoja rectangular)
        if len(approx) == 4:
            logger.debug("✅ Contorno de documento detectado correctamente")
            return approx
        else:
            logger.warning(f"Contorno no rectangular detectado ({len(approx)} puntos)")
            # Intentar usar el rectángulo mínimo que encierre el contorno
            rect = cv2.minAreaRect(largest_contour)
            box = cv2.boxPoints(rect)
            return np.array(box, dtype=np.int32)
    
    def correct_perspective(self, image: np.ndarray, contour: np.ndarray) -> np.ndarray:
        """
        Corregir la perspectiva de la imagen usando el contorno detectado
        
        Args:
            image: Imagen original
            contour: Contorno de 4 puntos del documento
            
        Returns:
            Imagen con perspectiva corregida
        """
        # Ordenar los puntos del contorno
        rect = self._order_points(contour.reshape(4, 2))
        
        # Calcular las dimensiones del rectángulo de destino
        (tl, tr, br, bl) = rect
        
        widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        maxWidth = max(int(widthA), int(widthB))
        
        heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        maxHeight = max(int(heightA), int(heightB))
        
        # Crear puntos de destino
        dst = np.array([
            [0, 0],
            [maxWidth - 1, 0],
            [maxWidth - 1, maxHeight - 1],
            [0, maxHeight - 1]
        ], dtype="float32")
        
        # Aplicar transformación de perspectiva
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
        
        logger.debug(f"Perspectiva corregida - Nueva dimensión: {warped.shape}")
        return warped
    
    def resize_image(self, image: np.ndarray) -> np.ndarray:
        """
        Redimensionar imagen a tamaño estándar
        
        Args:
            image: Imagen a redimensionar
            
        Returns:
            Imagen redimensionada
        """
        resized = cv2.resize(image, (self.target_width, self.target_height))
        logger.debug(f"Imagen redimensionada a: {resized.shape}")
        return resized
    
    def calculate_image_quality(self, image: np.ndarray) -> dict:
        """
        Calcular métricas de calidad de la imagen
        
        Args:
            image: Imagen a evaluar
            
        Returns:
            Diccionario con métricas de calidad
        """
        # Calcular nitidez usando la varianza del Laplaciano
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        sharpness = min(laplacian_var / 1000.0, 1.0)  # Normalizar
        
        # Calcular contraste
        contrast = gray.std() / 255.0
        
        # Calcular brillo promedio
        brightness = gray.mean() / 255.0
        
        quality_metrics = {
            'image_sharpness': round(sharpness, 3),
            'contrast': round(contrast, 3),
            'brightness': round(brightness, 3),
            'resolution': f"{image.shape[1]}x{image.shape[0]}",
            'overall_quality_score': round((sharpness + contrast) / 2, 3)
        }
        
        logger.debug(f"Métricas de calidad calculadas: {quality_metrics}")
        return quality_metrics
    
    def _order_points(self, pts: np.ndarray) -> np.ndarray:
        """
        Ordenar puntos en orden: top-left, top-right, bottom-right, bottom-left
        
        Args:
            pts: Array de 4 puntos
            
        Returns:
            Puntos ordenados
        """
        rect = np.zeros((4, 2), dtype="float32")
        
        # Top-left tendrá la suma más pequeña
        # Bottom-right tendrá la suma más grande
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]
        
        # Top-right tendrá la diferencia más pequeña
        # Bottom-left tendrá la diferencia más grande
        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]
        
        return rect
    
    def process_image_pipeline(self, image_path: str, save_debug=False) -> dict:
        """
        Pipeline completo de procesamiento de imagen
        
        Args:
            image_path: Ruta de la imagen a procesar
            save_debug: Si guardar imágenes de debug
            
        Returns:
            Diccionario con imagen procesada y métricas
        """
        result = {
            'success': False,
            'processed_image': None,
            'quality_metrics': {},
            'warnings': []
        }
        
        try:
            # 1. Cargar imagen
            original_image = self.load_image(image_path)
            if original_image is None:
                result['warnings'].append("No se pudo cargar la imagen")
                return result
            
            # 2. Preprocesar
            preprocessed = self.preprocess_image(original_image)
            
            # 3. Detectar contorno del documento
            contour = self.detect_document_contour(preprocessed)
            
            if contour is not None:
                # 4. Corregir perspectiva
                corrected = self.correct_perspective(original_image, contour)
            else:
                result['warnings'].append("No se pudo detectar contorno del documento")
                corrected = original_image
            
            # 5. Redimensionar a tamaño estándar
            final_image = self.resize_image(corrected)
            
            # 6. Calcular métricas de calidad
            quality_metrics = self.calculate_image_quality(final_image)
            
            # Guardar imágenes de debug si se solicita
            if save_debug:
                self._save_debug_images(image_path, original_image, preprocessed, final_image)
            
            result.update({
                'success': True,
                'processed_image': final_image,
                'quality_metrics': quality_metrics
            })
            
            logger.info(f"✅ Imagen procesada exitosamente: {Path(image_path).name}")
            
        except Exception as e:
            logger.error(f"Error en pipeline de procesamiento: {str(e)}")
            result['warnings'].append(f"Error en procesamiento: {str(e)}")
        
        return result
    
    def _save_debug_images(self, original_path: str, original: np.ndarray, 
                          preprocessed: np.ndarray, final: np.ndarray):
        """Guardar imágenes de debug para análisis"""
        try:
            debug_dir = Path("output/processed_images")
            debug_dir.mkdir(exist_ok=True)
            
            base_name = Path(original_path).stem
            
            cv2.imwrite(str(debug_dir / f"{base_name}_original.jpg"), original)
            cv2.imwrite(str(debug_dir / f"{base_name}_preprocessed.jpg"), preprocessed)
            cv2.imwrite(str(debug_dir / f"{base_name}_final.jpg"), final)
            
            logger.debug(f"Imágenes de debug guardadas para: {base_name}")
            
        except Exception as e:
            logger.warning(f"No se pudieron guardar imágenes de debug: {str(e)}")