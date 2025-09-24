import datetime
import json
import socket
import ssl
from urllib.parse import urlparse
import replicate
import requests
import os
import sys
from typing import Optional, Dict, Any, List
from GichubUpload import GichubUploadModel, GichubUploadService
import GicEncrypt
import firebase_admin
from firebase_admin import credentials, messaging
from firebase_admin import exceptions
import time

# JSR 20250512a: Se estan haciendo pruebas para entrenamiento fal
#https://fal.ai/models/fal-ai/turbo-flux-trainer/api?platform=python
#    Install the client
#    #
#    The client provides a convenient way to interact with the model API.
#    pip install fal-client
#    Setup your API Key
#    #
#    Set FAL_KEY as an environment variable in your runtime.
#    export FAL_KEY="YOUR_API_KEY"
#    Las variables de entorno se han colocado en /Users/{user}/.zshrc
import fal_client

# Identificador de la computadora que realizará el proceso
my_computer_id = ""

#access_token = os.environ.get("HUGGINGFACE_HUB_TOKEN")
#if access_token:
#    set_access_token(access_token)
#else:
#    raise ValueError("No se ha configurado el token de acceso. Asegúrate de configurar la variable de entorno HUGGINGFACE_HUB_TOKEN o usar set_access_token.")
#from transformers import AutoModel, AutoTokenizer

config = {
        # JSR 20250313: DATOSENC
    "constant_datosenc_pwd": "C0N574N7_D47053NC_P455W0RD",
    "constant_datosenc_sal": "C0N574N7_54LD3536UR1D4D_P455W0RD",
    "constant_key": "lPhXzI3Fv;TF(>R",
    "constant_baseUrl": "http://143.110.141.92:3002/api",
    #"constant_baseUrl": "http://192.168.100.187:3002/api",
    "constant_storageUrl": "http://143.110.141.92/api/storage/",
    #"constant_storageUrl": "http://192.168.100.187:3002/storage/",
    "sGichubProjectId": "GenerativeReplicate",
    "sGichubProjectUrl": "http://143.110.141.92:3002/storage/GenerativeReplicate",
    #"sGichubProjectUrl": "http://192.168.100.187:3002/storage/GenerativeReplicate",
}
training_id = ""
service = GichubUploadService(config["constant_baseUrl"], config["constant_key"])
gichub_path_trainer_pendientes = config["sGichubProjectId"] + "/trainer_pendientes"
gichub_url_trainer_pendientes = config["constant_storageUrl"] + gichub_path_trainer_pendientes + "/"
gichub_response_trainer_pendientes = None

# JSR 20250617a: Tipos de entrenamiento
RTVC_TYPE_TRAINER_NONE = 0
RTVC_TYPE_TRAINER_REPLICATE = 1
RTVC_TYPE_TRAINER_FAL = 2

# JSR 200250616: Enviar notificacion a moviles
def enviar_notificacion(token_dispositivo, titulo, cuerpo, datos_extra=None):
    """
    Versión alternativa con manejo más específico de errores
    """
    if not token_dispositivo:
        print("Error: Token de dispositivo vacío o inválido")
        return None

    try:
        # Construir el mensaje
        mensaje = messaging.Message(
            notification=messaging.Notification(
                title=titulo,
                body=cuerpo,
            ),
            token=token_dispositivo,
            data=datos_extra or {},
            # Android config necesaria para notificaciones en background
            android=messaging.AndroidConfig(
                priority="high",
                notification=messaging.AndroidNotification(
                    sound="default"
                    #, Solo si necesitas abrir la app al hacer click
                    #click_action="FLUTTER_NOTIFICATION_CLICK"  # puedes cambiarlo si no usas Flutter
                )
            ),
            apns=messaging.APNSConfig(
                payload=messaging.APNSPayload(
                    aps=messaging.Aps(
                        sound="default",
                        badge=0,
                        content_available=True
                    )
                )
            )
        )
        
        # Enviar mensaje con retry
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                respuesta = messaging.send(mensaje)
                print(f'Notificación enviada con ID: {respuesta}')
                return respuesta
                
            except exceptions.InvalidArgumentError as e:
                print(f"Error de argumento inválido: {e}")
                return None  # No reintentar para errores de argumento
                
            except exceptions.UnauthenticatedError as e:
                print(f"Error de autenticación: {e}")
                return None  # No reintentar para errores de auth
                
            except exceptions.NotFoundError as e:
                print(f"Token no válido o aplicación no encontrada: {e}")
                return None  # No reintentar para tokens inválidos
                
            except (exceptions.InternalError, exceptions.UnavailableError) as e:
                # Estos errores sí ameritan reintento
                retry_count += 1
                if retry_count < max_retries:
                    print(f"Error temporal, reintento {retry_count} de {max_retries}: {e}")
                    time.sleep(1)
                else:
                    print(f"Error después de {max_retries} intentos: {e}")
                    
            except Exception as e:
                # Cualquier otro error
                retry_count += 1
                if retry_count < max_retries:
                    print(f"Error general, reintento {retry_count} de {max_retries}: {e}")
                    time.sleep(1)
                else:
                    print(f"Error después de {max_retries} intentos: {e}")
        
    except Exception as e:
        print(f"Error inesperado al enviar la notificación: {e}")
        
    return None

