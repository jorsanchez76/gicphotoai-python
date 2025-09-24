import datetime
import json
import tarfile
from urllib.parse import urlparse
import replicate
import requests
import os
import sys
from mflux import Flux1, Config, ModelConfig
import requests
import json
from GichubUpload import GichubUploadModel, GichubUploadService
from typing import Optional, Dict, Any, List
import imghdr
import GicEncrypt
import time

# JSR 20250522 Uso de local fill (mascaras)
# https://huggingface.co/mit-han-lab/svdq-int4-flux.1-fill-dev
# https://github.com/mit-han-lab/nunchaku
# pip install diffusers
#import torch
#from diffusers import FluxFillPipeline
#from diffusers.utils import load_image
# pip install torch torchvision torchaudio
# pip install diffusers transformers safetensors
# #pip install nunchaku
# git clone https://github.com/mit-han-lab/nunchaku.git
# cd nunchaku
# export NUNCHAKU_BUILD_WITH_CUDA=0
# pip install -e .
# pip install gradio_client
#from nunchaku.models.transformer_flux import NunchakuFluxTransformer2dModel

#/Users/jorgesanchezreyes/mflux_env_312/bin/python p90_run_prompt.py shino20250203 "Photo of a woman in a yellow shirt and jeans, standing on a stage, making a peace sign with her hands. She is wearing sunglasses and has a belt around her waist. The stage is surrounded by metal bleachers, and there are several other people in the background. The scene is set in a stadium, and the woman appears to be the main focus of the image."

#https://github.com/google-gemini/gemini-image-editing-nextjs-quickstart
#https://ai.google.dev/gemini-api/docs/image-generation?hl=es-419#gemini-image-editing
#pip install -q -U google-genai
#source /Users/jorgesanchezreyes/mflux_env_312/bin/activate
#source ./mflux_env_312/bin/activate
#pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cpu
# o
#pip install torch torchvision torchaudio --extra-index-url https://download.pytorch.org/whl/nightly/cpu
# o
#pip install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cpu
# o
#pip install --default-timeout=1000 torch torchvision torchaudio --index-url https://download.pytorch.org/whl/nightly/cpu
#pip install -U gradio_client
from google import genai
from google.genai import types

from PIL import Image
from io import BytesIO
#import PIL.Image

from gradio_client import Client, handle_file
import shutil
import os

# Identificador de la computadora que realizará el proceso
my_computer_id = ""

import requests
import subprocess
import time
import sys
import torch
from diffusers import FluxFillPipeline
from diffusers.utils import load_image
from transformers import T5EncoderModel

import firebase_admin
from firebase_admin import credentials, messaging
from firebase_admin import exceptions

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
    "constant_storageUrl": "http://143.110.141.92:3002/storage/",
    #"constant_storageUrl": "http://192.168.100.187:3002/storage/", # en PROD, se podra usar /api/storage/
    "sGichubProjectId": "GenerativeReplicate",
    "sGichubProjectUrl": "http://143.110.141.92:3002/storage/GenerativeReplicate",
    #"sGichubProjectUrl": "http://192.168.100.187:3002/storage/GenerativeReplicate",
}
training_id = ""
service = GichubUploadService(config["constant_baseUrl"], config["constant_key"])

gichub_path_peticiones_pendientes = config["sGichubProjectId"] + "/peticiones_pendientes"
gichub_url_peticiones_pendientes = config["constant_storageUrl"] + gichub_path_peticiones_pendientes + "/"

gichub_response_peticiones_pendientes = None
gichub_uploaded_generate = False

import time
import re
from firebase_admin import messaging, exceptions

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

def handle_completion_upload_generate(result: Optional['GichubUploadModel'], error: Optional[Exception]) -> Dict[str, Any]:
    global gichub_uploaded_generate
    gichub_uploaded_generate = False
    error_header = "Error"
    if error:
        serror = str(error)
        print(f"{error_header}: {serror}")
    else:
        gichub_uploaded_generate = True

def handle_completion_peticiones_pendientes(result: Optional['GichubUploadModel'], error: Optional[Exception]) -> Dict[str, Any]:
    global gichub_response_peticiones_pendientes
    error_header = "Error Peticiones Pendientes"
    if error:
        serror = str(error)
        print(f"{error_header}: {serror}")
        gichub_response_peticiones_pendientes = None
    elif result:
        gichub_response_peticiones_pendientes = result.gichub_uploads
    else:
        serror = str(error)
        print(f"{error_header}: No se recibieron datos")
        gichub_response_peticiones_pendientes = None

def existe_imagen_web(url_imagen):
  """
  Verifica si una imagen existe en una URL web dada.

  Args:
    url_imagen: La URL completa de la imagen que se quiere verificar.

  Returns:
    True si la imagen existe en la URL, False en caso contrario.
    También devuelve False si ocurre un error al intentar acceder a la URL.
  """
  try:
    respuesta = requests.head(url_imagen, stream=True) # Usamos HEAD para solo obtener las cabeceras
    respuesta.raise_for_status()  # Lanza una excepción para códigos de error HTTP (4xx o 5xx)
    return True  # Si no hay excepción, la imagen (o al menos el recurso) existe
  except requests.exceptions.RequestException as e:
    # Captura errores como URL incorrecta, problemas de red, 404 Not Found, etc.
    print(f"Error al verificar la imagen: {e}") # Opcional: Imprimir el error para depuración
    return False

def download_urlfile_to_folder(url, local_folder):
    """
    Descarga un archivo desde una URL y lo guarda en una carpeta local.

    Args:
        url (str): La URL del archivo que se va a descargar.
        local_folder (str): La ruta a la carpeta local donde se guardará el archivo.
    """
    try:
        response = requests.get(url, stream=True)  # stream=True para manejar archivos grandes
        response.raise_for_status()  # Lanza una excepción para errores HTTP (4xx o 5xx)

        # Obtener el nombre del archivo de la URL (si es posible)
        parsed_url = urlparse(url)
        file_name = os.path.basename(parsed_url.path)
        if not file_name:  # Si no se puede obtener el nombre del archivo de la URL, usar un nombre genérico
            file_name = "downloaded_file"

        local_file_path = os.path.join(local_folder, file_name)

        # Crear la carpeta local si no existe
        os.makedirs(local_folder, exist_ok=True)  # exist_ok=True para evitar error si ya existe

        with open(local_file_path, 'wb') as file:
            for chunk in response.iter_content(chunk_size=8192): # Descargar en chunks para eficiencia
                if chunk:  # filter out keep-alive new chunks
                    file.write(chunk)

        print(f"Archivo descargado exitosamente y guardado en: {local_file_path}")

    except requests.exceptions.RequestException as e:
        print(f"Error al descargar el archivo desde '{url}': {e}")
        return None
    except Exception as e:
        print(f"Ocurrió un error inesperado: {e}")
        return None

def get_training_info(training_id):
    """
    Obtiene la información de un entrenamiento de Replicate.

    Args:
        training_id: ID del entrenamiento.

    Returns:
        Un diccionario con la información del entrenamiento si la consulta es exitosa,
        o None si hay un error.
    """
    training_id = training_id.replace('\n', '')
    api_token = os.environ.get("REPLICATE_API_TOKEN")
    if api_token is None:
        print("Error: La variable de entorno REPLICATE_API_TOKEN no está definida.")
        sys.exit(1)

    url = f"https://api.replicate.com/v1/trainings/{training_id}"
    headers = {"Authorization": f"Bearer {api_token}"}

    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # Maneja errores HTTP
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error al consultar el entrenamiento: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error al decodificar la respuesta JSON: {e}")
        print(f"Respuesta del servidor: {response.text}")
        return None

def download_weights(url, filename):
    """Descarga un archivo desde una URL."""
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()

        with open(filename, 'wb') as file:
          for chunk in response.iter_content(chunk_size=8192):
            if chunk: # filter out keep-alive new chunks
              file.write(chunk)
        print(f"Archivo descargado a {filename}")
    except requests.exceptions.RequestException as e:
        print(f"Error al descargar el archivo: {e}")
    
def get_training_weights(training_info):
    if training_info:
        print("Información del entrenamiento:")
        print(json.dumps(training_info, indent=2))
        if "output" in training_info and "weights" in training_info["output"]:
            weights_url = training_info["output"]["weights"]
            if weights_url:  # Verifica si la URL es válida
                filename = "weights_" + training_id + ".tar"  # Nombre del archivo de salida
                return weights_url
            else:
                print("No se encontró la URL de 'weights'.")
                return None
        else:
            print("No se encontró la clave 'output' o 'weights' en el resultado.")
            return None
    else:
        return None

