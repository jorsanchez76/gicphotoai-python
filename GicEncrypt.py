import os
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
import hashlib

def encrypt(data, password, salt):
    # Derivar clave manualmente con hashlib (mismo método que en decrypt)
    key = hashlib.pbkdf2_hmac('sha256', 
                              password.encode('utf-8') if isinstance(password, str) else password, 
                              salt, 
                              10000, 
                              32)  # 32 bytes = 256 bits
    
    # Generar IV aleatorio
    iv = os.urandom(16)
    
    # Cifrar
    cipher = AES.new(key, AES.MODE_CBC, iv)
    try:
        # Aplicar padding y cifrar
        padded_data = pad(data if isinstance(data, bytes) else data.encode('utf-8'), 16)
        ciphertext = cipher.encrypt(padded_data)
        
        # Concatenar IV + datos cifrados (formato compatible con iOS)
        return iv + ciphertext
    except Exception as e:
        print(f"Error al cifrar: {e}")
        return None

def decrypt(encrypted_bytes, password, salt):
    # Derivar clave manualmente con hashlib
    key = hashlib.pbkdf2_hmac('sha256', 
                              password.encode('utf-8'), 
                              salt, 
                              10000, 
                              32)  # 32 bytes = 256 bits
    
    # Extraer IV (primeros 16 bytes)
    iv = encrypted_bytes[:16]
    ciphertext = encrypted_bytes[16:]
    
    # Descifrar
    cipher = AES.new(key, AES.MODE_CBC, iv)
    try:
        decrypted = unpad(cipher.decrypt(ciphertext), 16)
        return decrypted
    except Exception as e:
        print(f"Error al descifrar: {e}")
        return None