def handle_completion_none(result: Optional['GichubUploadModel'], error: Optional[Exception]) -> Dict[str, Any]:
    error_header = "Error"
    if error:
        serror = str(error)
        print(f"{error_header}: {serror}")

def handle_completion_trainer_pendientes(result: Optional['GichubUploadModel'], error: Optional[Exception]) -> Dict[str, Any]:
    global gichub_response_trainer_pendientes
    error_header = "Error Trainer Pendientes"
    if error:
        serror = str(error)
        print(f"{error_header}: {serror}")
        gichub_response_trainer_pendientes = None
    elif result:
        gichub_response_trainer_pendientes = result.gichub_uploads
    else:
        serror = str(error)
        print(f"{error_header}: No se recibieron datos")
        gichub_response_trainer_pendientes = None

def verificar_extension_zip(nombre_archivo):
    """
    Verifica si el nombre de archivo tiene extensión .zip
        
    :param nombre_archivo: Nombre del archivo a verificar
    :return: Booleano indicando si termina en .zip
    """
    # Método 1: Usando endswith()
    return nombre_archivo.lower().endswith('.zip')
    
def verificacion_socket(url):
    """
    Método alternativo de verificación usando sockets
        
    :param url: URL a verificar
    :return: Diccionario con resultados de la verificación
    """
    try:
        # Parsear la URL
        parsed_url = urlparse(url)
        host = parsed_url.netloc
        
        # Determinar el puerto basado en el esquema o usar 3001 para http específico
        if ':' in host:
            host, puerto_str = host.split(':')
            puerto = int(puerto_str)
        else:
            if parsed_url.scheme == 'https':
                puerto = 443
            elif parsed_url.scheme == 'http' and '3001' in url:
                puerto = 3001
            else:
                puerto = 80

        # Crear contexto SSL
        contexto = ssl.create_default_context()

        # Intentar conexión con socket
        with socket.create_connection((host, puerto), timeout=10) as conexion:
            if parsed_url.scheme == 'https':
                with contexto.wrap_socket(conexion, server_hostname=host) as socket_ssl:
                    return {
                        'accesible': True,
                        'razon': 'Conexión SSL exitosa',
                        'puerto': puerto
                    }
            else:
                return {
                    'accesible': True,
                    'razon': f'Conexión TCP exitosa en puerto {puerto}',
                    'puerto': puerto
                }

    except (socket.error, ssl.SSLError) as e:
        return {
            'accesible': False,
            'razon': f'Error de conexión: {str(e)}',
            'puerto': puerto if 'puerto' in locals() else None
        }

def create_model_replicate(model_owner, model_name, description="A new model", visibility="public", hardware="cpu"):
    """
    Crea un modelo en Replicate.

    Args:
        model_owner: El propietario del modelo.
        model_name: El nombre del modelo.
        description: La descripción del modelo (opcional).
        visibility: La visibilidad del modelo (opcional, por defecto "public").
        hardware: El hardware para el modelo (opcional, por defecto "cpu").


    Returns:
        Un diccionario con la información del modelo creado, o None si hay un error.
    """

    api_token = os.environ.get("REPLICATE_API_TOKEN")
    if api_token is None:
        print("Error: La variable de entorno REPLICATE_API_TOKEN no está definida.")
        sys.exit(1)

    data = {
        "owner": model_owner,
        "name": model_name,
        "description": description,
        "visibility": visibility,
        "hardware": hardware,
    }

    url = "https://api.replicate.com/v1/models"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()  # Manejo de errores HTTP
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error al crear el modelo: {e}")
        print(f"Respuesta del servidor: {response.text}")
        return None
    except ValueError as e:
        print(f"Error al procesar la respuesta del servidor: {e}")
        print(f"Respuesta del servidor: {response.text}")
        return None

