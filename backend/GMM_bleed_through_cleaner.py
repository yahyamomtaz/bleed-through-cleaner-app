#%% LIBRARIES
import cv2
import numpy as np
from sklearn.decomposition import PCA
import glob
import os
import joblib
from sklearn.mixture import GaussianMixture
import matplotlib.pyplot as plt
from tqdm import tqdm
os.environ["LOKY_MAX_CPU_COUNT"] = "5" 
#%% LOAD IMAGES
def load_patches(patch_dir, num_patches=5000):
    image_paths = glob.glob(patch_dir + "/*.png")
    np.random.shuffle(image_paths)
    image_paths = image_paths[:num_patches]
    patches = [cv2.imread(img) for img in tqdm(image_paths)]
    return patches

patches_folder = os.path.join('Napoli_patches')
num_patches=2500
patches = load_patches(patches_folder,num_patches=num_patches)
print(f'Loaded {len(patches)} patches')
# %% CONVERT RGB INTO RGBLABUV (from RGB, LAB and LUV)
def convert_color_spaces(patch):
    rgb = patch
    lab = cv2.cvtColor(patch, cv2.COLOR_RGB2LAB)
    luv = cv2.cvtColor(patch, cv2.COLOR_RGB2LUV)
    stacked_channels = np.dstack((rgb, lab, luv[:,:,1:]))
    
    # Flatten to create a feature vector for PCA
    return stacked_channels.reshape((-1, stacked_channels.shape[2]))

# Convert all patches and stack the features
patch_features = [convert_color_spaces(patch) for patch in tqdm(patches)]
all_features = np.vstack(patch_features)
print(f'Converted patches into feature vectors')
# %% PCA
pca_weight_path = 'pca_model.pkl'

pca = PCA(n_components=3)

if os.path.exists(pca_weight_path):
    print('Loading PCA model')
    pca = joblib.load(pca_weight_path)
    pca_features = pca.transform(all_features)
else:
    print('Training PCA model')
    pca_features = pca.fit_transform(all_features)
    joblib.dump(pca, pca_weight_path)
print(f'PCA explained variance: {pca.explained_variance_ratio_}')
#%% GMM
n_components = 4  
gmm = GaussianMixture(n_components=n_components, covariance_type='full', random_state=0, max_iter=100) # covariance_type='full' means that each component may
# have its own general covariance matrix and so its own shape, size and orientation (if you set covariance_type='tied' then all components share the same general covariance matrix)
gmm.fit(pca_features)
joblib.dump(gmm, 'gmm_model.pkl')
gmm = joblib.load('gmm_model.pkl')
print(f'GMM converged: {gmm.converged_}')
# %%
import cv2
import numpy as np
from sklearn.decomposition import PCA
import glob
import os
import joblib
from sklearn.mixture import GaussianMixture

def convert_color_spaces(patch):
    rgb = patch
    
    # Convert to LAB and extract L channel
    lab = cv2.cvtColor(patch, cv2.COLOR_RGB2LAB)
    
    # Convert to LUV and extract L channel
    luv = cv2.cvtColor(patch, cv2.COLOR_RGB2LUV)
    
    # Stack RGB and L channels from LAB and LUV
    stacked_channels = np.dstack((rgb, lab, luv[:,:,1:]))
    
    # Flatten to create a feature vector for PCA
    return stacked_channels.reshape((-1, stacked_channels.shape[2]))

def build_mask_from_probs(probs, starting_mask, array_to_copy_shape):
    threshold = 0.5  
    bleed_through_mask = (probs > threshold).astype(np.uint8)
    bleed_through_mask_2d = np.zeros_like(array_to_copy_shape)
    bleed_through_mask_2d[starting_mask == 1] = bleed_through_mask.flatten()
    bleed_through_mask_2d = bleed_through_mask_2d.astype(np.uint8)
    return bleed_through_mask_2d

def GMM_masks_plotter(image, pca_weight='pca_model.pkl', gmm_weights='gmm_model.pkl'):
    image_converted = convert_color_spaces(image)
    pca = PCA(n_components=3)
    pca = joblib.load(pca_weight)
    pca_features = pca.transform(image_converted)
    gmm = GaussianMixture(n_components=4, covariance_type='tied', random_state=0)
    gmm = joblib.load(gmm_weights)

    probs = gmm.predict_proba(pca_features)
    array_to_copy_shape = image[:,:,0][:,:,None].copy()
    starting_mask = np.ones_like(array_to_copy_shape)

    fig, axs = plt.subplots(2,2, figsize=(10,10))
    axs = axs.flatten()

    prob_0 = probs[:, 0]
    mask_0 = build_mask_from_probs(prob_0, starting_mask, array_to_copy_shape)
    axs[0].imshow(mask_0, cmap='gray')
    axs[0].set_title('Component 0')

    prob_1 = probs[:, 1]
    mask_1 = build_mask_from_probs(prob_1, starting_mask, array_to_copy_shape)
    axs[1].imshow(mask_1, cmap='gray')
    axs[1].set_title('Component 1')

    prob_2 = probs[:, 2]
    mask_2 = build_mask_from_probs(prob_2, starting_mask, array_to_copy_shape)
    axs[2].imshow(mask_2, cmap='gray')
    axs[2].set_title('Component 2')

    prob_3 = probs[:, 3]
    mask_3 = build_mask_from_probs(prob_3, starting_mask, array_to_copy_shape)
    axs[3].imshow(mask_3, cmap='gray')
    axs[3].set_title('Component 3')

    plt.show()
    # background_mask = build_mask_from_probs(background_probs, starting_mask, array_to_copy_shape)
    
    # inpainted_image = cv2.inpaint(L_channel, background_mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)

    # inpainted_image = image.copy()

    # for channel in range(inpainted_image.shape[2]):
        
    #     inpainted_image[:,:,channel] = cv2.inpaint(inpainted_image[:,:,channel], background_mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
    
    # return inpainted_image
# %%
import matplotlib.pyplot as plt
import patchify
import numpy as np
from PIL import Image
patch_size = 400
img = np.array(Image.open('Napoli_Biblioteca_dei_Girolamini_CF_2_16_Filippino/CNMD0000263308_0045_Carta_20r.jpg'))
patches = patchify.patchify(img, (patch_size, patch_size, 3), step=patch_size)
patch4_3 = patches[4,3,0]
GMM_masks_plotter(patch4_3)
plt.imshow(patch4_3)
plt.show()

# %%
