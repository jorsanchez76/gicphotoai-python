import requests
import json
#import uuid
from typing import Optional, Callable, Dict, Any, Union
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

@dataclass
class GichubUpload:
    """
    Clase equivalente a GichubUpload de Objective-C
    """
    name: str = ""
    size: int = 0
    is_directory: bool = False
    created: str = ""
    modified: str = ""

    @classmethod
    def from_dictionary(cls, dictionary: Optional[Dict[str, Any]]) -> 'GichubUpload':
        """
        Crea una instancia desde un diccionario
        """
        if not dictionary:
            return cls()
        
        return cls(
            name=dictionary.get("name", ""),
            size=int(dictionary.get("size", 0)),
            is_directory=bool(dictionary.get("isDirectory", False)),
            created=dictionary.get("created", ""),
            modified=dictionary.get("modified", "")
        )

    def to_dictionary(self) -> Dict[str, Any]:
        """
        Convierte la instancia a un diccionario
        """
        return {
            "name": self.name,
            "size": self.size,
            "isDirectory": self.is_directory,
            "created": self.created,
            "modified": self.modified
        }

@dataclass
class GichubUploadModel:
    """
    Clase equivalente a GichubUploadModel de Objective-C
    """
    status: bool = False
    message: str = ""
    gichub_uploads: List[GichubUpload] = field(default_factory=list)

    @classmethod
    def from_dictionary(cls, dictionary: Optional[Dict[str, Any]]) -> 'GichubUploadModel':
        """
        Crea una instancia desde un diccionario
        """
        if not dictionary:
            return cls()

        # Crear la instancia base
        instance = cls()
        instance.status=bool(dictionary.get("status", False)),
        instance.message=dictionary.get("message", "")
        
        # Procesar el array de archivos
        files_array = dictionary.get("files", [])
        instance.gichub_uploads = [
            GichubUpload.from_dictionary(file_dict) 
            for file_dict in files_array
        ]

        return instance

    def to_dictionary(self) -> Dict[str, Any]:
        """
        Convierte la instancia a un diccionario
        """
        return {
            "status": self.status,
            "message": self.message,
            "files": [
                upload.to_dictionary() 
                for upload in self.gichub_uploads
            ]
        }

    def __init__(self, data: Optional[Dict[str, Any]] = None):
        """
        Constructor que acepta un diccionario opcional
        """
        if data:
            model = self.from_dictionary(data)
            self.status = model.status
            self.message = model.message
            self.gichub_uploads = model.gichub_uploads
        else:
            self.status = False
            self.message = ""
            self.gichub_uploads = []

