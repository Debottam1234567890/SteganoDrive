import os
import cv2
import numpy as np
import hashlib
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import ui

def generate_target_indices(password: str, num_targets: int, total_pixels: int):
    seed_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
    seed_int = int(seed_hash[:8], 16)
    np.random.seed(seed_int)
    return np.random.choice(total_pixels, size=num_targets, replace=False)

if __name__ == "__main__":
    ui.print_banner()
    
    true_file = ui.get_input("Enter the true file name to hide: ").strip()
    decoy_file = ui.get_input("Enter the decoy file name: ").strip()
    video = ui.get_input("Enter the cover video name: ").strip()
    output_path = ui.get_input("Enter the output video name (e.g., secret.avi): ").strip()
    
    true_password = ui.get_input("Enter True Master Password: ", is_password=True).strip()
    decoy_password = ui.get_input("Enter Decoy Master Password: ", is_password=True).strip()
    
    true_layer = int(hashlib.sha256(true_password.encode('utf-8')).hexdigest()[-1], 16) % 2
    decoy_layer = int(hashlib.sha256(decoy_password.encode('utf-8')).hexdigest()[-1], 16) % 2
    
    if true_layer == decoy_layer:
        ui.log_error("Password entropy collision. Please change one password slightly.")
        exit()
        
    if not os.path.exists(true_file):
        ui.log_error("True file does not exist.")
        exit()
    if not os.path.exists(decoy_file):
        ui.log_error("Decoy file does not exist.")
        exit()
    if not os.path.exists(video):
        ui.log_error("Video file does not exist.")
        exit()

    def build_payload(file_path, password):
        ext = Path(file_path).suffix
        ext = ext + (' ' * (10 - len(ext)))
        ext_bin = "".join([f"{ord(c):08b}" for c in ext])
        
        with open(file_path, "rb") as f:
            raw_bytes = f.read()
            
        aes_key = hashlib.sha256(password.encode("utf-8")).digest()
        cipher = AESGCM(aes_key)
        nonce = os.urandom(12)
        encrypted_bytes = cipher.encrypt(nonce, raw_bytes, None)
        secure_bytes = nonce + encrypted_bytes
        
        payload_bits = "".join([f"{b:08b}" for b in secure_bytes])
        header_bits = format(len(payload_bits), '032b')
        return ext_bin + header_bits + payload_bits

    true_master_payload = build_payload(true_file, true_password)
    decoy_master_payload = build_payload(decoy_file, decoy_password)
    
    ui.log_info(f"True payload bits: {len(true_master_payload)}")
    ui.log_info(f"Decoy payload bits: {len(decoy_master_payload)}")

    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        ui.log_error("Could not open the video file.")
        exit()
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    frame_capacity = width * height * 3
    
    ui.display_stats_table(f"T:{Path(true_file).name} | D:{Path(decoy_file).name}", video, frame_capacity)
    
    true_chunks = [
        true_master_payload[i:i + frame_capacity] 
        for i in range(0, len(true_master_payload), frame_capacity)
    ]
    decoy_chunks = [
        decoy_master_payload[i:i + frame_capacity] 
        for i in range(0, len(decoy_master_payload), frame_capacity)
    ]
    
    if max(len(true_chunks), len(decoy_chunks)) > total_frames:
        ui.log_error("The video is too short to hold this much data.")
        cap.release()
        exit()
        
    if not output_path.lower().endswith('.avi') and not output_path.lower().endswith('.mkv'):
        output_path += '.avi'

    fourcc = cv2.VideoWriter_fourcc(*'FFV1')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    ui.log_info(f"Streaming dual-layer data into {output_path}...")
    
    frame_index = 0
    with ui.create_progress_bar() as progress:
        task = progress.add_task("[bright_cyan]Processing Frames...", total=total_frames)
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
                
            flat_rgb = frame.flatten()
            
            if frame_index < len(decoy_chunks):
                d_chunk = decoy_chunks[frame_index]
                d_pass = f"{decoy_password}_{frame_index}"
                d_idx = generate_target_indices(d_pass, len(d_chunk), len(flat_rgb))
                
                d_arr = np.array(list(d_chunk), dtype=np.uint8)
                clear_mask = ~(1 << decoy_layer) & 255
                flat_rgb[d_idx] = (flat_rgb[d_idx] & clear_mask) | (d_arr << decoy_layer)
                
            if frame_index < len(true_chunks):
                t_chunk = true_chunks[frame_index]
                t_pass = f"{true_password}_{frame_index}"
                t_idx = generate_target_indices(t_pass, len(t_chunk), len(flat_rgb))
                
                t_arr = np.array(list(t_chunk), dtype=np.uint8)
                clear_mask = ~(1 << true_layer) & 255
                flat_rgb[t_idx] = (flat_rgb[t_idx] & clear_mask) | (t_arr << true_layer)
                
            out.write(flat_rgb.reshape((height, width, 3)))
            frame_index += 1
            progress.update(task, advance=1)
            
    cap.release()
    out.release()
    ui.log_success(f"Encrypted video saved securely as {output_path}")