def get_training_version(training_info):
    if training_info:
        print("Información del entrenamiento:")
        print(json.dumps(training_info, indent=2))
        if "output" in training_info and "version" in training_info["output"]:
            model_version = training_info["output"]["version"]
            if model_version:  # Verifica si la URL es válida
                return model_version
            else:
                print("No se encontró la version del modelo.")
                return None
        else:
            print("No se encontró la clave 'output' o 'version' en el resultado.")
            return None
    else:
        return None

def extract_weights(tar_path, output_dir="."):
    """
    Extrae un archivo TAR, gestionando posibles errores y especificando un directorio de salida.

    Args:
        tar_path: Ruta completa al archivo TAR.
        output_dir: Directorio donde se extraerán los archivos.  Por defecto es el directorio actual.
    """
    try:
        # Crea el directorio de salida si no existe
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        with tarfile.open(tar_path, 'r') as tar:
            for member in tar.getmembers():
                # Evita errores al descomprimir archivos con nombres raros o problemáticos
                try:
                    tar.extract(member, output_dir)
                except (tarfile.TarError, OSError) as e:
                    print(f"Error al extraer '{member.name}': {e}")
                    continue

        print(f"Archivos extraídos exitosamente en: {output_dir}")
    except tarfile.TarError as e:
        print(f"Error al descomprimir el archivo TAR: {e}")
    except FileNotFoundError:
        print(f"Error: El archivo '{tar_path}' no se encontró.")

def renombrar_carpeta(ruta_actual, nuevo_nombre):
    """
    Renombra una carpeta a un nuevo nombre.

    Args:
        ruta_actual: La ruta completa de la carpeta a renombrar.
        nuevo_nombre: El nuevo nombre para la carpeta.
    
    Returns:
        True si la carpeta fue renombrada exitosamente, False en caso contrario. Maneja errores.
    """

    if not os.path.exists(ruta_actual):
        print(f"La carpeta '{ruta_actual}' no existe.")
        return False

    try:
        nuevo_path = os.path.join(os.path.dirname(ruta_actual), nuevo_nombre)  #Construye el nuevo path
        os.rename(ruta_actual, nuevo_path)
        print(f"La carpeta '{ruta_actual}' se ha renombrado a '{nuevo_nombre}'")
        return True
    except OSError as e:
        print(f"Error al renombrar la carpeta: {e}")
        return False
    
def generar_nombre_archivo(ext = "tmp", prefijo = "", sufijo = ""):
    """
    Genera un nombre de archivo con la fecha y hora actual en el formato yyyymmdd-hhmmss.png.
    
    Returns:
        str: El nombre de archivo generado.  Devuelve None si ocurre un error.
    """
    try:
        # Obtener la fecha y hora actual
        ahora = datetime.datetime.now()

        # Formatear la fecha y hora a la cadena deseada
        nombre_archivo = prefijo + ahora.strftime("%Y%m%d-%H%M%S-%f") + sufijo +"." + ext
        return nombre_archivo
    except Exception as e:
        print(f"Error generando el nombre del archivo: {e}")
        return "image.png"
    
def verificar_carpeta_simple(nombre_carpeta):
    """
    Versión simplificada que solo retorna si existe o no
        
    :param nombre_carpeta: Nombre o ruta de la carpeta a verificar
    :return: Boolean indicando si existe
    """
    if not os.path.exists(nombre_carpeta):
        print(f"La carpeta '{nombre_carpeta}' no existe.")
        return False
    print(f"La carpeta '{nombre_carpeta}' si existe.")
    return True
    
def check_status_until_ready_fal(request_id, url_base="https://queue.fal.run/fal-ai/flux-pro", poll_interval=1):
    FAL_KEY = os.getenv("FAL_KEY")
    if not FAL_KEY:
        raise EnvironmentError("La variable de entorno FAL_KEY no está definida.")

    url = f"{url_base}/requests/{request_id}/status"
    headers = {
        "Authorization": f"Key {FAL_KEY}"
    }

    print(f"Consultando estado de la solicitud {request_id}...")
    while True:
        response = requests.get(url, headers=headers)
        if response.status_code != 200 and response.status_code != 202:
            print("Error al consultar el estado:", response.status_code, response.text)
            break

        data = response.json()
        status = data.get("status")

        print(f"Estado actual: {status}")
        if status != "IN_QUEUE" and status != "IN_PROGRESS":
            print("Estado final:", status)
            return data  # puedes retornar también el resultado completo si lo deseas

        time.sleep(poll_interval)

