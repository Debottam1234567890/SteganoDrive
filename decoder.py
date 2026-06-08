import os
import numpy as np
import hashlib
import sys
import tty
import termios
import cv2
import math
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import ui

def generate_target_indices(password: str, num_targets: int, total_pixels: int):
    seed_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
    seed_int = int(seed_hash[:8], 16)
    np.random.seed(seed_int)
    indices = np.random.choice(total_pixels, size=num_targets, replace=False)
    return indices

def get_keypress():
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(sys.stdin.fileno())
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ch

if __name__ == "__main__":
    ui.print_banner()
    
    video = ui.get_input("Enter the encrypted video name: ").strip()
    password = ui.get_input("Enter Master Password: ", is_password=True).strip()
    
    bit_layer = int(hashlib.sha256(password.encode('utf-8')).hexdigest()[-1], 16) % 2
    
    output_base = ui.get_input("Enter the output file name (WITHOUT extension): ").strip()

    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        ui.log_error("Could not open the video file.")
        exit()
        
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frame_capacity = width * height * 3
    
    ret, frame_0 = cap.read()
    if not ret:
        ui.log_error("Could not read Frame 0.")
        exit()
        
    flat_frame_0 = frame_0.flatten()

    ui.log_info("Extracting Header...")
    password_0 = f"{password}_0"
    header_indices = generate_target_indices(password_0, 112, frame_capacity)
    
    extracted_header_bits = [str((flat_frame_0[idx] >> bit_layer) & 1) for idx in header_indices]
    header_binary = ''.join(extracted_header_bits)

    extension_binary = header_binary[:80]
    length_binary = header_binary[80:]

    extension_chars = [chr(int(extension_binary[k:k+8], 2)) for k in range(0, 80, 8)]
    extension_str = ''.join(extension_chars).strip()

    payload_length = int(length_binary, 2)
    total_bits_needed = 112 + payload_length

    ui.log_success(f"Header Decoded. Target Payload Length: {payload_length} bits.")
    
    num_frames_needed = math.ceil(total_bits_needed / frame_capacity)
    ui.log_info(f"Total frames to process: {num_frames_needed}")
    
    extracted_payload_bits = []
    
    bits_in_frame_0 = min(total_bits_needed, frame_capacity)
    full_indices_0 = generate_target_indices(password_0, bits_in_frame_0, frame_capacity)
    payload_indices_0 = full_indices_0[112:]
    
    with ui.create_progress_bar() as progress:
        task = progress.add_task("[bright_cyan]Extracting Payload...", total=num_frames_needed)
        
        extracted_payload_bits.extend(((flat_frame_0[payload_indices_0] >> bit_layer) & 1).astype(str).tolist())
        progress.update(task, advance=1)
        
        for frame_index in range(1, num_frames_needed):
            ret, frame = cap.read()
            if not ret:
                ui.log_error("Video ended before payload could be fully extracted.")
                break
                
            dynamic_password = f"{password}_{frame_index}"
            
            flat_rgb_sequence = frame.flatten()
            
            remaining_bits = total_bits_needed - (frame_capacity * frame_index)
            bits_in_this_frame = min(remaining_bits, frame_capacity)
            
            target_indices = generate_target_indices(dynamic_password, bits_in_this_frame, frame_capacity)
            
            extracted_payload_bits.extend(((flat_rgb_sequence[target_indices] >> bit_layer) & 1).astype(str).tolist())
            progress.update(task, advance=1)
            
    cap.release()

    extracted_payload_bits_string = ''.join(extracted_payload_bits)

    byte_list = [int(extracted_payload_bits_string[i:i+8], 2) for i in range(0, len(extracted_payload_bits_string), 8)]

    byte_array = bytearray(byte_list)
    output_path = output_base + extension_str
    
    try:
        aes_key = hashlib.sha256(password.encode("utf-8")).digest()
        cipher = AESGCM(aes_key)
        nonce = bytes(byte_array[:12])
        encrypted_bytes = bytes(byte_array[12:])
        byte_array = bytearray(cipher.decrypt(nonce, encrypted_bytes, None))
    except Exception as e:
        ui.log_error("Decryption failed. Incorrect password or corrupted payload.")
        exit()
        
    with open(output_path, "wb") as f:
        f.write(byte_array)

    ui.log_success(f"Decrypted file saved at {output_path}. Press 'D' to delete or 'Q' to exit.")

    while True:
        key = get_keypress().upper()
        if key == 'D':
            os.remove(output_path)
            ui.log_warning(f"File {output_path} has been securely deleted.")
            break
        elif key == 'Q':
            ui.log_info(f"File {output_path} preserved. Exiting System...")
            break