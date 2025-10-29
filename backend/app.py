import os
import uuid
import threading
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from PIL import Image
import numpy as np
import torch
from backend.bleed_through_cleaner import bleed_through_cleaner

# --- Configuration ---
UPLOAD_FOLDER = '/tmp/uploads'
RESULT_FOLDER = '/tmp/results'
MODELS_FOLDER = 'backend/models'
FRONTEND_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'build')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)

# --- Flask App Initialization ---
app = Flask(__name__, static_folder=os.path.join(FRONTEND_FOLDER, 'static'))

CORS(app)

# --- Task Management ---
tasks = {}
tasks_lock = threading.Lock()

def process_image_task(task_id, image_path, image_name):
    """
    The background task for processing an image.
    """
    try:
        def check_cancellation():
            with tasks_lock:
                return tasks.get(task_id, {}).get('cancelled', False)

        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"Using device: {device} for task {task_id}")
        cleaner = bleed_through_cleaner(image_path=image_path, models_folder_path=MODELS_FOLDER, device=device)

        cleaned_image = cleaner.NLM_image_inpainting(
            ornament_model_name='Residual_attention_UNet_ornament_extraction_finetuning',
            text_model_name='Residual_attention_UNet_text_extraction_finetuning',
            filter_strength=12, 
            templateWindowSize=25, 
            searchWindowSize=60,
            save_folder_path_mask_page=None,
            cancellation_token=check_cancellation
        )

        if check_cancellation():
            with tasks_lock:
                tasks[task_id]['status'] = 'CANCELLED'
            return

        if cleaned_image is None:
             raise Exception("Image processing failed or was cancelled.")

        processed_image_filename = f"processed_{image_name}"
        processed_image_path = os.path.join(RESULT_FOLDER, processed_image_filename)
        if cleaned_image.dtype != np.uint8:
            cleaned_image = np.clip(cleaned_image, 0, 255).astype(np.uint8)
        Image.fromarray(cleaned_image).save(processed_image_path)

        with tasks_lock:
            tasks[task_id]['status'] = 'COMPLETED'
            tasks[task_id]['result_path'] = f'/results/{processed_image_filename}'

    except Exception as e:
        print(f"Error processing task {task_id}: {e}")
        with tasks_lock:
            tasks[task_id]['status'] = 'FAILED'
            tasks[task_id]['error'] = str(e)
    finally:
        if os.path.exists(image_path):
            os.remove(image_path)

# --- API Routes ---
@app.route('/api/predict', methods=['POST'])
def predict():
    if 'image' not in request.files:
        return jsonify({"error": "No image file provided"}), 400
    
    file = request.files['image']
    original_filename = file.filename or 'image.png'
    temp_filename = f"{uuid.uuid4().hex}_{original_filename}"
    image_path = os.path.join(UPLOAD_FOLDER, temp_filename)
    file.save(image_path)

    task_id = str(uuid.uuid4())
    
    with tasks_lock:
        tasks[task_id] = {'status': 'PROCESSING', 'cancelled': False}
    
    thread = threading.Thread(target=process_image_task, args=(task_id, image_path, original_filename))
    thread.daemon = True
    thread.start()
    
    return jsonify({"task_id": task_id})

@app.route('/api/status/<task_id>', methods=['GET'])
def get_status(task_id):
    with tasks_lock:
        task = tasks.get(task_id)
    
    if not task:
        return jsonify({"error": "Task not found"}), 404
    
    response = {'status': task.get('status'), 'task_id': task_id}
    if task.get('status') == 'COMPLETED':
        response['processed_image'] = task.get('result_path')
    elif task.get('status') == 'FAILED':
        response['error'] = task.get('error', 'An unknown error occurred.')
    
    return jsonify(response)

@app.route('/api/cancel/<task_id>', methods=['POST'])
def cancel_task(task_id):
    with tasks_lock:
        task = tasks.get(task_id)
        if not task:
            return jsonify({"error": "Task not found"}), 404
            
        if task['status'] == 'PROCESSING' or task['status'] == 'PENDING':
            tasks[task_id]['cancelled'] = True
            tasks[task_id]['status'] = 'CANCELLING'
            return jsonify({"message": "Cancellation request received."})
        
        return jsonify({"message": f"Task is not in a cancellable state. Status: {task['status']}"}), 400

@app.route('/results/<filename>')
def get_result_image(filename):
    return send_from_directory(RESULT_FOLDER, filename)

# --- Frontend Serving ---
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    if path.startswith(("api/", "results/")):
        return jsonify({"error": "Route not found"}), 404

    build_dir = os.path.join(os.getcwd(), 'frontend', 'build')
    if path and os.path.exists(os.path.join(build_dir, path)):
        return send_from_directory(build_dir, path)
    else:
        return send_from_directory(build_dir, 'index.html')

# --- Main Execution ---
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)