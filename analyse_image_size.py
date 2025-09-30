import os
import cv2
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from tqdm import tqdm

# --- Configuration: Set the path to your image directory ---
IMAGE_DIR = "/data1/home/lwx/work/DataSet/ify_competition/Autopilot_Dataset/images/train"
# -------------------------------------------------------------

def analyze_image_sizes(image_dir):
    """
    Iterates through an image directory to collect image dimensions and aspect ratios.
    """
    sizes = []
    aspect_ratios = []
    
    print("Starting image size analysis...")
    image_files = [f for f in os.listdir(image_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    
    if not image_files:
        print("Error: No image files found in the specified directory.")
        return pd.DataFrame(), np.array([])

    for filename in tqdm(image_files, desc="Analyzing images"):
        try:
            path = os.path.join(image_dir, filename)
            # Use OpenCV for efficient image reading
            img = cv2.imread(path)
            if img is None:
                print(f"Warning: Could not read image {filename}. Skipping.")
                continue
            h, w, _ = img.shape
            
            sizes.append((w, h))
            aspect_ratios.append(w / h)
        except Exception as e:
            print(f"Error processing image {filename}: {e}")
            
    return pd.DataFrame(sizes, columns=['width', 'height']), np.array(aspect_ratios)

def plot_and_save_analysis(df, aspect_ratios):
    """
    Visualizes the analysis results and saves the plot to a subfolder.
    """
    print("\n--- Size Statistics Summary ---")
    print(df.describe())

    plt.figure(figsize=(14, 6))

    # 1. Scatter plot for width vs. height
    plt.subplot(1, 2, 1)
    plt.scatter(df['width'], df['height'], alpha=0.2, s=15, c='dodgerblue')
    plt.title('Image Size Distribution (Width vs. Height)', fontsize=14)
    plt.xlabel('Width (pixels)', fontsize=12)
    plt.ylabel('Height (pixels)', fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.6)

    # 2. Histogram for aspect ratios
    plt.subplot(1, 2, 2)
    plt.hist(aspect_ratios, bins=60, edgecolor='black', color='skyblue')
    plt.title('Image Aspect Ratio Distribution', fontsize=14)
    plt.xlabel('Aspect Ratio (Width / Height)', fontsize=12)
    plt.ylabel('Number of Images', fontsize=12)

    # Add reference lines for common aspect ratios
    common_ratios = [
        {'value': 1.0, 'color': 'r', 'label': 'Square (1:1)'},
        {'value': 16/9, 'color': 'g', 'label': 'Widescreen (16:9)'},
        {'value': 4/3, 'color': 'b', 'label': 'Standard (4:3)'}
    ]

    for ratio in common_ratios:
        plt.axvline(x=ratio['value'], color=ratio['color'], linestyle='--', label=ratio['label'])

    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.6)
    
    # Adjust layout to prevent titles from overlapping
    plt.tight_layout(pad=2.0)

    # --- Save the plot to a file ---
    # Create an 'output_plots' directory in the current working directory
    output_dir = os.path.join(os.getcwd(), 'output_plots')
    os.makedirs(output_dir, exist_ok=True)
    
    # Define the output path
    output_path = os.path.join(output_dir, 'image_size_analysis.png')
    
    # Save the figure with high resolution and a tight bounding box
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    
    print(f"\n📊 Plot saved successfully to: {os.path.abspath(output_path)}")
    
    # (Optional) Uncomment the line below if you want the plot to pop up when running the script
    plt.show()

# --- Main execution block ---
if __name__ == "__main__":
    if not os.path.isdir(IMAGE_DIR):
        print(f"Error: Directory '{IMAGE_DIR}' does not exist. Please update the IMAGE_DIR path in the script.")
    else:
        df_sizes, aspect_ratios = analyze_image_sizes(IMAGE_DIR)
        if not df_sizes.empty:
            plot_and_save_analysis(df_sizes, aspect_ratios)