def set_training_replicate(model_owner, model_name, user_id, url_images_zip, json_trigger=None):
    my_destination = model_owner + "/" + model_name
    my_trigger = json_trigger if json_trigger else "TOK" + user_id
    try:
        training_info = replicate.trainings.create(
            destination=my_destination,
            version="ostris/flux-dev-lora-trainer:b6af14222e6bd9be257cbc1ea4afda3cd0503e1133083b9d1de0364d8568e6ef",
            input={
                "steps": 1000,
                "lora_rank": 16,
                "optimizer": "adamw8bit",
                "batch_size": 1,
                "resolution": "512,768,1024",
                "autocaption": True,
                "input_images": url_images_zip,
                "trigger_word": my_trigger,
                "learning_rate": 0.0004,
                "wandb_project": "flux_train_replicate",
                "wandb_save_interval": 100,
                "caption_dropout_rate": 0.05,
                "cache_latents_to_disk": False,
                "wandb_sample_interval": 100,
                "gradient_checkpointing": False
            },
        )
        return training_info
    except Exception as e:
        print(f"Error al procesar el Training: {e}")
        return None

def on_queue_update(update):
    if isinstance(update, fal_client.InProgress):
        for log in update.logs:
           print(log["message"])

def set_training_fal(user_id, url_images_zip, json_trigger=None):
    my_trigger = json_trigger if json_trigger else "TOK" + user_id
    try:
        # JSR 20250512: La consulta fue ok, pero el resultado no se guardo correctamente, lo recrearemos
        result = fal_client.subscribe(
            "fal-ai/turbo-flux-trainer",
            arguments={
                "images_data_url": url_images_zip,
                "trigger_phrase": my_trigger,
                "steps": 1000, # sugerido para aprendizaje: 2000, default: 1000
                "learning_rate": 0.00115, #default
                "training_style": "subject", #default
                "face_crop": True #default
            },
            with_logs=True,
            on_queue_update=on_queue_update,
        )
        #diffusers_lora_file = {
        #    "url": "https://v3.fal.media/files/penguin/YeWxcf1jP-9JFyqiqrMRV_pytorch_lora_weights.safetensors",
        #    "content_type": "application/octet-stream",
        #    "file_name": "pytorch_lora_weights.safetensors",
        #    "file_size": 129184944
        #}
        #config_file = {
        #    "url": "https://v3.fal.media/files/panda/aJakRoAXhsZMofM7_n3ra_config.json",
        #     "content_type": "application/octet-stream",
        #     "file_name": "config.json",
        #     "file_size": 1340
        #}
        #result = {
        #    "diffusers_lora_file": diffusers_lora_file,
        #    "config_file": config_file
        #}
        diffusers_lora_file2 = result["diffusers_lora_file"]
        diffusers_lora_file3 = diffusers_lora_file2["url"]
        config_file2 = result["config_file"]
        config_file3 = config_file2["url"]
        training_info = {
            "diffusers_lora_file": diffusers_lora_file3,
            "config_file": config_file3
        }

        print(training_info)
        print("pausar aqui, para ver el resultado, y ver como se llama el modelo")
        return training_info
    except Exception as e:
        print(f"Error al procesar el Training: {e}")
        return None

