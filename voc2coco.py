import os
import json
import xml.etree.ElementTree as ET
from PIL import Image
from tqdm import tqdm

def get_image_extension(file_name, image_dir):
    # 尝试不同的图片后缀
    for extension in ['.jpg', '.JPG', '.png']:
        image_path = os.path.join(image_dir, file_name + extension)
        if os.path.exists(image_path):
            return extension
    return '.jpg'  # 如果没有找到，返回默认的.jpg后缀

def convert_voc_to_coco(voc_dir, coco_dir, image_set='train'):
    """
    Convert VOC format dataset to COCO format.

    :param voc_dir: Directory containing VOC dataset.
    :param coco_dir: Directory to save COCO format dataset.
    :param image_set: Image set to convert (e.g., 'train', 'val').
    """
    # Paths to VOC directories
    annotations_dir = os.path.join(voc_dir, 'annotations', image_set)
    images_dir = os.path.join(voc_dir, 'images', image_set)  # 或者其他图像存放的目录
    # image_set_file = os.path.join(voc_dir, 'ImageSets', 'Main', f'{image_set}_basenames.txt')
    image_set_file = os.path.join(voc_dir, f'{image_set}.txt')

    # 定义类别和ID映射 电科院类别 15class
    '''categories = ['fire', 'smoke', 'nest', 'dxyw', 'coated_steel_sheet', 'dustproof_net', 'tower_crane',
            'truck_crane', 'bulldozer', 'pump_truck', 'cement_mixer_truck', 'truck', 'excavator',
            'greenhouse', 'tarpaulin', 'piling_rig', 'piling_rig_b', 'piling_rig_c', 'oil_tanker_truck', 'truck_crane_b', 'sgjx', 'roller']'''
    #categories = ['tarpaulin', 'coated_steel_sheet', 'dustproof_net', 'film', 'jianzhufanghuwang', 'greenhouse', 'youli']

    categories = ['smoke']
    categories_map = {
        'smoke':'smoke',
  
    }
    '''categories_map = {
        'tarpaulin':'tarpaulin',
        'coated_steel_sheet':'coated_steel_sheet',
        'dustproof_net':'dustproof_net',
        'film':'film',
        'jianzhufanghuwang':'jianzhufanghuwang',
        'greenhouse':'greenhouse',
        'youli':'youli'
    }'''
    '''categories_map = {'nest': None,
                'truck_crane_b': None,
                'dustproof_net': None,
                'excavator': 'excavator',
                'coated_steel_sheet': None, 
                'fire': None,                    
                'smoke': None, 
                'bulldozer': None, 
                'tower_crane': None, 
                'greenhouse': None, 
                'truck_crane': 'truck_crane', 
                'piling_rig': 'piling_rig',
                'piling_rig_b': 'piling_rig_b',
                'piling_rig_c': 'piling_rig',
                'fandouche': None, 
                'sgjx': None, 'ta': None, 
                'dxyw': None, 
                'pump_truck': None, 
                'truck': None, 
                'roller': None, 
                'tarpaulin': None, 
                'cement_mixer_truck': None, 
                'dxdg': None, 
                'sgqx': None, 
                'bridge_crane': None, 
                'oil_tanker_truck': None, 
                'xxyw': None, 
                'fnss': None, 
                'construction_machinery': None,
                'fzc': None, 
                'coated_steel_sheet_a': None, 
                'other': None}'''

    category_id_map = {category: idx + 1 for idx, category in enumerate(categories)}  # 类别ID从1开始
    category_info = [{'id': idx + 1, 'name': category, 'supercategory': 'none'} for idx, category in enumerate(categories)]

    # Create COCO format JSON dictionary
    coco_format = {
        'images': [],
        'type': image_set,
        'annotations': [],
        'categories': category_info
    }

    '''if os.path.exists(image_set_file):
        # Read image set file
        with open(image_set_file, 'r') as f:
            image_filenames = f.read().strip().split()
    else:'''
    image_filenames = [f for f in os.listdir(images_dir) if f.endswith(('.jpg', '.png', '.jpeg', '.JPG', '.PNG', '.JPEG'))]

    # Iterate over image filenames
    annotation_id = 1
    for image_filename in tqdm(image_filenames):
        image_filename, extension = os.path.splitext(image_filename)
        # Construct full paths
        xml_file = os.path.join(annotations_dir, f'{image_filename}.xml')
        # extension = get_image_extension(image_filename, images_dir)
        image_file = os.path.join(images_dir, f'{image_filename}{extension}') 

        # Check if files exist
        if not os.path.exists(xml_file):
            print(f"Warning: Missing files for xml {image_filename}")
            continue
        if not os.path.exists(image_file):
            print(f"Warning: Missing files for image {image_filename}")
            continue
        
        # Read XML annotation
        try:
            tree = ET.parse(xml_file)
        except:
            print(xml_file)
            #raise
        root = tree.getroot()

        # Read image file (for width and height)
        image = Image.open(image_file)
        image_width, image_height = image.size

        # Create image entry in COCO format
        coco_image = {
            'file_name': f'{image_filename}{extension}',  # 保持原文件名
            'height': image_height,
            'width': image_width,
            'id': hash(image_filename)  # 使用哈希作为唯一ID，或者你可以使用其他方式生成ID
        }
        coco_format['images'].append(coco_image)

        # Iterate over object elements in XML
        for obj in root.findall('object'):
            category = obj.find('name').text
            
            try:
                category = categories_map[category]
            except:
                continue
            try:
                assert category in categories or category is None
            except:
                print(f'error: {category}')
                
            
            # category_id = category_id_map.get(category, 1)  # !!!此处有错误，错把其他类别识别为了1类
            category_id = category_id_map.get(category, 0)  # !!!设置一个默认类0，管理其他类，不会写入coco_format中，
            if category_id == 0:
                continue
            
            bndbox = obj.find('bndbox')
            try:
                xmin = int(bndbox.find('xmin').text)
                ymin = int(bndbox.find('ymin').text)
                xmax = int(bndbox.find('xmax').text)
                ymax = int(bndbox.find('ymax').text)
            except:
                xmin = int(float(bndbox.find('xmin').text))
                ymin = int(float(bndbox.find('ymin').text))
                xmax = int(float(bndbox.find('xmax').text))
                ymax = int(float(bndbox.find('ymax').text))
            o_width = xmax - xmin
            o_height = ymax - ymin

            coco_annotation = {
                'segmentation': [],  # For simplicity, we skip polygon segmentation
                'area': o_width * o_height,
                'iscrowd': 0,
                'image_id': hash(image_filename),  # 使用与图像相同的哈希ID
                'bbox': [xmin, ymin, o_width, o_height],
                'category_id': category_id,
                'id': annotation_id
            }
            coco_format['annotations'].append(coco_annotation)
            annotation_id += 1

    # 由于我们使用了哈希作为图像ID，因此最好对它们进行排序，以确保JSON文件的顺序性（可选）
    coco_format['images'] = sorted(coco_format['images'], key=lambda x: x['id'])
    coco_format['annotations'] = sorted(coco_format['annotations'], key=lambda x: x['id'])

    # Save COCO format JSON file
    coco_json_file = os.path.join(coco_dir, f'{image_set}.json')
    with open(coco_json_file, 'w') as f:
        json.dump(coco_format, f, indent=4)

    print(f'Converted {image_set} set from VOC to COCO format and saved to {coco_json_file}')



# 使用示例
# voc_dataset_dir = '/data1/datasets/shudian_coco'
voc_dataset_dir = '/mnt/18T/liwx/H800-Mount/DataSet/DataSet_Smoke_V2/smoke_all'
# voc_dataset_dir = './a_smoke'

convert_voc_to_coco(voc_dataset_dir, voc_dataset_dir, image_set='train')
convert_voc_to_coco(voc_dataset_dir, voc_dataset_dir, image_set='val')
#convert_voc_to_coco(voc_dataset_dir, voc_dataset_dir, image_set='test')
