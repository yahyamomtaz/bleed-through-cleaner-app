# THIS PYTHON FILE IS USED TO CLEAN THE IMAGES IN THE FOLDER folder_path AND TO SAVE THE RESULTS INTO cleaned_folder_path

from bleed_through_cleaner import bleed_through_cleaner
import os
import torch
from PIL import Image
import time
import matplotlib.pyplot as plt

models_folder_path = 'models'
device = 'cuda' if torch.cuda.is_available() else 'cpu'
print('Using device:', device)

method = 'biweight'

folder_path = 'Napoli_Biblioteca_dei_Girolamini_CF_2_16_Filippino'
cleaned_folder_path = folder_path+'_cleaned_'+str(method)
os.makedirs(cleaned_folder_path, exist_ok=True)

times = []
sizes = []
for image_name in os.listdir(folder_path):
    image_path = os.path.join(folder_path, image_name)
    save_path = os.path.join(cleaned_folder_path, image_name.replace('.jpg', '.png'))
    if os.path.exists(save_path):
        continue
    else:
        try:
            start = time.time()
            cleaner = bleed_through_cleaner(image_path, models_folder_path, device)
            if method == 'NLM':
                cleaned_image = cleaner.NLM_image_inpainting(filter_strength=12, templateWindowSize=25, searchWindowSize=60)
            elif method == 'biweight':
                cleaned_image = cleaner.biweight_image_inpainting(sigma_clip_sigma=None, sigma_clip_sigma_lower=1.5, 
                                                                        sigma_clip_sigma_upper=2, sigma_clip_maxiters=3)
            elif method == 'GMM':
                cleaned_image = cleaner.GMM_image_inpainting()

            end = time.time()
            time_duration = int(end-start)
            times.append(time_duration)
            img_size = cleaned_image.flatten().shape[0]
            sizes.append(img_size)
            Image.fromarray(cleaned_image).save(save_path)
        except Exception as e:
            print(f'Error with image {image_name}: {e}')

plt.plot(sizes, times, 'o')
plt.xlabel('Image size (pixels)')
plt.ylabel('Time (s)')

plt.savefig('time_vs_size_'+str(method)+'.png')