def get_model_info_replicate(model_owner, model_name):
    """
    Consulta el API de Replicate para obtener información de un modelo.

    Args:
        api_token: Token de API de Replicate.
        model_name: Nombre del modelo.
        model_owner: Propietario del modelo (opcional, por defecto "replicate").

    Returns:
        Un diccionario con la información del modelo si la consulta es exitosa,
        o None si hay un error.
    """

    api_token = os.environ.get("REPLICATE_API_TOKEN")
    if api_token is None:
        print("Error: La variable de entorno REPLICATE_API_TOKEN no está definida.")
        sys.exit(1)

    url = f"https://api.replicate.com/v1/models/{model_owner}/{model_name}"
    headers = {
        "Authorization": f"Bearer {api_token}"
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Lanza excepción para códigos de error
        model_data = response.json()
        return model_data
    except requests.exceptions.RequestException as e:
        print(f"Error al consultar el API: {e}")
        return None
    except ValueError as e:
        print(f"Error al procesar la respuesta del API: {e}")
        print(f"Respuesta del API: {response.text}")
        return None
    
def generar_nombre_archivo():
    """
    Genera un nombre de archivo con la fecha y hora actual en el formato yyyymmdd-hhmmss.png.
    
    Returns:
        str: El nombre de archivo generado.  Devuelve None si ocurre un error.
    """
    try:
        # Obtener la fecha y hora actual
        ahora = datetime.datetime.now()

        # Formatear la fecha y hora a la cadena deseada
        nombre_archivo = "T" + ahora.strftime("%Y%m%d-%H%M%S-%f") + ".json"
        return nombre_archivo
    except Exception as e:
        print(f"Error generando el nombre del archivo: {e}")
        return "image.png"

def procesaArchivoJson(archivo_json) -> bool:
    #replicate_owner = os.environ.get("REPLICATE_OWNER")
    #if replicate_owner is None:
    #    print("Error: no se encontró OWNER")
    #    archivo_json["error"] = "Error: no se encontró OWNER"
    #    return False
    #replicate_model = os.environ.get("REPLICATE_MODEL")
    #if replicate_model is None:
    #    print("Error: La variable de entorno REPLICATE_MODEL no está definida.")
    #    archivo_json["error"] = "Error: La variable de entorno REPLICATE_MODEL no está definida."
    #    return False
    user_id = archivo_json.get("user_id")
    url_images_zip = archivo_json.get("url_images_zip")
    
    #model_info = get_model_info_replicate(replicate_owner, replicate_model)
    #if model_info is None:
    #    model_info = create_model_replicate(replicate_owner, replicate_model, "Create Model " + replicate_model, "public", "cpu")

    #if model_info:
    #    print("Información del Modelo:")
    #    for key, value in model_info.items():
    #        print(f"- {key}: {value}")

    if not verificar_extension_zip(url_images_zip):
        print("Error: Verifique que la URL de las imagenes tenga extension .zip.")
        archivo_json["error"] = "Error: Verifique que la URL de las imagenes tenga extension .zip."
        return False

    existe_zip = verificacion_socket(url_images_zip)
    if not existe_zip["accesible"]:
        print("Error: Verifique que la URL de las imagenes de entrenamiento exista.")
        archivo_json["error"] = "Error: Verifique que la URL de las imagenes de entrenamiento exista."
        return False

    # JSR 20250617a: Tipos de entrenamiento
    training_info = None
    if archivo_json.get("type_trainer") == RTVC_TYPE_TRAINER_REPLICATE:

        replicate_owner = os.environ.get("REPLICATE_OWNER")
        if replicate_owner is None:
            print("Error: no se encontró OWNER")
            archivo_json["error"] = "Error: no se encontró OWNER"
            return False
        replicate_model = os.environ.get("REPLICATE_MODEL")
        if replicate_model is None:
            print("Error: La variable de entorno REPLICATE_MODEL no está definida.")
            archivo_json["error"] = "Error: La variable de entorno REPLICATE_MODEL no está definida."
            return False
        model_info = get_model_info_replicate(replicate_owner, replicate_model)
        if model_info is None:
            model_info = create_model_replicate(replicate_owner, replicate_model, "Create Model " + replicate_model, "public", "cpu")
        if model_info:
            print("Información del Modelo:")
            for key, value in model_info.items():
                print(f"- {key}: {value}")

        training_info = set_training_replicate(replicate_owner, replicate_model, user_id, url_images_zip, archivo_json["trigger"])
    elif archivo_json.get("type_trainer") == RTVC_TYPE_TRAINER_FAL:
        training_info = set_training_fal(user_id, url_images_zip, archivo_json["trigger"])

    if training_info is None:
        print("Error: No se pudo generar Training, verifique que user_id o url_images_zip sean válidos.")
        archivo_json["error"] = "Error: No se pudo generar Training, verifique que user_id o url_images_zip sean válidos."
        return False
    
    print("Training creado exitosamente:")
    try:
        archivo_json["training_id"] = training_info.id
        for key, value in training_info:
            print(f"- {key}: {value}")
    except Exception as e:
        print(f"Error generando el nombre del archivo: {e}")
        archivo_json["training_id"] = ""
    
    try:
        archivo_json["diffusers_lora_file"] = training_info["diffusers_lora_file"]
    except Exception as e:
        print(f"Error generando el diffusers_lora_file del archivo: {e}")
        archivo_json["diffusers_lora_file"] = ""

    try:
        archivo_json["config_file"] = training_info["config_file"]
    except Exception as e:
        print(f"Error generando el config_file del archivo: {e}")
        archivo_json["config_file"] = ""

    return True

if __name__ == "__main__":
    cred = credentials.Certificate('/Volumes/2TbJorgeSuperFast/mflux/gicphotoai-firebase-adminsdk-fbsvc-b9b6705ad4.json')
    firebase_admin.initialize_app(cred)
    
    gichub_path_trainer_error = config["sGichubProjectId"] + "/trainer_error"
    gichub_response_trainer_pendientes = None
    service.gichub_list(gichub_path_trainer_pendientes, handle_completion_trainer_pendientes)
    if gichub_response_trainer_pendientes is not None:
        for gichub in gichub_response_trainer_pendientes:
            
            # JSR 20250313: DATOSENC
            #if gichub.name.lower().endswith(".json"):
            if gichub.name.lower().endswith(".jse"):
            
                download_url = gichub_url_trainer_pendientes + gichub.name
                if download_url:
                    try:
                        json_file_response = requests.get(download_url)
                        json_file_response.raise_for_status() # Verificar si la descarga del archivo json fue exitosa

                        # JSR 20250313: DATOSENC
                        decrypted_data = GicEncrypt.decrypt(json_file_response.content, config["constant_datosenc_pwd"], config["constant_datosenc_sal"].encode('utf-8'))
                        decrypted_text = decrypted_data.decode("utf-8")
                        archivo_json = json.loads(decrypted_text)

                        # Obtener el computer_id del registro JSON
                        computer_id = archivo_json.get("computer_id")
                        if computer_id is None:
                            computer_id = ""

                        # Verificar si esta solicitud es para esta computadora
                        print(f"  COMP: {computer_id}")
                        if computer_id == my_computer_id:
                            user_id = archivo_json.get("user_id")
                            gichub_path_trainer_ok = config["sGichubProjectId"] + "/" + user_id + "/trainer_ok"

                            result = None
                            result = procesaArchivoJson(archivo_json)
                            print(f"  Leído contenido JSON de: {gichub.name}")
                            try:
                                fcm_token = archivo_json.get("fcm_token")
                            except Exception as e:
                                fcm_token = ""
                            if result:
                                print(f"  Trainer Ok")
                                enviar_notificacion(fcm_token, "From: FlirtzyReplicate", "Your request for trainer was processed.", {"clave1": "valor1"})
                            else:
                                print(f"  Trainer Error")
                                enviar_notificacion(fcm_token, "From: FlirtzyReplicate", "Your request for trainer had errors.", {"clave1": "valor1"})

                            json_str = json.dumps(archivo_json)  # Convierte a string JSON
                            json_bytes = json_str.encode('utf-8')  # Convierte a bytes
                            json_encode = GicEncrypt.encrypt(json_bytes, config["constant_datosenc_pwd"], config["constant_datosenc_sal"].encode('utf-8'))

                            # JSR 20250310: Las peticiones "/trainer_error", se juntarán a la peticiones "/trainer_ok", para descargar en un solo proceso,
                            # y el dispositivo se encargará de remarcar las peticiones con error
                            # JSR 20250512a: Temporalmente no hay que borrar las peticiones
                            service.gichub_upload(gichub_path_trainer_ok, gichub.name, json_encode, handle_completion_none)
                            service.gichub_delete(gichub_path_trainer_pendientes, gichub.name, handle_completion_none)
                    except requests.exceptions.RequestException as json_err:
                        msg_error = f"  Error al leer el archivo JSON {gichub.name}: {json_err}"
                        print(msg_error)
                        
                        if not json_file_response.content == None:
                            msg_content_str = json_file_response.text
                            msg_json = {
                                "error": msg_error,
                                "data": msg_content_str
                            }
                            msg_str = json.dumps(msg_json)  # Convierte a string JSON
                            msg_bytes = msg_str.encode('utf-8')
                            service.gichub_upload(gichub_path_trainer_error, gichub.name, msg_bytes, handle_completion_none)
                            service.gichub_delete(gichub_path_trainer_pendientes, gichub.name, handle_completion_none)

                        if json_file_response is not None:
                            print(f"  Código de estado HTTP (JSON): {json_file_response.status_code}")
                            print(f"  Respuesta del servidor (JSON): {json_file_response.text}")
                    except json.JSONDecodeError as decode_err:
                        msg_error = f"  Error al parsear JSON de{gichub.name}: {json_err}"
                        print(msg_error)
                        
                        if not json_file_response.content == None:
                            msg_content_str = json_file_response.text
                            msg_json = {
                                "error": msg_error,
                                "data": msg_content_str
                            }
                            msg_str = json.dumps(msg_json)  # Convierte a string JSON
                            msg_bytes = msg_str.encode('utf-8')
                            service.gichub_upload(gichub_path_trainer_error, gichub.name, msg_bytes, handle_completion_none)
                            service.gichub_delete(gichub_path_trainer_pendientes, gichub.name, handle_completion_none)