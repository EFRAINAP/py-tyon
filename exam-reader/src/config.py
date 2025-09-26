"""
Configuración y constantes del proyecto Exam Reader
"""
import yaml
import os
from pathlib import Path

class Config:
    """Clase para manejar la configuración del proyecto"""
    
    def __init__(self, config_path="config.yaml"):
        self.config_path = config_path
        self.config = self._load_config()
        self._setup_paths()
    
    def _load_config(self):
        """Cargar configuración desde archivo YAML"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            print(f"⚠️ Archivo de configuración {self.config_path} no encontrado. Usando valores por defecto.")
            return self._default_config()
    
    def _default_config(self):
        """Configuración por defecto si no existe el archivo"""
        return {
            'detection': {
                'circle_threshold': 0.6,
                'min_circle_area': 100,
                'max_circle_area': 500,
                'gaussian_blur': [5, 5],
                'adaptive_threshold_C': 2,
                'morphology_kernel': [3, 3],
                'perspective_tolerance': 0.02
            },
            'image': {
                'target_width': 2480,
                'target_height': 3508,
                'min_dpi': 300,
                'max_file_size_mb': 50
            },
            'directories': {
                'input': 'input/scanned_exams',
                'output': 'output/results',
                'templates': 'templates',
                'processed_images': 'output/processed_images',
                'answer_keys': 'answer_keys'
            }
        }
    
    def _setup_paths(self):
        """Crear directorios si no existen"""
        base_path = Path.cwd()
        for dir_name in self.config['directories'].values():
            dir_path = base_path / dir_name
            dir_path.mkdir(parents=True, exist_ok=True)
    
    def get(self, section, key=None):
        """Obtener valor de configuración"""
        if key is None:
            return self.config.get(section, {})
        return self.config.get(section, {}).get(key)
    
    @property
    def detection_config(self):
        """Configuración de detección"""
        return self.get('detection')
    
    @property
    def image_config(self):
        """Configuración de imagen"""
        return self.get('image')
    
    @property
    def directories(self):
        """Directorios del proyecto"""
        return self.get('directories')

# Instancia global de configuración
config = Config()

# Constantes útiles
SUPPORTED_FORMATS = ['.jpg', '.jpeg', '.png', '.pdf', '.tiff', '.bmp']
ANSWER_OPTIONS = ['A', 'B', 'C', 'D', 'E']
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"