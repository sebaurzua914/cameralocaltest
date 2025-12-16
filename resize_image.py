import os
from PIL import Image

input_folder = 'images/'
output_folder = 'dimencionada/'
target_size = 640

# Create the output folder if it doesn't exist
os.makedirs(output_folder, exist_ok=True)

# Get a list of all image files in the input folder
image_files = [f for f in os.listdir(input_folder) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp'))]

for image_file in image_files:
    input_path = os.path.join(input_folder, image_file)
    output_path = os.path.join(output_folder, image_file)

    try:
        with Image.open(input_path) as img:
            width, height = img.size

            if width > height:
                # Landscape image, resize based on width
                new_width = target_size
                new_height = int(height * (new_width / width))
            else:
                # Portrait or square image, resize based on height
                new_height = target_size
                new_width = int(width * (new_height / height))

            resized_img = img.resize((new_width, new_height), Image.LANCZOS)
            resized_img.save(output_path)
            print(f"Resized {image_file} to {new_width}x{new_height}")
    except Exception as e:
        print(f"Error processing {image_file}: {e}")

print("Image resizing complete.")