def get_result_fal(request_id, url_base="https://queue.fal.run/fal-ai/flux-pro"):
    FAL_KEY = os.getenv("FAL_KEY")
    if not FAL_KEY:
        raise EnvironmentError("La variable de entorno FAL_KEY no está definida.")
    headers = {
            "Authorization": f"Key {FAL_KEY}",
            "Content-Type": "application/json"
        }
    
    result_url = f"{url_base}/requests/{request_id}"
    response = requests.get(result_url, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        print("Error al obtener resultado:", response.status_code, response.text)
        return None
    
def genera_imagen_local_fill(archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        #####
        # Define el ID del modelo
        model_id = "/Volumes/2TbJorgeSuperFast/Workspace/mflux/mflux_py/optimized_flux1_fill_dev_fp16"

        # Verifica si MPS está disponible
        if not torch.backends.mps.is_available():
            return f"ERROR en genera_imagen_local_fill: 'MPS no está disponible. Asegúrate de que PyTorch esté configurado correctamente.'"
            
        # Configura el dispositivo explícitamente como MPS
        device = torch.device("mps")

        # Carga el codificador de texto
        try:
            text_encoder = T5EncoderModel.from_pretrained(
                model_id,
                subfolder="text_encoder_2",
                torch_dtype=torch.bfloat16  # Compatible con MPS
            ).to(device)  # Mueve explícitamente a MPS
        except Exception as e:
            return f"ERROR en genera_imagen_local_fill al cargar text_encoder: '{e}'"

        # Carga el pipeline de difusión para inpainting
        try:
            pipe = FluxFillPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.bfloat16,
                text_encoder_2=text_encoder,
                device=device  # Especifica MPS aquí
            )
        except Exception as e:
            return f"ERROR en genera_imagen_local_fill al cargar pipeline: '{e}'"

        # Mueve el pipeline a MPS y habilita offloading
        try:
            pipe.to(device)  # Mueve explícitamente a MPS
            #pipe.enable_model_cpu_offload()  # Mueve partes a CPU dinámicamente
        except Exception as e:
            return f"ERROR en genera_imagen_local_fill al configurar pipeline: '{e}'"

        # Habilita optimizaciones para reducir el uso de memoria
        pipe.vae.enable_tiling()
        pipe.vae.enable_slicing()

        # Carga una imagen y una máscara
        try:
            if len(archivo_json.get("image")) > 0:
                gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
            if len(archivo_json.get("mask")) > 0:
                gichub_user_mask_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("mask")
            image = load_image(gichub_user_image_surl)
            mask = load_image(gichub_user_mask_surl)
        except Exception as e:
            return f"ERROR en genera_imagen_local_fill al cargar las imágenes: '{e}'"

        # Genera la imagen editada
        try:
            my_seed = archivo_json.get("seed")
            for i in range(0, archivo_json.get("num_outputs")):
                image = pipe(
                    prompt=archivo_json.get("prompt"),
                    image=image,
                    mask_image=mask,
                    height=archivo_json.get("height"),
                    width=archivo_json.get("width"),
                    guidance_scale=archivo_json.get("guidance_scale"),
                    num_inference_steps=archivo_json.get("num_inference_steps"),
                    max_sequence_length=256,  # Reducido para menor uso de memoria
                    #generator=torch.Generator(device="cpu").manual_seed(0)
                    generator=torch.Generator(device="mps").manual_seed(my_seed + i)
                ).images[0]
                # Guarda la imagen generada
                image_path = local_images + "/" + generar_nombre_archivo(ext="png", prefijo="image-", sufijo="-lfi")
                image.save(image_path)
                images.append(image_path)
            archivo_json["images"] = images

        except Exception as e:
            return f"ERROR en genera_imagen_local_fill durante la inferencia: '{e}'"
        #####

    except Exception as e:
        return f"ERROR en genera_imagen_local_fill: '{e}'"
    return None

def genera_imagen_local_flux(weights_name, archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        type_model_config = 0 # 0 = schnell, 1 = dev
        if archivo_json.get("model") == "dev":
            type_model_config = 1
        my_seed = archivo_json.get("seed")
        lora_paths = []
        lora_scales = []
        if not weights_name == "":
            lora_paths.append(
                "./" + weights_name + "/flux_train_replicate/lora.safetensors"
            )
            lora_scales.append(
                1.0
            )

        init_image = None
        init_mask = None
        init_strength = None
        if len(archivo_json.get("image")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
            if existe_imagen_web(gichub_user_image_surl):
                download_urlfile_to_folder(gichub_user_image_surl, "imgtmp")
                init_image = "imgtmp/" + archivo_json.get("image")
                is_image = imghdr.what(init_image)
                if not is_image:
                    init_image = None
        if len(archivo_json.get("mask")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("mask")
            if existe_imagen_web(gichub_user_image_surl):
                download_urlfile_to_folder(gichub_user_image_surl, "imgtmp")
                init_mask = "imgtmp/" + archivo_json.get("mask")
                is_image = imghdr.what(init_mask)
                if not is_image:
                    init_mask = None

        init_strength = archivo_json.get("image_strength")
        if init_image == None:
            init_strength = None
            init_mask = None

        if type_model_config == 0:
            settings_model_config = ModelConfig.FLUX1_SCHNELL
            #my_quantize = 4 # con 2 mete ruido, con 3 desaparecen brazos o agrega piernas # Ya se establece los bits quantize en my_local_path
            my_local_path = "/Volumes/2TbJorgeSuperFast/mflux/schnell_8bits"
        else:
            settings_model_config = ModelConfig.FLUX1_DEV
            #my_quantize = 4 # Ya se establece los bits quantize en my_local_path
            my_local_path = "/Volumes/2TbJorgeSuperFast/mflux/dev_8bits"

        # Ya se establece los bits quantize en my_local_path
        #flux = Flux1(model_config=settings_model_config, quantize=my_quantize, lora_paths=lora_paths, lora_scales=lora_scales)
        flux = Flux1(model_config=settings_model_config, local_path=my_local_path, lora_paths=lora_paths, lora_scales=lora_scales)
        
        # Guardar el modelo después de cargarlo
        save_path = f"/Volumes/2TbJorgeSuperFast/mflux/saved_models/{user_id}_model"
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        flux.save_model(save_path)
        
        #https://replicate.com/dsalazarrojas/model20250203
        if weights_name == "":
            trigger = "" 
        else:
            trigger1 = archivo_json.get("trigger")
            if (trigger1 == None) or (trigger1 == ""):
                trigger = "TOK" + user_id + " "
            else:
                trigger = trigger1 + " "
                
        for i in range(0, archivo_json.get("num_outputs")):
            image = flux.generate_image(
                seed=my_seed+i,
                prompt = trigger + archivo_json.get("prompt"),
                config=Config(
                    num_inference_steps=archivo_json.get("num_inference_steps"),  # "schnell" works well with 2-4 steps, "dev" works well with 20-25 steps
                    height=archivo_json.get("height"),
                    width=archivo_json.get("width"), # Cada segundo, se puede generar un estimado de imagen de 85x85 (7255 pixeles por segundo)
                    guidance=archivo_json.get("guidance_scale"),
                    init_image_path=init_image,
                    init_image_strength=init_strength, # subir fuerza, se parece a la referencia, bajar fuerza se parece a la modelo
                    #init_mask_path=init_mask,
                )
            )
            image_path = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-lfl")
            image.save(path=image_path)
            images.append(image_path)
        archivo_json["images"] = images

        if init_image != None:
            os.remove(init_image)

        print("OK en genera_imagen_local_flux: " + image_path)
        return None
    except Exception as e:
        return f"ERROR en genera_imagen_local_flux: '{e}'"

#JSR 20250512
#https://fal.ai/models/fal-ai/flux/dev/api#queue-submit
# Configuración de modelos FAL-AI
FAL_MODELS = {
    "flux-lora": {
        "base": "flux-lora",
        "model": "flux-lora",
        "suffix": "-sfa"
    },
    "flux-kontext": {
        "base": "flux-pro",
        "model": "flux-pro/kontext",
        "suffix": "-seko"
    },
    "nano-banana-edit": {
        "base": "nano-banana",
        "model": "nano-banana/edit",
        "suffix": "-nbn"
    },
    "ideogram-character-base": {
        "base": "ideogram",
        "model": "ideogram/character",
        "suffix": "-icb"
    },
    "qwen-image-edit": {
        "base": "qwen-image-edit",
        "model": "qwen-image-edit",
        "suffix": "-qie"
    }
}

def map_flux_lora_params(archivo_json, user_id, config):
    trigger1 = archivo_json.get("trigger")
    if (trigger1 == None) or (trigger1 == ""):
        trigger = "TOK" + user_id + " "
    else:
        trigger = trigger1 + " "
    
    formato = archivo_json.get("output_format")
    output_format = "jpeg" if formato in ["webp", "jpg"] else formato
    
    return {
        "prompt": trigger + archivo_json.get("prompt"),
        "image_size": { "width": archivo_json.get("width"), "height": archivo_json.get("height")},
        "num_inference_steps": archivo_json.get("num_inference_steps"),
        "seed": archivo_json.get("seed"),
        "guidance_scale": archivo_json.get("guidance_scale"),
        "sync_mode": False,
        "num_images": archivo_json.get("num_outputs"),
        "enable_safety_checker": not archivo_json.get("disable_safety_checker"),
        "output_format": output_format,
        "loras": [{"path": archivo_json.get("training_id"), "scale": 1.0}]
    }

def map_kontext_params(archivo_json, user_id, config):
    gichub_user_image_surl = ""
    if len(archivo_json.get("image")) > 0:
        gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
    
    prompt = archivo_json.get("prompt")
    if prompt == None:
        prompt = ""
    prompt_edit = archivo_json.get("prompt_edit")
    if prompt_edit == None:
        prompt_edit = ""
    
    formato = archivo_json.get("output_format")
    output_format = "jpeg" if formato in ["webp", "jpg"] else formato
    
    return {
        "prompt": prompt_edit + " " + prompt,
        "image_url": gichub_user_image_surl,
        "seed": archivo_json.get("seed"),
        "guidance_scale": archivo_json.get("guidance_scale"),
        "sync_mode": False,
        "num_images": archivo_json.get("num_outputs"),
        "safety_tolerance": archivo_json.get("safety_tolerance"),
        "output_format": output_format,
        "aspect_ratio": archivo_json.get("aspect_ratio")
    }


def map_ideogram_character_params(archivo_json, user_id, config):
    formato = archivo_json.get("output_format")
    output_format = "jpeg" if formato in ["webp", "jpg"] else formato
    
    params = {
        # Obligatorios
        "prompt": archivo_json.get("prompt"),
        "reference_image_urls": [config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("reference_image")],
        
        # Opcionales implementados
        "sync_mode": False,
        "num_images": archivo_json.get("num_outputs"),
        "seed": archivo_json.get("seed"),
        
        # Interno (no del modelo FAL)
        "output_format": output_format,
    }
    
    # Parámetros opcionales con valores por defecto
    if archivo_json.get("rendering_speed"):
        params["rendering_speed"] = archivo_json.get("rendering_speed")  # "TURBO", "BALANCED", "QUALITY"
    
    if archivo_json.get("style"):
        params["style"] = archivo_json.get("style")  # "AUTO", "REALISTIC", "FICTION"
        
    #if archivo_json.get("expand_prompt") is not None:
    #    params["expand_prompt"] = archivo_json.get("expand_prompt")
        
    if archivo_json.get("negative_prompt"):
        params["negative_prompt"] = archivo_json.get("negative_prompt")
        
    # Manejo de image_size - construir desde width/height como flux-lora
    params["image_size"] = {"width": archivo_json.get("width"), "height": archivo_json.get("height")}
    
    return params

def map_nano_banana_edit_params(archivo_json, user_id, config):
    formato = archivo_json.get("output_format")
    output_format = "jpeg" if formato in ["webp", "jpg"] else formato
    
    # Construir las URLs de las imágenes
    image_urls = []
    if len(archivo_json.get("image1", "")) > 0:
        gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image1")
        image_urls.append(gichub_user_image_surl)
    
    # Agregar imagen de referencia si existe
    if archivo_json.get("image2") and len(archivo_json.get("image2")) > 0:
        gichub_user_ref_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image2")
        image_urls.append(gichub_user_ref_image_surl)
    
    params = {
        # Obligatorios según el schema de nano-banana/edit
        "prompt": archivo_json.get("prompt"),
        "image_urls": image_urls,
        
        # Opcionales con valores por defecto
        "num_images": archivo_json.get("num_outputs", 1),
        "output_format": output_format,
        "sync_mode": False
    }
    
    return params

def map_qwen_image_edit_params(archivo_json, user_id, config):
    import base64
    import mimetypes
    import requests
    
    formato = archivo_json.get("output_format")
    output_format = "jpeg" if formato in ["webp", "jpg"] else formato
    
    # Descargar imagen y convertir a Data URI
    image_url_http = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
    try:
        response = requests.get(image_url_http)
        response.raise_for_status()
        image_data = base64.b64encode(response.content).decode('utf-8')
        mime_type = response.headers.get('content-type', 'image/jpeg')
        image_url = f"data:{mime_type};base64,{image_data}"
    except Exception as e:
        raise Exception(f"Error descargando imagen: {e}")
    
    params = {
        # Obligatorios
        "prompt": archivo_json.get("prompt"),
        "image_url": image_url,
        
        # Manejo de image_size: preset o custom
        "num_inference_steps": archivo_json.get("num_inference_steps", 30),
        "seed": archivo_json.get("seed"),
        "guidance_scale": archivo_json.get("guidance_scale", 4),
        "sync_mode": False,
        "num_images": archivo_json.get("num_outputs", 1),
        "enable_safety_checker": not archivo_json.get("disable_safety_checker", False),
        "output_format": output_format,
        "negative_prompt": archivo_json.get("negative_prompt", " "),
        "acceleration": archivo_json.get("acceleration", "none")
    }
    
    # Manejo de image_size: preset tiene prioridad sobre custom
    image_size_preset = archivo_json.get("image_size_preset")
    #if image_size_preset and image_size_preset != "":
    #    params["image_size"] = image_size_preset
    #else:
    #    params["image_size"] = {"width": archivo_json.get("width"), "height": archivo_json.get("height")}
    
    return params

def genera_imagen_fal_generic(param_mapper, modelo_config, archivo_json):
    try:
        FAL_BASE = modelo_config["base"]
        FAL_API_URL_BASE = f"https://queue.fal.run/fal-ai/{FAL_BASE}"
        FAL_MODEL = modelo_config["model"]
        FAL_API_URL_MODEL = f"https://queue.fal.run/fal-ai/{FAL_MODEL}"
        FAL_KEY = os.getenv("FAL_KEY")

        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        headers = {
            "Authorization": f"Key {FAL_KEY}",
            "Content-Type": "application/json"
        }
        
        data = param_mapper(archivo_json, user_id, config)

        response = requests.post(FAL_API_URL_MODEL, headers=headers, json=data)
        if response.status_code == 200:
            json_response = response.json()
            request_id = json_response.get("request_id")
            print("Request ID:", request_id)
            status_request = check_status_until_ready_fal(request_id, FAL_API_URL_BASE)
            if status_request["status"] == "COMPLETED":

                result = get_result_fal(request_id, FAL_API_URL_BASE)
                
                #JSR20250904a: 
                has_nsfw_concepts = result.get("has_nsfw_concepts", [])
                if has_nsfw_concepts:
                    archivo_json["has_nsfw_concepts"] = has_nsfw_concepts

                items = result["images"]
                for i, item in enumerate(items):
                    item_url = item["url"]
                    parsed_url = urlparse(item_url)
                    file_name = os.path.basename(parsed_url.path)
                    download_urlfile_to_folder(item_url, local_images)
                    image_org = local_images + "/" + file_name
                    output_format = data.get("output_format", "jpeg")
                    image_path = local_images + "/" + generar_nombre_archivo(ext=output_format, prefijo="image-", sufijo=modelo_config["suffix"])
                    os.rename(image_org, image_path)
                    
                    # Aplicar overlay NSFW si corresponde a esta imagen específica
                    if has_nsfw_concepts and i < len(has_nsfw_concepts) and has_nsfw_concepts[i]:
                        apply_nsfw_overlay(image_path)
                    
                    images.append(image_path)
                archivo_json["images"] = images

                return None
            else:
                msg = "Unknown error"
                if status_request["status"] != None:
                    msg = status_request["status"]
                return f"ERROR en genera_imagen_fal_generic [request]: '{msg}'"
        else:
            print("Error:", response.status_code, response.text)
            return f"ERROR en genera_imagen_fal_generic [request]: '{response.text}'"
    except Exception as e:
        return f"ERROR en genera_imagen_fal_generic: '{e}'"

#https://fal.ai/models/fal-ai/flux-lora/api?platform=http
#https://fal.ai/models/fal-ai/flux-lora/image-to-image/api#schema-input
#https://fal.ai/models/fal-ai/clarity-upscaler
#https://replicate.com/philz1337x/clarity-upscaler
#https://replicate.com/philz1337x/clarity-upscaler/versions/dfad41707589d68ecdccd1dfa600d55a208f9310748e44bfe35b4a6291453d5e
#https://fal.ai/dashboard/usage
# JSR 20250904: Procedimiento/versión anterior para FAL.AI - NO se está usando actualmente
# Se mantiene por compatibilidad pero toda la funcionalidad FAL.AI usa genera_imagen_fal_generic()
def genera_imagen_server_fal(archivo_json):
    try:
        FAL_BASE = "flux-lora"
        FAL_API_URL_BASE = f"https://queue.fal.run/fal-ai/{FAL_BASE}"
        FAL_MODEL = "flux-lora"
        FAL_API_URL_MODEL = f"https://queue.fal.run/fal-ai/{FAL_MODEL}"
        FAL_KEY = os.getenv("FAL_KEY")  # O asigna directamente: FAL_KEY = "tu_clave_aqui"

        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        trigger1 = archivo_json.get("trigger")
        if (trigger1 == None) or (trigger1 == ""):
            trigger = "TOK" + user_id + " "
        else:
            trigger = trigger1 + " "

        #JSR 20250512: Usar el url de training como query no funciona.
        #url = archivo_json.get("training_id")
        #url = "https://queue.fal.run/fal-ai/flux/dev"
        headers = {
            "Authorization": f"Key {FAL_KEY}",
            "Content-Type": "application/json"
        }
        formato = archivo_json.get("output_format")
        output_format = "jpeg" if formato in ["webp", "jpg"] else formato
        data = {
            "prompt": trigger + archivo_json.get("prompt"),
            "image_size": { "width": archivo_json.get("width"), "height": archivo_json.get("height")},
            "num_inference_steps": archivo_json.get("num_inference_steps"),
            "seed": archivo_json.get("seed"),
            "guidance_scale": archivo_json.get("guidance_scale"),
            "sync_mode": False,
            "num_images": archivo_json.get("num_outputs"),
            "enable_safety_checker": not archivo_json.get("disable_safety_checker"),
            "output_format": output_format,
            "loras": [{"path": archivo_json.get("training_id"), "scale": 1.0}], #[archivo_json.get("training_id")]
        }

        response = requests.post(FAL_API_URL_MODEL, headers=headers, json=data)
        if response.status_code == 200:
            json_response = response.json()
            request_id = json_response.get("request_id")
            print("Request ID:", request_id)
            status_request = check_status_until_ready_fal(request_id, FAL_API_URL_BASE)
            if status_request["status"] == "COMPLETED":
                result = get_result_fal(request_id, FAL_API_URL_BASE)
                items = result["images"]
                # JSR 20250904: Procedimiento/versión anterior para FAL.AI - NO se está usando actualmente
                # Se mantiene por compatibilidad pero toda la funcionalidad FAL.AI usa genera_imagen_fal_generic()
                for item in items:
                    item_url = item["url"]
                    parsed_url = urlparse(item_url)
                    file_name = os.path.basename(parsed_url.path)
                    download_urlfile_to_folder(item_url, local_images)
                    image_org = local_images + "/" + file_name
                    image_path = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-sfa")
                    os.rename(image_org, image_path)
                    images.append(image_path)
                archivo_json["images"] = images
                return None
            else:
                msg = "Unknow error"
                if status_request["status"] != None:
                    msg = status_request["status"]
                return f"ERROR en genera_imagen_server_fal [request]: '{msg}'"
        else:
            print("Error:", response.status_code, response.text)
            return f"ERROR en genera_imagen_server_fal [request]: '{response.text}'"
    except Exception as e:
        return f"ERROR en genera_imagen_server_fal: '{e}'"
    
def genera_imagen_server_flux(model_version, archivo_json, isItemBytes, useTrigger):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []
        
        # Log de propiedades importantes
        print(f"=== genera_imagen_server_flux LOG ===")
        print(f"model_version: {model_version}")
        print(f"image: {archivo_json.get('image')}")
        print(f"mask: {archivo_json.get('mask')}")
        print(f"type: {archivo_json.get('type')}")
        print(f"subtype2: {archivo_json.get('subtype2')}")
        print(f"======================================")

        init_image = None
        init_mask = None
        init_strength = None
        if len(archivo_json.get("image")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
            if existe_imagen_web(gichub_user_image_surl):
                init_image = gichub_user_image_surl
        if len(archivo_json.get("mask")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("mask")
            if existe_imagen_web(gichub_user_image_surl):
                init_mask = gichub_user_image_surl
        init_strength = archivo_json.get("image_strength")
        if init_image == None:
            init_strength = None
            init_mask = None

        trigger = ""
        if useTrigger:
            trigger1 = archivo_json.get("trigger")
            if (trigger1 == None) or (trigger1 == ""):
                trigger = "TOK" + user_id + " "
            else:
                trigger = trigger1 + " "

        print(f"=== INIT VALUES LOG ===")
        print(f"init_image: {init_image}")
        print(f"init_mask: {init_mask}")
        print(f"init_strength: {init_strength}")
        print(f"========================")
        
        pre_input = {
            "model": archivo_json.get("model"),
            "prompt": trigger + archivo_json.get("prompt"),
            "go_fast": archivo_json.get("go_fast"),
            "lora_scale": 1,
            "megapixels": archivo_json.get("megapixels"),
            "num_outputs": archivo_json.get("num_outputs"),
            "aspect_ratio": archivo_json.get("aspect_ratio"),
            "output_format": archivo_json.get("output_format"),
            "output_quality": archivo_json.get("output_quality"),
            "prompt_strength": archivo_json.get("prompt_strength"),
            "extra_lora_scale": archivo_json.get("extra_lora_scale"),
            "num_inference_steps": archivo_json.get("num_inference_steps"),
            "disable_safety_checker": archivo_json.get("disable_safety_checker"),
            "width": archivo_json.get("width"),
            "height": archivo_json.get("height"),
            "seed": archivo_json.get("seed"),
        }
        if init_image != None:
            pre_input.setdefault("image", init_image)
            # Test de conectividad para image
            try:
                response = requests.get(init_image, timeout=10)
                print(f"✓ Imagen accesible: {response.status_code} - {init_image}")
            except Exception as e:
                print(f"✗ Error accediendo imagen: {e} - {init_image}")
        if init_mask != None:
            pre_input.setdefault("mask", init_mask)
            # Test de conectividad para mask
            try:
                response = requests.get(init_mask, timeout=10)
                print(f"✓ Mask accesible: {response.status_code} - {init_mask}")
            except Exception as e:
                print(f"✗ Error accediendo mask: {e} - {init_mask}")

        print(f"=== PRE_INPUT LOG ===")
        print(f"pre_input: {pre_input}")
        print(f"=====================")

        if isItemBytes:
            pre_input["num_outputs"] = 1
            for i in range(0, archivo_json.get("num_outputs")):
                pre_input["seed"] = archivo_json.get("seed") + i
                output = replicate.run(
                    model_version,
                    input = pre_input,
                )
                item = output
                image_path = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-sfl")
                response = requests.get(item.url)
                with open(image_path, 'wb') as f:
                    f.write(response.content)
                images.append(image_path)
        else:
            output = replicate.run(
                model_version,
                input = pre_input,
            )
            for item in output:
                image_path = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-sfl")
                with open(image_path, 'wb') as f:
                    f.write(item.read())
                images.append(image_path)
        archivo_json["images"] = images
        print("OK en genera_imagen_server_flux: " + image_path)
        return None
    except Exception as e:
        return f"ERROR en genera_imagen_server_flux: '{e}'"
    
def genera_imagen_server_generate_genai(archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []
        prompt = archivo_json.get("prompt")
        client = genai.Client(api_key=os.getenv("GENAI_KEY"))
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",
            contents=[prompt],
            config=types.GenerateContentConfig(
            response_modalities=['Text', 'Image']
            )
        )
        for part in response.candidates[0].content.parts:
            if part.text is not None:
                print(part.text)
            elif part.inline_data is not None:
                image = Image.open(BytesIO(part.inline_data.data))
                image_path = local_images + "/" + generar_nombre_archivo(ext="png", prefijo="image-", sufijo="-sgge")
                image.save(image_path)
                images.append(image_path)
        archivo_json["images"] = images
        print("OK en genera_imagen_server_generate_genai: " + image_path)  
        return None
    except Exception as e:
        return f"ERROR en genera_imagen_server_generate_genai: '{e}'"

# JSR 20250905: Procedimiento/versión anterior para FAL.AI - NO se está usando actualmente
# Se mantiene por compatibilidad pero toda la funcionalidad FAL.AI usa genera_imagen_fal_generic()
def genera_imagen_server_edit_kontext(archivo_json):
    try:
        FAL_BASE = "flux-pro"
        FAL_API_URL_BASE = f"https://queue.fal.run/fal-ai/{FAL_BASE}"
        FAL_MODEL = "flux-pro/kontext"
        FAL_API_URL_MODEL = f"https://queue.fal.run/fal-ai/{FAL_MODEL}"
        FAL_KEY = os.getenv("FAL_KEY")  # Debes exportar FAL_KEY en tu entorno

        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        gichub_user_image_surl = ""
        if len(archivo_json.get("image")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")

        headers = {
            "Authorization": f"Key {FAL_KEY}",
            "Content-Type": "application/json"
        }
        prompt = archivo_json.get("prompt")
        if prompt == None:
            prompt = ""
        prompt_edit = archivo_json.get("prompt_edit")
        if prompt_edit == None:
            prompt_edit = ""
        formato = archivo_json.get("output_format")
        output_format = "jpeg" if formato in ["webp", "jpg"] else formato
        data = {
            "prompt":  prompt_edit + " " + prompt,
            "image_url": gichub_user_image_surl,
            "seed": archivo_json.get("seed"),
            "guidance_scale": archivo_json.get("guidance_scale"),
            "sync_mode": False,
            "num_images": archivo_json.get("num_outputs"),
            "safety_tolerance": archivo_json.get("safety_tolerance"),
            "output_format": output_format,
            "aspect_ratio":  archivo_json.get("aspect_ratio")
        }

        response = requests.post(FAL_API_URL_MODEL, headers=headers, json=data)
        if response.status_code == 200:
            json_response = response.json()
            request_id = json_response.get("request_id")
            print("Request ID:", request_id)
            status_request = check_status_until_ready_fal(request_id, FAL_API_URL_BASE)
            if status_request["status"] == "COMPLETED":
                result = get_result_fal(request_id, FAL_API_URL_BASE)
                items = result["images"]
                # JSR 20250905: Procedimiento/versión anterior para FAL.AI - NO se está usando actualmente
                # Se mantiene por compatibilidad pero toda la funcionalidad FAL.AI usa genera_imagen_fal_generic()
                for item in items:
                    item_url = item["url"]
                    parsed_url = urlparse(item_url)
                    file_name = os.path.basename(parsed_url.path)
                    download_urlfile_to_folder(item_url, local_images)
                    image_org = local_images + "/" + file_name
                    image_path = local_images + "/" + generar_nombre_archivo(ext=output_format, prefijo="image-", sufijo="-seko")
                    os.rename(image_org, image_path)
                    images.append(image_path)
                archivo_json["images"] = images
                return None
            else:
                msg = "Unknow error"
                if status_request["status"] != None:
                    msg = status_request["status"]
                return f"ERROR en genera_imagen_server_edit_kontext [request]: '{msg}'"
        else:
            print("Error:", response.status_code, response.text)
            return f"ERROR en genera_imagen_server_edit_kontext [request]: '{response.text}'"

    except Exception as e:
        return f"ERROR en genera_imagen_server_edit_kontext: '{e}'"

def genera_imagen_server_edit_genai(archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []
        prompt = archivo_json.get("prompt")
        if prompt == None:
            prompt = ""
        prompt_edit = archivo_json.get("prompt_edit")
        if prompt_edit == None:
            prompt_edit = ""
        if len(archivo_json.get("image")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
            if existe_imagen_web(gichub_user_image_surl):
                init_image = gichub_user_image_surl
        image = None
        try:
            response = requests.get(init_image)
            response.raise_for_status()
            image = Image.open(BytesIO(response.content))
        except Exception as e:
            return f"ERROR al descargar imagen en genera_imagen_server_edit_genai: '{e}'"
            
        client = genai.Client(api_key=os.getenv("GENAI_KEY"))
        response = client.models.generate_content(
            model="gemini-2.0-flash-exp-image-generation",
            contents=[prompt + " " + prompt_edit, image],
            config=types.GenerateContentConfig(
            response_modalities=['Text', 'Image']
            )
        )
        for part in response.candidates[0].content.parts:
            if part.text is not None:
                print(part.text)
            elif part.inline_data is not None:
                image = Image.open(BytesIO(part.inline_data.data))
                image_path = local_images + "/" + generar_nombre_archivo(ext="png", prefijo="image-", sufijo="-sege")
                image.save(image_path)
                images.append(image_path)
        archivo_json["images"] = images
        print("OK en genera_imagen_server_edit_genai: " + image_path)  
        return None
    except Exception as e:
        return f"ERROR en genera_imagen_server_edit_genai: '{e}'"
    
def is_backend_running(url="http://127.0.0.1:7860/"):
    try:
        r = requests.get(url, timeout=2)
        return r.status_code == 200
    except Exception:
        return False

def start_backend():
    env_python = "/Volumes/2TbJorgeSuperFast/pinokio/api/clarity-refiners-ui.git/app/env/bin/python"
    app_path = "/Volumes/2TbJorgeSuperFast/pinokio/api/clarity-refiners-ui.git/app/app.py"
    return subprocess.Popen([env_python, app_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def genera_imagen_local_upscaler_clarity(archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        # 1. Verifica si ya está corriendo
        lanzado_por_script = False
        proc = None
        if not is_backend_running():
            print("Backend no estaba corriendo, iniciando...")
            proc = start_backend()
            # Espera a que arranque (aumenta el tiempo si tu modelo es pesado)
            for i in range(240):
                if is_backend_running():
                    print("Backend iniciado correctamente.")
                    lanzado_por_script = True
                    break
                time.sleep(2)
            else:
                print("Error: el backend no arrancó a tiempo.")
                sys.exit(1)
        else:
            print("Backend ya está corriendo, continuando...")

        client = Client("http://127.0.0.1:7860/")
        gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
        result = client.predict(
                param_0=handle_file(gichub_user_image_surl),
                param_1=archivo_json.get("prompt_upscaler"),
                param_2=archivo_json.get("negative_prompt"),
                param_3=archivo_json.get("seed"),
                param_4=False, # "Reuse previous seed"
                param_5=archivo_json.get("scale_factor"),
                param_6=0.6, # "ControlNet Scale"
                param_7=1, # "ControlNet Scale Decay"
                param_8=6, # "Condition Scale"
                param_9=archivo_json.get("tiling_width"),
                param_10=archivo_json.get("tiling_height"),
                param_11=0.15, # "Denoise Strength"
                param_12=archivo_json.get("num_inference_steps_upscaler"),
                param_13="DDIM", # "Solver"
                param_14=True, # "Auto-save"
                api_name="/process_and_update"
        )
        print(result)
        if lanzado_por_script and proc is not None:
            print("Cerrando proceso...")
            proc.terminate()
            print("Proceso cerrado...")

        image_path = result[1][0]['image']
        print(image_path)

        # Ruta destino en tu proyecto
        destino = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-lucl")

        # Mover y renombrar
        shutil.move(image_path, destino)
        images.append(destino)
        print(f'Archivo movido a: {destino}')

        archivo_json["images"] = images
        print("OK en genera_imagen_server: " + image_path)
            
        return None
        
    except Exception as e:
        return f"ERROR en genera_imagen_local_upscaler_clarity: '{e}'"
    
def genera_imagen_server_fdev(archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        images = []

        # Manejo de imagen base para image-to-image mode
        init_image = None
        if len(archivo_json.get("image")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
            if existe_imagen_web(gichub_user_image_surl):
                init_image = gichub_user_image_surl

        # Configuración del trigger para LoRA personalizada
        trigger1 = archivo_json.get("trigger")
        if (trigger1 == None) or (trigger1 == ""):
            trigger = "TOK" + user_id + " "
        else:
            trigger = trigger1 + " "
        
        # Modelo específico black-forest-labs/flux-dev-lora
        model_version = "black-forest-labs/flux-dev-lora"
        
        # Configuración de parámetros para flux-dev-lora
        pre_input = {
            "prompt": trigger + archivo_json.get("prompt"),
            "go_fast": archivo_json.get("go_fast", True),
            "guidance": archivo_json.get("guidance_scale", 3),
            "lora_scale": archivo_json.get("lora_scale", 1),
            "megapixels": archivo_json.get("megapixels", "1"),
            "num_outputs": archivo_json.get("num_outputs"),
            "aspect_ratio": archivo_json.get("aspect_ratio"),
            "lora_weights": archivo_json.get("training_id"),  # Este es el LoRA weights parameter
            "output_format": archivo_json.get("output_format"),
            "output_quality": archivo_json.get("output_quality", 80),
            "prompt_strength": archivo_json.get("prompt_strength", 0.8),
            "extra_lora_scale": archivo_json.get("extra_lora_scale", 1),
            "num_inference_steps": archivo_json.get("num_inference_steps", 28),
            "disable_safety_checker": archivo_json.get("disable_safety_checker", False),
            "seed": archivo_json.get("seed"),
        }
        
        # Agregar imagen base si existe (para image-to-image mode)
        if init_image != None:
            pre_input.setdefault("image", init_image)
        
        # Agregar extra_lora si existe
        if archivo_json.get("extra_lora"):
            pre_input.setdefault("extra_lora", archivo_json.get("extra_lora"))

        # Ejecutar la generación
        output = replicate.run(
            model_version,
            input = pre_input,
        )
        
        # Procesar resultados
        for item in output:
            image_path = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-sfdev")
            with open(image_path, 'wb') as f:
                f.write(item.read())
            images.append(image_path)
        
        archivo_json["images"] = images
        print("OK en genera_imagen_server_fdev: " + image_path)
        return None
    except Exception as e:
        return f"ERROR en genera_imagen_server_fdev: '{e}'"

def genera_imagen_server_upscaler_philz(archivo_json):
    try:
        user_id = archivo_json.get("user_id")
        init_image = None
        init_mask = None
        if len(archivo_json.get("image")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("image")
            if existe_imagen_web(gichub_user_image_surl):
                init_image = gichub_user_image_surl
        if len(archivo_json.get("mask")) > 0:
            gichub_user_image_surl = config["sGichubProjectUrl"] + "/" + user_id + "/images/" + archivo_json.get("mask")
            if existe_imagen_web(gichub_user_image_surl):
                init_mask = gichub_user_image_surl
        if init_image == None:
            init_mask = None

        trigger = ""
        model_version = "philz1337x/clarity-upscaler:dfad41707589d68ecdccd1dfa600d55a208f9310748e44bfe35b4a6291453d5e"
        
        pre_input = {
            "prompt": archivo_json.get("prompt_upscaler"),
            "seed": archivo_json.get("seed"),
            "scale_factor": archivo_json.get("scale_factor"),
            "output_format": archivo_json.get("output_format"),
            "num_inference_steps": archivo_json.get("num_inference_steps_upscaler"),
            "dynamic": archivo_json.get("dynamic"), #1
            "handfix": archivo_json.get("handfix"),
            "pattern": archivo_json.get("pattern"),
            "sharpen": archivo_json.get("sharpen"), #10,
            "sd_model": archivo_json.get("sd_model"),
            "scheduler": archivo_json.get("scheduler"), #"creativity": 0.35,
            "creativity": archivo_json.get("creativity"),
            "downscaling": archivo_json.get("downscaling"),
            "resemblance": archivo_json.get("resemblance"),
            "tiling_width": archivo_json.get("tiling_width"),
            "tiling_height": archivo_json.get("tiling_height"),
            #"custom_sd_model": archivo_json.get("custom_sd_model"),
            "negative_prompt": archivo_json.get("negative_prompt"),
            "downscaling_resolution": archivo_json.get("downscaling_resolution"),
        }
        if init_image != None:
            pre_input.setdefault("image", init_image)
        if init_mask != None:
            pre_input.setdefault("mask", init_mask)

        local_images = "images-" + user_id

        images = []
        output = replicate.run(
            model_version,
            input = pre_input,
        )

        for item in output:
            image_path = local_images + "/" + generar_nombre_archivo(ext=archivo_json.get("output_format"), prefijo="image-", sufijo="-suph")
            with open(image_path, 'wb') as f:
                f.write(item.read())
            images.append(image_path)
        
        archivo_json["images"] = images

        print("OK en genera_imagen_server: " + image_path)
            
        return None
    except Exception as e:
        return f"ERROR en genera_imagen_server_upscaler_philz: '{e}'"
    
def apply_nsfw_overlay(image_path: str, overlay_path: str = "output_nsfw.png") -> str:
    """
    Aplica una imagen de overlay NSFW centrada en aspect fit sobre la imagen original.
    
    Args:
        image_path: Ruta de la imagen original
        overlay_path: Ruta de la imagen de overlay NSFW (por defecto "output_nsfw.png")
    
    Returns:
        La misma ruta de imagen (se modifica in-place)
    """
    try:
        if not os.path.exists(overlay_path):
            print(f"Warning: Overlay NSFW no encontrado en {overlay_path}")
            return image_path
            
        base_image = Image.open(image_path)
        overlay_image = Image.open(overlay_path)
        
        base_width, base_height = base_image.size
        overlay_width, overlay_height = overlay_image.size
        
        aspect_ratio = min(base_width / overlay_width, base_height / overlay_height)
        
        new_overlay_width = int(overlay_width * aspect_ratio)
        new_overlay_height = int(overlay_height * aspect_ratio)
        
        overlay_resized = overlay_image.resize((new_overlay_width, new_overlay_height), Image.Resampling.LANCZOS)
        
        x_offset = (base_width - new_overlay_width) // 2
        y_offset = (base_height - new_overlay_height) // 2
        
        if overlay_resized.mode == 'RGBA':
            base_image.paste(overlay_resized, (x_offset, y_offset), overlay_resized)
        else:
            base_image.paste(overlay_resized, (x_offset, y_offset))
        
        base_image.save(image_path)
        print(f"Overlay NSFW aplicado a: {image_path}")
        
        base_image.close()
        overlay_image.close()
        if 'overlay_resized' in locals():
            overlay_resized.close()
            
    except Exception as e:
        print(f"Error aplicando overlay NSFW: {e}")
    
    return image_path

def get_file_data(file_path: str) -> bytes:
    with open(file_path, 'rb') as file:
        return file.read()

def procesaArchivoJson_local(gichub, archivo_json) -> str:
    msg_error = None
    subtype2 = archivo_json.get("subtype2")
    if subtype2 == "1" or subtype2 == "2": #SIMPLE & ADVANCE
        training_id = archivo_json.get("training_id")
        if training_id == None or training_id == "":
            init_image = archivo_json.get("image")
            init_mask = archivo_json.get("mask")
            if init_image == None or init_image == "" or init_mask == None or init_mask == "":
                msg_error = genera_imagen_local_flux("", archivo_json) # OK
            else:
                msg_error = genera_imagen_local_fill(archivo_json) # OK
        else:
            weights_name = ""
            if training_id.startswith("https:/"): # FAL_TRAINING
                training_url = training_id

                training_filename = os.path.basename(urlparse(training_url).path)
                # JSR 20250617b: Truncar hasta _pytorch_lora_weights
                end = training_filename.find("_pytorch_lora_weights")
                if end != -1:
                    training_id = training_filename[:end]
                    weights_name = "output_" + training_id
                    if not verificar_carpeta_simple(weights_name):
                        output_filename = weights_name + "/flux_train_replicate"

                        if not os.path.exists(output_filename):
                            os.makedirs(output_filename)
                            print(f"Carpeta creada: {output_filename}")
                        else:
                            print(f"La carpeta ya existe: {output_filename}")
                        download_urlfile_to_folder(training_url, output_filename)
                        parsed_url = urlparse(training_url)
                        filename = os.path.basename(parsed_url.path)
                        new_filename = os.path.join(output_filename, "lora.safetensors")
                        os.rename(output_filename + "/" + filename, new_filename)    
                        print(f"Archivo renombrado a: {new_filename}")
                #start = training_url.find("penguin/")
                #if start != -1:
                #    start += len("penguin/")
                #    end = training_url.find("_pytorch_lora_weights", start)
                #    if end != -1:
                #        training_id = training_url[start:end]
                #        weights_name = "output_" + training_id
                #        if not verificar_carpeta_simple(weights_name):
                #            output_filename = weights_name + "/flux_train_replicate"
                #            if not os.path.exists(output_filename):
                #                os.makedirs(output_filename)
                #                print(f"Carpeta creada: {output_filename}")
                #            else:
                #                print(f"La carpeta ya existe: {output_filename}")
                #            download_urlfile_to_folder(training_url, output_filename)
                #            parsed_url = urlparse(training_url)
                #            filename = os.path.basename(parsed_url.path)
                #            new_filename = os.path.join(output_filename, "lora.safetensors")
                #            os.rename(output_filename + "/" + filename, new_filename)    
                #            print(f"Archivo renombrado a: {new_filename}")
            else: # REPLICATE_FLUX_TRAINING
                weights_name = "output_" + training_id
                if not verificar_carpeta_simple(weights_name):
                    training_info = get_training_info(training_id)
                    weights_url = get_training_weights(training_info)
                    if weights_url == None:
                        print("Error: no se encontró Weights: " + user_id)
                        archivo_json["error"] = "Error: no se encontró Weights: " + user_id
                        return False
                    filename_weight = "weights_" + training_id + ".tar"  # Nombre del archivo de salida
                    download_weights(weights_url, filename_weight)
                    extract_weights(filename_weight)
                    renombrar_carpeta("output", weights_name)
            msg_error = genera_imagen_local_flux(weights_name, archivo_json) # OK
    elif subtype2 == "4": #EDIT
        msg_error = genera_imagen_server_edit_genai(archivo_json) # CAMBIAR A KONTEXT LOCAL?
    elif subtype2 == "8": #UPSCALE
        msg_error = genera_imagen_local_upscaler_clarity(archivo_json) # OK
    elif subtype2 == "16": #GENERATE
        #Para evitar gastos, durante las pruebas se utiliza la version local flux
        #msg_error = genera_imagen_server_generate_genai(archivo_json) # OK # NO HAY VERSION LOCAL
        msg_error = genera_imagen_local_flux("", archivo_json) # OK
    else:
        msg_error = "Error: No se encontro subtype2 tipo local: " + subtype2
    return msg_error

def procesaArchivoJson_server(gichub, archivo_json) -> str:
    msg_error = None
    subtype2 = archivo_json.get("subtype2")
    if subtype2 == "1" or subtype2 == "2": #SIMPLE & ADVANCE
        training_id = archivo_json.get("training_id")
        if training_id == None or training_id == "":
            init_image = archivo_json.get("image")
            init_mask = archivo_json.get("mask")
            if (init_image != None and init_image != "") and (init_mask == None or init_mask == ""):
                model_version = "fal-ai/qwen-image-edit"
                #isItemBytes = True
                msg_error = genera_imagen_fal_generic(map_qwen_image_edit_params, FAL_MODELS["qwen-image-edit"], archivo_json)
            elif init_image == None or init_image == "" or init_mask == None or init_mask == "":
                model_version = "black-forest-labs/flux-1.1-pro"
                isItemBytes = True
                useTrigger = False
                msg_error = genera_imagen_server_flux(model_version, archivo_json, isItemBytes, useTrigger)
            else:
                model_version = "black-forest-labs/flux-fill-dev"
                isItemBytes = False
                useTrigger = False
                msg_error = genera_imagen_server_flux(model_version, archivo_json, isItemBytes, useTrigger)
        else:
            if training_id.startswith("http"): # FAL_TRAINING
                msg_error = genera_imagen_fal_generic(map_flux_lora_params, FAL_MODELS["flux-lora"], archivo_json)
            else: # REPLICATE_FLUX_TRAINING
                training_info = get_training_info(training_id)
                model_version = get_training_version(training_info)
                if model_version == None:
                    print("Error: no se encontró Versión: " + user_id)
                    archivo_json["error"] = "Version not found: " + training_id
                    return False
                isItemBytes = False
                useTrigger = True
                msg_error = genera_imagen_server_flux(model_version, archivo_json, isItemBytes, useTrigger) # OK
    elif subtype2 == "4": #EDIT
        msg_error = genera_imagen_fal_generic(map_kontext_params, FAL_MODELS["flux-kontext"], archivo_json)
    elif subtype2 == "8": #UPSCALE
        msg_error = genera_imagen_server_upscaler_philz(archivo_json) # OK
    elif subtype2 == "16": #GENERATE
        msg_error = genera_imagen_server_generate_genai(archivo_json) # OK
    elif subtype2 == "32": #NANO BANANA EDIT
        msg_error = genera_imagen_fal_generic(map_nano_banana_edit_params, FAL_MODELS["nano-banana-edit"], archivo_json)
    elif subtype2 == "64": #IDEOGRAM CHARACTER BASE
        msg_error = genera_imagen_fal_generic(map_ideogram_character_params, FAL_MODELS["ideogram-character-base"], archivo_json)
    elif subtype2 == "128": #QWEN IMAGE EDIT
        msg_error = genera_imagen_fal_generic(map_qwen_image_edit_params, FAL_MODELS["qwen-image-edit"], archivo_json)
    else:
        msg_error = "Error: No se encontro subtype2 tipo server: " + subtype2
    return msg_error

# JSR 20250604 Verificar si gichub es necesario, o se puede borrar (en teoria, solo se utiliza el nombre del archivo)
def procesaArchivoJson(gichub, archivo_json) -> bool:
    replicate_owner = os.environ.get("REPLICATE_OWNER")
    if replicate_owner is None:
        print("Error: La variable de entorno REPLICATE_OWNER no está definida.")
        sys.exit(1)
    replicate_model = os.environ.get("REPLICATE_MODEL")
    if replicate_model is None:
        print("Error: La variable de entorno REPLICATE_MODEL no está definida.")
        sys.exit(1)

    type = archivo_json.get("type")
    if type == "0" or type == "1":
        user_id = archivo_json.get("user_id")
        local_images = "images-" + user_id
        # Crea el directorio de salida si no existe
        if not verificar_carpeta_simple(local_images):
            os.makedirs(local_images)
        gichub_path_user_generate = config["sGichubProjectId"] + "/" + user_id + "/generate_ok"
        if type == "0":
            msg_error = procesaArchivoJson_local(gichub, archivo_json)
        elif type == "1":
            msg_error = procesaArchivoJson_server(gichub, archivo_json)
        if msg_error != None:
            archivo_json["error"] = msg_error
            print(f"ERROR en procesaArchivoJson: '{msg_error}'")
            return False
        else:
            for img in archivo_json["images"]:
                file_data = get_file_data(img)
                service.gichub_upload_with_verification(gichub_path_user_generate, os.path.basename(img), file_data, handle_completion_upload_generate)
                os.remove(img)
            if gichub_uploaded_generate:
                print("Imagen cargada: " + img)
            else:
                archivo_json["error"] = "No se logró cargar la imagen"
                return False
    else:
        type_str = str(type) if type is not None else "None"
        msg = "Error: No se encontro type: " + type_str
        print(msg)
        archivo_json["error"] = msg
        return False
    return True

if __name__ == "__main__":
    cred = credentials.Certificate('/Volumes/2TbJorgeSuperFast/mflux/gicphotoai-firebase-adminsdk-fbsvc-b9b6705ad4.json')
    firebase_admin.initialize_app(cred)

    gichub_path_peticiones_error = config["sGichubProjectId"] + "/peticiones_error"
    gichub_response_peticiones_pendientes = None
    service.gichub_list(gichub_path_peticiones_pendientes, handle_completion_peticiones_pendientes)
    if gichub_response_peticiones_pendientes is not None:
        for gichub in gichub_response_peticiones_pendientes:

            # JSR 20250313: DATOSENC
            #if gichub.name.lower().endswith(".json"):
            if gichub.name.lower().endswith(".jse"):
            
                download_url = gichub_url_peticiones_pendientes + gichub.name
                if download_url:
                    try:
                        json_file_response = requests.get(download_url)
                        json_file_response.raise_for_status() # Verificar si la descarga del archivo json fue exitosa

                        # JSR 20250313: DATOSENC
                        decrypted_data = GicEncrypt.decrypt(json_file_response.content, config["constant_datosenc_pwd"], config["constant_datosenc_sal"].encode('utf-8'))
                        if (decrypted_data == None):
                            # JSR 20250501: Al desencriptar solicitudes de android sdk < 26, la encriptacion no es soportada
                            service.gichub_delete(gichub_path_peticiones_pendientes, gichub.name, handle_completion_none)
                        else:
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
                                gichub_path_peticiones_ok = config["sGichubProjectId"] + "/" + user_id + "/peticiones_ok"
                                gichub_path_generate_ok = config["sGichubProjectId"]  + "/" + user_id +  "/generate_ok"

                                result = procesaArchivoJson(gichub, archivo_json)
                                print(f"  Leído contenido JSON de: {gichub.name}")
                                try:
                                    fcm_token = archivo_json.get("fcm_token")
                                except Exception as e:
                                    fcm_token = ""
                                if result:
                                    print(f"  Peticion Ok")
                                    enviar_notificacion(fcm_token, "From: FlirtzyReplicate", "Your request was processed: " + archivo_json.get("prompt", "")[:20], {"clave1": "valor1"})
                                else:
                                    print(f"  Peticion Error")
                                    enviar_notificacion(fcm_token, "From: FlirtzyReplicate", "Your request had errors: " + archivo_json.get("prompt", "")[:20], {"clave1": "valor1"})
                                #est_flirtzy_notification(fcm_token)

                                json_str = json.dumps(archivo_json)  # Convierte a string JSON
                                json_bytes = json_str.encode('utf-8')  # Convierte a bytes
                                json_encode = GicEncrypt.encrypt(json_bytes, config["constant_datosenc_pwd"], config["constant_datosenc_sal"].encode('utf-8'))

                                # JSR 20250310: Las peticiones "/peticiones_error", se juntarán a la peticiones "/peticiones_ok", para descargar en un solo proceso,
                                # y el dispositivo se encargará de remarcar las peticiones con error
                                service.gichub_upload(gichub_path_peticiones_ok, gichub.name, json_encode, handle_completion_none)
                                service.gichub_delete(gichub_path_peticiones_pendientes, gichub.name, handle_completion_none)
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
                            service.gichub_upload(gichub_path_peticiones_error, gichub.name, msg_bytes, handle_completion_none)
                            service.gichub_delete(gichub_path_peticiones_pendientes, gichub.name, handle_completion_none)

                        if json_file_response is not None:
                            print(f"  Código de estado HTTP (JSON): {json_file_response.status_code}")
                            print(f"  Respuesta del servidor (JSON): {json_file_response.text}")
                    except json.JSONDecodeError as decode_err:
                        msg_error = f"  Error al parsear JSON de {gichub.name}: {decode_err}"
                        print(msg_error)
                        
                        if not json_file_response.content == None:
                            msg_content_str = json_file_response.text
                            msg_json = {
                                "error": msg_error,
                                "data": msg_content_str
                            }
                            msg_str = json.dumps(msg_json)  # Convierte a string JSON
                            msg_bytes = msg_str.encode('utf-8')
                            service.gichub_upload(gichub_path_peticiones_error, gichub.name, msg_bytes, handle_completion_none)
                            service.gichub_delete(gichub_path_peticiones_pendientes, gichub.name, handle_completion_none)
                else:
                    service.gichub_delete(gichub_path_peticiones_pendientes, gichub.name, handle_completion_none)
            else:
                service.gichub_delete(gichub_path_peticiones_pendientes, gichub.name, handle_completion_none)