class GichubUploadService:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.api_key = api_key

    def gichub_upload(self, 
                 in_folder: str, 
                 to_filename: str, 
                 data_file: bytes,
                 completion: Callable[[Optional[GichubUploadModel], Optional[Exception]], None]) -> None:
        """
        Sube un archivo usando multipart/form-data
        """
        try:
            # Configurar solamente el API key en los headers
            headers = {
                "key": self.api_key
            }

            # Preparar los datos del formulario
            files = {
                'dataFile': ('datafile.dat', data_file, 'application/octet-stream')
            }
            
            data = {
                'inFolder': in_folder,
                'toFilename': to_filename
            }

            # Realizar la petición POST
            url = f"{self.base_url}/gichub/gichubUpload"
            response = requests.post(
                url=url,
                headers=headers,
                files=files,
                data=data
            )

            self._handle_response(response, completion)

        except Exception as error:
            completion(None, error)

    def gichub_move(self,
                    in_folder: str,
                    to_folder: str,
                    to_filename: str,
                    completion: Callable[[Optional[GichubUploadModel], Optional[Exception]], None]) -> None:
        """
        Mueve un archivo entre carpetas
        """
        try:
            headers = {
                "Content-Type": "application/json; charset=UTF-8",
                "key": self.api_key
            }

            data = {
                "inFolder": in_folder,
                "toFolder": to_folder,
                "toFilename": to_filename
            }

            url = f"{self.base_url}/gichub/gichubMove"
            response = requests.post(
                url=url,
                headers=headers,
                json=data
            )

            self._handle_response(response, completion)

        except Exception as error:
            completion(None, error)

    def gichub_list(self,
                    in_folder: str,
                    completion: Callable[[Optional[GichubUploadModel], Optional[Exception]], None]) -> None:
        """
        Lista los archivos en una carpeta
        """
        try:
            headers = {
                "Content-Type": "application/json; charset=UTF-8",
                "key": self.api_key
            }

            data = {
                "inFolder": in_folder
            }

            url = f"{self.base_url}/gichub/gichubList"
            response = requests.post(
                url=url,
                headers=headers,
                json=data
            )

            self._handle_response(response, completion)

        except Exception as error:
            completion(None, error)

    def gichub_delete(self,
                     in_folder: str,
                     to_filename: str,
                     completion: Callable[[Optional[GichubUploadModel], Optional[Exception]], None]) -> None:
        """
        Elimina un archivo
        """
        try:
            headers = {
                "Content-Type": "application/json; charset=UTF-8",
                "key": self.api_key
            }

            data = {
                "inFolder": in_folder,
                "toFilename": to_filename
            }

            url = f"{self.base_url}/gichub/gichubDelete"
            response = requests.post(
                url=url,
                headers=headers,
                json=data
            )

            self._handle_response(response, completion)

        except Exception as error:
            completion(None, error)

    def gichub_upload_with_verification(self,
                                      in_folder: str,
                                      to_filename: str,
                                      data_file: bytes,
                                      completion: Callable[[Optional[GichubUploadModel], Optional[Exception]], None],
                                      max_retries: int = 5,
                                      delay_seconds: int = 2) -> None:
        """
        Sube un archivo y verifica que esté disponible usando gichub_list
        """
        import time
        
        def handle_upload_completion(result: Optional[GichubUploadModel], error: Optional[Exception]):
            if error:
                completion(None, error)
                return
            
            # Verificar que el archivo esté disponible
            retry_count = 0
            while retry_count < max_retries:
                def handle_list_completion(list_result: Optional[GichubUploadModel], list_error: Optional[Exception]):
                    nonlocal retry_count
                    
                    if list_error:
                        retry_count += 1
                        if retry_count >= max_retries:
                            completion(None, Exception(f"Error verificando archivo tras {max_retries} intentos: {list_error}"))
                            return
                        time.sleep(delay_seconds)
                        self.gichub_list(in_folder, handle_list_completion)
                        return
                    
                    if list_result and list_result.gichub_uploads:
                        # Buscar el archivo en la lista
                        for upload in list_result.gichub_uploads:
                            if upload.name == to_filename:
                                completion(result, None)  # Archivo encontrado
                                return
                    
                    # Archivo no encontrado, reintentar
                    retry_count += 1
                    if retry_count >= max_retries:
                        completion(None, Exception(f"Archivo no encontrado tras {max_retries} intentos de verificación"))
                        return
                    
                    time.sleep(delay_seconds)
                    self.gichub_list(in_folder, handle_list_completion)
                
                self.gichub_list(in_folder, handle_list_completion)
                break
        
        # Realizar el upload inicial
        self.gichub_upload(in_folder, to_filename, data_file, handle_upload_completion)

    def _handle_response(self,
                        response: requests.Response,
                        completion: Callable[[Optional[GichubUploadModel], Optional[Exception]], None]) -> None:
        """
        Maneja la respuesta de las peticiones HTTP
        """
        if response.status_code == 200:
            try:
                json_data = response.json()
                gichub_upload = GichubUploadModel(json_data)
                completion(gichub_upload, None)
            except json.JSONDecodeError as json_error:
                completion(None, json_error)
        else:
            error = Exception(
                f"Error en la petición: HTTP Status Code {response.status_code}"
            )
            completion(None, error)

# Ejemplo de uso
def handle_completion(result: Optional[GichubUploadModel], error: Optional[Exception]):
    if error:
        print(f"Error: {error}")
        return
    
    if result:
        print("Operación exitosa:")
        print(result.__dict__)

# Configuración y uso
"""
CONSTANT_BASE_URL = "https://tu-api-base-url"
CONSTANT_KEY = "tu-api-key"

service = GichubUploadService(CONSTANT_BASE_URL, CONSTANT_KEY)

# Ejemplo de upload
with open('archivo.dat', 'rb') as f:
    data_file = f.read()
    service.gichub_upload("carpeta_entrada", "archivo.dat", data_file, handle_completion)

# Ejemplo de move
service.gichub_move("carpeta_origen", "carpeta_destino", "archivo.dat", handle_completion)

# Ejemplo de list
service.gichub_list("carpeta", handle_completion)

# Ejemplo de delete
service.gichub_delete("carpeta", "archivo.dat", handle_completion)
"""
